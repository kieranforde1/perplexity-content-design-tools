# Guide for AI tools and new contributors

Read this before changing anything. It covers what the project is for, the rules it
follows, where things live and how to work on it. [README.md](README.md) explains how to
run it, [ROADMAP.md](ROADMAP.md) explains what's next, and [HANDOVER.md](HANDOVER.md) has
the current state, the owner's decisions and how to set up a new computer. Update
HANDOVER.md in the same pull request as any change it describes.

## What this project is for

Content rules for a company's published product language, built from the outside as working tools
rather than a one-off report. Perplexity is the first target. The tool is meant to show
a systematic way of solving content problems:

1. Collect public text into one table, with a source link for every piece.
2. Find the terms and show where the wording varies.
3. Check the public text against the settled terms, the same way every time.
4. Group messages said in more than one place into patterns, each with one string to
   reuse.

All four steps are built. A person settles the terms in a glossary and picks the real
patterns, and `content check` tests the public text against both. `content skill` turns the
glossary and the patterns into the pplx-content skill that a writer, or an AI writing
tool, uses on new text. Recommendations, tone and style are paused. Their designs are
under "Later" in [ROADMAP.md](ROADMAP.md). Don't build them unless the owner asks.

The code has to stay simple enough for a content designer to explain every part:
plain names, small files, and comments that say why. If a choice is between simple and
clever, choose simple.

## Rules you must follow

These aren't preferences. Breaking one can cause real harm to the owner or the company
being audited.

**Sources**
- The tools' data comes from first-party, public sources: pages the company publishes
  itself, readable without signing in. Only these go into `strings.csv`.
- Third-party public pages (reviews, tutorials, forum posts, news, screenshots seen
  online) may be read as research, to find out what the signed-in app says and whether
  a name is still in use (rule changed by the owner on 2026-11-27). What they show is
  never presented as the company's wording or rule. Cite the page in a `question` or
  `note`, and quote 20 words at most. Strings that only a third party shows go to the
  owner to confirm before they reach `typed_strings.csv`.
- Never use brand analyses made by outsiders, community "design system" reconstructions,
  or leaked or compiled prompts.
- Never use anything behind a sign-in or an organization-only page, even if an account
  could open it.
- Never automate the company's apps. App text is typed in by hand, or transcribed from
  the owner's own screenshots (see below). Screenshots are never committed.
- Fetch politely. `content fetch` obeys robots.txt, waits at least a second between
  requests and names a contact in its user agent. Don't work around any of that, and
  don't crawl from CI.

**What gets committed**
- Committed data holds excerpts of 20 words at most. Full page text stays in `cache/`,
  which is gitignored and can be rebuilt with `content fetch`.
- Never commit `cache/`, `private/`, `viewer/`, `reports/`, `.env` or `uv.lock`. Tests
  check that `private/` stays untracked and that committed excerpts stay short.
- No code reads `private/`. It's for the owner's own notes.
- Never name individual people who work at the company being audited, anywhere in the
  repo: code, data, docs or commit messages.
- The viewer uses Perplexity's published brand colors from the Brand Hub. No logos, no
  brand font files, no screenshots.
- Don't publish anything (GitHub Pages, hosting, `reports/`) unless the owner asks.

**How findings are worded**
- Write findings the way an in-house content designer would write to their team: what's
  wrong, the fix, and a short question only where only the team can answer it.
- State facts as facts. Never present a guess about the reasons behind a choice as a
  fact.
- Recommendations are suggestions backed by evidence. Each one carries a question for
  the team, because outside-in work can't know the reasons behind a choice.
- A standard is only called a company rule if the company published it.

**How everything is written** (the owner's style, for code comments, docs, the viewer,
cards and commit messages)
- Plain statements. Nothing that reads as AI-written: no em dashes, no "ensure",
  "leverage", "seamless", "robust" or "comprehensive", and no clever or question titles.
- Say a fact once, where it belongs. No label or boilerplate repeated on every row or card.
- Keep the deterministic tools (glossary, check, patterns, skill) apart from the analysis
  (the front-page cards and the Patterns tab).
- This is a demo of a method for one reader, not a production system. Build what shows
  the method; leave out what only production would need.

**Ask the owner before you**
- change the columns of `data/<target>/strings.csv` (later steps and hand labels
  depend on them)
