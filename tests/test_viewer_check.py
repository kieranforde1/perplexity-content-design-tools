"""The viewer's "Test a line of copy" box (viewer_check.js) must give the same answers as
the skill's check script (skill_check_text.py). The sample sentences are invented; one
test also runs both on the committed excerpts."""

import csv
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from content import config, glossary

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src" / "content"
COMPANY = "Example"
ENTRIES = [
    {"term": "Help Panel", "status": "use", "use_instead": ""},
    {"term": "Deep Dive", "status": "use", "use_instead": ""},
    {"term": "AI assistants", "status": "use", "use_instead": ""},
    {"term": "Pro Search", "status": "use", "use_instead": ""},
    {"term": "Gadget", "status": "deprecated", "use_instead": "Tool"},
    {"term": "disabled", "status": "avoid", "use_instead": "turned off"},
    {"term": "Admin Portal", "status": "avoid", "use_instead": "Admin Console"},
    {"term": "portal", "status": "avoid", "use_instead": "Admin Console"},
    {"term": "simply", "status": "avoid", "use_instead": ""},
    {"term": "preset", "status": "avoid", "use_instead": "effort"},
]
TEXT = """Turn on the Help Panel to see tips.
Turn on the help Panel from settings.
The help panel opens on the right.
# Using the Help Panel
# Using The help panel
Open the Example Help Panel. Then try the Help-Panel.
Ask the AI Assistant. Ask the AI assistants. Ask the AI Assistants.
Run a Pro Searches job, then a pro-search, then ProSearch.
The Gadget is old. A gadget is a general word. Two Gadgets.
This is disabled. It was Disabled. Simply do it.
The Admin Portal has a portal. See admin-portal.png and a portal/page.
Use `Help panel` in code, then the help Panel.
- list item with the Deep dive
1. numbered item: Deep Dive and DEEP DIVE
Pick a higher effort preset. Pick a preset. Pick a preset effort.
"""


