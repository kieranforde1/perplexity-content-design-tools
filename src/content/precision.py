"""`content sample`: measure how often the check is right.

A check that flags the wrong words gets switched off, so its accuracy has to be shown,
not claimed. This draws a fixed sample of flagged strings into
`data/<target>/precision_sample.csv`. A person marks each one in the `right` column:
`yes` if the string really breaks the rule, `no` if the check is wrong. `content sample
--score` then counts, for each kind of problem, how many of the marked strings were right.
The viewer shows the same counts on the Check tab.

The draw is the same every time (a fixed seed over the findings in a fixed order), and it
never overwrites the file once it exists, because the labels in it are a person's.
"""

from __future__ import annotations

import csv
import random
from collections import Counter, defaultdict
from collections.abc import Callable

from content import check, evidence, glossary, strings, terms
from content.config import Target

COLUMNS = ("standard_id", "category", "string_id", "flagged", "source_url", "right", "note")
ANSWERS = ("yes", "no")
SIZE = 100
# Every kind of problem gets at least this many strings, so a small kind still gets a score.
MIN_PER_CATEGORY = 5
SEED = 20261130


def flagged_pairs(target: Target) -> dict[str, list[tuple[str, str]]]:
    """(standard_id, string ID) for every flagged string, by category, in file order."""
    by_category: dict[str, list[tuple[str, str]]] = defaultdict(list)
    with (target.data_dir / "findings.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for sid in row["string_ids"].split():
                by_category[row["category"]].append((row["standard_id"], sid))
    return by_category


def shares(sizes: dict[str, int], size: int) -> dict[str, int]:
    """How many strings each category gets: in proportion to how many it flags, but at
    least MIN_PER_CATEGORY (or all of them, if it flags fewer)."""
    total = sum(sizes.values())
    return {
        c: min(n, max(MIN_PER_CATEGORY, round(size * n / total))) for c, n in sizes.items()
    }


def draw(target: Target, size: int = SIZE) -> list[dict[str, str]]:
    pairs = flagged_pairs(target)
    rng = random.Random(SEED)
    picked = []
    for category, n in sorted(shares({c: len(p) for c, p in pairs.items()}, size).items()):
        picked += [(category, *pair) for pair in rng.sample(sorted(set(pairs[category])), n)]
    entries = {f"glossary:{g['term']}": g for g in glossary.read(target.glossary)}
    by_id = {t.string.id: t for t in terms.load_texts(target)}
    rows = []
    for category, standard_id, sid in picked:
        text = by_id[sid] if sid in by_id else None
        entry = entries.get(standard_id)
        flagged = ""
        if text and entry:
            phrases = target.check.other_things.get(entry["term"], ())
            spans = check.marks(entry, text.text, text.string.kind, target.display_name, phrases)
            flagged = ", ".join(dict.fromkeys(text.text[s:e] for s, e in spans))
        rows.append({
            "standard_id": standard_id,
            "category": category,
            "string_id": sid,
            "flagged": flagged,
            "source_url": text.string.source_url if text else "",
            "right": "",
            "note": "",
        })
    return rows


def read(target: Target) -> list[dict[str, str]]:
    path = target.precision_sample
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def score(rows: list[dict[str, str]]) -> dict[str, tuple[int, int]]:
    """(right, marked) for each category, counting only rows a person has marked."""
    right: Counter[str] = Counter()
    marked: Counter[str] = Counter()
    for r in rows:
        answer = r["right"].strip().lower()
        if answer in ANSWERS:
            marked[r["category"]] += 1
            right[r["category"]] += answer == "yes"
    return {c: (right[c], marked[c]) for c in check.CATEGORIES if marked[c]}


def interval(right: int, marked: int) -> tuple[float, float]:
    """The range the true rate probably sits in (95%), so 3 of 3 doesn't read as 100%.

    This is the Wilson score interval. A kind with few marked strings gets a wide range."""
    z = 1.96
    p = right / marked
    centre = (p + z * z / (2 * marked)) / (1 + z * z / marked)
    spread = z * ((p * (1 - p) / marked + z * z / (4 * marked * marked)) ** 0.5)
    spread /= 1 + z * z / marked
    return max(0.0, centre - spread), min(1.0, centre + spread)


def run(target: Target, *, log: Callable[[str], None] = print) -> list[dict[str, str]]:
    path = target.precision_sample
    if path.exists():
        raise FileExistsError(
            f"{path} already exists and may hold a person's marks. Delete it to draw again."
        )
    rows = draw(target)
    terms.write_csv(path, COLUMNS, rows)
    filled = evidence.write_public_copy(target, strings.read(target.local_strings), log=log)
    log(f"Wrote {path} ({len(rows)} strings). Mark each one yes or no in the right column.")
    log(f"Wrote {target.public_strings} (committed, {filled} evidence excerpts)")
    return rows


def report(target: Target, *, log: Callable[[str], None] = print) -> int:
    rows = read(target)
    if not rows:
        log(f"No sample yet. Run `content sample --target {target.name}` first.")
        return 1
    scores = score(rows)
    marked = sum(m for _, m in scores.values())
    log(f"{marked} of {len(rows)} strings marked.")
    for category, (right, n) in scores.items():
        low, high = interval(right, n)
        log(f"  {category}: {right} of {n} right ({right / n:.0%}), likely {low:.0%} to {high:.0%}")
    wrong = [r for r in rows if r["right"].strip().lower() == "no"]
    if wrong:
        log("Marked no, to fix:")
        for r in wrong:
            note = f" ({r['note']})" if r["note"].strip() else ""
            log(f"  {r['standard_id']}: {r['flagged']}{note}")
    return 0
