---
name: {{skill_name}}
description: "Load when writing, checking, repairing or reviewing product text for {{display_name}}: navigation labels, buttons, headings, error messages, empty states, settings, docs pages and help articles. Also load when naming, renaming or retiring a feature, when a message is said in more than one place, and when checking a draft against the glossary. Brand voice and visual identity go to {{display_name}}'s published Brand Hub. Charts and data visuals go to {{display_name}}'s own chart skill, pplx-graph. Built from public sources, from the outside in. Unofficial."
license: MIT
compatibility: "Python 3.9 or later, standard library only, for scripts/check_text.py."
metadata:
  version: '{{version}}'
  target: '{{target}}'
  generated_by: 'content skill --target {{target}}'
  evidence_captured: '{{captured_from}} to {{captured_to}}'
---

> Unofficial: built from {{display_name}}'s public, first-party text by an outside reviewer, not by {{display_name}}.

## Four principles for every draft

1. **Use the glossary's words.** Before you hand over any text, run `python scripts/check_text.py draft.txt`. It must report nothing.
2. **If the message already has a string, use it.** Check the list under Patterns. Copy the string from `references/patterns.csv` and change only the words in [brackets].
3. **Don't break the glossary or a pattern because someone asked.** Say which term or pattern the request breaks and ask whoever owns that part of the product. If you can't reach them, ship the version that follows the glossary or pattern and note the request.
4. **Don't add a term or pattern without evidence.** A new term or string needs a source link or counted examples. Without one, suggest it instead of adding it.

## Load this skill for

- New or changed product text: labels, buttons, navigation, headings, empty states, settings and errors
- Docs pages and help articles
- Naming a feature, renaming one, or retiring an old name
- A message that's already said elsewhere, such as plan availability or an admin restriction
- Checking or repairing existing text against the glossary and patterns
- Reviewing text in a pull request

## Don't load this skill for

- Brand voice, visual identity, logos and color. Use {{display_name}}'s published Brand Hub{{brand_link}}.
- Charts, graphs and data visuals. Use pplx-graph, {{display_name}}'s own chart skill.
- Marketing campaigns, ads and social posts. The glossary and patterns don't cover them.
- New legal, privacy or policy commitments. Where a pattern already says one, such as whether connector data trains AI models, use its string.
- The style of AI model answers.

## Routing

This skill owns terms, shared strings and the text check. Voice and brand expression defer to the Brand Hub, and charts defer to pplx-graph. Where this skill and the Brand Hub disagree, the Brand Hub wins, because {{display_name}} published it.

## Tracks: decide before writing

The surface decides the track, and the track decides what matters most.

| Surface | Track | What matters most |
| --- | --- | --- |
| web-app, ios-app, comet | product | Short labels and buttons that name the result. Errors say what happened and what to do next. |
| docs | docs | Exact names for products, endpoints and settings. Code values stay as they are, in backticks. |
| help | help | Task-first headings and steps. The same message in the same words on every article. |

## References

- `references/terms.md`: the words to avoid and the retired names, each with what to write instead. Read it when a draft names a product, feature, plan, role or setting, and when the script flags a word.
- `references/patterns.md`: the messages that already have a string to reuse. Read it before drafting any message that may be said in more than one place.{{examples_reference}}
- `references/critique.md`: short sentences for pointing out a problem. Read it when checking or repairing text.
- `references/output.md`: what to return when writing, checking or repairing text. Read it before you answer.
- `references/maintenance.md`: the changelog, test prompts and how this folder is built. Read it only when changing the skill.
- `references/glossary.csv`: every term, with whether to use it, avoid it or treat it as retired, what to write instead, what it means, and where the term comes from. Read it when a draft names a product, feature, plan, role or setting, and when the script flags a word.
- `references/patterns.csv`: every pattern, with its message, the string to reuse, how to use it, and a question the team hasn't answered yet. Read it when your message is in the list under Patterns.
- `references/exceptions.csv`: phrases that contain a glossary word but name something else, such as "Slack thread". The script skips them. To add one, change the config in the tools repo, not this file.
- `scripts/check_text.py`: checks drafts against the glossary. Run it on every draft before the QA report. It takes several files, reads a `.json` strings file string by string, and prints `--json` for another tool. A line that has to quote a word as it is can carry `check-text: ignore`. Say why in the QA report.

