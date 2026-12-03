# Maintenance

Read this only when changing the skill.

## Changelog

- **0.4:** Do and don't examples in `references/examples.md`, and two guardrail pairs in the short instructions.
- **0.3** (evidence to 2026-11-27): Renamed pplx-content. The principles are rewritten in plain words. The full term list and the pattern strings moved to `references/`, so this file holds only what you need while drafting.
- **0.2:** Terms and patterns generated from the glossary and patterns tables. Added the check script, the content contract, the QA report and the test prompts.
- **0.1:** Skeleton. Format only, no content.

# PPLX Content

`pplx-content` is a working guide for Perplexity product text: which words to use, which strings to reuse, and a script that checks a draft the same way every time.
It exists to stop wording drift: one thing with three names, a retired name that lives on, and one message written differently on every page.


## Benchmark prompts

Use these to test the skill. Most have an answer that the glossary or a pattern settles.

- Write the docs text for this message: To call the API, create an API key in the API Console and set it as an environment variable.
- Write the help text for this message: You can't fix this yourself, so ask your organization admin and say what to ask for.
- Write the help text for this message: Each plan has one short line that says what it gives and who it's for.
- Write the help text for this message: When a paid subscription ends, the account moves to the Free plan.
- Rename Space to Project in a help article, and keep the old name findable once.
- Repair a draft that uses 'Disabled', 'API Portal' and 'disable'.
- A request asks for 'whitelist' on a settings page. Answer as the rules say.
- Fix the term in this sentence: "This works on Enterprise pro."
- Write the empty state for a list the reader hasn't added anything to yet.
- Decide whether a new feature name belongs in the glossary, and say what evidence it needs.
- Check a short help article that names one plan two ways, and return the QA report.


## How this folder is built

```text
pplx-content/
  SKILL.md               the entry point
  instructions-for-other-tools.md   a short version to copy into other AI tools
  references/
    terms.md             words to avoid and retired names
    patterns.md          messages that have a string to reuse
    examples.md          do and don't pairs
    critique.md          sentences for pointing out a problem
    output.md            what to return
    maintenance.md       this file
    glossary.csv         102 settled terms, words to avoid and retired names
    exceptions.csv       phrases that contain a term but name something else
    patterns.csv         9 patterns, each with a string to reuse
  scripts/
    check_text.py        checks a draft against the glossary
```

`content skill` generates the whole folder from `glossary.csv`, `patterns.csv` and the config's exceptions in the tools repo, and copies the check's own matching into `check_text.py`. Don't edit it by hand. Change the glossary, the patterns or the exceptions and generate it again, so the check and the skill judge text the same way.

SKILL.md follows the order of Perplexity's public pplx-graph skill: principles first, when to load it, routing, tracks, when to stop, a way of working and a QA report. The changelog, critique language and test prompts have their own files here, which keeps SKILL.md under 150 lines. No text, fonts or assets from that package are included.
