"""Eval 4: how much the same pages change between two fetches. Needs a fresh cache/ of the
API docs pages. `uv run python evals/drift.py`. Strings are compared by hash."""

import csv
import importlib.util
from pathlib import Path

from content import config, extract, glossary

ROOT = Path(__file__).resolve().parent.parent
target = config.load("perplexity", ROOT)
DOCS = "https://docs.perplexity.ai"

fresh, full = extract.strings_from_cache(target)
fresh = [s for s in fresh if s.source_url.startswith(DOCS)]
with (target.data_dir / "strings.csv").open(newline="", encoding="utf-8") as f:
    old = [r for r in csv.DictReader(f) if r["source_url"].startswith(DOCS)]
old_hashes, new_hashes = {r["hash"] for r in old}, {s.hash for s in fresh}
gone_ids = {r["id"] for r in old if r["hash"] not in new_hashes}
added = [s for s in fresh if s.hash not in old_hashes]

old_pages, new_pages = {r["source_url"] for r in old}, {s.source_url for s in fresh}
by_page_old: dict[str, set[str]] = {}
by_page_new: dict[str, set[str]] = {}
for r in old:
    by_page_old.setdefault(r["source_url"], set()).add(r["hash"])
for s in fresh:
    by_page_new.setdefault(s.source_url, set()).add(s.hash)
changed = [u for u in old_pages & new_pages if by_page_old[u] != by_page_new[u]]

# Problems lost: committed findings that list a string that has gone.
with (target.data_dir / "findings.csv").open(newline="", encoding="utf-8") as f:
    lost = sum(len(set(r["string_ids"].split()) & gone_ids) for r in csv.DictReader(f))

# Problems gained: the skill's check script on the strings that are new.
script = ROOT / "src" / "content" / "skill_check_text.py"
spec = importlib.util.spec_from_file_location("check_text", script)
assert spec and spec.loader
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
checker.COMPANY = target.display_name
entries = glossary.read(target.glossary)
exceptions = {t: list(p) for t, p in target.check.other_things.items()}
gained = sum(len(checker.problems([full[s.id]], entries, exceptions)) for s in added)

print(f"pages in both: {len(old_pages & new_pages)}, new pages: {len(new_pages - old_pages)}")
print(f"pages changed: {len(changed)}")
gone = len(old_hashes - new_hashes)
print(f"unique strings: {len(old_hashes)} before, gone {gone}, new {len(new_hashes - old_hashes)}")
print(f"problems lost {lost}, gained {gained}")
