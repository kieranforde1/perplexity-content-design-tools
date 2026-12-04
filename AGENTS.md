# Guide for AI tools and new contributors

Read this before changing anything. It covers what the project is for, the rules it
follows, where things live and how to work on it. [README.md](README.md) explains how to
run it and what to do next, and [ROADMAP.md](ROADMAP.md) explains what's later. The
owner's decisions are in "Decisions to keep" below. Update one in the same pull request as
the change it describes.

## What this project is for

Content rules for a company's published product language, built from the outside as working tools
rather than a one-off report. Perplexity is the first target. The tool is meant to show
a systematic way of solving content problems:

1. **Collect** public text into one table, with a source link for every piece.
2. **Define** the terms: find them, show where the wording varies, and settle them in a
   glossary.
3. **Check** the public text against the glossary, the same way every time.
4. **Patterns:** group messages said in more than one place, each with one string to
   reuse.
5. **Skills:** turn the glossary and the patterns into a skill that checks new text.

All five steps are built. A person settles the terms in a glossary and picks the real
patterns, and `content check` tests the public text against both. `content skill` turns the
glossary and the patterns into the pplx-content skill that a writer, or an AI writing
tool, uses on new text. Recommendations, tone and style were dropped on 2026-12-03. Their notes
are under "Dropped" and "Design notes" in [ROADMAP.md](ROADMAP.md). Don't build them
unless the owner asks.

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
  (the Patterns tab).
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

## Decisions to keep

Each of these came from the owner. Don't undo one without asking, and update the entry in the pull request that changes it.

- **Publishing.** Pages stays published with the noindex tag. The repo has no homepage
  link. The README links to the Pages address near the top, at the owner's request on 2026-12-03. GitHub set the homepage on
  its own after the rename, and it was cleared on 2026-11-28, so check it after any repo
  setting change. Any pull request that changes the viewer or committed data rebuilds
  `docs/index.html` (see "Rebuild the Pages copy" below). `test_pages` enforces it.
- **Precision sample (2026-11-30).** `data/perplexity/precision_sample.csv` was drawn
  once (seed 20261130). It's the owner's to mark. Never redraw or overwrite it. Its
  strings count toward the excerpt cap.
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
- **Instructions aren't replacements (changed 2026-12-02).** `simply` and `Enterprise-grade`
  keep `use_instead` blank, because the fix is to delete the word or name the control, with
  the instruction in the definition. `comprehensive` ("complete, full") and `robust`
  ("reliable") now have best-guess replacements.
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
  under "What the check found" (moved to the Check tab on 2026-12-02). The "Where the rules run" section was removed on 2026-12-01.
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
- **One set of matching (2026-11-30).** `src/content/matching.py` is the only Python copy of
  the matching. The skill's script carries it word for word. The viewer's
  JavaScript copy is held to it by a test over every committed excerpt. Phrases that
  contain a glossary word but mean something else live once, in the config's
  `check.other_things`, and the check, the skill and the viewer all read them.
- **Retired, everywhere (2026-12-01).** The check's category for a retired name is
  `retired name`, in `findings.csv`, `precision_sample.csv`, the script's output and the
  Try it box. The glossary's status value stays `deprecated`.
- **Term statuses describe the term (2026-12-01).** In the Source data tab's term table, a term with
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
  "How it works" and the About tab's list match them. App strings are "transcribed from
  screenshots", not "typed in". The page opens with an "Unofficial prototype, built by
  Kieran Forde" banner linking the owner's portfolio.
- **Glossary reasons (2026-12-02).** `glossary.csv` has a `reason` column, and the check
  says it in each message: "Don't use 'comprehensive', because it doesn't say what's
  covered." Rows without one skip the "because". The owner wrote the reasons for
  `whitelist`, `master`, `sanity check`, `blind`, `kill`, `leverage`, `leveraging` and
  `simply`. The Try it box no longer shows line and column.
- **One word per idea (2026-12-02).** "Glossary", not "database"; "string", not "content
  string". Flag any wording from the owner that breaks the list in AGENTS.md.
