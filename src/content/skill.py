"""`content skill`: build a content skill from the glossary and the patterns.

The skill is what a writer, or an AI writing tool, uses on new text: the settled terms,
the strings to reuse, and a script that checks a draft the same way every time. It's
written to a folder at the top of the repo, named by the config's `skill.name`, and
committed.

SKILL.md holds the principles and the way of working, and stays under 150 lines, because a
long skill file costs space every time the skill loads. The lists of retired names and
words to avoid, the full glossary and the pattern strings live in references/, so they're
read when needed. A short instructions-for-other-tools.md can be copied into another AI
tool's own instructions file.

Everything in it comes from committed data (glossary.csv, patterns.csv, the "How to
use it:" start of each note in pattern_proposals.csv, the config's check exceptions and
the hand-written do and don't pairs in skill_examples.md),
so the check and the skill work from the same rules. There's no build date: the only
dates are the evidence range, taken from the strings table. So the same data always
gives the same files, and a test can compare the committed copy with a fresh build.

The layout of SKILL.md is in skill_template.md. The check script is skill_check_text.py,
copied with the company name filled in.
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable
from pathlib import Path

from content import glossary, pattern_table, patterns, strings
from content.config import Target

VERSION = "0.4"
TEMPLATE = Path(__file__).parent / "skill_template.md"
SCRIPT = Path(__file__).parent / "skill_check_text.py"
MATCHING = Path(__file__).parent / "matching.py"
RULES_START = "# ---- RULES:"
RULES_END = "# ---- END OF RULES ----"
PATTERN_COLUMNS = ("pattern_id", "message", "shared_wording", "how_to_use", "question")
EXCEPTION_COLUMNS = ("term", "phrase")
HOW_TO_USE = "How to use it:"
# Do and don't pairs a person writes for one company, beside its glossary. Optional.
EXAMPLES = "skill_examples.md"
EXAMPLES_REFERENCE = (
    "\n- `references/examples.md`: do and don't pairs for terms, patterns and guardrails. Read it "
    "when a request pushes against a term, a pattern or a limit of this skill."
)
# Benchmark prompts that don't depend on the data. The rest are built from it.
GENERAL_PROMPTS = (
    "Write the empty state for a list the reader hasn't added anything to yet.",
    "Decide whether a new feature name belongs in the glossary, and say what evidence it needs.",
    "Check a short help article that names one plan two ways, and return the QA report.",
)


def skill_dir(target: Target) -> Path:
    return target.root / target.skill_name


def to_csv(columns: tuple[str, ...], rows: list[dict[str, str]]) -> str:
    """A CSV file's text, with plain newlines so the output is the same on every machine."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def cell(text: str) -> str:
    """Text that's safe inside a Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def how_to_use(note: str) -> str:
    """The first sentence after "How to use it:" in a proposal's note, or ''.

    The rest of a note explains how the draft was made, which is for the reviewer, not
    the writer."""
    note = note.strip()
    if not note.startswith(HOW_TO_USE):
        return ""
    return patterns.SENTENCE_END.split(note.removeprefix(HOW_TO_USE).strip())[0]


def evidence_dates(target: Target) -> tuple[str, str]:
    """The first and last capture dates in the committed strings table."""
    with target.public_strings.open(newline="", encoding="utf-8") as f:
        dates = sorted({r["captured_on"] for r in csv.DictReader(f) if r["captured_on"]})
    if not dates:
        raise ValueError(f"No capture dates in {target.public_strings}")
    return dates[0], dates[-1]


def brand_link(target: Target) -> str:
    """A link to the company's brand page, if the config lists one."""
    for source in target.sources:
        if source.surface == "brand" and source.urls:
            return f" ({source.urls[0]})"
    return ""


def alphabetical(text: str) -> str:
    return text.lower()


def terms_section(entries: list[dict[str, str]], company: str) -> str:
    """The two lists of terms, for references/terms.md. Everything else about a term,
    including the words to use, is in references/glossary.csv."""
    bases = {b: sum(1 for e in entries if e["basis"] == b) for b in glossary.BASES}
    lines = [
        f"`references/glossary.csv` has {len(entries)} terms. {bases['published']} come "
        f"from {company}'s own pages, {bases['observed']} from how its public text uses "
        f"them, and {bases['recommendation']} are the reviewer's suggestions.",
        "",
        "### Retired names",
        "",
        "| Retired name | Current name |",
        "| --- | --- |",
    ]
    retired = [e for e in entries if e["status"] == "deprecated"]
    for e in sorted(retired, key=lambda e: alphabetical(e["term"])):
        lines.append(f"| {cell(e['term'])} | {cell(e['use_instead'])} |")
    # Words with the same replacement share a row, so the table stays short. Rows sort by
    # the first word to avoid, so a writer can find a word quickly.
    by_replacement: dict[str, list[str]] = {}
    for e in entries:
        if e["status"] == "avoid":
            replacement = e["use_instead"].strip() or "Reword without it"
            by_replacement.setdefault(replacement, []).append(e["term"])
    avoid_rows = [
        (sorted(avoided, key=alphabetical), replacement)
        for replacement, avoided in by_replacement.items()
    ]
    avoid_rows.sort(key=lambda row: alphabetical(row[0][0]))
    lines += ["", "### Words to avoid", "", "| Avoid | Instead |", "| --- | --- |"]
    for avoided, replacement in avoid_rows:
        lines.append(f"| {cell(', '.join(avoided))} | {cell(replacement)} |")
    return "\n".join(lines)


