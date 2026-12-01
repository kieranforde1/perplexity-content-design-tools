# Handover

Where the work stands, what's been decided and how to pick it up on another computer.
[AGENTS.md](AGENTS.md) has the rules and [ROADMAP.md](ROADMAP.md) the plan. This file has
what neither of them records, and what git history doesn't make obvious.

Keep it current: any change that sets a decision, moves a number below or changes how a
new machine is set up updates this file in the same pull request.

Last updated: 2026-12-02.

## Where things stand

- Pull requests 6 to 39 are merged into `main`. #38 added the eval plans in
  [EVALS.md](EVALS.md). #39 made the tools' own words consistent, rewrote two pattern
  strings, added the About tab and showed each pattern as before and after. Check with
  `gh pr list`.
- The command is `content` (for example `uv run content check --target perplexity`), and
  the package is `src/content/`.
- Built: fetch, extract, typed, terms, review, glossary check, check (with `--baseline`),
  patterns, sample (with `--score`), view and skill. Paused: recommend, style and tone.
  Their designs are under "Later" in the roadmap.
- Numbers: 592 pages, 45,066 strings (516 transcribed from screenshots of the app), 106 glossary rows,
  9 patterns (115 rules in all), 62 terms for review, 106 findings across 76 of those
  rules, 1,325 strings that break at least one, 1,162 of 1,200 committed excerpts and
  273 tests. The precision sample holds 102 strings, none marked yet.
- The viewer is published with GitHub Pages from `docs/` on `main`, at the repo's Pages
  address (the repo is `perplexity-content-design-tools`). It carries a noindex tag.

## Decisions to keep

Each of these came from the owner. Don't undo one without asking.

- **Publishing.** Pages stays published with the noindex tag. The repo has no homepage
  link, and nothing in the repo links to the Pages address. GitHub set the homepage on
  its own after the rename, and it was cleared on 2026-11-28, so check it after any repo
  setting change. Any pull request that changes the viewer or committed data rebuilds
  `docs/index.html` (see "Rebuild the Pages copy" below). `test_pages` enforces it.
- **The front-page cards are hand-written** (`data/perplexity/headlines.csv`). Whenever
  the data changes, re-check every number and claim on each card, and list any that
  moved for the owner to approve before the link is shared. All 14 were checked on
  2026-11-30. Two were rewritten with the owner's go-ahead: "Help still calls some
  sessions threads" (32 help strings on 19 pages) and "One help article calls the Free
  plan Standard" (the second article said "standard plan availability", which isn't
  the Free plan).
- **Precision sample (2026-11-30).** `data/perplexity/precision_sample.csv` was drawn
  once (seed 20261130). It's the owner's to mark. Never redraw or overwrite it. Its
  strings count toward the excerpt cap, which leaves 38 spare.
- **Sources (2026-11-27).** Third-party public pages can be read as research. Only
  first-party pages go into the data. See AGENTS.md.
- **Sources added (2026-11-27).** The company's product changelog (49 entries plus the
  index) and 21 hub guides. Page footers are skipped by the extractor, because the same
  footer links counted once per page swamped the real uses.
- **Spelling (2026-11-27).** US spelling throughout, except the company's own text and the
  `aria-labelledby` attribute.
- **Repo name (2026-11-28).** `perplexity-content-design-tools`. The local folder can keep
  its old name.
- **The sign-in pattern (2026-11-27).** `api-console-sign-in` is rejected in
  `pattern_proposals.csv`. It describes two near-copy pages, not a message to users. It
  isn't a front-page card either.
- **Instructions aren't replacements (2026-11-27).** `simply`, `robust` and
  `comprehensive` keep `use_instead` blank, with the instruction in the definition.
- **Space (2026-11-30).** The definition notes that existing Spaces moved to Projects
  automatically.
- **Pro Search (2026-11-30).** It's applied automatically, not switched on. The card asks
  whether the free limit is five a day or three, because two pages disagree.
- **"Turned off by your organization" (2026-11-30).** No change to that pattern.
- **Thread and session (2026-11-30).** "Session" is the word people see for a saved
  conversation. "Thread" is right for the API's thread objects and for threads in other
  apps (Slack, Teams, email, Jira). Those pages are listed under
  `check.other_meaning_pages` in the config. A question for the team is still open:
  whether "Ask thread", used in one 2026 Help article, is a deliberate sub-type.
