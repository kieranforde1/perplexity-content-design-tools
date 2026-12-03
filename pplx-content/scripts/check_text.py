#!/usr/bin/env python3
"""Check copy against the glossary. Python 3 standard library only.

Usage:
    python scripts/check_text.py draft.md other.txt en.json
    python scripts/check_text.py < draft.txt
    python scripts/check_text.py --json en.json

It prints one line per problem, as `file:line:column: message`, and exits 1 if there are
any, so a writer, a writing tool, a pre-commit hook or CI gets the same answer every time.
`--json` prints the problems as a JSON list instead. It exits 2 if a file can't be read.

A .json file is read as a strings file, the way product UI text is usually stored: every
string value is checked, and its key path takes the place of the line number
(`en.json:settings.title:1: message`).

Each line of the draft is read as one string, the way the check reads each row of its
strings table. A line that starts with # is a heading, where title case is allowed. Words in
backticks are code and aren't checked. A line that contains "check-text: ignore" isn't
checked at all, for the rare line that has to quote a word as it is.

The rules are the check's own (src/content/matching.py in the tools repo), pasted in below
by `content skill`, so a word the check passes, this script passes too:
- Words to avoid count in any case. Retired (deprecated) names count when capitalized,
  because a lowercase "space" is the general word, not the old product name.
- Terms to use are flagged when their capitals, spaces or hyphens differ from the
  glossary. All-lowercase uses are left alone: they may be the general word ("a
  project"), which only a person can tell. ALL CAPS is styling, so it's left alone too.
- Plurals and a leading company name count as the same term.
- A term inside a phrase that names something else ("Slack thread", "admin portal") isn't
  a use of it. Those phrases are the check's own, in references/exceptions.csv.
The check's page-specific exceptions, such as changelog pages and rename guides, don't
apply to a new draft, so they aren't here.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

# Filled in by `content skill`. A term can start with the company name or not.
COMPANY = "Perplexity"
GLOSSARY = Path(__file__).resolve().parent.parent / "references" / "glossary.csv"
EXCEPTIONS = Path(__file__).resolve().parent.parent / "references" / "exceptions.csv"
IGNORE = "check-text: ignore"

# ---- RULES: from src/content/matching.py in the tools repo. ----

# A capital straight after one of these starts a sentence, so it isn't a wrong capital.
SENTENCE_BREAK = re.compile(r"[.!?:;\"'“(\[]\s*$")


def strip_company(words: list[str], company: str) -> list[str]:
    if len(words) > 1 and words[0].lower() == company.lower():
        return words[1:]
    return words


def strip_possessive(form: str) -> str:
    return re.sub(r"['’]s$", "", form)


def shape(form: str, company: str) -> str:
    """The parts of a form that count as a real variant: case, spacing and hyphens.

    A plural or a leading company name is a normal grammatical choice, so both go."""
    text = " ".join(strip_company(form.split(), company))
    if len(text) > 3 and text.endswith("s") and not text.endswith("ss"):
        text = text[:-1]
    return text


def form_pattern(term: str, company: str) -> re.Pattern[str]:
    """The term in any case, with spaces or hyphens, plural or not, with or without the
    company name in front. Word boundaries keep "kill" out of "skill"."""
    words = strip_company(term.replace("-", " ").split(), company)
    if len(words[-1]) > 3:
        words[-1] = words[-1].removesuffix("s")
    body = r"[\s-]?".join(re.escape(w) for w in words)
    return re.compile(rf"\b(?:{re.escape(company)}\s+)?{body}(?:es|s)?\b", re.IGNORECASE)


def inside_identifier(text: str, start: int, end: int) -> bool:
    """True for a match that's part of a file name, URL or code ID rather than prose:
    the "SKILL" in "SKILL.md", the "deep-research" in "sonar-deep-research", and
    "sonar-pro" on its own (a lowercase name joined by a hyphen is a model or tool ID)."""
    matched = text[start:end]
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    after_next = text[end + 1] if end + 1 < len(text) else ""
    return (
        (before != "" and before in "-_/.")
        or (after != "" and after in "-_/")
        or (after == "." and after_next.isalnum())
        or ("-" in matched and matched == matched.lower())
    )


def spans_of(phrases: list[str] | tuple[str, ...], text: str) -> list[tuple[int, int]]:
    """Where each phrase appears in the text, in any case."""
    found = []
    for phrase in phrases:
        # "master the" must not match inside "master they": a phrase starts and ends at a word edge.
        edge = r"(?<![A-Za-z0-9_])" + re.escape(phrase) + r"(?![A-Za-z0-9_])"
        for m in re.finditer(edge, text, re.IGNORECASE):
            found.append((m.start(), m.end()))
    return found


def is_inside(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(s <= start and end <= e for s, e in spans)


def longer_spans(
    term: str,
    terms: list[str],
    text: str,
    company: str,
    exceptions: dict[str, list[str]] | dict[str, tuple[str, ...]],
) -> list[tuple[int, int]]:
    """Where longer glossary terms that contain this one are used in the text.

    "API Portal" and "portal" are both in the glossary. The words of "API Portal" belong
    to the longer term, so "portal" inside it isn't reported as well. A longer term only
    claims words where it is itself a use: not inside an identifier, and not inside a
    phrase that names something else."""
    own = term.lower()
    found = []
    for other in terms:
        if len(other) <= len(own) or own not in other.lower():
            continue
        elsewhere = spans_of(list(exceptions.get(other, ())), text)
        for m in form_pattern(other, company).finditer(text):
            if inside_identifier(text, m.start(), m.end()) or is_inside(*m.span(), elsewhere):
                continue
            found.append(m.span())
    return found


def is_plural(form: str) -> bool:
    words = strip_possessive(form).split()
    last = words[-1] if words else ""
    return len(last) > 3 and last.endswith("s") and not last.endswith("ss")


def squash(text: str) -> str:
    """The letters alone, in lowercase: what's left once case, spaces and hyphens go."""
    return re.sub(r"[\s-]", "", text).lower()