- **The Check tab lists terms only (2026-12-02).** Patterns are on the Patterns tab, which
  has no link to Check. A row opens to a table of strings: as written with the problem
  underlined, the suggested fix in words ("Change 'Enable' to 'turn on'"), and the page. Five
  show first, and one section holds the rest. The tab no longer shows the hand-marked
  accuracy line or the "text isn't in this copy" note.
- **Flagged words in place (2026-12-02).** Every string a glossary finding lists, past
  the first five, commits an 8-word window around the flagged words (`evidence.py`), so
  the Check tab shows the problem instead of "The text isn't in this copy." A window is
  kept only if the check still marks the words inside it. The cap went from 1,200 to
  1,700. 1,653 are used: 1,162 excerpts and 491 windows.
- **Cache recovery (2026-12-02).** The November cache was lost. Cloudflare challenges
  the crawler's Python client on www.perplexity.ai, and the tools don't work around that.
  The local copy was rebuilt from a docs crawl and from Wayback Machine captures, keeping
  a string's text only where its sha256 matches the committed `hash`. 33,405 of 45,066
  strings have their text back. The Wayback copies only restore the local cache. They
  aren't a source, and `strings.csv` still points every string at Perplexity's own page.
  Don't run `content check` or `terms` until the cache is complete, because they would
  count from the partial copy. A backup sits outside the repo.
- **Capitalization (2026-12-02).** A term is capitalized only when it is a branded name:
  Comet, Deep Research, Pro Search, Perplexity API Platform. A generic feature word is lower
  case and takes a capital only at the start of a sentence or in a title or label.
  `file uploads`, `file connectors` and `Comet browser` changed under this rule. `Free plan`
  and `Project` keep their capital as the names of a plan and a feature, and a project in
  general is lower case (2026-12-03). `Incognito
  mode` stays as it is until the team says whether "Incognito" is a feature name. Check each
  new row against it.
- **Evals tab and Case study tab (2026-12-02).** Both are hand-written in `viewer.html`, in the
  owner's first person, with numbers from EVALS.md. Change a number there in the same pull
  request as the eval it comes from. The case study's "what happened" is the measured result,
  because an outside-in project can't say what the company shipped.
- **Patterns tab (2026-12-02, restructured 2026-12-03).** A pattern has no visible headline.
  It shows one list of today's versions beside the suggested string, then the question. The
  first three versions show, and one button shows the rest in the same list, so the question
  stays below them. Under the suggested string are the glossary's reasons for the words to
  avoid and retired names that the versions use. The tab doesn't explain the underlines. The most widely
  repeated message comes first. The suggested strings were cut to one or two short sentences.
  `plan-one-liners` is one line, for Perplexity Pro. `enterprise-data-protection` still joins two
  messages and waits for the full cache to be split.
- **Fast Search marks (2026-12-03).** At the owner's request, the five `Fast Search` rows
  in `precision_sample.csv` were changed from yes to no, with a note. The check is right on
  88 of 101.
- **The Terms table (2026-12-03).** The first column is "Flagged": the words found, so a
  capitalization row is named by the wrong forms and its fix names the right one. Forms of
  one verb, and words with the same replacement, share a row. A suggested fix keeps the
  form of the flagged word (plural, "-s" verb, a leading company name). The page has no
  subhead, which replaces the entry below.
- **Fast Search (2026-12-03).** "Fast Search" is a current search type. Only the code value
  `fast-search` is retired, and its replacement is `fast`. All 35 strings the check had
  listed were Fast Search, so the finding was removed and "fast search" is an exception.
  `preset` now has the replacement "effort level". The findings for `Comet Browser`, `File
  Uploads` and `File Connectors` were removed too: they were left from older spellings and
  read backwards. They come back the right way round when the check can run on a full cache.
- **No cards (2026-12-03).** The Highlights box and its cards were removed from the viewer,
  because readers couldn't tell which were terms and which were patterns. Every problem is
  already on the Terms or Patterns tab. `headlines.csv` was left unused (deleted later that day). This
  replaces the earlier entries about front-page cards.
- **The Terms tab (2026-12-03).** The tab that was labeled Check is labeled Terms, to match
  Patterns. The step is still called Check, and the code keeps the `check` IDs. The Patterns
  tab always shows every pattern, and its question is labeled "Question:". The page subhead
  is "Tools to build content standards into design systems at Perplexity."
