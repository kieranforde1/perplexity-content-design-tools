"""`content view`: build one offline HTML page to browse the glossary, patterns and evidence.

The page has all its data built in, so it opens from disk with no server and loads
nothing from the web. Text from crawled pages is inserted as plain text, never as HTML.
`content review` serves the same page with editing switched on.

`--evidence-only` builds from committed data alone and keeps only strings with an
excerpt, so the page is small and holds nothing the repo doesn't.

Readers see a string as a "string". The code keeps the name `string`, because the
strings.csv data contract is locked.
"""

from __future__ import annotations

import csv
import html
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict
from datetime import date
from pathlib import Path

from content import check, evidence, glossary, pattern_table, precision, strings, typed
from content.config import Target
from content.strings import String
from content.terms import AUTHORITY

HERE = Path(__file__).parent
TEMPLATE = HERE / "viewer.html"
PLACEHOLDER = "__PAGE_DATA__"
# The page's style and script are kept in their own files to be readable, and pasted in
# at build time so the built page is still one file that works offline.
PARTS = {
    "__VIEWER_CSS__": HERE / "viewer.css",
    "__VIEWER_JS__": HERE / "viewer.js",
    "__CHECK_TEXT_JS__": HERE / "viewer_check.js",
}
# The company name is written into the title at build time, so a reader that
# doesn't run scripts, such as a link preview, still sees what the page is.
COMPANY = "__COMPANY__"

# A pattern proposal's note can start with advice for the team. Only that first sentence
# is shown, because the rest of the note is about how the draft was made.
HOW_TO_USE = "How to use it:"


def embed(data: object) -> str:
    """JSON that is safe inside a <script> tag: no '<' can close the tag early."""
    return json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")


