"""Checks on the data that's actually published in this repo, not just the code that writes it.

The rules come from how the tools handle other people's text: the repo commits evidence,
not a copy of the company's pages. So only a capped number of excerpts are filled in,
each one is short, every crawled string links to a real public page, and the table's
shape never drifts.
"""

import csv
from pathlib import Path

import pytest

from content import config, glossary, pattern_table, strings, view
from content.cli import main

REPO_ROOT = Path(__file__).resolve().parent.parent
STRING_FILES = sorted(REPO_ROOT.glob("data/*/strings.csv"))


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_there_is_committed_data_to_check() -> None:
    assert STRING_FILES, "no data/*/strings.csv files found"


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_columns_match_the_strings_table(path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as f:
        header = next(csv.reader(f))
    assert tuple(header) == strings.COLUMNS


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_only_evidence_excerpts_are_committed(path: Path) -> None:
    limit = config.load(path.parent.name, REPO_ROOT).max_committed_excerpts
    filled = sum(1 for r in rows(path) if r["excerpt"])
    assert filled <= limit, f"{filled} excerpts committed, over the limit of {limit}"


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_excerpts_are_short(path: Path) -> None:
    too_long = [
        r["id"]
        for r in rows(path)
        if len(r["excerpt"].removesuffix(" …").split()) > strings.EXCERPT_MAX_WORDS
    ]
    assert not too_long, f"{len(too_long)} excerpts over {strings.EXCERPT_MAX_WORDS} words"


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_crawled_strings_link_to_public_pages(path: Path) -> None:
    bad = [
        r["id"]
        for r in rows(path)
        if r["method"] == "crawl" and not r["source_url"].startswith("https://")
    ]
    assert not bad, f"{len(bad)} crawled strings without an https:// source"


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_values_are_ones_the_table_allows(path: Path) -> None:
    allowed = {
        "kind": set(strings.KINDS),
        "surface": set(strings.SURFACES),
        "stage": set(strings.STAGES),
        "method": set(strings.METHODS),
    }
    for row in rows(path):
        for column, values in allowed.items():
            assert row[column] in values, f"{row['id']}: unknown {column} {row[column]!r}"


@pytest.mark.parametrize(
    "path", sorted(REPO_ROOT.glob("data/*/typed_strings.csv")), ids=lambda p: p.parent.name
)
def test_typed_app_strings_are_short(path: Path) -> None:
    limit = strings.EXCERPT_MAX_WORDS
    too_long = [r["text"] for r in rows(path) if len(r["text"].split()) > limit]
    assert not too_long, f"typed strings over {strings.EXCERPT_MAX_WORDS} words: {too_long}"


@pytest.mark.parametrize(
    "path", sorted(REPO_ROOT.glob("data/*/glossary_proposals.csv")), ids=lambda p: p.parent.name
)
def test_glossary_proposals_can_be_applied(path: Path) -> None:
    # The review page finds a proposal by its term, and an update needs a row to replace.
    proposals = rows(path)
    terms = [glossary.key(r["term"]) for r in proposals]
    assert len(terms) == len(set(terms)), "a term is proposed twice"
    have = {glossary.key(r["term"]) for r in glossary.read(path.parent / "glossary.csv")}
    for r in proposals:
        assert r["change"] in glossary.CHANGES, r["term"]
        assert r["decision"] in ("", "accept", "reject", "applied"), r["term"]
        # An applied proposal is history: its term can be renamed or removed later.
        if r["change"] == "update" and r["decision"] != "applied":
            assert glossary.key(r["term"]) in have, f"{r['term']}: no glossary row to update"


@pytest.mark.parametrize(
    "path", sorted(REPO_ROOT.glob("data/*/findings.csv")), ids=lambda p: p.parent.name
)
def test_findings_name_terms_as_the_glossary_writes_them(path: Path) -> None:
    # A finding left over from an older spelling of a term reads backwards on the Words to fix tab.
    terms = {r["term"] for r in glossary.read(path.parent / "glossary.csv")}
    stale = [
        r["term"] for r in rows(path)
        if r["standard_id"].startswith("glossary:") and r["term"] not in terms
    ]
    assert not stale


@pytest.mark.parametrize(
    "path", sorted(REPO_ROOT.glob("data/*/pattern_proposals.csv")), ids=lambda p: p.parent.name
)
def test_pattern_files_pass_their_check(path: Path) -> None:
    # The same check a person runs: `content patterns --check`. Every string ID has to be in
    # the committed strings table, so a re-crawl that changes an ID shows up here.
    target = path.parent.name
    assert main(["patterns", "--check", "--target", target, "--root", str(REPO_ROOT)]) == 0


@pytest.mark.parametrize(
    "path", sorted(REPO_ROOT.glob("data/*/patterns.csv")), ids=lambda p: p.parent.name
)
def test_every_pattern_version_can_be_read(path: Path) -> None:
    # The Patterns tab shows every version from the committed table alone, and its counts
    # come from the columns a person wrote, so the two have to agree.
    target = config.load(path.parent.name, REPO_ROOT)
    by_id = {s.id: s for s in strings.read(target.public_strings)}
    for p in pattern_table.read(path):
        versions = view.pattern_versions(p, by_id)
        assert all(v["parts"] for v in versions), f"{p['pattern_id']}: a version has no text"
        assert len(versions) == int(p["variants"]), p["pattern_id"]
        pages = {by_id[i].source_url for i in p["string_ids"].split()}
        assert len(pages) == int(p["pages"]), p["pattern_id"]


@pytest.mark.parametrize("path", STRING_FILES, ids=lambda p: p.parent.name)
def test_ids_are_unique(path: Path) -> None:
    ids = [r["id"] for r in rows(path)]
    assert len(ids) == len(set(ids))
