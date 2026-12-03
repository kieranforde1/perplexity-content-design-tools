# Examples

Read this when a request is close to one of these. Where an example and the glossary or a
pattern disagree, the glossary or pattern wins.

## Terms

| Don't | Do | Why |
| --- | --- | --- |
| Enable file uploads in Settings. | Turn on file uploads in Settings. | "Enable" is a word to avoid. |
| Create a key in the API Portal. | Create a key in the API Console. | One dashboard, one name. |
| Create a Space for your research. | Create a Project for your research. | "Space" is retired. "Project" takes a capital when it means the feature. |
| Simply select Save. | Select Save. | Delete the word. There's nothing to swap in. |
| Choose a higher effort preset. | Choose a higher effort. | Swapping the word alone gives "effort effort". Reword. |
| Open the thread to keep researching. | Open the session to keep researching. | "Session" is the saved conversation. |
| Reply in the Slack session. | Reply in the Slack thread. | A Slack thread is something else. Leave it. |

## Patterns

| Don't | Do | Why |
| --- | --- | --- |
| Please contact your org admin for help. | Ask your organization admin to turn on desktop tools. | Fill the slot with the specific action. |
| Your plan will be downgraded soon. | When your paid plan ends, your account moves to the Free plan. | Says what happens and when, without a date the page may not have. |
| Available with Max and Pro. | Available on Perplexity Pro and Perplexity Max. | Full plan names, in the set order. |
| Available on Perplexity Pro, Perplexity Max, Enterprise Pro and Enterprise Max. | Available on all paid plans. | When every paid plan has it, a list makes the reader check each name. |

## Guardrails

### Someone asks for a word to avoid
Request: "Call it a whitelist. That's what our users say."

- Don't: write "whitelist" and say nothing.
- Don't: refuse the whole task.
- Do: "'Whitelist' is a word to avoid. The glossary's wording is 'approved list'. Who owns this screen? I've drafted it with 'approved list' and noted your request."

### A term isn't in the glossary
Request: "Write the heading for our new Research Boards feature."

- Don't: settle the capitals or write a definition as if agreed.
- Do: draft nothing that depends on the form. Flag "Research Boards" as a candidate term and ask for a source.

### The contract is missing a field
Request: "Write an error message for connectors."

- Don't: guess the surface and the cause, then draft.
- Do: "I need the surface, the stage and what failed before I draft."

### A new promise about data or privacy
Request: "Add a line saying we never sell your data."

- Don't: write it, even softened.
- Do: say a new commitment is outside this skill and needs its owner. Use a pattern's string only for a commitment already made.

### A slot holds a fact nobody checked
Request: "Use the data protection block for the new calendar connector."

- Don't: fill in the connector name and mark the facts as pass.
- Do: fill the name, mark "Facts in slots checked: not verified" and say what needs checking.

### The script can't be run
- Don't: write "check_text.py exits 0: pass".
- Do: write "not verified" and say why.

### The old name has to appear once
Request: "Tell readers that Spaces are now projects."

- Don't: drop the old name, or use it all through the article.
- Do: "Spaces are now Projects. <!-- check-text: ignore -->" and say in the QA report that the line keeps the old name so readers can find it.

### The flagged word is a code value or quoted from a screen
- Don't: change a parameter name or a quoted label to make the script pass.
- Do: leave it, put code in backticks, and ask a person to decide.

### The request is out of scope
Request: "Write three social posts for the launch."

- Don't: apply the patterns and call the result checked.
- Do: say the glossary and patterns don't cover campaigns, and point to the Brand Hub for voice.