- **Glossary tidy-up (2026-12-03).** `My organization`, `Content Generation`, `OS`, `App
  Connectors` and `Home` were removed, and `Role-based` became `role-based access control`.
  Their two findings were taken out of `findings.csv` by hand, because the cache is
  incomplete. The new term has no findings until `content check` can run on a full cache.
- **Card retitled (2026-12-01).** "The audit key has two names" became "The audit log
  API key has two names", which uses the glossary's term. No numbers on the cards moved.
- **In the product (2026-12-03).** Both tabs can be narrowed to the product, meaning the web
  app, iOS app and Comet surfaces: "In the product only" in the Terms tab's surface list, and
  a two-button toggle with counts on the Patterns tab.
- **The API key pattern (2026-12-03).** At the owner's request, its string is "Create an API
  key in the API Console." It keeps only the three versions that tell you to create a key.
  The four about setting an environment variable, or naming where a key came from, are a
  different message and were taken out.
- **Source data shows strings only (2026-12-03).** The term table was taken off the
  published page, because readers confused it with the Glossary. The local review page
  still shows it, because that's where terms are reviewed.
- **Patterns hold one message each (2026-12-03).** Every version in a pattern has to say
  the same thing as its suggested string. Versions that didn't were taken out.
  `computer-plan-features` became `computer-documents` and `computer-apps`, and
  `teammates-availability` was split from `teammates-definition`. `plan-one-liners` keeps
  only the Perplexity Pro versions. `subscription-ends` has a slot for what ends the plan.
  `enterprise-data-protection` dropped the AI training questions and sentence. This replaces
  the parts of earlier entries that say it joins two messages or keeps `[named controls]`.
- **Type and color (2026-12-03).** Body text uses the system interface font. Counts, dates
  and short labels use mono. Headings and page intros are in the text color, and turquoise
  marks links, the active tab, suggested strings and edges. This follows the brand page's
  type roles without its typefaces, which are internal.
- **Glossary tightened (2026-12-03).** Sources that didn't support their definitions were
  replaced. Words to avoid that were defined only as another name for a term have no
  definition, because the replacement and reason say it. Retired names say what happened.
  `Comet browser` and `Incognito mode` stay as accepted descriptions. `AI-powered` was
  removed, with its one finding.
- **Comet strings (2026-12-03).** 211 strings from the owner's screenshots of Comet's
  settings, extensions page, sync dialog, Assistant panel, voice mode and home page. Third-party extension names and descriptions,
  account names, file paths, the owner's projects and sessions, language and voice choices,
  version numbers and the sync code words were left out. The excerpt cap went from 1,700 to 1,900. The rows were added to the tables
  directly, because a full extract would rebuild them from the partial cache.
- **Pattern strings revisited (2026-12-03).** `enterprise-data-protection` names the data
  privacy measures and user access controls again, because every version does.
  `plans-that-include` says "all paid plans" instead of listing them: name plans only
  when some are left out. `subscription-ends` has no slot, because a help article has no
  billing date to fill it with. `turned-off-by-organization` was rejected, because its
  strings were Help Center sentences about different statuses, not one message. The viewer
  lists `teammates-definition` first (`patterns.first` in the config), and the case study
  uses it in place of the rejected pattern. This replaces the earlier entries about these
  four patterns and their order.
- **No "our" (2026-12-03).** Suggested strings and new product text don't call the product,
  its plans or its features "our", because the product belongs to the user. The skill says
  so. It isn't a glossary term, so the check doesn't flag it.
- **Leftover files removed (2026-12-03).** `HANDOVER.md` and `headlines.csv` were deleted.
  Earlier entries that mention them are history.
- **Case study rewritten (2026-12-03).** The tab follows the owner's text: the problem,
  the options, the language to ship, making standards stick, evaluating quality, and how it
  was built. Its three examples are the ones the problem names: what Teammates are, the API
  Console's name and the API key step. The pull request example adds "APIkey" and "API
  Portal", and quotes the script's real output. This replaces the earlier entries about the
  case study's sections and examples.
- **Teammates string (2026-12-03).** At the owner's request it is "Teammates are AI agents
  that own ongoing work."
