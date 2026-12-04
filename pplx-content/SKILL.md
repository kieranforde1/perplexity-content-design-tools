---
name: pplx-content
description: "Load when writing, checking, repairing or reviewing product text for Perplexity: navigation labels, buttons, headings, error messages, empty states, settings, docs pages and help articles. Also load when naming, renaming or retiring a feature, when a message is said in more than one place, and when checking a draft against the glossary. Brand voice and visual identity go to Perplexity's published Brand Hub. Charts and data visuals go to Perplexity's own chart skill, pplx-graph. Built from public sources, from the outside in. Unofficial."
license: MIT
compatibility: "Python 3.9 or later, standard library only, for scripts/check_text.py."
metadata:
  version: '0.4'
  target: 'perplexity'
  generated_by: 'content skill --target perplexity'
  evidence_captured: '2026-11-25 to 2026-12-03'
---

> Unofficial: built from Perplexity's public, first-party text by an outside reviewer, not by Perplexity.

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

- Brand voice, visual identity, logos and color. Use Perplexity's published Brand Hub (https://www.perplexity.ai/hub/brand).
- Charts, graphs and data visuals. Use pplx-graph, Perplexity's own chart skill.
- Marketing campaigns, ads and social posts. The glossary and patterns don't cover them.
- New legal, privacy or policy commitments. Where a pattern already says one, such as whether connector data trains AI models, use its string.
- The style of AI model answers.

## Routing

This skill owns terms, shared strings and the text check. Voice and brand expression defer to the Brand Hub, and charts defer to pplx-graph. Where this skill and the Brand Hub disagree, the Brand Hub wins, because Perplexity published it.

## Tracks: decide before writing

The surface decides the track, and the track decides what matters most.

| Surface | Track | What matters most |
| --- | --- | --- |
| web-app, ios-app, comet | product | Short labels and buttons that name the result. Errors say what happened and what to do next. |
| docs | docs | Exact names for products, endpoints and settings. Code values stay as they are, in backticks. |
| help | help | Task-first headings and steps. The same message in the same words on every article. |

## References

- `references/terms.md`: the words to avoid and the retired names, each with what to write instead. Read it when a draft names a product, feature, plan, role or setting, and when the script flags a word.
- `references/patterns.md`: the messages that already have a string to reuse. Read it before drafting any message that may be said in more than one place.
- `references/examples.md`: do and don't pairs for terms, patterns and guardrails. Read it when a request pushes against a term, a pattern or a limit of this skill.
- `references/critique.md`: short sentences for pointing out a problem. Read it when checking or repairing text.
- `references/output.md`: what to return when writing, checking or repairing text. Read it before you answer.
- `references/maintenance.md`: the changelog, test prompts and how this folder is built. Read it only when changing the skill.
- `references/glossary.csv`: every term, with whether to use it, avoid it or treat it as retired, what to write instead, what it means, and where the term comes from. Read it when a draft names a product, feature, plan, role or setting, and when the script flags a word.
- `references/patterns.csv`: every pattern, with its message, the string to reuse, how to use it, and a question the team hasn't answered yet. Read it when your message is in the list under Patterns.
- `references/exceptions.csv`: phrases that contain a glossary word but name something else, such as "Slack thread". The script skips them. To add one, change the config in the tools repo, not this file.
- `scripts/check_text.py`: checks drafts against the glossary. Run it on every draft before the QA report. It takes several files, reads a `.json` strings file string by string, and prints `--json` for another tool. A line that has to quote a word as it is can carry `check-text: ignore`. Say why in the QA report.

## Terms

101 terms are settled. `references/terms.md` lists the words to avoid and the retired names. `references/glossary.csv` has every term with its definition and where it comes from. Use the glossary form of a term, and flag a term that isn't in it.

## Patterns

10 messages have a string to reuse. `references/patterns.md` lists them, and `references/patterns.csv` has the strings. Use a pattern's string word for word, and fill only its slots.

## When to stop

No wording is drafted until the content contract in step 1 is complete. If a field is missing, ask for it, or return a plan that names the missing fields. Don't draft around the gap.

## Operating flow

### Step 1: Content contract

The contract decides every later choice. Its values match the strings table, so new text and checked text can be compared.

```json
{
  "surface": "web-app | ios-app | comet | docs | help",
  "stage": "sign-up | first-use | answering | error | upgrade | settings | other",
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
