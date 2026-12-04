---
name: Perplexity content design tools
description: The design language of the viewer, a prototype that shows a glossary, a check and patterns for Perplexity's public text. Unofficial.
colors:
  off-white: "#FAF8F5"
  off-black: "#121516"
  turquoise-200: "#92DCE2"
  turquoise-300: "#35BDC8"
  turquoise-500: "#20808D"
  turquoise-600: "#1A6872"
  turquoise-700: "#114F56"
  warm-orange-2: "#FFB693"
  warm-orange-6: "#9C451C"
  muted: "#585959"
  line: "#DEDDDA"
  control-line: "#858483"
  chip: "#ECEAE7"
typography:
  display:
    fontFamily: ui-serif, Charter, Georgia, serif
    fontSize: 34px
    fontWeight: 500
    lineHeight: 1.2
    letterSpacing: -0.01em
  heading:
    fontFamily: ui-serif, Charter, Georgia, serif
    fontSize: 24px
    fontWeight: 500
    lineHeight: 1.3
  body:
    fontFamily: system-ui, -apple-system, Segoe UI, Roboto, sans-serif
    fontSize: 16px
    lineHeight: 1.6
  small:
    fontFamily: system-ui, -apple-system, Segoe UI, Roboto, sans-serif
    fontSize: 14px
    lineHeight: 1.5
  code:
    fontFamily: ui-monospace, Menlo, Consolas, monospace
    fontSize: 14px
  metadata:
    fontFamily: ui-monospace, Menlo, Consolas, monospace
    fontSize: 13px
rounded:
  sm: 6px
  md: 8px
  full: 999px
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 48px
components:
  button-primary:
    backgroundColor: "{colors.turquoise-600}"
    textColor: "{colors.off-white}"
    rounded: "{rounded.sm}"
    padding: 8px
  chip:
    backgroundColor: "{colors.chip}"
    textColor: "{colors.off-black}"
    rounded: "{rounded.full}"
    padding: 4px
  tile:
    backgroundColor: "{colors.off-white}"
    textColor: "{colors.off-black}"
    rounded: "{rounded.md}"
    padding: 12px
---

# Perplexity content design tools