- **The viewer leads with the system (2026-11-30).** It's titled "Perplexity content
  design tools". The Overview shows how it works and the test box, then the site findings
  under "What the check found". The "Where the rules run" section was removed on 2026-12-01.
- **Paused commands fail (2026-11-30).** `recommend`, `style` and `tone` print "Not built
  yet" and exit 2, so a script can't mistake them for a success.
- **Plain names (2026-11-30).** The command and package are `content`, not `audit`. A
  row of the strings table is a "string" everywhere, in code too: `strings.csv`,
  `strings.py`, the `string_ids` column of `findings.csv` and `string_id` in the
  precision sample. `FETCH_CONTACT` replaced `AUDIT_CONTACT`. The words the project uses
  are listed in AGENTS.md under "Words this project uses". Don't call the tools "the
  audit".
- **`term_candidates.csv` stays committed (2026-11-30).** It's the record of why each
  candidate term was kept or rejected, so nothing is dropped silently. It holds counts
  and reasons, not page text.
- **The viewer source is three files (2026-11-30).** `viewer.html`, `viewer.css` and
  `viewer.js`. `content view` pastes them, and `viewer_check.js`, into one page, so the
  built page still works offline.
- **One set of rules (2026-11-30).** `src/content/matching.py` is the only Python copy of
  the matching rules. The skill's script carries it word for word. The viewer's
  JavaScript copy is held to it by a test over every committed excerpt. Phrases that
  contain a glossary word but mean something else live once, in the config's
  `check.other_things`, and the check, the skill and the viewer all read them.
- **Retired, everywhere (2026-12-01).** The check's category for a retired name is
  `retired name`, in `findings.csv`, `precision_sample.csv`, the script's output and the
  Try it box. The glossary's status value stays `deprecated`.
- **Term statuses describe the term (2026-12-01).** On the Source data tab, a term with
  a question for the team shows "Open question", not "Needs a decision", because a term
  can be accepted and still have a question open.
- **Two pattern strings rewritten (2026-12-01).** `turned-off-by-organization` gives the
  status, then the next step: "Turned off by your organization. Ask your organization
  admin to turn it on." `enterprise-data-protection` names only controls a reader can
  check and leaves `[named controls]` for the team. Its training sentence stays passive
  on purpose (see its note). The skill no longer says it skips all privacy wording: it
  skips new commitments, and uses a pattern's string for one already made.
- **The About tab (2026-12-01)** is the owner's account of how the tools were made, in
  the first person. It lives in `viewer.html`. Its three counts come from
  `term_candidates.csv`, `terms.csv` and the precision sample, so they follow a re-run.
  Its "What's next" line changes once the precision sample is marked.
- **The overview's five steps (2026-12-02)** are the owner's words, in the first person:
  Collect, Define, Check, Patterns and Skills. Step names stay one word. The README's
  "How it works" and the About tab's rules match them. App strings are "transcribed from
  screenshots", not "typed in". The page opens with an "Unofficial prototype, built by
  Kieran Forde" banner linking the owner's portfolio.
- **Glossary reasons (2026-12-02).** `glossary.csv` has a `reason` column, and the check
  says it in each message: "Don't use 'comprehensive', because it doesn't say what's
  covered." Rows without one skip the "because". The owner wrote the reasons for
  `whitelist`, `master`, `sanity check`, `blind`, `kill`, `leverage`, `leveraging` and
  `simply`. The Try it box no longer shows line and column.
- **One word per idea (2026-12-02).** "Glossary", not "database"; "string", not "content
  string". Flag any wording from the owner that breaks the list in AGENTS.md.
- **Card retitled (2026-12-01).** "The audit key has two names" became "The audit log
  API key has two names", which uses the glossary's term. No numbers on the cards moved.
- **Patterns read as before and after (2026-12-01).** Each pattern lists today's
  versions, the one on the most pages first, each with its pages, then the suggested
  string. In a version, the words the suggested string doesn't use are underlined,
  ignoring capitals. The Check tab's marks keep their fill, because there a mark is a
  broken rule, not a difference. Versions are put together by the strings table's `hash`,
  which the committed copy keeps for every row. The committed copy also keeps one excerpt
  for each version (13 more), so the public copy shows them all, and a test checks that
  the versions match the `variants` and `pages` columns.

## Working rules git doesn't show

- This repo is a personal project, outside any employer's systems. Push and use `gh` as
  the owner's personal GitHub account, and never use an employer's tools or build
  system for it.
- Commits use the owner's GitHub noreply address. Check `git config user.email` first.
- CI doesn't start on its own for pull requests. Run
  `gh workflow run ci.yml --ref <branch>`.