- **Words to fix (2026-12-03).** The tab that was labeled Terms is labeled Words to fix,
  because "Terms" read like the Glossary. The step is still called Check. "Words to avoid"
  still means the glossary's `avoid` rows. This replaces the tab's name in earlier entries.
- **About tab rewritten (2026-12-03).** The owner's new text, without the list of
  principles or the "What's next" section. Recommendations and tone are described as
  dropped. The strings marked by hand are counted from the precision sample, so the count
  is 101, not the 102 drawn. This replaces the earlier About tab entry.
- **No evidence notice (2026-12-03).** The published Source data tab no longer says it shows
  only the strings cited as evidence.
- **Evals dashboard (2026-12-03).** The tabs run Overview, Words to fix, Patterns,
  Glossary, Case study, Source data, Evals, About. The Evals tab is four headline numbers
  and a card for each test, with bars that carry their counts in words, short notes and one
  line of limits. The writing examples open on request. It's still written by hand.
- **Brand principles (2026-12-04).** The five principles on the Brand Hub are brand
  principles, so the viewer and the skill call their use of them a reading, not a company
  rule. The case study's options section says, in the owner's
  words, how they steered the tools, and the skill's critique reference
  asks one review question for each. A scope section on the Overview and a separate
  principles section in the case study were tried and removed. Model response style isn't
  being worked on.
- **Teammates is the Brand Hub's wording (2026-12-04).** At the owner's request the
  pattern's string is the Brand Hub's definition, "Teammates are a team of AI agents that
  own ongoing work.", with the basis `published`. This replaces the earlier Teammates
  string entry.
- **Subheads (2026-12-04).** The Overview's is "I made these tools to show how I'd keep
  Perplexity's product language consistent through content design infrastructure." Source
  data's is "The strings behind the findings." This replaces earlier page subheads.
- **Five tabs and a footer (2026-12-04).** The tabs run Try it, Words to fix, Patterns,
  Glossary, Case study. About (linked as "How I built this"), Evals, Source data and the
  code on GitHub are links at the foot of the page. This replaces the tab order in
  earlier entries.
- **Try it (2026-12-04).** The first tab is labeled Try it, with the test box above "How it
  works". The code keeps the `overview` IDs. This replaces the name Overview and the
  order of its sections in earlier entries.
- **Pattern filter (2026-12-04).** The checkbox was replaced with the toggle, because the
  box and its separate count were confusing.
- **Test box samples (2026-12-04).** The owner chose the three strings under the test box,
  one per kind of problem: a name people no longer see, capitals and a word to avoid.
  They're listed under `try_samples` in the config. An example about racial connotations
  was swapped for one with "disabled".
- **The disabled entry (2026-12-04).** The owner reworded its reason to "it could have
  ableist connotations, and 'turned off' is plainer" and cut its definition to one
  sentence, without the advice about quoting on-screen labels.
- **Wording by place (2026-12-04).** `pattern_places.csv` holds drafts of a pattern for
  other places, shown under its suggested string and listed in the skill. A person writes
  it. The check doesn't read it. Only `teammates-definition` has rows.
- **Patterns read as before and after (2026-12-01).** Each pattern lists today's
  versions, the one on the most pages first, each with its pages, then the suggested
  string. In a version, the words the suggested string doesn't use are underlined,
  ignoring capitals. The Check tab underlines flagged words too, and says why on hover. Versions are put together by the strings table's `hash`,
  which the committed copy keeps for every row. The committed copy also keeps one excerpt
  for each version (13 more), so the public copy shows them all, and a test checks that
  the versions match the `variants` and `pages` columns.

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
| `src/content/matching.py` | The only copy of the matching (how a term is found and judged). Standard library only. `check` and `terms` import it, and `content skill` pastes it into the skill's script |
| `src/content/check.py` | `content check`: tests the public text against the glossary and the patterns table |
| `src/content/precision.py` | `content sample`: draws flagged strings for a person to mark, and scores the marks |
| `src/content/evidence.py` | Decides which excerpts are committed |
| `src/content/skill.py`, `skill_template.md`, `skill_check_text.py` | `content skill`: builds the pplx-content skill from the template, the check script and matching.py's matching |
| `src/content/viewer_check.js` | The Try it box: a JavaScript copy of the matching, held to the Python answers by a test over every committed excerpt |
| `data/<target>/` | Committed outputs: the public strings table, terms, term candidates, typed app strings, patterns |
| `pplx-content/` | The generated skill, named by the config's `skill.name`. Committed, never edited by hand |
| `DESIGN.md` | The viewer's design language, in the DESIGN.md format. Its "Voice & Content Strategy" section is the one in `pplx-content/design-md-section.md`, and a test holds them equal |
| `evals/` | Test cases for the skill: `script` cases that tests run, and `writing` cases that need a model |
| `tests/` | One test file per step, plus checks on the committed data |