- add a source, a surface or a stage
- add a dependency
- delete or overwrite anything a person has filled in (`review`, `definition`,
  `typed_strings.csv`, `glossary.csv`, `patterns.csv`, a proposal's `decision`, the
  `right` and `note` columns of `precision_sample.csv`)
- run `content terms` while the review page may be in use: it rewrites `terms.csv` and can
  overwrite edits saved during the run

## Where things live

| Path | What it is |
| --- | --- |
| `targets/<name>.yaml` | Everything company-specific: sources, stage rules, boilerplate, term settings |
| `src/content/cli.py` | The `content` command and its subcommands |
| `src/content/fetch.py` | Polite crawler. Writes `cache/<target>/` |
| `src/content/extract.py` | Turns cached pages into the strings table |
| `src/content/strings.py` | The strings table: columns, IDs, allowed values |
| `src/content/terms.py` | The term map: candidates, clusters, decisions, questions |
| `src/content/patterns.py` | `content patterns`: groups look-alike sentences. Writes `cache/<target>/pattern_candidates.csv` |
| `src/content/pattern_table.py` | Rules for `patterns.csv` and `pattern_proposals.csv`, used by `content patterns --check` |
| `src/content/view.py`, `viewer.html`, `viewer.css`, `viewer.js` | The offline viewer. The build pastes the style and scripts into one page |
| `src/content/review.py` | The local review page, which saves a person's edits |
| `src/content/typed.py` | Rules for typed app strings, used by `content typed`, extract and review |
| `src/content/glossary.py` | Rules for the glossary, used by `content glossary --check` and by applying proposals |
| `src/content/matching.py` | The only copy of the matching rules (how a term is found and judged). Standard library only. `check` and `terms` import it, and `content skill` pastes it into the skill's script |
| `src/content/check.py` | `content check`: tests the public text against the glossary and the patterns table |
| `src/content/precision.py` | `content sample`: draws flagged strings for a person to mark, and scores the marks |
| `src/content/evidence.py` | Decides which excerpts are committed |
| `src/content/skill.py`, `skill_template.md`, `skill_check_text.py` | `content skill`: builds the pplx-content skill from the template, the check script and matching.py's rules |
| `src/content/viewer_check.js` | The Try it box: a JavaScript copy of the rules, held to the Python answers by a test over every committed excerpt |
| `data/<target>/` | Committed outputs: the public strings table, terms, term candidates, typed app strings, patterns, front-page headlines |
| `pplx-content/` | The generated skill, named by the config's `skill.name`. Committed, never edited by hand |
| `tests/` | One test file per step, plus checks on the committed data |

### Words this project uses

Use these words, and only these, in code, docs, the viewer and commit messages. Keep every
page and doc consistent with them, with one word for each idea ("glossary", not
"database" or "terminology database"; "string", not "content string"). If the owner's
wording breaks this, flag it in the reply before using it.

- **string**: one row of the strings table, a piece of text from a page or the app.
- **term**: a word or name in the glossary.
- **rule**: a glossary row or a pattern. A string *breaks* a rule.
- **problem**: one string breaking one rule, as the script, the test box and
  `--baseline` report it.
