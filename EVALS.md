# Evals

How we test whether the tools give right answers, as opposed to whether the code runs
(that's `tests/`). Each eval has a plan and a results section. Results are filled in only
when the eval has been run, with the date.

## 1. Precision of the check

Status: run on 2026-12-02. The patterns were rewritten on 2026-12-03 and haven't been re-marked. The capitalization questions are open.

**Question.** When `content check` flags a string, is it a real problem?

**Method.** `content sample` drew 102 flagged strings into
`data/perplexity/precision_sample.csv`, spread across the terms and patterns. A person marks each one
in the review page's Precision sample tab: `right` is yes (a real problem) or no (the check
is wrong), with a note where the answer isn't obvious. `content sample --score` counts the
yes marks per term or pattern.

**Reading the score.** The score is per kind of problem, not per term or pattern: 72 avoided term, 15
capitalization, 6 retired name, 6 same message, 3 spelling or spacing. The smaller kinds
are too small to trust on their own, so `--score` prints a range beside each percentage
(for 3 of 3 right it's 44% to 100%). Read the range, not the percentage. It also lists
every string marked no with its note, which is the fix list.

**What to do with it.** A term or pattern that gets a no mark is fixed in the glossary, in the
config's exceptions or in `matching.py`. If a small kind has a wide range, top it up with
more strings drawn by hand for that kind before drawing any conclusion. `content sample`
won't redraw, since the file holds the owner's marks.

**Limit.** One person marks, so there's no check on that person's own consistency. Say so
when the number is shown.

**Results (2026-12-02).** The owner marked 101 of the 102 strings. The one left blank is an
`Organization settings` capitalization string.

| Kind of problem | Right | Likely range |
| --- | --- | --- |
| Avoided term | 72 of 72 (100%) | 95% to 100% |
| Retired name | 1 of 6 (17%) | 3% to 56% |
| Spelling or spacing | 3 of 3 (100%) | 44% to 100% |
| Capitalization | 11 of 14 (79%) | 52% to 92% |
| Same message, different words | 1 of 6 (17%) | 3% to 56% |

- **Words to avoid and spelling hold up.** The check is right on every one marked.
- **Retired names were re-marked on 2026-12-03.** All six were first marked yes. Five were
  "Fast Search", a current search type: only the code value `fast-search` is retired. The
  owner had the five changed to no, which took the total from 93 to 88 of 101. "fast search"
  is now an exception in the config. The first marks missed it because one person marked
  and the glossary said the name was retired.
- **Capitalization marks follow the glossary as it stands.** `AI models`, `File uploads` and
  `Incognito mode` were marked no. The yes marks on `Comet Browser`, `File connectors`,
  `Perplexity API Platform` and `MCP server` carry notes asking whether each is a branded
  name. If the glossary changes, those marks need another look.
- **Patterns are the weak spot.** In `plan-one-liners` the suggested string is much longer
  than the strings it replaces. In `enterprise-data-protection` it joins two messages, so it
  isn't equivalent to either. Both were narrowed to one message on 2026-12-03, after this
  sample was marked.
- **Limit.** One person marked, so there's no check on that person's own consistency.

## 2. Recall of the check

Status: run on 2026-12-02 (`evals/recall.py`, fixtures in `tests/fixtures/recall_cases.csv`).

**Question.** What does the check miss?

**Method.** Precision can't show misses, so this needs strings where the answer is known.
Two sets, both invented, kept in `tests/fixtures/`:

- About 50 sentences written to contain a retired or avoided term, a clean sentence, or a
  look-alike phrase the config says to skip. Each has its expected problems written next to
  it.
- A swap test: take committed excerpts the check finds clean, replace a word with a retired
  term from the glossary, and check that the new problem is found.

Count misses and false alarms against the expected answers.

**Limit.** This only finds misses for terms already in the glossary. It can't find terms
that vary in the public text but were never added. For that, count the accepted terms in
`terms.csv` whose candidate wasn't covered by a glossary row when the term was proposed.
That count is the share of the glossary that came late.

**Results (2026-12-02).**

| Test | Result |
| --- | --- |
| 52 invented sentences with the expected problems written next to them | All 43 planted problems found, 0 false alarms on the clean and edge lines |
| 135 swaps of a word to avoid or a retired name into clean committed excerpts | 126 found (93%). Before the fix below, 125 |

- **Found and fixed.** An exception phrase such as "master the" matched inside "master they"
  and hid the problem. Exceptions now match whole words (`spans_of` in `matching.py`,
  `spansOf` in `viewer_check.js`, with a test).
- **Found, not fixed.** The 9 misses are all lowercase terms with a hyphen: `fast-search`,
  `seat-tier caps` and `auto top-up`. The check reads a lowercase hyphenated word as a code ID
  ("sonar-pro"), so it skips them. For `auto top-up`, which is an avoided term, that is a real
  gap, and the same rule lets a lowercase `enterprise-grade` through. The fix is to stop
  skipping a hyphenated word that is itself the glossary term, only for avoided terms. It
  changes `content check`, so it needs the full cache and a re-run of the findings.
- **Not measured.** The share of the glossary that came late. The invented sentences were
  written knowing the glossary, so they show the matching works, not what the glossary lacks.

## 3. Does the skill help a writer?

Status: run on 2026-12-02 (`evals/writing_prompts.json`, answers in `evals/results/writing/`,
scored by `evals/score_writing.py`).

**Question.** Does text written with the pplx-content skill have fewer problems than text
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

5. Blind read: pick 5 to 8 pairs, hide which answer used the skill, and judge which is
   better writing. Do this before looking at the check's counts.

Keep the prompts and the answers in this repo, since they are invented and not company
text.

**Limit.** The skill and the check are built from the same glossary, so fewer problems
shows the skill follows the glossary, not that the writing is better. Only step 5 speaks
to quality, so report the two results side by side.

**Results (2026-12-02).** Two Claude sessions answered the same 20 briefs. One read the skill's
SKILL.md and references without running its script. The other had no access to the repo.

| | Answers with a problem | Problems |
| --- | --- | --- |
| With the skill | 0 of 20 | 0 |
| Without the skill | 4 of 20 | 4: `thread`, `Space`, `sidecar`, `robust` |

- **Second round.** The four flagged answers went back with the script's messages. All four
  came back clean with no new problem.
- **Blind read.** Six pairs, order shuffled, read before looking at which was which. I picked the
  skill's answer in four. The two I picked the other way were a shorter answer that used the
  pattern string exactly, and a plainer one. One reader, six pairs.
- **A miss inside the result.** In the second round the answer to brief 17 still says
  "enterprise-grade", lowercase. The check doesn't flag it (see eval 2), so "clean" there is
  the check's answer, not a clean answer.
- **Limit.** Both sets came from one model, and the skill and the check share a glossary. The
  briefs that contain a word to avoid (`enable`, `whitelist`, `Spaces`, `sidecar`,
  `enterprise-grade`, `robust`) were the hard cases, and the skill's answers held on all of them.

## 4. How fast the check goes out of date

Status: run on 2026-12-02 on the API docs pages only.

**Question.** How many problems appear or disappear when the same pages are fetched again
later?

**Method.** Re-fetch a sample of about 30 pages some weeks after the first fetch, run the
check on both versions with `--baseline`, and count problems gained and lost. This needs
`FETCH_CONTACT` set and follows the fetch rules in AGENTS.md. Don't run it from CI.

**Results (2026-12-02).** The Help Center, pricing and changelog pages couldn't be fetched
again, because www.perplexity.ai challenges the crawler. The 212 API docs pages could. The
first fetch was on 2026-11-25 and the second on 2026-12-02, so this is seven days, not weeks.
Strings are compared by their hash.

| | Count |
| --- | --- |
| Pages in both fetches | 210 (2 pages are new) |
| Pages with any change | 12 (6%) |
| Strings gone / new | 60 / 443, out of about 16,000 unique strings |
| Problems lost / gained | 1 / 15 (9 of them `thread`, 4 `preset`) |

- **Limit.** The lost count comes from the committed findings, which list string IDs, and the
  gained count from running the check script on the new strings. Seven days on one section of
  the site says little about the rest. Repeat it on the other pages once they can be fetched.

## Eval cases for the skill

`evals/pplx-content.eval.json` holds 13 cases, each marked positive, negative or edge. The
nine `script` cases run the skill's check script on invented text, and `tests/test_evals.py`
runs them on every build, so they hold the script to its expected problems. The four
`writing` cases are prompts with what a good answer must do (pass the script, leave out a
word to avoid, ask for a missing contract). They need a model to write the answer, so
they're the first prompts for eval 3 and aren't run yet.

## Checks that already exist as tests

These hold the tools to their own answers, so they aren't evals of quality:

- The viewer's Try it box, the skill's script and `content check` give the same problems
  on every committed excerpt (`tests/test_viewer_check.py`, `tests/test_skill.py`).
- The committed skill matches a fresh build, and its SKILL.md stays under 150 lines
  (`tests/test_skill.py`).
- The accept and reject counts in `terms.csv` and `pattern_proposals.csv` show how often
  the proposals were right. They aren't scored anywhere yet.