def patterns_section(
    rows: list[dict[str, str]], company: str,
    places: dict[str, list[dict[str, str]]] | None = None,
) -> str:
    """Which messages already have a string. The strings themselves, how to use them and
    the open questions are in references/patterns.csv."""
    lines = [
        f"These {len(rows)} messages each have one string to reuse, in "
        f"`references/patterns.csv`. The strings are the reviewer's suggestions, not "
        f"wording {company} has published.",
        "",
    ]
    for row in rows:
        lines.append(f"- `{row['pattern_id']}`: {row['message']}")
        for x in (places or {}).get(row["pattern_id"], []):
            lines.append(f"  - {x['place']}: {x['wording']}")
    if places:
        lines += ["", "Where a place has its own wording above, use that wording there."]
    return "\n".join(lines)


def design_md_section(
    entries: list[dict[str, str]], rows: list[dict[str, str]], company: str
) -> str:
    """The "Voice & Content Strategy" section of a DESIGN.md (the format at
    github.com/google-labs-code/design.md), for a design system's own file. It is prose
    only, and covers what the glossary and the patterns settle: terms and shared strings.
    Tone of voice is the Brand Hub's."""

    def quoted(words: list[str]) -> str:
        names = [f'"{w}"' for w in words]
        return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]

    def uses(status: str) -> list[str]:
        """One line for each replacement, with every word it replaces."""
        groups: dict[str, list[str]] = {}
        for e in entries:
            if e["status"] == status and e["use_instead"].strip():
                groups.setdefault(e["use_instead"].strip(), []).append(e["term"])
        lines = []
        for use_instead, old in sorted(groups.items(), key=lambda g: alphabetical(g[0])):
            new_words = [o.strip() for o in use_instead.split(",") if o.strip()]
            old_words = sorted(old, key=alphabetical)
            lines.append(f"  - Use {quoted(new_words)}, not {quoted(old_words)}")
        return lines

    reworded = sorted(
        (e["term"] for e in entries if e["status"] == "avoid" and not e["use_instead"].strip()),
        key=alphabetical,
    )
    lines = [
        "## Voice & Content Strategy",
        "",
        f"Built from {company}'s public text by `content skill`, unofficially. It covers terms and "
        "shared strings. Tone of voice and brand expression belong to the Brand Hub.",
        "",
        f"- **Terminology:** Use the glossary's term for every product, feature, plan, role and "
        f"setting. {len(entries)} terms are settled in `pplx-content/references/glossary.csv`. "
        "Pick one word per concept and keep it.",
        "- **Retired names:** Write the current name.",
        *uses("deprecated"),
        "- **Words to avoid:** Write what the glossary says to use instead.",
        *uses("avoid"),
        *([f"  - Reword without {quoted(reworded)}"] if reworded else []),
        f"- **Shared strings:** {len(rows)} messages have one string to reuse, in "
        "`pplx-content/references/patterns.csv`. Use it word for word and fill only its slots.",
        *[f"  - `{r['pattern_id']}`: {r['message']}" for r in rows],
    ]
    return "\n".join(lines) + "\n"


def benchmark_prompts(
    entries: list[dict[str, str]], rows: list[dict[str, str]], company: str
) -> list[str]:
    """Test requests built from real terms and patterns, plus a few general ones."""
    prompts = []
    # The four shortest strings make the clearest tests. They stay in file order.
    shortest = sorted(rows, key=lambda r: len(r["shared_wording"]))[:4]
    for row in rows:
        if row in shortest:
            surface = row["surfaces"].split()[0] if row["surfaces"].split() else "help"
            prompts.append(f"Write the {surface} text for this message: {row['message']}")
    retired = [e for e in entries if e["status"] == "deprecated" and e["basis"] == "published"]
    if retired:
        old, new = retired[0]["term"], retired[0]["use_instead"]
        prompts.append(
            f"Rename {old} to {new} in a help article, and keep the old name findable once."
        )
    avoided: dict[str, str] = {}
    for e in entries:
        replacement = e["use_instead"].strip().lower()
        if e["status"] == "avoid" and replacement and replacement not in avoided:
            avoided[replacement] = e["term"]
    words = [f"'{w}'" for w in list(avoided.values())[:3]]
    if len(words) == 3:
        prompts.append(f"Repair a draft that uses {words[0]}, {words[1]} and {words[2]}.")
    if len(avoided) > 3:
        word = list(avoided.values())[3]
        prompts.append(f"A request asks for '{word}' on a settings page. Answer as the rules say.")
    for e in entries:
        # The company name in front doesn't count, so "Perplexity Pro" is one word here.
        words_in = e["term"].split()
        if words_in[0].lower() == company.lower():
            words_in = words_in[1:]
        if e["status"] == "use" and len(words_in) == 2 and words_in[1][:1].isupper():
            wrong = f"{words_in[0]} {words_in[1].lower()}"
            prompts.append(f"Fix the term in this sentence: \"This works on {wrong}.\"")
            break
    return prompts + list(GENERAL_PROMPTS)