- **finding**: one row of `findings.csv`, which groups a rule's problems by surface.
- **pattern**: a message said in more than one place, with one shared string to reuse.
- **retired**: what the tools, the viewer and the docs call a glossary row whose status
  is `deprecated` (the glossary's value stays `deprecated`). A finding about one has the
  category `retired name`.
- **the check**: `content check` and the rules it runs. **The tools**: the whole repo.
  Don't call either "the audit".

### Data contracts

`strings.csv` columns (locked): id, excerpt, kind, source_url, surface, stage,
captured_on, method, hash. Allowed values are in `src/content/strings.py`. There are two
copies of the table:

- `cache/<target>/strings.csv` (local, gitignored): every row with its excerpt. `terms`
  and `view` read this when it exists.
- `data/<target>/strings.csv` (committed): every row, but the excerpt is only filled in
  for evidence, meaning strings cited in `terms.csv`, the first `evidence_per_finding`
  strings of each row in `findings.csv`, the first string of each version of a pattern
  in `patterns.csv`, and typed strings. The config's
  `max_committed_excerpts` caps how many, and a test enforces it. The repo commits
  evidence, not a copy of the company's pages.

`cache/<target>/full_text.csv` holds each string's full text by ID, for counting.

`terms.csv` is written by `content terms`, but a person owns three columns: `term`,
`review` (accept, reject or blank) and `definition`. They're matched on the `key`
column and kept on every re-run. Never write to them from code, except through the
review page.

`glossary.csv` is written by a person, either directly or through "Apply accepted" on
the review page, and never by other code: term, status (use, avoid or deprecated),
use_instead, reason (why an avoid or retired row is one, which the check quotes), definition, basis and source_url. `basis` says how sure we can be:
`published` (Perplexity said it, and source_url points to where), `observed` (its public
text uses the term this way) or `recommendation` (the reviewer's suggestion, never
presented as Perplexity's rule). `content glossary --check` checks the file.

`glossary_proposals.csv` holds drafted glossary rows for a person to review: section,
the glossary columns, change (`update` an existing term or `add` a new one), evidence_id,
note and decision (blank, accept, reject, or `applied` once "Apply accepted" has written
it into `glossary.csv`, after the same check as `content glossary --check`).

`patterns.csv` holds the patterns a person has accepted, and is never written by code:
pattern_id, message (one sentence), shared_wording, basis (as in the glossary), variants
and pages (counts from the string IDs), surfaces (space-separated), question and
string_ids (space-separated IDs from `data/<target>/strings.csv`). There's no status
column: every row is a real pattern, and every row asks the team a question. Shared
wording uses the glossary's `use` terms, and it's a recommendation unless the company
published it.

`pattern_proposals.csv` holds drafted patterns for a person to decide: the same columns,
plus note (how the draft was made, and where it was changed to match the glossary) and
decision (blank, accept or reject). For now a person copies accepted rows into
`patterns.csv`; a review tab will do it later. `content patterns --check` checks both files,
including that quoted text is 20 words at most.

`typed_strings.csv` holds app text from normal use of the product, typed in by hand or
transcribed from the owner's screenshots and checked by the owner: text, kind, source_url,
surface, stage, captured_on. 20 words at most per string. `source_url` is a web address,
or a short description such as "web app, sign-up screen". `content typed --check` checks
the file. Never add strings that didn't come from a person's own use of the product, and
leave out anything personal: usernames, account details and the person's own chats.

`precision_sample.csv` is drawn once by `content sample` and then belongs to a person:
standard_id, category, string_id, flagged (the words the check marked), source_url,
right (blank, yes or no) and note. Its strings are committed as evidence, so they count
toward `max_committed_excerpts`.

`headlines.csv` holds the viewer's front-page cards, written by a person: title, line (24
words at most), tab (findings, glossary or terms) and term. A card opens that tab searched
for the term, so the term must be in the glossary. Anything quoted in a line is 20 words
at most. A test checks both.

`pplx-content/` (the folder named by the config's `skill.name`) is written by `content skill` and by nothing
else: `SKILL.md`, `references/glossary.csv` (the glossary's columns, copied),
`references/patterns.csv` (pattern_id, message, shared_wording, how_to_use, question,
where how_to_use is the first sentence of the proposal's "How to use it:" note),
`references/exceptions.csv` (term, phrase: the config's `check.other_things`, so the
script skips the same phrases `content check` skips) and `scripts/check_text.py` (standard
library only). It has no build date, so a test can compare the committed copy with a
fresh build. To change it, change the glossary, the patterns, the config's exceptions or
the template, then run `content skill` again. The viewer's Try it box reads the same
exceptions, and a test runs it and the script over every committed excerpt.

## How people take part

The tool proposes and a person decides. Three steps need a person:

- **Reviewing terms:** accepting or rejecting each proposed term and writing definitions
  in their own words.
- **Adding app strings** from normal use of the product.
- **Marking the precision sample:** saying whether each flagged string is a real problem.

All three are done in the local review page:

```bash
uv run content review --target perplexity
```

## How to work on it

```bash
uv sync                     # Python 3.12 is pinned in .python-version
uv run pytest -q            # tests
uv run ruff check .         # lint
uv run mypy                 # types
```

Run all three before committing. CI runs them on every pull request.

- **Work on a branch** and open a pull request into `main`.
- **Commit messages say why** the change was made. The diff already shows what changed.
- **Check `git config user.email` before committing.** Commits must use the owner's
  personal identity for this repo.
- **Fetch needs `FETCH_CONTACT` set.** Most work doesn't need fetch at all: `extract`,
  `terms`, `view` and `review` all run from the cache and the committed data.
- **New behavior gets a test.** Fixtures in `tests/fixtures/` are invented examples, not
  copies of the company's pages.