This file follows the [DESIGN.md format](https://github.com/google-labs-code/design.md). It describes the viewer in this repo, and it is unofficial: no part of it comes from Perplexity, except the published Brand Hub colors.

## Overview

A reference page for a content designer: quiet, flat and made to be read. The nearest thing is a well-set help article, with a serif for headings, the system sans for text, mono for counts and dates, and one accent that marks where to act. It has to work as a single offline file, so it loads nothing from the web.

## Colors

The palette is Perplexity's published Brand Hub colors, with greys mixed from Off Black and Off White, so no new hues are added.

- **Off White (#FAF8F5)** is the page, and **Off Black (#121516)** is the text. Dark mode swaps them.
- **Turquoise 600 (#1A6872)** is for links and the main button. Turquoise 500 is for borders and focus rings, because it is too light for small text. Headings and page intros stay in the text color, so turquoise marks links, the active tab, suggested strings and edges. Dark mode uses Turquoise 300 and 200.
- **Warm Orange (#9C451C, or #FFB693 in dark mode)** marks a problem, and only a problem. Words that break a term or pattern are underlined in it.
- **Muted, line and chip greys** are for secondary text, dividers and chips. Form controls use a darker edge, so they meet 3:1.

## Typography

No brand typefaces are bundled, because they are licensed. Headings use the system serif, body text uses the system interface sans, and counts, dates and short labels use the system mono, so nothing is downloaded. Body text is 16px at a 1.6 line height, and prose stays under 70 characters wide.

## Layout

One column, 1,120px at most, with 16px side gutters at phone width. Tables scroll inside their own box, so the page never scrolls sideways. Spacing steps are 4, 8, 16, 24 and 48px.

## Elevation & Depth

Flat. Depth comes from 1px lines and a tint, not from shadows or gradients, which the brand's own guidance avoids. Motion is limited to hover and focus states.

## Shapes

Controls have 6px corners. Cards, tiles and table boxes have 8px corners. Chips and badges are fully round.

<!-- generated from pplx-content/design-md-section.md by `content skill`: start -->
## Voice & Content Strategy

Built from Perplexity's public text by `content skill`, unofficially. It covers terms and shared strings. Tone of voice and brand expression belong to the Brand Hub.

- **Terminology:** Use the glossary's term for every product, feature, plan, role and setting. 101 terms are settled in `pplx-content/references/glossary.csv`. Pick one word per concept and keep it.
- **Retired names:** Write the current name.
  - Use "Agent API", not "Sonar"
  - Use "Choose sources", not "Focus"
  - Use "effort level", not "preset"
  - Use "fast", not "fast-search"
  - Use "Microsoft 365 connector", not "OneDrive connector" or "SharePoint connector"
  - Use "Microsoft Entra ID", not "Azure AD"
  - Use "Project", not "Space"
  - Use "Skills", not "Workflows"
  - Use "usage limits", not "seat-tier caps"
- **Words to avoid:** Write what the glossary says to use instead.
  - Use "API Console", not "API Portal" or "portal"
  - Use "API project", not "API Group"
  - Use "approved list", not "whitelist"
  - Use "Assistant panel", not "sidecar"
  - Use "audit log API key", not "Audit API key"
  - Use "automatic top-up", not "Auto reload" or "auto top-up"
  - Use "Comet Assistant queries", not "Browser Agent (Comet Assistant) Queries" or "browser agent queries"
  - Use "complete" or "full", not "comprehensive"
  - Use "Free plan", not "Free (Standard) plan" or "free Standard tier"
  - Use "gaps" or "can't see", not "blind"
  - Use "main switch", not "master"
  - Use "organization admin", not "Enterprise admin", "Enterprise administrator", "org admin" or "organization administrator"
  - Use "organization analytics API key", not "Analytics API key"
  - Use "quick check", not "sanity check"
  - Use "reliable", not "robust"
  - Use "secondary", not "slave"
  - Use "session", not "thread"
  - Use "stop" or "end", not "kill"
  - Use "turn off", not "disable"
  - Use "turn on" or "lets", not "enable"
  - Use "turned off", not "Disabled"
  - Use "turned on", not "Enabled"
  - Use "turning off", not "disabling"
  - Use "turning on", not "enabling"
  - Use "use", not "leverage"
  - Use "using", not "leveraging"
  - Reword without "Enterprise-grade" or "simply"
- **Shared strings:** 10 messages have one string to reuse, in `pplx-content/references/patterns.csv`. Use it word for word and fill only its slots.
  - `api-key-setup`: To call the API, create an API key in the API Console.
  - `ask-organization-admin`: You can't fix this yourself, so ask your organization admin and say what to ask for.
  - `plan-one-liners`: One line says what Perplexity Pro gives and who it's for.
  - `computer-documents`: The Computer feature list says what files Computer can make.
  - `computer-apps`: The Computer feature list says Computer connects to your apps.
  - `teammates-definition`: One line says what Teammates are.
  - `teammates-availability`: One line says who can use Teammates.
  - `enterprise-data-protection`: Connector pages say which security protections Enterprise organizations get.
  - `plans-that-include`: Connector pages say the connector is on every paid plan.
  - `subscription-ends`: When a paid subscription ends, the account moves to the Free plan.
<!-- generated from pplx-content/design-md-section.md by `content skill`: end -->

## Components

- **Buttons** are turquoise with Off White text, and a secondary button is an outline.
- **Chips** name a surface or a kind of problem, and carry no action.
- **Tiles** count a kind of problem, and clicking one filters the table.
- **Stats, cards and bars** show the eval results. Every bar has its count in words beside it.
- **Footer links** open About, Evals and Source data, which have no tab. The open one is bold.
- **Underlined words** show a term or pattern problem, and say why on hover or focus.

## Do's and Don'ts

- Do keep text and background at WCAG AA contrast (4.5:1 for body text, 3:1 for control edges).
- Do show the reason beside every instruction to change a word.
- Don't use shadows, gradients, logos, brand fonts or screenshots.
- Don't use the orange for anything but a problem.
- Don't load anything from the web, so the page works offline.
