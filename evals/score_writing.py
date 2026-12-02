"""Eval 3: run the skill's check script on sets of answers.

`uv run python evals/score_writing.py a.json b.json`. Each file maps a brief number to the
copy. Prints the problems per answer for each set."""
import importlib.util
import json
import sys
from pathlib import Path

from content import config, glossary

ROOT = Path(__file__).resolve().parent.parent
target = config.load("perplexity", ROOT)
script = ROOT / "src" / "content" / "skill_check_text.py"
spec = importlib.util.spec_from_file_location("ct", script)
assert spec and spec.loader
ct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ct)
ct.COMPANY = target.display_name
entries = glossary.read(target.glossary)
exceptions = {t: list(p) for t, p in target.check.other_things.items()}

for path in sys.argv[1:]:
    answers = json.load(open(path, encoding="utf-8"))
    total, clean, rows = 0, 0, []
    for n in sorted(answers, key=int):
        found = ct.problems(answers[n].splitlines(), entries, exceptions)
        total += len(found)
        clean += not found
        rows.append((n, [t for _, _, t, _ in found]))
    print(f"{Path(path).name}: {len(answers)} answers, {clean} clean, {total} problems")
    for n, terms in rows:
        if terms:
            print("  ", n, terms)
