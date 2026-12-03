# PPLX Content: instructions for AI tools

> Unofficial: built from Perplexity's public, first-party text by an outside reviewer, not by Perplexity.

When you write, change or review user-facing text for Perplexity:

1. Use the terms in `pplx-content/references/glossary.csv`. Don't write a word whose status is `avoid` or `deprecated`. Write what its `use_instead` column says.
2. Run `python pplx-content/scripts/check_text.py <changed files>`. It checks Markdown, text and JSON strings files, and exits 1 when a string has a problem. Fix each line and run it again until it exits 0.
3. If your message is in `pplx-content/references/patterns.csv`, use that pattern's string word for word, and fill only its slots.
4. A problem on a code value, or on a word quoted from a screen as shown, needs a person to decide.
5. Don't call the product, its plans or its features "our", because the product belongs to the user.

- Don't: use a word to avoid because someone asked. Do: name the word, ask who owns the text, and use the glossary's wording until they answer.
- Don't: report a check as passed if you didn't run it. Do: say it isn't verified.

More do and don't pairs are in `pplx-content/references/examples.md`.

Copy this file to where your tool reads instructions, for example `.github/copilot-instructions.md` (GitHub Copilot and its code review), `.cursor/rules/pplx-content.mdc` (Cursor), `AGENTS.md` (Codex and others) or `CLAUDE.md` (Claude Code). It stays short on purpose, because some tools only read the first few thousand characters.