def pattern_rows(target: Target) -> list[dict[str, str]]:
    """patterns.csv, with each pattern's "How to use it:" note from the proposals."""
    proposals = pattern_table.read(target.pattern_proposals)
    notes = {p["pattern_id"]: p.get("note", "") for p in proposals}
    return [
        {**row, "how_to_use": how_to_use(notes.get(row["pattern_id"], ""))}
        for row in pattern_table.read(target.pattern_table)
    ]


def render(target: Target) -> dict[str, str]:
    """Every file in the skill folder, by path inside it. Nothing is written here."""
    problems = glossary.check_file(target.glossary)
    if problems:
        line, problem = problems[0]
        raise ValueError(f"Fix the glossary first (line {line}: {problem}).")
    known = pattern_table.known_ids(target.public_strings)
    pattern_problems = pattern_table.check_file(target.pattern_table, known)
    if pattern_problems:
        line, problem = pattern_problems[0]
        raise ValueError(f"Fix the patterns table first (line {line}: {problem}).")
    entries = glossary.read(target.glossary)
    if not entries:
        raise FileNotFoundError(f"No glossary rows in {target.glossary}")
    rows = pattern_rows(target)
    first, last = evidence_dates(target)
    company = target.display_name
    examples_path = target.data_dir / EXAMPLES
    examples = examples_path.read_text(encoding="utf-8") if examples_path.exists() else ""

    values = {
        "skill_name": target.skill_name,
        "skill_title": target.skill_title,
        "display_name": company,
        "target": target.name,
        "version": VERSION,
        "captured_from": first,
        "captured_to": last,
        "brand_link": brand_link(target),
        "stages": " | ".join(strings.STAGES),
        "terms": terms_section(entries, company),
        "patterns": patterns_section(
            rows, company, pattern_table.read_places(target.pattern_places)
        ),
        "benchmarks": "\n".join(f"- {p}" for p in benchmark_prompts(entries, rows, company)),
        "term_count": str(len(entries)),
        "pattern_count": str(len(rows)),
        "examples_reference": EXAMPLES_REFERENCE if examples else "",
        "examples_tree": "\n    examples.md          do and don't pairs" if examples else "",
        "examples_pointer": (
            f"\n\nMore do and don't pairs are in `{target.skill_name}/references/examples.md`."
            if examples else ""
        ),
    }
    text = TEMPLATE.read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    if "{{" in text:
        raise ValueError(f"{TEMPLATE.name} has a placeholder that nothing fills in")
    return {
        **split_template(text),
        **({"references/examples.md": examples.strip() + "\n"} if examples else {}),
        "design-md-section.md": design_md_section(entries, rows, company),
        "references/glossary.csv": to_csv(glossary.COLUMNS, entries),
        "references/patterns.csv": to_csv(PATTERN_COLUMNS, rows),
        "references/exceptions.csv": to_csv(EXCEPTION_COLUMNS, exception_rows(target)),
        "scripts/check_text.py": script_text(company),
    }


def split_template(text: str) -> dict[str, str]:
    """The template holds several files. SKILL.md comes first, and each line like
    `<<< references/terms.md >>>` starts the next file. SKILL.md stays short, because a
    long skill file costs space every time the skill is loaded."""
    first, *rest = re.split(r"(?m)^<<< (\S+) >>>\n", text)
    files = {"SKILL.md": first.rstrip() + "\n"}
    for path, content in zip(rest[::2], rest[1::2], strict=True):
        files[path] = content.strip() + "\n"
    return files


def script_text(company: str) -> str:
    """The skill's check script: skill_check_text.py with the company filled in and the
    rules from matching.py pasted in place of its import, so it runs on its own."""
    after_marker = MATCHING.read_text(encoding="utf-8").split(RULES_START, 1)[1]
    rules = after_marker.split("\n", 1)[1].strip("\n")
    script = SCRIPT.read_text(encoding="utf-8").replace("{{display_name}}", company)
    head, rest = script.split(RULES_START, 1)
    _, tail = rest.split(RULES_END, 1)
    start = f"{RULES_START} from src/content/matching.py in the tools repo. ----"
    return f"{head}{start}\n\n{rules}\n\n{RULES_END}{tail}"


def exception_rows(target: Target) -> list[dict[str, str]]:
    """The phrases that contain a term but name something else (the config's
    `check.other_things`), so the skill's script skips the same matches the check does."""
    return [
        {"term": term, "phrase": phrase}
        for term, phrases in sorted(target.check.other_things.items())
        for phrase in phrases
    ]


def run(target: Target, *, log: Callable[[str], None] = print) -> dict[str, str]:
    files = render(target)
    folder = skill_dir(target)
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        # A pre-commit hook runs the script directly, so it has to be executable.
        if name.startswith("scripts/"):
            path.chmod(0o755)
    log(f"Wrote {len(files)} files to {folder}")
    return files
