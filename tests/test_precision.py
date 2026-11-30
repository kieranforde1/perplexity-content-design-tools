"""Tests for `audit sample`, the hand-marked accuracy check. Every snippet is invented."""

from pathlib import Path

import pytest
from test_check import findings, write_target

from audit import evidence, precision, snippets, terms

GLOSSARY = "Disabled,avoid,Turned off,,recommendation,\nHelp Panel,use,,,observed,\n"


def test_shares_are_proportional_with_a_floor() -> None:
    assert precision.shares({"a": 90, "b": 10, "c": 2}, 100) == {"a": 88, "b": 10, "c": 2}
    assert precision.shares({"a": 990, "b": 10}, 100) == {"a": 99, "b": 5}


def test_draw_is_the_same_every_time_and_names_the_flagged_words(tmp_path: Path) -> None:
    target = write_target(tmp_path, GLOSSARY)
    findings(target)
    first = precision.draw(target)
    assert first == precision.draw(target)
    assert {r["category"] for r in first} == {"avoided term", "capitalization"}
    assert all(r["right"] == "" for r in first)
    assert {r["flagged"] for r in first if r["category"] == "avoided term"} == {"disabled"}


def test_run_never_overwrites_a_persons_marks(tmp_path: Path) -> None:
    target = write_target(tmp_path, GLOSSARY)
    findings(target)
    rows = precision.run(target, log=lambda _: None)
    # Sampled strings are committed as evidence, so a person can read what they mark.
    public = {s.id: s for s in snippets.read(target.public_snippets)}
    assert all(public[r["snippet_id"]].excerpt for r in rows)
    assert {r["snippet_id"] for r in rows} <= evidence.sample_ids(target)
    with pytest.raises(FileExistsError):
        precision.run(target, log=lambda _: None)


def test_score_counts_only_marked_rows(tmp_path: Path) -> None:
    rows = [
        {"category": "avoided term", "right": "yes"},
        {"category": "avoided term", "right": "no"},
        {"category": "avoided term", "right": ""},
        {"category": "capitalization", "right": "Yes"},
    ]
    assert precision.score(rows) == {"avoided term": (1, 2), "capitalization": (1, 1)}


def test_report_prints_each_kind(tmp_path: Path) -> None:
    target = write_target(tmp_path, GLOSSARY)
    findings(target)
    rows = precision.draw(target)
    rows[0]["right"] = "yes"
    terms.write_csv(target.precision_sample, precision.COLUMNS, rows)
    lines: list[str] = []
    assert precision.report(target, log=lines.append) == 0
    assert lines[0] == f"1 of {len(rows)} strings marked."
    assert "1 of 1 right (100%)" in lines[1]
