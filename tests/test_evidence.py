import csv
from pathlib import Path

from content import config, evidence, strings


def make(text: str, method: str = "crawl") -> strings.String:
    return strings.build(
        text, "sentence", "https://docs.example.com/a", "docs", "other", "2026-11-25", method
    )


def target(root: Path, limit: int = 500, per_finding: int = 5) -> config.Target:
    (root / "targets").mkdir()
    (root / "targets" / "example.yaml").write_text(
        "name: example\nsources:\n  - name: docs\n    surface: docs\n"
        "    urls: [https://docs.example.com/a]\n"
        f"max_committed_excerpts: {limit}\nevidence_per_finding: {per_finding}\n"
    )
    return config.load("example", root)


def write_findings(t: config.Target, *string_ids: list[str]) -> None:
    t.data_dir.mkdir(parents=True, exist_ok=True)
    with (t.data_dir / "findings.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["finding_id", "string_ids"])
        writer.writerows([(f"f{n}", " ".join(ids)) for n, ids in enumerate(string_ids)])


def test_each_finding_keeps_only_its_first_few_excerpts(tmp_path: Path) -> None:
    t = target(tmp_path, per_finding=2)
    a, b, c, d = (make(f"Finding sentence {n}.") for n in "abcd")
    write_findings(t, [a.id, b.id, c.id], [d.id])
    evidence.write_public_copy(t, [a, b, c, d], log=lambda _: None)
    committed = strings.read(t.public_strings)
    assert [s.excerpt for s in committed] == [a.excerpt, b.excerpt, "", d.excerpt]


def test_each_version_of_a_pattern_keeps_one_excerpt(tmp_path: Path) -> None:
    t = target(tmp_path)
    first = make("Ask your admin to turn it on.")
    # The same text on another page shares the hash, so it's the same version.
    same = strings.build(
        first.excerpt, "sentence", "https://docs.example.com/b", "docs", "other",
        "2026-11-25", "crawl",
    )
    other = make("Contact your administrator.")
    t.data_dir.mkdir(parents=True, exist_ok=True)
    with t.pattern_table.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["pattern_id", "string_ids"])
        writer.writerow(["ask-admin", f"{first.id} {same.id} {other.id}"])
    evidence.write_public_copy(t, [first, same, other], log=lambda _: None)
    committed = strings.read(t.public_strings)
    assert [s.excerpt for s in committed] == [first.excerpt, "", other.excerpt]


def test_findings_evidence_counts_towards_the_limit(tmp_path: Path) -> None:
    t = target(tmp_path, limit=1)
    a, b = make("First finding sentence."), make("Second finding sentence.")
    write_findings(t, [a.id, b.id])
    messages: list[str] = []
    assert evidence.write_public_copy(t, [a, b], log=messages.append) == 2
    assert any("over the limit of 1" in m for m in messages)


def test_only_cited_and_typed_rows_keep_their_excerpt() -> None:
    cited, other, mine = make("Cited sentence here."), make("Other sentence here."), make(
        "My typed string here.", "typed"
    )
    public = evidence.public_copy([cited, other, mine], {cited.id})
    assert [s.excerpt for s in public] == [cited.excerpt, "", mine.excerpt]
    # Everything else about each row stays the same.
    assert [s.id for s in public] == [cited.id, other.id, mine.id]
    assert [s.hash for s in public] == [cited.hash, other.hash, mine.hash]


def test_going_over_the_limit_is_reported(tmp_path: Path) -> None:
    t = target(tmp_path, limit=1)
    messages: list[str] = []
    rows = [make("One typed string.", "typed"), make("Two typed strings.", "typed")]
    assert evidence.write_public_copy(t, rows, log=messages.append) == 2
    assert any("over the limit of 1" in m for m in messages)


def test_viewer_falls_back_to_the_committed_copy(tmp_path: Path) -> None:
    t = target(tmp_path)
    assert evidence.load_table(t) == ([], False)
    strings.write(t.public_strings, [make("Committed row.")])
    rows, full = evidence.load_table(t)
    assert len(rows) == 1 and not full
    strings.write(t.local_strings, [make("Local row."), make("Another local row.")])
    rows, full = evidence.load_table(t)
    assert len(rows) == 2 and full
    # The evidence-only build skips the local copy even when it's there.
    rows, full = evidence.load_table(t, committed_only=True)
    assert [s.excerpt for s in rows] == ["Committed row."] and not full


def test_a_window_keeps_the_flagged_words_and_a_few_around_them() -> None:
    text = "one two three four five six seven eight nine ten eleven twelve"
    start = text.index("seven")
    expected = "… five six seven eight nine ten eleven twelve"
    assert evidence.window(text, start, start + 5) == expected
    assert evidence.window(text, 0, 3) == "one two three four five six seven eight …"
    assert evidence.window("Short one.", 0, 5) == "Short one."


def write_glossary_finding(t: config.Target, term: str, string_ids: list[str]) -> None:
    t.data_dir.mkdir(parents=True, exist_ok=True)
    (t.data_dir / "glossary.csv").write_text(
        "term,status,use_instead,reason,definition,basis,source_url\n"
        f"{term},avoid,,,,recommendation,\n"
    )
    with (t.data_dir / "findings.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["finding_id", "standard_id", "string_ids"])
        writer.writerow(["f0", f"glossary:{term}", " ".join(string_ids)])


def write_full_text(t: config.Target, rows: list[strings.String], texts: list[str]) -> None:
    t.cache_dir.mkdir(parents=True, exist_ok=True)
    with t.full_text.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "text"])
        writer.writerows([(s.id, text) for s, text in zip(rows, texts, strict=True)])


def test_flagged_strings_past_the_first_few_keep_a_window(tmp_path: Path) -> None:
    t = target(tmp_path, per_finding=1)
    texts = [
        "Our docs simply explain how to set up the account.",
        "Once the account is ready you can simply turn on the setting from the menu.",
    ]
    first, second = (make(text) for text in texts)
    write_glossary_finding(t, "simply", [first.id, second.id])
    write_full_text(t, [first, second], texts)
    evidence.write_public_copy(t, [first, second], log=lambda _: None)
    committed = strings.read(t.public_strings)
    assert committed[0].excerpt == first.excerpt
    assert committed[1].excerpt == "… you can simply turn on the setting from …"


def test_no_window_without_the_full_text(tmp_path: Path) -> None:
    t = target(tmp_path, per_finding=0)
    flagged = make("You can simply turn it on.")
    write_glossary_finding(t, "simply", [flagged.id])
    evidence.write_public_copy(t, [flagged], log=lambda _: None)
    assert strings.read(t.public_strings)[0].excerpt == ""