def load_python_checker(company: str = COMPANY) -> ModuleType:
    path = SRC / "skill_check_text.py"
    spec = importlib.util.spec_from_file_location("check_text", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    vars(module)["COMPANY"] = company
    return module


def both_checkers(
    text: str,
    entries: list[dict[str, str]],
    company: str,
    exceptions: dict[str, list[str]] | None = None,
) -> tuple[list[list[object]], list[list[object]]]:
    """What the Python script and the JavaScript copy each report for the same text."""
    python = load_python_checker(company)
    expected = [
        [line, column, rule]
        for line, column, _term, rule in python.problems(text.splitlines(), entries, exceptions)
    ]
    script = (
        "const {checkText} = require(process.argv[1]);"
        "const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "const out = checkText(input.text, input.entries, input.company, input.exceptions);"
        "console.log(JSON.stringify(out.problems.map(p => [p.line, p.column, p.rule])));"
    )
    payload = {"text": text, "entries": entries, "company": company, "exceptions": exceptions}
    result = subprocess.run(
        ["node", "-e", script, str(SRC / "viewer_check.js")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return expected, json.loads(result.stdout)


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")


@NODE
def test_javascript_matches_the_skill_script() -> None:
    exceptions = {"portal": ["admin portal"]}
    text = TEXT + "Sign in to the admin portal.\n"
    expected, got = both_checkers(text, ENTRIES, COMPANY, exceptions)
    assert expected, "the sample text should break some rules"
    assert got == expected


@NODE
def test_javascript_matches_the_skill_script_on_the_real_rules() -> None:
    """The real glossary and exceptions, run over every committed excerpt, so a rule
    that only shows up in real text can't make the two checkers disagree."""
    target = config.load("perplexity", REPO_ROOT)
    entries = glossary.read(target.glossary)
    exceptions = {t: list(p) for t, p in target.check.other_things.items()}
    with (target.data_dir / "strings.csv").open(newline="", encoding="utf-8") as f:
        excerpts = [r["excerpt"] for r in csv.DictReader(f) if r["excerpt"].strip()]
    text = "\n".join(" ".join(e.split()) for e in excerpts)
    expected, got = both_checkers(text, entries, target.display_name, exceptions)
    assert len(expected) > 100, "real excerpts should break plenty of rules"
    assert got == expected


def rule(kind: str, term: str, texts: list[str]) -> dict[str, object]:
    """A Words to fix tab rule row, shaped the way `content view` builds it."""
    return {
        "standard_id": f"glossary:{term}",
        "kind": kind,
        "term": term,
        "strings": [{"parts": [[t, False]]} for t in texts],
    }


def test_chosen_samples_are_public_strings_with_a_problem(tmp_path: Path) -> None:
    """The page says the samples come from public pages, and a sample that passes the check
    would look broken."""
    target = config.load("perplexity", REPO_ROOT)
    assert len(target.try_samples) == 3
    with target.public_strings.open(newline="", encoding="utf-8") as f:
        public = {r["excerpt"] for r in csv.DictReader(f) if r["method"] == "crawl"}
    assert set(target.try_samples) <= public
    script = REPO_ROOT / target.skill_name / "scripts" / "check_text.py"
    for sample in target.try_samples:
        result = subprocess.run(
            [sys.executable, str(script)], input=sample, capture_output=True, text=True
        )
        assert result.returncode == 1, sample


@pytest.mark.skipif(shutil.which("node") is None, reason="node isn't installed")
def test_samples_are_flagged_strings_from_the_rules() -> None:
    """Each sample is a string from a rule that the box flags, one per kind of rule, the
    shortest in its rule that reads as copy, and never more than three. Patterns don't
    give samples."""
    rules = [
        rule("replace", "disabled", ["This is fine.", "It was disabled here, sadly.", "Disabled."]),
        rule("replace", "simply", ["Simply do it."]),
        rule("retired", "Gadget", ["A gadget is a general word.", "The Gadget is old."]),
        {"standard_id": "pattern:p1", "kind": "pattern", "term": "p1",
         "strings": [{"parts": [["Ask the AI Assistant.", False]]}]},
        rule("write", "Help Panel", ["Turn on the help Panel."]),
        rule("write", "Pro Search", ["Run a ProSearch."]),
        rule("avoid", "Admin Portal", ["The Admin Portal opens."]),
    ]
    script = (
        "const {sampleLines} = require(process.argv[1]);"
        "const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "console.log(JSON.stringify(sampleLines(input.rules, input.entries, input.company)));"
    )
    result = subprocess.run(
        ["node", "-e", script, str(SRC / "viewer_check.js")],
        input=json.dumps({"rules": rules, "entries": ENTRIES, "company": COMPANY}),
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == [
        "It was disabled here, sadly.",
        "The Gadget is old.",
        "Turn on the help Panel.",
    ]


@NODE
def test_no_replacement_where_a_neighbor_is_already_the_replacement() -> None:
    """"effort preset" would become "effort effort", so both checkers say to reword."""
    entries = [{"term": "preset", "status": "avoid", "use_instead": "effort"}]
    expected, got = both_checkers("A higher effort preset.\nPick a preset.", entries, COMPANY)
    assert got == expected
    assert "Reword without 'preset'" in str(expected[0][2])
    assert "Use 'effort' instead" in str(expected[1][2])


@NODE
def test_a_suggested_fix_keeps_the_form_of_the_flagged_word() -> None:
    cases = [
        ("Spaces", "Space", "Project", "Projects"),
        ("presets", "preset", "effort level", "effort levels"),
        ("enables", "enable", "turn on", "turns on"),
        ("enable", "enable", "lets", "let"),
        ("enables", "enable", "lets", "lets"),
        ("Workflow", "Workflows", "Skills", "Skill"),
        ("API Keys", "API key", "API key", "API keys"),
        ("Pro searches", "Pro Search", "Pro Search", "Pro Searches"),
        ("seat tier cap", "seat-tier caps", "usage limits", "usage limit"),
        ("Focus", "Focus", "Choose sources", "Choose sources"),
        ("Example API Portals", "API Portal", "API Console", "Example API Consoles"),
        ("Example enables", "enable", "turn on", "Example turns on"),
        ("API platform", "Example API Platform", "Example API Platform", "API Platform"),
    ]
    script = (
        "const {agree} = require(process.argv[1]);"
        "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "console.log(JSON.stringify(cases.map(c => agree(c[0], c[1], c[2], 'Example'))));"
    )
    result = subprocess.run(
        ["node", "-e", script, str(SRC / "viewer_check.js")],
        input=json.dumps(cases), capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout) == [c[3] for c in cases]


@NODE
def test_a_two_word_replacement_is_not_repeated() -> None:
    entries = [{"term": "preset", "status": "avoid", "use_instead": "effort level"}]
    expected, got = both_checkers("A higher effort preset.", entries, COMPANY)
    assert got == expected
    assert "Reword without 'preset'" in str(expected[0][2])


@NODE
def test_an_exception_phrase_only_matches_whole_words() -> None:
    """"master the" is an exception for "master", but it must not hide "master they"."""
    entries = [{"term": "master", "status": "avoid", "use_instead": "main switch"}]
    exceptions = {"master": ["master the"]}
    text = "Master the basics.\nThe master they use is old."
    expected, got = both_checkers(text, entries, COMPANY, exceptions)
    assert got == expected
    assert [line for line, _, _ in expected] == [2]