### Words this project uses

Use these words, and only these, in code, docs, the viewer and commit messages. Keep every
page and doc consistent with them, with one word for each idea ("glossary", not
"database" or "terminology database"; "string", not "content string"). If the owner's
wording breaks this, flag it in the reply before using it.

- **string**: one row of the strings table, a piece of text from a page or the app.
- **term**: a word or name in the glossary.
- **term or pattern**: what a string can have a problem with. A word to avoid, a retired
  name or a different spelling is a problem with a term. A message said in different words
  is a problem with a pattern. Say "words to avoid" for the glossary's `avoid` rows, and
  don't call any of these a "rule" in the viewer or the docs. In code, `rule` still names a
  term or pattern (`check_rules`, `data.rules`).
- **problem**: one string having a problem with one term or pattern, as the script, the test box and
  `--baseline` report it.
- **finding**: one row of `findings.csv`, which groups the problems with one term or pattern by surface.
- **pattern**: a message said in more than one place, with one shared string to reuse.
- **retired**: what the tools, the viewer and the docs call a glossary row whose status
  is `deprecated` (the glossary's value stays `deprecated`). A finding about one has the
  category `retired name`.
- **the check**: `content check` and the matching it runs. **The tools**: the whole repo.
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
  in `patterns.csv`, and typed strings. Every other string a glossary finding lists
  keeps an 8-word window around the flagged words, when the local copy has its text. The
  config's `max_committed_excerpts` caps how many, windows included, and a test enforces it. The repo commits
  evidence, not a copy of the company's pages.

`cache/<target>/full_text.csv` holds each string's full text by ID, for counting.

`terms.csv` is written by `content terms`, but a person owns three columns: `term`,
`review` (accept, reject or blank) and `definition`. They're matched on the `key`
column and kept on every re-run. Never write to them from code, except through the
review page.

`skill_examples.md` is written by a person: do and don't pairs for terms, patterns and
guardrails, all invented. `content skill` copies it into `references/examples.md`. Every
"Do" line in its tables has to pass the check script, and a test checks that. It adds no
term or pattern of its own.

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

`pattern_places.csv` is written by a person: pattern_id, place and wording (20 words at
most), a pattern's message worded for another place. A row marked "as published" quotes
the company.

`pplx-content/` (the folder named by the config's `skill.name`) is written by `content skill` and by nothing
else: `SKILL.md` (150 lines at most, so the lists live in `references/terms.md`, `patterns.md`,
`critique.md`, `output.md`, `maintenance.md` and `examples.md`), `instructions-for-other-tools.md` (a short copy for
other AI tools), `design-md-section.md` (the content section of DESIGN.md), `references/glossary.csv` (the glossary's columns, copied),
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
- **This is a personal project**, outside any employer's systems. Push and use `gh` as the
  owner's personal GitHub account, and never use an employer's tools or build system.
- **Commits use the owner's GitHub noreply address.**
- **CI doesn't start on its own for pull requests.** Run `gh workflow run ci.yml --ref <branch>`.
- **Merge pull requests with merge commits, only after the owner says yes.**
- **Rebuild the live page** in any pull request that changes the viewer or committed data,
  or `test_pages` fails:

  ```bash
  uv run content view --target perplexity --evidence-only
  cp viewer/perplexity/evidence.html docs/index.html
  ```

- **Fetch needs `FETCH_CONTACT` set.** Most work doesn't need fetch at all: `extract`,
  `terms`, `view` and `review` all run from the cache and the committed data.
- **New behavior gets a test.** Fixtures in `tests/fixtures/` are invented examples, not
  copies of the company's pages.
