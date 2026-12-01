"""Which excerpts get committed.

The repo commits evidence, not a copy of the company's pages. There are two copies of
the strings table:

- cache/<target>/strings.csv, on your computer only: every row, every excerpt.
- data/<target>/strings.csv, committed: every row, so IDs, kinds and source links are
  all there, but the excerpt is only filled in for evidence. Evidence means the strings
  the term map cites as examples, the first few strings each finding lists, the strings
  drawn for the precision sample (so a person can read what they're marking), one string
  for each version of a pattern, and every typed app string.

`extract`, `terms` and `check` all rewrite the committed copy through
`write_public_copy`, which reads the same files each time, so whichever runs last keeps
the same evidence.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import replace

from content import strings
from content.config import Target
from content.strings import String


def cited_ids(target: Target) -> set[str]:
    """String IDs that terms.csv cites as examples."""
    path = target.data_dir / "terms.csv"
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8") as f:
        return {i for row in csv.DictReader(f) for i in (row.get("example_ids") or "").split()}


def finding_ids(target: Target) -> set[str]:
    """The first few string IDs of each finding in findings.csv.

    A finding can list hundreds of strings. A few are enough to show what it points at.
    """
    path = target.data_dir / "findings.csv"
    if not path.exists():
        return set()
    keep = target.evidence_per_finding
    with path.open(newline="", encoding="utf-8") as f:
        return {
            i for row in csv.DictReader(f) for i in (row.get("string_ids") or "").split()[:keep]
        }


def sample_ids(target: Target) -> set[str]:
    """String IDs in the precision sample, if one has been drawn."""
    path = target.precision_sample
    if not path.exists():
        return set()
    with path.open(newline="", encoding="utf-8") as f:
        return {row["string_id"] for row in csv.DictReader(f)}


def pattern_ids(target: Target, rows: list[String]) -> set[str]:
    """The first string of each version of each pattern in patterns.csv.

    Strings with the same text share a hash, so one excerpt shows a version. The Patterns
    tab then lists every version, each with all its pages.
    """
    path = target.pattern_table
    if not path.exists():
        return set()
    hashes = {s.id: s.hash for s in rows}
    keep: set[str] = set()
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            seen: set[str] = set()
            for i in (row.get("string_ids") or "").split():
                if i in hashes and hashes[i] not in seen:
                    seen.add(hashes[i])
                    keep.add(i)
    return keep


def public_copy(rows: list[String], cited: set[str]) -> list[String]:
    return [
        s if s.method == "typed" or s.id in cited else replace(s, excerpt="")
        for s in rows
    ]


def write_public_copy(
    target: Target, rows: list[String], *, log: Callable[[str], None] = print
) -> int:
    """Write the committed table and return how many excerpts it fills in."""
    cited = cited_ids(target) | finding_ids(target) | sample_ids(target) | pattern_ids(target, rows)
    public = public_copy(rows, cited)
    strings.write(target.public_strings, public)
    filled = sum(1 for s in public if s.excerpt)
    if filled > target.max_committed_excerpts:
        log(
            f"Warning: {filled} excerpts would be committed, over the limit of "
            f"{target.max_committed_excerpts} in the config. The committed-data test will fail."
        )
    return filled


def load_table(target: Target, *, committed_only: bool = False) -> tuple[list[String], bool]:
    """The fullest table available, and whether it's the full local one.

    On a fresh clone only the committed copy exists, so the viewer still works.
    `committed_only` skips the local copy, for a build that holds only what's committed.
    """
    if target.local_strings.exists() and not committed_only:
        return strings.read(target.local_strings), True
    if target.public_strings.exists():
        return strings.read(target.public_strings), False
    return [], False
