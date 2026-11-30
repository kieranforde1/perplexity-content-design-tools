#!/usr/bin/env python3
"""Check copy against the glossary. Python 3 standard library only.

Usage:
    python scripts/check_text.py draft.md other.txt en.json
    python scripts/check_text.py < draft.txt
    python scripts/check_text.py --json en.json

It prints one line per problem, as `file:line:column: rule`, and exits 1 if there are
any, so a writer, a writing tool, a pre-commit hook or CI gets the same answer every time.
`--json` prints the problems as a JSON list instead. It exits 2 if a file can't be read.

A .json file is read as a strings file, the way product UI text is usually stored: every
string value is checked, and its key path takes the place of the line number
(`en.json:settings.title:1: rule`).

Each line of the draft is read as one string, the way the audit reads each row of its
table. A line that starts with # is a heading, where title case is allowed. Words in
backticks are code and aren't checked. A line that contains "check-text: ignore" isn't
checked at all, for the rare line that has to quote a word as it is.

The rules are the audit's own (src/audit/matching.py in the audit repo), pasted in below
by `audit skill`, so a word the audit passes, this script passes too:
- Words to avoid count in any case. Retired (deprecated) names count when capitalized,
  because a lowercase "space" is the general word, not the old product name.
- Terms to use are flagged when their capitals, spaces or hyphens differ from the
  glossary. All-lowercase uses are left alone: they may be the general word ("a
  project"), which only a person can tell. ALL CAPS is styling, so it's left alone too.
- Plurals and a leading company name count as the same term.
- A term inside a phrase that names something else ("Slack thread", "admin portal") isn't
  a use of it. Those phrases are the audit's own, in references/exceptions.csv.
The audit's page-specific exceptions, such as changelog pages and rename guides, don't
apply to a new draft, so they aren't here.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

# Filled in by `audit skill`. A term can start with the company name or not.
COMPANY = "{{display_name}}"
GLOSSARY = Path(__file__).resolve().parent.parent / "references" / "glossary.csv"
EXCEPTIONS = Path(__file__).resolve().parent.parent / "references" / "exceptions.csv"
IGNORE = "check-text: ignore"

# ---- RULES: `audit skill` pastes src/audit/matching.py's rules in place of this import. ----
from audit.matching import (  # noqa: E402
    form_pattern,
    inside_identifier,
    is_inside,
    skips_lowercase,
    spans_of,
    spelling_problem,
)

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
            # A longer glossary term that contains this one ("API Portal" holds "portal")
            # already reports those words, so they aren't reported twice.
            longer = [
                m.span()
                for other in entries
                if len(other["term"]) > len(term) and term.lower() in other["term"].lower()
                for m in patterns[other["term"]].finditer(text)
            ]
            elsewhere = spans_of(exceptions.get(term, []), text)
            for match in patterns[term].finditer(text):
                start, end = match.span()
                form = match.group()
                if inside_identifier(text, start, end) or is_inside(start, end, elsewhere):
                    continue
                if status in ("avoid", "deprecated"):
                    if is_inside(start, end, longer) or skips_lowercase(status, term, form):
                        continue
                    kind = "deprecated name" if status == "deprecated" else "avoided term"
                    replacement = entry["use_instead"].strip()
                    fix = f"Use '{replacement}' instead." if replacement else (
                        f"Reword without '{term}'."
                    )
                else:
                    kind = spelling_problem(
                        term, form, text, start, labels=heading, company=COMPANY
                    ) or ""
                    if not kind:
                        continue
                    fix = f"Write '{term}'."
                rule = f"{kind} '{form}'. {fix}"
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
