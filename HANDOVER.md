# Handover

Where the work stands, what's been decided and how to pick it up on another computer.
[AGENTS.md](AGENTS.md) has the rules and [ROADMAP.md](ROADMAP.md) the plan. This file has
what neither of them records, and what git history doesn't make obvious.

Keep it current: any change that sets a decision, moves a number below or changes how a
new machine is set up updates this file in the same pull request.

Last updated: 2026-11-30.

## Where things stand

- Pull requests 6 to 33 are merged into `main`. #34 (the precision sample, two card
  rewrites and the README diagram) was waiting for the owner's yes on 2026-11-30. Check
  with `gh pr list`.
- Built: fetch, extract, typed, terms, review, glossary check, check (with `--baseline`),
  patterns, sample (with `--score`), view and skill. Paused: recommend, style and tone. Their designs are under
  "Later" in the roadmap.
- Numbers: 592 pages, 45,066 strings (516 typed in from the app), 106 glossary rows,
  9 patterns (115 rules in all), 62 terms for review, 106 findings across 76 of those
  rules, 1,325 strings that break at least one, 1,149 of 1,200 committed excerpts and
  263 tests. The precision sample holds 102 strings, none marked yet.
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
  strings count toward the excerpt cap, which leaves 51 spare.
- **Sources (2026-11-27).** Third-party public pages can be read as research. Only
  first-party pages go into the audit's data. See AGENTS.md.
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
  standards". The Overview shows how it works, the test box and where the rules run (site,
  draft, pre-commit and CI), then the site findings under "Evidence from the public site".
- **Paused commands fail (2026-11-30).** `recommend`, `style` and `tone` print "Not built
  yet" and exit 2, so a script can't mistake them for a success.
- **One set of rules (2026-11-30).** `src/audit/matching.py` is the only Python copy of
  the matching rules. The skill's script carries it word for word. The viewer's
  JavaScript copy is held to it by a test over every committed excerpt. Phrases that
  contain a glossary word but mean something else live once, in the config's
  `check.other_things`, and the audit, the skill and the viewer all read them.

## Working rules git doesn't show

- This repo is a personal project, outside any employer's systems. Push and use `gh` as
  the owner's personal GitHub account, and never use an employer's tools or build
  system for it.
- Commits use the owner's GitHub noreply address. Check `git config user.email` first.
- CI doesn't start on its own for pull requests. Run
  `gh workflow run ci.yml --ref <branch>`.
- Merge pull requests with merge commits, only after the owner says yes.
- Never run `audit terms` while `audit review` may be open: terms rewrites `terms.csv` and
  can overwrite edits saved during the run. Stop any review page first.

## Setting up another computer

1. Clone the repo and run `uv sync`. If that machine's uv is set to use a company package
   index (look for `UV_DEFAULT_INDEX` or `UV_CONSTRAINT` in the environment), point this
   repo at public PyPI instead:
   `env -u UV_CONSTRAINT -u UV_BUILD_CONSTRAINT UV_DEFAULT_INDEX=https://pypi.org/simple uv sync`.
2. Install Node. The test that holds the viewer's JavaScript to the Python rules needs
   it, and is skipped without it.
3. Get the cache. `cache/` holds the full page text and isn't in git (about 30 MB). Copy
   it from the old machine, which is best because it keeps the capture dates
   (2026-11-25 to 2026-11-27). Otherwise rebuild it with `audit fetch` and `audit
   extract`, which captures today's pages, so the numbers and the cards will move.
4. Fetching needs `AUDIT_CONTACT` set. It goes in the user agent. The owner used the
   repo's GitHub noreply address. If fetch fails with `CERTIFICATE_VERIFY_FAILED`
   behind a network proxy, build a bundle from the system's trusted certificates and
   point `SSL_CERT_FILE` at it. Never turn verification off.
5. Copy `private/` by hand as well, if you want the owner's notes. Nothing reads it, and
   it's not in git.
6. Run `uv run pytest -q`, `uv run ruff check .` and `uv run mypy`. All should pass.

### Rebuild the Pages copy

```bash
uv run audit view --target perplexity --evidence-only
cp viewer/perplexity/evidence.html docs/index.html
```

## Next steps, in order

1. **Mark the precision sample.** Open `data/perplexity/precision_sample.csv` in a
   spreadsheet and put `yes` or `no` in the `right` column of each row, with a note where
   the answer isn't obvious. Then run `audit sample --score`, `audit view
   --evidence-only` and the Pages copy step. The Check tab shows the result.
2. **Before the link is shared:** re-check every card (see "Decisions to keep").
3. **Optional, larger tidy-ups** a design-engineer reader might still notice. Each one
   touches a lot of files, so ask first:
   - The command and package are called `audit`, though the project is now tools. Renaming
     to something like `pplx` changes every command in the docs.
   - The code says "snippet" where the docs and viewer say "string". The
     `snippets.csv` columns are locked, so a rename needs the owner's decision.
   - The review page can't mark the precision sample yet, so marking happens in a
     spreadsheet.

## Open questions for the team

These go in the viewer, and can't be answered from outside:

- Is "Pro Search" a name people should still learn, or only a plan limit?
- Is the free Pro Search limit five a day or three?
- Is "Ask thread" a deliberate name?

The owner can't add more app strings, so the product changelog stands in for the
signed-in screens.