def title_case(text: str) -> str:
    return " ".join(w[:1].upper() + w[1:] for w in text.split())


def skips_lowercase(status: str, term: str, form: str) -> bool:
    """A retired name is a name, so a lowercase "space" is the general word, not the old
    product. Words to avoid count in any case."""
    return status == "deprecated" and form == form.lower() and term != term.lower()


def replacement_fix(term: str, use_instead: str) -> str:
    """What to do instead of a word to avoid or a retired name. A glossary row can offer
    more than one word ("stop, end"), and each is quoted on its own."""
    options = [o.strip() for o in use_instead.split(",") if o.strip()]
    if not options:
        return f"Reword without '{term}'."
    return "Use " + " or ".join(f"'{o}'" for o in options) + " instead."


def repeats_neighbor(text: str, start: int, end: int, use_instead: str) -> bool:
    """True where the word before or after a use is already the replacement, as in
    "effort preset" with "effort" to use. Swapping would say "effort effort", so the
    message offers no replacement there."""

    def bare(word: str) -> str:
        return re.sub(r"^[^a-z0-9]+|[^a-z0-9]+$", "", word.lower())

    left = re.search(r"(\S+)\s+$", text[:start])
    right = re.match(r"\s+(\S+)", text[end:])
    for option in use_instead.split(","):
        words = option.lower().split()
        if not words:
            continue
        # A two-word option repeats on its first word too: "effort level" after "effort".
        if left and bare(left.group(1)) in {words[-1], words[0]}:
            return True
        if right and bare(right.group(1)) == words[0]:
            return True
    return False


def avoid_message(form: str, reason: str, fix: str) -> str:
    """The problem for a word to avoid or a retired name: what not to write, why, and what
    to write instead. A glossary row without a reason skips the "because"."""
    why = reason.strip().rstrip(".")
    return f"Don't use '{form}', because {why}. {fix}" if why else f"Don't use '{form}'. {fix}"


def spelling_problem(
    term: str, form: str, text: str, start: int, *, labels: bool, company: str
) -> str | None:
    """How one use of a term to use is written: "" for the glossary form, the kind of
    variant otherwise, or None where it isn't compared at all.

    `labels` is True for titles, headings, nav, buttons and labels, where title case is
    allowed. A capital that starts a sentence is allowed everywhere."""
    written = shape(form, company)
    # All lowercase may be the general word ("a project"), which only a person can tell.
    if written == written.lower() and term != term.lower():
        return None
    # ALL CAPS is styling, usually a header, not a different spelling.
    if len(written) > 1 and written == written.upper() and term != term.upper():
        return None
    # "AI Assistant" names one thing. It isn't a variant of the plural term "AI assistants".
    if is_plural(term) and not is_plural(form):
        return None
    base = shape(term, company)
    allowed = {base}
    if start == 0 or SENTENCE_BREAK.search(text[:start]):
        allowed.add(base[:1].upper() + base[1:])
    if labels:
        allowed.add(title_case(base))
    lowered = {a.lower() for a in allowed}
    # "Pro Searches" loses only its "s" in shape(), leaving "Pro Searche".
    if written.endswith("e") and written[:-1].lower() in lowered:
        written = written[:-1]
    if written in allowed:
        return ""
    if written.lower() in lowered:
        return "capitalization"
    if squash(written) in {squash(a) for a in allowed}:
        return "spelling or spacing"
    return "other variant"

