# Evals

How we test whether the tools give right answers, as opposed to whether the code runs
(that's `tests/`). Each eval has a plan and a results section. Results are filled in only
when the eval has been run, with the date.

Not every eval is built. The status line under each heading says which are.

## 1. Precision of the check

Status: ready, waiting on the owner's marks.

**Question.** When `content check` flags a string, is it a real problem?

**Method.** `content sample` drew 102 flagged strings into
`data/perplexity/precision_sample.csv`, spread across the rules. A person marks each one
in the review page's Precision sample tab: `right` is yes (a real problem) or no (the check
is wrong), with a note where the answer isn't obvious. `content sample --score` counts the
yes marks per rule.

**What to do with it.** A rule with many no marks gets fixed in the glossary, in the
config's exceptions or in `matching.py`. Then the check is re-run and a fresh sample is
drawn for that rule only.

**Results.** Not marked yet (102 of 102 blank on 2026-11-30).

## 2. Recall of the check

Status: planned, not built.

**Question.** What does the check miss?

**Method.** Precision can't show misses, so this needs strings where the answer is known.
Two sets, both invented, kept in `tests/fixtures/`:

- About 50 sentences written to contain a retired or avoided term, a clean sentence, or a
  look-alike phrase the config says to skip. Each has its expected problems written next to
  it.
- A swap test: take committed excerpts the check finds clean, replace a word with a retired
  term from the glossary, and check that the new problem is found.

Count misses and false alarms against the expected answers.

**Results.** Not run.

## 3. Does the skill help a writer?

Status: planned, not built.

**Question.** Does text written with the pplx-content skill break fewer rules than text
written without it?

**Method.**

1. Write about 20 prompts for new product text: an empty state, an error message, a
   settings label, a confirmation. Cover the glossary's use, avoid and retired terms.
2. For each prompt, get one answer from a model with the skill and one without. Use a
   session that has no access to this repo, so the glossary can't leak in another way.
3. Run `pplx-content/scripts/check_text.py` on every answer. Compare problems per answer
   between the two sets.
4. Second round: give each flagged answer back to the model with the script's output, and
   count how many problems it fixes without adding new ones.

Keep the prompts and the answers in this repo, since they are invented and not company
text.

**Results.** Not run.

## Checks that already exist as tests

These hold the tools to their own answers, so they aren't evals of quality:

- The viewer's Try it box, the skill's script and `content check` give the same problems
  on every committed excerpt (`tests/test_viewer_check.py`, `tests/test_skill.py`).
- The committed skill matches a fresh build (`tests/test_skill.py`).
- The accept and reject counts in `terms.csv` and `pattern_proposals.csv` show how often
  the proposals were right. They aren't scored anywhere yet.