- Merge pull requests with merge commits, only after the owner says yes.
- Never run `content terms` while `content review` may be open: terms rewrites `terms.csv` and
  can overwrite edits saved during the run. Stop any review page first.

## Setting up another computer

1. Clone the repo and run `uv sync`. If that machine's uv is set to use a company package
   index (look for `UV_DEFAULT_INDEX` or `UV_CONSTRAINT` in the environment), point this
   repo at public PyPI instead:
   `env -u UV_CONSTRAINT -u UV_BUILD_CONSTRAINT UV_DEFAULT_INDEX=https://pypi.org/simple uv sync`.
2. Install Node. The test that holds the viewer's JavaScript to the Python rules needs
   it, and is skipped without it.
3. The cache is optional. `cache/` holds the full text of every page, so it stays out of
   git: the repo commits evidence (20 words at most per string), not a copy of the
   company's pages. Everything except `fetch`, `extract`, `terms` and `patterns` runs from
   the committed data. To rebuild it, run `content fetch` and `content extract`. That
   captures today's pages, so the numbers and the cards may move a little. Copying
   `cache/` from the old machine keeps the 2026-11-25 to 2026-11-27 capture instead.
4. Fetching needs `FETCH_CONTACT` set. It goes in the user agent. The owner used the
   repo's GitHub noreply address. If fetch fails with `CERTIFICATE_VERIFY_FAILED`
   behind a network proxy, build a bundle from the system's trusted certificates and
   point `SSL_CERT_FILE` at it. Never turn verification off.
5. Nothing else is needed. The owner's working style is in AGENTS.md ("How everything is
   written"). `private/` holds only the owner's own notes, such as who the work is for,
   and nothing reads it.
6. Run `uv run pytest -q`, `uv run ruff check .` and `uv run mypy`. All should pass.

### Rebuild the Pages copy

```bash
uv run content view --target perplexity --evidence-only
cp viewer/perplexity/evidence.html docs/index.html
```

## Next steps, in order

1. **Mark the precision sample.** Run `uv run content review --target perplexity`, open
   the Precision sample tab and mark each string yes (a real problem) or no (the check is
   wrong), with a note where the answer isn't obvious. Then run `content sample --score`,
   `content view --evidence-only` and the Pages copy step. The Check tab shows the result.
   Record the score in [EVALS.md](EVALS.md), which also has the plans for three more evals.
   `content sample --score` now prints a range beside each percentage and lists the
   strings marked no.
2. **Before the link is shared:** re-check every card (see "Decisions to keep").
3. **Left from the tidy-up pass.** See "Found in the tidy-up pass".

## Found in the tidy-up pass

Checked on 2026-11-30. Done:

- The viewer passes WCAG 2.2 AA checks for contrast (text, borders, focus ring), reflow at
  320px, labels and keyboard use of the tabs, in light and dark mode. Placeholder text
  was the one failure (3.98:1 in dark mode) and now uses the muted color.
- The review page was clicked through with the server running. Every tab loads and
  counts its rows.
- Viewer highlights and new precision draws now skip the config's `other_things`, as the
  check does. Before, "RTX PRO" could be highlighted as a use of "Pro".
- The rule that a longer term claims its words ("portal" inside "API Portal") is now one
  function, `matching.longer_spans`, used by the check and the skill's script. The Try it
  box follows it. Before, the script and the box let a longer term claim words inside an
  identifier or an exception phrase, which the check didn't.
- Config entries that did nothing were removed: plurals already covered by the singular,
  and `macOS` (candidate terms start with a capital letter). `Slack thread` and
  `master the` stay: they match nothing on the site but protect drafts.
- The README's review section names the current tabs, and its strings-table section
  points to AGENTS.md instead of repeating it.

Left, for the owner to decide:

- Smaller code changes, not made: `terms.best_of` repeats grouping that `spellings()`
  does, `terms.general_word` does two jobs, and the token pre-filter is written in both
  `check.py` and `terms.py`.
- On the old machine only: `cache/perplexity/snippets.csv` is unused since the rename and
  can be deleted by hand.

## Open questions for the team

These go in the viewer, and can't be answered from outside:

- Is "Pro Search" a name people should still learn, or only a plan limit?
- Is the free Pro Search limit five a day or three?
- Is "Ask thread" a deliberate name?

The owner can't add more app strings, so the product changelog stands in for the
signed-in screens.