# ---- END OF RULES ----

# Markdown list markers and headings come before the string itself.
MARKER = re.compile(r"^\s*(?:#+|[-*>]|\d+[.)])\s+")
CODE = re.compile(r"`[^`]*`")


def problems(
    lines: list[str],
    entries: list[dict[str, str]],
    exceptions: dict[str, list[str]] | None = None,
) -> list[tuple[int, int, str, str]]:
    """(line, column, term, rule) for every problem. Lines and columns count from 1.
    `exceptions` maps a term to phrases that contain it but name something else."""
    exceptions = exceptions or {}
    patterns = {e["term"]: form_pattern(e["term"], COMPANY) for e in entries}
    all_terms = [e["term"] for e in entries]
    found = []
    for number, raw in enumerate(lines, start=1):
        if IGNORE in raw:
            continue
        marker = MARKER.match(raw)
        offset = marker.end() if marker else 0
        heading = raw.lstrip().startswith("#")
        # Blank out code so its offsets still line up with the line as written.
        text = CODE.sub(lambda m: " " * len(m.group()), raw[offset:])
        for entry in entries:
            term, status = entry["term"], entry["status"]
            longer = longer_spans(term, all_terms, text, COMPANY, exceptions)
            elsewhere = spans_of(exceptions.get(term, []), text)
            for match in patterns[term].finditer(text):
                start, end = match.span()
                form = match.group()
                if inside_identifier(text, start, end) or is_inside(start, end, elsewhere):
                    continue
                if status in ("avoid", "deprecated"):
                    if is_inside(start, end, longer) or skips_lowercase(status, term, form):
                        continue
                    use = entry["use_instead"]
                    if repeats_neighbor(text, start, end, use):
                        use = ""
                    fix = replacement_fix(term, use)
                    rule = avoid_message(form, entry.get("reason") or "", fix)
                else:
                    kind = spelling_problem(
                        term, form, text, start, labels=heading, company=COMPANY
                    ) or ""
                    if not kind:
                        continue
                    rule = f"{kind} '{form}'. Write '{term}'."
                found.append((number, offset + start + 1, term, rule))
    return sorted(found)


def read_glossary(path: Path = GLOSSARY) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as f:
        return [row for row in csv.DictReader(f) if row["term"].strip()]


def read_exceptions(path: Path = EXCEPTIONS) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    if not path.exists():
        return found
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            found.setdefault(row["term"], []).append(row["phrase"])
    return found


def json_strings(data: object, path: str = "") -> list[tuple[str, str]]:
    """(key path, text) for every string in a strings file, in file order."""
    if isinstance(data, str):
        return [(path or "(root)", data)]
    if isinstance(data, dict):
        found = []
        for key, value in data.items():
            found += json_strings(value, f"{path}.{key}" if path else str(key))
        return found
    if isinstance(data, list):
        found = []
        for n, value in enumerate(data):
            found += json_strings(value, f"{path}[{n}]")
        return found
    return []


def check_source(
    name: str,
    text: str,
    entries: list[dict[str, str]],
    exceptions: dict[str, list[str]],
) -> list[dict[str, object]]:
    """Problems in one file's text. A .json file is checked string by string."""
    found = []
    if name.endswith(".json"):
        for key, value in json_strings(json.loads(text)):
            for _, column, term, rule in problems(value.splitlines(), entries, exceptions):
                found.append(
                    {"file": name, "key": key, "column": column, "term": term, "rule": rule}
                )
        return found
    for line, column, term, rule in problems(text.splitlines(), entries, exceptions):
        found.append({"file": name, "line": line, "column": column, "term": term, "rule": rule})
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check copy against the glossary.")
    parser.add_argument("files", nargs="*", help="Files to check. None reads standard input.")
    parser.add_argument("--json", action="store_true", help="Print the problems as JSON.")
    args = parser.parse_args(argv)
    entries, exceptions = read_glossary(), read_exceptions()
    found: list[dict[str, object]] = []
    try:
        if not args.files:
            found = check_source("<stdin>", sys.stdin.read(), entries, exceptions)
        for name in args.files:
            text = Path(name).read_text(encoding="utf-8")
            found += check_source(name, text, entries, exceptions)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f"check_text.py: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(found, ensure_ascii=False, indent=2))
    else:
        for p in found:
            where = p["key"] if "key" in p else p["line"]
            print(f"{p['file']}:{where}:{p['column']}: {p['rule']}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