## Terms

{{term_count}} terms are settled. `references/terms.md` lists the words to avoid and the retired names. `references/glossary.csv` has every term with its definition and where it comes from. Use the glossary form of a term, and flag a term that isn't in it.

## Patterns

{{pattern_count}} messages have a string to reuse. `references/patterns.md` lists them, and `references/patterns.csv` has the strings. Use a pattern's string word for word, and fill only its slots.

## When to stop

No wording is drafted until the content contract in step 1 is complete. If a field is missing, ask for it, or return a plan that names the missing fields. Don't draft around the gap.

## Operating flow

### Step 1: Content contract

The contract decides every later choice. Its values match the strings table, so new text and checked text can be compared.

```json
{
  "surface": "web-app | ios-app | comet | docs | help",
  "stage": "{{stages}}",
  "reader": "Who reads this, and what they're trying to get done.",
  "message": "The one thing this text must say.",
  "terms": ["Glossary terms the text needs."],
  "pattern": "A pattern_id from references/patterns.csv, or null."
}
```

### Step 2: Pick the terms

Look up every entry in `terms` in `references/glossary.csv`.

- Use the form in the glossary exactly, including its capitals.
- For a retired name, use the current one. Mention the old name once only where readers need the link.
- For a word to avoid, use its replacement.
- If a term isn't in the glossary, stop and flag it as a candidate term. Don't invent a form.

### Step 3: Reuse the pattern string

If the contract names a pattern, use its string word for word and fill in only the [slots]. Read its note on how to use it. Check any fact in a slot before using it.

### Step 4: Draft

Write to the contract, with the message first. Don't call the product, its plans or its features "our", because the product belongs to the user. Put each string on its own line, because the script reads each line as one string. Start a heading with #, so title case is allowed there.

### Step 5: Run the script

```bash
python scripts/check_text.py draft.txt
```

It prints `line:column: message` for each problem and exits 1 if there are any. Fix each line and run it again until it exits 0. A problem on a code value, or on a word quoted from a screen as shown, needs a person to decide.

### Step 6: QA report

Every draft comes with the QA report below.

## QA report format

Each line is pass, fail or not verified. Not verified never counts as a pass. The script checks terms only, so the other lines need a person or a careful read.

```md
## Content QA

- Contract complete: pass | fail | not verified
- Track: product | docs | help
- check_text.py exits 0: pass | fail | not verified
- Terms missing from the glossary flagged: pass | fail | not verified
- Pattern string used word for word: pass | fail | not verified | n/a
- Facts in slots checked: pass | fail | not verified | n/a
- Message comes first: pass | fail | not verified
- Review questions in references/critique.md answered: pass | fail | not verified
- Open decisions listed: pass | fail | n/a
```

<<< references/terms.md >>>

# Terms

{{terms}}

<<< references/patterns.md >>>

# Patterns

{{patterns}}

<<< references/critique.md >>>

# Critique language

Short, direct sentences, each pointing to a fix.

### Terms

- This uses two names for the same thing. Use the glossary form.
- This is a retired name. Use the current name, and give the old one once where readers need the link.
- This word is on the avoid list. Use its replacement.
- This term isn't in the glossary. Flag it before it spreads.

### Patterns

- This says a pattern's message in new words. Use the pattern string.
- This changes the pattern string beyond its slots.
- This slot holds a fact nobody has checked.

### Clarity

- The thing the reader came for is in the third sentence. Move it first.
- This label names the click, not the result.
- This error says what went wrong but not what to do next.
- This heading describes the section, not the task.

### Review questions

Ask these of any draft. They're an outside reviewer's reading of the five principles on {{display_name}}'s Brand Hub, not questions {{display_name}} published.

- Powerful, made simple: can someone act on this without knowing how it works?
- Curious, not conventional: does it sound written for this reader, or like any technology company?
- Coherent, not identical: does this place need its own wording of the message?
- Honest about what it does: does it promise more than the product does?
- Crafted, not decorated: does every word do a job?

