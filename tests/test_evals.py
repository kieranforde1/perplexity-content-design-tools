"""Tests for evals/pplx-content.eval.json. The `script` cases run the skill's check script
on invented text, so they run here. The `writing` cases need a model to write the text, so
this test only checks that each one is well formed and names real glossary terms."""

import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_FILE = REPO_ROOT / "evals" / "pplx-content.eval.json"
SCRIPT = REPO_ROOT / "pplx-content" / "scripts" / "check_text.py"
KEBAB = re.compile(r"^[a-z]+(-[a-z]+)*$")


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_text", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CASES = json.loads(EVAL_FILE.read_text(encoding="utf-8"))["cases"]
SCRIPT_CASES = [c for c in CASES if c["kind"] == "script"]


def test_the_eval_file_has_each_kind_of_case() -> None:
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids))
    assert all(KEBAB.match(i) for i in ids)
    assert {c["type"] for c in CASES} == {"positive", "negative", "edge"}
    assert {c["kind"] for c in CASES} == {"script", "writing"}


@pytest.mark.parametrize("case", SCRIPT_CASES, ids=[c["id"] for c in SCRIPT_CASES])
def test_the_script_gives_the_expected_problems(case: dict[str, object]) -> None:
    script = load_script()
    found = script.problems(
        str(case["text"]).splitlines(), script.read_glossary(), script.read_exceptions()
    )
    expect = case["expect"]
    assert isinstance(expect, dict)
    assert sorted({term for _, _, term, _ in found}) == sorted(expect["terms"])
    for phrase in expect.get("message_contains", []):
        assert any(phrase in message for _, _, _, message in found), phrase


def test_writing_cases_name_real_terms() -> None:
    glossary = {e["term"].lower(): e["status"] for e in load_script().read_glossary()}
    for case in (c for c in CASES if c["kind"] == "writing"):
        assert str(case["prompt"]).strip() and case["run"] == "needs a model"
        for word in case["expect"].get("excludes", []):
            assert glossary.get(word.lower()) in ("avoid", "deprecated"), word