def read_csv(path: Path | None) -> list[dict[str, str]]:
    if path is None or not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def overview(
    rows: list[String],
    glossary_rows: list[dict[str, str]],
    findings: Sequence[Mapping[str, str]],
    pattern_rows: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """The numbers in the front page's steps. Counted before an evidence-only build drops
    rows, because the committed table still has every row, only without most excerpts."""
    return {
        # Typed app strings have no public page, so only crawled rows count as pages.
        "pages": len({s.source_url for s in rows if s.method == "crawl"}),
        "app_strings": sum(1 for s in rows if s.method == "typed"),
        "strings": len(rows),
        "glossary_terms": len(glossary_rows),
        # A string that breaks two rules is counted once.
        "breaking_strings": len({i for f in findings for i in f["string_ids"].split()}),
        "rules": len({f["standard_id"] for f in findings}),
        # The Words to fix tab lists terms only, so it counts the strings that break one.
        "term_strings": len({
            i for f in findings if f["standard_id"].startswith("glossary:")
            for i in f["string_ids"].split()
        }),
        "patterns": len(pattern_rows),
    }


# The Words to fix tab's default order: the problems a newcomer understands at once come first, so
# one message in many wordings, then old names and two spellings of one thing. Style
# choices come last.
READING_ORDER = (
    check.PATTERN_CATEGORY, "retired name", "other variant", "avoided term",
    "capitalization", "spelling or spacing",
)
# A finding's `written` column quotes up to three forms, each with its count.
QUOTED_FORM = re.compile(r"'(.*?)' \(\d+\)(?:, |$)")


def string_parts(text: str, spans: list[tuple[int, int]]) -> list[tuple[str, bool]]:
    """The text cut into pieces, each marked True if it breaks the rule."""
    parts: list[tuple[str, bool]] = []
    at = 0
    for start, end in sorted(spans):
        if start < at:
            continue
        if start > at:
            parts.append((text[at:start], False))
        parts.append((text[start:end], True))
        at = end
    if at < len(text):
        parts.append((text[at:], False))
    return parts


# A word on the Patterns tab: letters and digits, with any hyphen, apostrophe or underscore
# inside it, so "Expert-level" and "Perplexity's" are one word each.
WORD = re.compile(r"\w+(?:['’-]\w+)*")


def unused_words(text: str, wording: str) -> list[tuple[int, int]]:
    """Where `text` has words that `wording` doesn't use, ignoring capitals. Words next to
    each other are marked as one, so a changed phrase reads as one change."""
    used = {w.lower() for w in WORD.findall(wording)}
    spans: list[tuple[int, int]] = []
    for m in WORD.finditer(text):
        if m.group().lower() in used:
            continue
        if spans and not text[spans[-1][1]:m.start()].strip():
            spans[-1] = (spans[-1][0], m.end())
        else:
            spans.append((m.start(), m.end()))
    return spans


def rule_kind(source: str, entry: dict[str, str] | None) -> str:
    """How the Words to fix tab states a rule: "pattern" (one string to reuse), "write" (the
    glossary form), "replace" or "retired" (a word and what to use instead), or "avoid"
    (a word with nothing to use instead)."""
    if entry is None:
        return "pattern" if source == "pattern" else "avoid"
    if entry["status"] == "use":
        return "write"
    if not entry["use_instead"].strip():
        return "avoid"
    return "retired" if entry["status"] == "deprecated" else "replace"


# Words to avoid whose forms are separate glossary rows: "enable", "Enabled", "enabling".
VERBS = ("enable", "disable", "kill", "leverage")


def family(entry: dict[str, str]) -> str:
    """The verb a term is a form of, or ''."""
    term = entry["term"].lower()
    for verb in VERBS:
        stem = verb.removesuffix("e")
        if term in (verb, verb + "s", stem + "ed", stem + "ing"):
            return verb
    return ""


def row_groups(
    by_rule: dict[str, list[dict[str, str]]], entries: dict[str, dict[str, str]]
) -> list[list[str]]:
    """Which standards share a row on the Words to fix tab. Words with the same status go
    together when they're forms of one verb, or have the same replacement. Each group
    lists the standard with the most strings first."""
    groups: dict[str, list[str]] = {}
    for standard_id in by_rule:
        source, _, name = standard_id.partition(":")
        entry = entries.get(name) if source == "glossary" else None
        key = standard_id
        if entry and entry["status"] != "use" and entry["use_instead"].strip():
            same = family(entry) or entry["use_instead"].strip().lower()
            key = f"{entry['status']}:{same}"
        groups.setdefault(key, []).append(standard_id)

    def size(standard_id: str) -> int:
        return len({i for f in by_rule[standard_id] for i in f["string_ids"].split()})

    return [sorted(g, key=lambda s: (-size(s), s.lower())) for g in groups.values()]


def check_rules(
    findings: list[dict[str, str]],
    glossary_rows: list[dict[str, str]],
    wordings: dict[str, str],
    by_id: dict[str, String],
    company: str,
    other_things: Mapping[str, tuple[str, ...]] | None = None,
    messages: Mapping[str, str] | None = None,
) -> list[dict[str, object]]:
    """One row per rule for the Words to fix tab. A rule can have several findings, one per
    surface or kind of variant, so they're put together and each string counted once.

    Strings with text in this build are listed with the words that break the rule marked.
    The rest are counted, with the pages they're on, so the reader can still open them.
    `wordings` is each pattern's shared wording, and `messages` its one-sentence message,
    both by pattern_id."""
    by_rule: dict[str, list[dict[str, str]]] = {}
    for f in findings:
        by_rule.setdefault(f["standard_id"], []).append(f)
    entries = {g["term"]: g for g in glossary_rows}
    ranked: list[tuple[tuple[int, int, str], dict[str, object]]] = []
    for standards in row_groups(by_rule, entries):
        standard_id = standards[0]
        group = [f for s in standards for f in by_rule[s]]
        source, _, name = standard_id.partition(":")
        entry = entries.get(name) if source == "glossary" else None
        members = [
            entries[n] for n in (s.partition(":")[2] for s in standards) if n in entries
        ] if source == "glossary" else []
        if members:
            name = ", ".join(m["term"] for m in members)
        kind = rule_kind(source, entry)
        categories = [c for c in READING_ORDER if any(f["category"] == c for f in group)]
        ids = list(dict.fromkeys(i for f in group for i in f["string_ids"].split()))
        forms = list(dict.fromkeys(
            form for f in group for form in QUOTED_FORM.findall(f["written"])
        ))
        marked: list[dict[str, object]] = []
        unmarked: list[dict[str, object]] = []
        hidden: list[str] = []
        for string_id in ids:
            s = by_id.get(string_id)
            if s and s.excerpt:
                spans = [
                    span
                    for m in members
                    for span in check.marks(
                        m, s.excerpt, s.kind, company, (other_things or {}).get(m["term"], ())
                    )
                ]
                # An excerpt stops at 20 words, so the words that break a glossary rule
                # can fall past its end. Strings that show them go first.
                (marked if spans or not entry else unmarked).append({
                    "id": string_id,
                    "surface": s.surface,
                    "parts": string_parts(s.excerpt, spans),
                    "source_url": s.source_url,
                })
            else:
                hidden.append(s.source_url if s else "")
        shown = marked + unmarked
        surfaces = {s for f in group for s in f["surfaces"].split()}
        rule: dict[str, object] = {
            "standard_id": standard_id,
            "kind": kind,
            "term": name,
            "members": [
                {
                    "term": m["term"],
                    "use_instead": m["use_instead"].strip(),
                    "reason": (m.get("reason") or "").strip(),
                }
                for m in members
            ],
            "use_instead": entry["use_instead"].strip() if entry else "",
            "reason": (entry.get("reason") or "").strip() if entry else "",
            "message": (messages or {}).get(name, "") if source == "pattern" else "",
            "wording": wordings.get(name, "") if source == "pattern" else "",
            # Only other spellings are shown next to the rule. A word to avoid is wrong in
            # any form, but every form is searchable.
            "forms": forms if source == "glossary" else [],
            "categories": categories,
            "count": len(ids),
            "surfaces": [s for s in AUTHORITY if s in surfaces],
            "strings": shown,
            "more": {
                "strings": len(hidden),
                "pages": list(dict.fromkeys(url for url in hidden if url)),
            },
        }
        rank = READING_ORDER.index(categories[0]) if categories else len(READING_ORDER)
        ranked.append(((rank, -len(ids), name.lower()), rule))
    return [rule for _, rule in sorted(ranked, key=lambda pair: pair[0])]


def how_to_use(note: str) -> str:
    """The first sentence after "How to use it:" in a proposal's note, or blank."""
    if not note.startswith(HOW_TO_USE):
        return ""
    rest = note.removeprefix(HOW_TO_USE).strip()
    return re.split(r"(?<=\.)\s+(?=[A-Z])", rest, maxsplit=1)[0]


# The surfaces a person reads inside the product, which the viewer can filter to.
PRODUCT_SURFACES = ("web-app", "ios-app", "comet")


def pattern_reasons(
    texts: list[tuple[str, str]],
    glossary_rows: list[dict[str, str]],
    company: str,
    other_things: Mapping[str, tuple[str, ...]],
) -> list[dict[str, str]]:
    """Why today's versions need changing, where the glossary says: each word to avoid or
    retired name used in them, once, with its reason. `texts` is (text, kind) pairs."""
    found: dict[str, dict[str, str]] = {}
    for text, kind in texts:
        hits = [
            (start, end, entry)
            for entry in glossary_rows
            if entry["status"] != "use" and (entry.get("reason") or "").strip()
            for start, end in check.marks(
                entry, text, kind, company, other_things.get(entry["term"], ())
            )
        ]
        for start, end, entry in hits:
            # "portal" inside "API Portal" belongs to the longer term.
            if any(s <= start and end <= e and e - s > end - start for s, e, _ in hits):
                continue
            found.setdefault(
                entry["term"], {"term": entry["term"], "reason": entry["reason"].strip()}
            )
    return list(found.values())


def pattern_versions(pattern: dict[str, str], by_id: dict[str, String]) -> list[dict[str, object]]:
    """The pattern's strings put together by text, so each version is shown once with all
    its pages, the version on the most pages first.

    Strings with the same text share a hash. The committed table keeps every row's hash, so
    this works from committed data too, where most strings have no excerpt. Each version
    has the words the shared wording doesn't use marked."""
    groups: dict[str, list[String]] = {}
    for string_id in pattern.get("string_ids", "").split():
        s = by_id.get(string_id)
        if s:
            groups.setdefault(s.hash, []).append(s)
    versions = []
    for group in groups.values():
        text = next((s.excerpt for s in group if s.excerpt), "")
        pages = list(dict.fromkeys(s.source_url for s in group))
        in_product = any(s.surface in PRODUCT_SURFACES for s in group)
        parts = string_parts(text, unused_words(text, pattern["shared_wording"]))
        versions.append((pages, parts, in_product))
    versions.sort(key=lambda v: -len(v[0]))
    return [
        {"parts": parts, "pages": pages, "product": in_product}
        for pages, parts, in_product in versions
    ]


def read_patterns(
    target: Target, by_id: dict[str, String], glossary_rows: list[dict[str, str]]
) -> list[dict[str, object]]:
    """patterns.csv, each row with its how-to-use line from the proposal, its versions and
    the glossary's reasons for changing them."""
    advice = {
        p["pattern_id"]: how_to_use(p.get("note", ""))
        for p in pattern_table.read(target.pattern_proposals)
    }
    places = pattern_table.read_places(target.pattern_places)
    rows: list[dict[str, object]] = []
    for p in pattern_table.read(target.pattern_table):
        used = [by_id[i] for i in p.get("string_ids", "").split() if i in by_id]
        rows.append({
            **p,
            "how_to_use": advice.get(p["pattern_id"], ""),
            "first": p["pattern_id"] == target.patterns.first,
            "places": places.get(p["pattern_id"], []),
            "versions": pattern_versions(p, by_id),
            "reasons": pattern_reasons(
                [(s.excerpt, s.kind) for s in used if s.excerpt],
                glossary_rows, target.display_name, target.check.other_things,
            ),
        })
    return rows


def build_data(
    target: Target, today: date, *, editable: bool = False, evidence_only: bool = False
) -> dict[str, object]:
    rows, full = evidence.load_table(target, committed_only=evidence_only)
    # Rules are resolved before rows are dropped, so a rule still links to the page for a
    # string whose excerpt isn't in this build.
    by_id = {s.id: s for s in rows}
    findings = read_csv(target.data_dir / "findings.csv")
    glossary_rows = glossary.read(target.glossary)
    patterns = read_patterns(target, by_id, glossary_rows)
    wordings = {str(p["pattern_id"]): str(p["shared_wording"]) for p in patterns}
    messages = {str(p["pattern_id"]): str(p["message"]) for p in patterns}
    rules = check_rules(
        findings, glossary_rows, wordings, by_id, target.display_name, target.check.other_things,
        messages,
    )
    numbers = overview(rows, glossary_rows, findings, patterns)
    if evidence_only:
        rows = [s for s in rows if s.excerpt]
    terms = read_csv(target.data_dir / "terms.csv")
    # Said on the Source data tab of a local build whose strings have mostly no text. The
    # published copy shows only the evidence, and says nothing about it.
    notice = ""
    if not full and not evidence_only:
        notice = (
            "Most of the strings' text isn't on this computer. Run `content extract` to get it."
        )
    return {
        "display_name": target.display_name,
        "editable": editable,
        "today": today.isoformat(),
        "notice": notice,
        "overview": numbers,
        "values": {"surface": sorted({s.surface for s in rows})},
        "allowed": {
            "kind": list(strings.KINDS),
            "surface": list(strings.SURFACES),
            "stage": list(strings.STAGES),
            "glossary_status": list(glossary.STATUSES),
            "glossary_basis": list(glossary.BASES),
            # The Words to fix tab offers categories in this order.
            "finding_category": list(READING_ORDER),
        },
        "terms": terms,
        # The About tab's counts, read from the files, so its steps stay right after a re-run.
        "about": {
            "candidates": len(read_csv(target.data_dir / "term_candidates.csv")),
            "sample": sum(1 for r in precision.read(target) if r.get("right")),
        },
        "glossary": glossary_rows,
        "try_samples": list(target.try_samples),
        # The Try it box skips the same phrases the check and the skill skip.
        "check_exceptions": {
            term: list(phrases) for term, phrases in target.check.other_things.items()
        },
        # Drafts for the reviewer only, so the plain and evidence-only pages leave them out.
        "glossary_proposals": (
            read_csv(target.data_dir / "glossary_proposals.csv") if editable else []
        ),
        # The rows a person marks in review mode, with each string's text to read.
        "precision_sample": [
            {**r, "excerpt": by_id[r["string_id"]].excerpt if r["string_id"] in by_id else ""}
            for r in precision.read(target)
        ] if editable else [],
        "rules": rules,
        # Hand-marked accuracy, by kind of problem: [right, marked]. Empty until a person marks
        # the precision sample.
        "precision": {c: list(v) for c, v in precision.score(precision.read(target)).items()},
        "patterns": patterns,
        "typed_strings": typed.read(target.typed_strings),
        "strings": [asdict(s) for s in rows],
    }


def render(
    target: Target,
    *,
    editable: bool = False,
    evidence_only: bool = False,
    today: date | None = None,
) -> str:
    data = build_data(
        target, today or date.today(), editable=editable, evidence_only=evidence_only
    )
    page = TEMPLATE.read_text(encoding="utf-8")
    for placeholder, path in PARTS.items():
        page = page.replace(placeholder, path.read_text(encoding="utf-8").rstrip("\n"))
    page = page.replace(COMPANY, html.escape(target.display_name))
    return page.replace(PLACEHOLDER, embed(data))


def run(
    target: Target,
    *,
    evidence_only: bool = False,
    today: Callable[[], date] = date.today,
    log: Callable[[str], None] = print,
) -> Path:
    # A separate file, so the evidence build never overwrites the full one.
    name = "evidence.html" if evidence_only else "index.html"
    out = target.root / "viewer" / target.name / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(target, evidence_only=evidence_only, today=today()), encoding="utf-8")
    log(f"Wrote {out} ({out.stat().st_size / 1_000_000:.1f} MB). Open it in a browser.")
    return out