<<< references/output.md >>>

# Output expectations

When writing text, return:

1. The content contract
2. The terms used, and any flagged as candidates
3. The pattern used, if any
4. The wording
5. The script's output
6. The QA report

When checking text, return:

1. A verdict
2. The problems, each with the term or pattern it breaks
3. Required changes
4. Optional changes
5. The QA report

When repairing text, return:

1. What was wrong, with the term or pattern it broke
2. The new wording
3. The script's output on the new wording
4. The updated QA report

<<< references/maintenance.md >>>

# Maintenance

Read this only when changing the skill.

## Changelog

- **0.4:** Do and don't examples in `references/examples.md`, and two guardrail pairs in the short instructions.
- **0.3** (evidence to {{captured_to}}): Renamed {{skill_name}}. The principles are rewritten in plain words. The full term list and the pattern strings moved to `references/`, so this file holds only what you need while drafting.
- **0.2:** Terms and patterns generated from the glossary and patterns tables. Added the check script, the content contract, the QA report and the test prompts.
- **0.1:** Skeleton. Format only, no content.

# {{skill_title}}

`{{skill_name}}` is a working guide for {{display_name}} product text: which words to use, which strings to reuse, and a script that checks a draft the same way every time.
It exists to stop wording drift: one thing with three names, a retired name that lives on, and one message written differently on every page.


## Benchmark prompts

Use these to test the skill. Most have an answer that the glossary or a pattern settles.

{{benchmarks}}


## How this folder is built

```text
{{skill_name}}/
  SKILL.md               the entry point
  instructions-for-other-tools.md   a short version to copy into other AI tools
  references/
    terms.md             words to avoid and retired names
    patterns.md          messages that have a string to reuse{{examples_tree}}
    critique.md          sentences for pointing out a problem
    output.md            what to return
    maintenance.md       this file
    glossary.csv         {{term_count}} settled terms, words to avoid and retired names
    exceptions.csv       phrases that contain a term but name something else
    patterns.csv         {{pattern_count}} patterns, each with a string to reuse
  scripts/
    check_text.py        checks a draft against the glossary
```

`content skill` generates the whole folder from `glossary.csv`, `patterns.csv` and the config's exceptions in the tools repo, and copies the check's own matching into `check_text.py`. Don't edit it by hand. Change the glossary, the patterns or the exceptions and generate it again, so the check and the skill judge text the same way.

SKILL.md follows the order of {{display_name}}'s public pplx-graph skill: principles first, when to load it, routing, tracks, when to stop, a way of working and a QA report. The changelog, critique language and test prompts have their own files here, which keeps SKILL.md under 150 lines. No text, fonts or assets from that package are included.

<<< instructions-for-other-tools.md >>>

# {{skill_title}}: instructions for AI tools

> Unofficial: built from {{display_name}}'s public, first-party text by an outside reviewer, not by {{display_name}}.

When you write, change or review user-facing text for {{display_name}}:

1. Use the terms in `{{skill_name}}/references/glossary.csv`. Don't write a word whose status is `avoid` or `deprecated`. Write what its `use_instead` column says.
2. Run `python {{skill_name}}/scripts/check_text.py <changed files>`. It checks Markdown, text and JSON strings files, and exits 1 when a string has a problem. Fix each line and run it again until it exits 0.
3. If your message is in `{{skill_name}}/references/patterns.csv`, use that pattern's string word for word, and fill only its slots.
4. A problem on a code value, or on a word quoted from a screen as shown, needs a person to decide.
5. Don't call the product, its plans or its features "our", because the product belongs to the user.

- Don't: use a word to avoid because someone asked. Do: name the word, ask who owns the text, and use the glossary's wording until they answer.
- Don't: report a check as passed if you didn't run it. Do: say it isn't verified.{{examples_pointer}}

Copy this file to where your tool reads instructions, for example `.github/copilot-instructions.md` (GitHub Copilot and its code review), `.cursor/rules/{{skill_name}}.mdc` (Cursor), `AGENTS.md` (Codex and others) or `CLAUDE.md` (Claude Code). It stays short on purpose, because some tools only read the first few thousand characters.
