"""Eval 2: what does the check miss? Run with `uv run python evals/recall.py`.

Part A runs invented sentences with the expected problems written next to them
(tests/fixtures/recall_cases.csv). Part B takes committed excerpts the check finds clean, puts
one glossary word to avoid into each, and counts the ones the check doesn't catch.
Both use the skill's check script, which carries the same matching as `content check`.
"""

import csv
import importlib.util
import json
import random
from pathlib import Path

from content import config, glossary

ROOT = Path(__file__).resolve().parent.parent
target = config.load("perplexity", ROOT)
script = ROOT / "src" / "content" / "skill_check_text.py"
spec = importlib.util.spec_from_file_location("check_text", script)
assert spec and spec.loader
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
checker.COMPANY = target.display_name
entries = glossary.read(target.glossary)
exceptions = {t: list(p) for t, p in target.check.other_things.items()}


def terms_found(text: str) -> set[str]:
    return {term for _, _, term, _ in checker.problems([text], entries, exceptions)}


# Part A: written sentences with known answers.
cases_file = ROOT / "tests/fixtures/recall_cases.csv"
cases = list(csv.DictReader(cases_file.open(encoding="utf-8")))
missed, false_alarms = [], []
expected_total = 0
for case in cases:
    expected = {t for t in case["expected_terms"].split(";") if t}
    got = terms_found(case["text"])
    expected_total += len(expected)
    for t in sorted(expected - got):
        missed.append((case["text"], t))
    for t in sorted(got - expected):
        false_alarms.append((case["text"], t))

# Part B: swap a word to avoid into text the check finds clean.
rng = random.Random(20261202)
with (target.data_dir / "strings.csv").open(newline="", encoding="utf-8") as f:
    clean = [r["excerpt"] for r in csv.DictReader(f) if len(r["excerpt"].split()) >= 8]
clean = [" ".join(e.split()) for e in clean]
clean = [e for e in clean if not terms_found(e) and not any(c in e for c in "`_/<>{}")]
swap_terms = [e["term"] for e in entries if e["status"] in ("avoid", "deprecated")]
swap_total, swap_missed = 0, []
for term in swap_terms:
    for text in rng.sample(clean, 3):
        words = text.split()
        i = rng.randrange(2, len(words) - 1)
        swapped = " ".join(words[:i] + [term] + words[i + 1:])
        swap_total += 1
        if term not in terms_found(swapped):
            swap_missed.append((swapped, term))

result = {
    "part_a_sentences": len(cases),
    "part_a_expected_problems": expected_total,
    "part_a_missed": len(missed),
    "part_a_false_alarms": len(false_alarms),
    "part_b_swaps": swap_total,
    "part_b_missed": len(swap_missed),
}
print(json.dumps(result, indent=1))
for text, t in missed:
    print("MISSED     ", t, "|", text)
for text, t in false_alarms:
    print("FALSE ALARM", t, "|", text)
for text, t in swap_missed[:20]:
    print("SWAP MISSED", t, "|", text[:140])
(ROOT / "evals/results").mkdir(exist_ok=True)
out = ROOT / "evals/results/recall.json"
out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
