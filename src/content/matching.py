"""How a glossary term is found in text, and how one use of it is judged.

This is the only copy of these rules in Python. `content check` and `content terms` import it,
and `content skill` pastes everything below the RULES line into the skill's
scripts/check_text.py, so the check and the skill can't judge the same words
differently. It uses the standard library only, because the skill's script must run
anywhere. The viewer's Try it box is a JavaScript copy (viewer_check.js), held to the
same answers by a test over every committed excerpt.
"""

from __future__ import annotations

import re

# ---- RULES: `content skill` copies from here to the end of the file. ----

# A capital straight after one of these starts a sentence, so it isn't a wrong capital.
SENTENCE_BREAK = re.compile(r"[.!?:;\"'“(\[]\s*$")


def strip_company(words: list[str], company: str) -> list[str]:
    if len(words) > 1 and words[0].lower() == company.lower():
        return words[1:]
    return words


def strip_possessive(form: str) -> str:
    return re.sub(r"['’]s$", "", form)


def shape(form: str, company: str) -> str:
    """The parts of a form that count as a real variant: case, spacing and hyphens.

    A plural or a leading company name is a normal grammatical choice, so both go."""
    text = " ".join(strip_company(form.split(), company))
    if len(text) > 3 and text.endswith("s") and not text.endswith("ss"):
        text = text[:-1]
    return text


def form_pattern(term: str, company: str) -> re.Pattern[str]:
    """The term in any case, with spaces or hyphens, plural or not, with or without the
    company name in front. Word boundaries keep "kill" out of "skill"."""
    words = strip_company(term.replace("-", " ").split(), company)
    if len(words[-1]) > 3:
        words[-1] = words[-1].removesuffix("s")
    body = r"[\s-]?".join(re.escape(w) for w in words)
    return re.compile(rf"\b(?:{re.escape(company)}\s+)?{body}(?:es|s)?\b", re.IGNORECASE)


def inside_identifier(text: str, start: int, end: int) -> bool:
    """True for a match that's part of a file name, URL or code ID rather than prose:
    the "SKILL" in "SKILL.md", the "deep-research" in "sonar-deep-research", and
    "sonar-pro" on its own (a lowercase name joined by a hyphen is a model or tool ID)."""
    matched = text[start:end]
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    after_next = text[end + 1] if end + 1 < len(text) else ""
    return (
        (before != "" and before in "-_/.")
        or (after != "" and after in "-_/")
        or (after == "." and after_next.isalnum())
        or ("-" in matched and matched == matched.lower())
    )


def spans_of(phrases: list[str] | tuple[str, ...], text: str) -> list[tuple[int, int]]:
    """Where each phrase appears in the text, in any case."""
    found = []
    for phrase in phrases:
        # "master the" must not match inside "master they": a phrase starts and ends at a word edge.
        edge = r"(?<![A-Za-z0-9_])" + re.escape(phrase) + r"(?![A-Za-z0-9_])"
        for m in re.finditer(edge, text, re.IGNORECASE):
            found.append((m.start(), m.end()))
    return found


def is_inside(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(s <= start and end <= e for s, e in spans)


def longer_spans(
    term: str,
    terms: list[str],
    text: str,
    company: str,
    exceptions: dict[str, list[str]] | dict[str, tuple[str, ...]],
) -> list[tuple[int, int]]:
    """Where longer glossary terms that contain this one are used in the text.

    "API Portal" and "portal" are both in the glossary. The words of "API Portal" belong
    to the longer term, so "portal" inside it isn't reported as well. A longer term only
    claims words where it is itself a use: not inside an identifier, and not inside a
    phrase that names something else."""
    own = term.lower()
    found = []
    for other in terms:
        if len(other) <= len(own) or own not in other.lower():
            continue
        elsewhere = spans_of(list(exceptions.get(other, ())), text)
        for m in form_pattern(other, company).finditer(text):
            if inside_identifier(text, m.start(), m.end()) or is_inside(*m.span(), elsewhere):
                continue
            found.append(m.span())
    return found


def is_plural(form: str) -> bool:
    words = strip_possessive(form).split()
    last = words[-1] if words else ""
    return len(last) > 3 and last.endswith("s") and not last.endswith("ss")


def squash(text: str) -> str:
    """The letters alone, in lowercase: what's left once case, spaces and hyphens go."""
    return re.sub(r"[\s-]", "", text).lower()


def title_case(text: str) -> str:
    return " ".join(w[:1].upper() + w[1:] for w in text.split())


def skips_lowercase(status: str, term: str, form: str) -> bool:
    """A retired name is a name, so a lowercase "space" is the general word, not the old
    product. Words to avoid count in any case."""
    return status == "deprecated" and form == form.lower() and term != term.lower()


def replacement_fix(term: str, use_instead: str) -> str:
    """What to do instead of a word to avoid or a retired name. A glossary row can offer
    more than one word ("stop, end"), and each is quoted on its own."""
    options = [o.strip() for o in use_instead.split(",") if o.strip()]
    if not options:
        return f"Reword without '{term}'."
    return "Use " + " or ".join(f"'{o}'" for o in options) + " instead."


def repeats_neighbor(text: str, start: int, end: int, use_instead: str) -> bool:
    """True where the word before or after a use is already the replacement, as in
    "effort preset" with "effort" to use. Swapping would say "effort effort", so the
    message offers no replacement there."""

    def bare(word: str) -> str:
        return re.sub(r"^[^a-z0-9]+|[^a-z0-9]+$", "", word.lower())

    left = re.search(r"(\S+)\s+$", text[:start])
    right = re.match(r"\s+(\S+)", text[end:])
    for option in use_instead.split(","):
        words = option.lower().split()
        if not words:
            continue
        # A two-word option repeats on its first word too: "effort level" after "effort".
        if left and bare(left.group(1)) in {words[-1], words[0]}:
            return True
        if right and bare(right.group(1)) == words[0]:
            return True
    return False


def avoid_message(form: str, reason: str, fix: str) -> str:
    """The problem for a word to avoid or a retired name: what not to write, why, and what
    to write instead. A glossary row without a reason skips the "because"."""
    why = reason.strip().rstrip(".")
    return f"Don't use '{form}', because {why}. {fix}" if why else f"Don't use '{form}'. {fix}"


def spelling_problem(
    term: str, form: str, text: str, start: int, *, labels: bool, company: str
) -> str | None:
    """How one use of a term to use is written: "" for the glossary form, the kind of
    variant otherwise, or None where it isn't compared at all.

    `labels` is True for titles, headings, nav, buttons and labels, where title case is
    allowed. A capital that starts a sentence is allowed everywhere."""
    written = shape(form, company)
    # All lowercase may be the general word ("a project"), which only a person can tell.
    if written == written.lower() and term != term.lower():
        return None
    # ALL CAPS is styling, usually a header, not a different spelling.
    if len(written) > 1 and written == written.upper() and term != term.upper():
        return None
    # "AI Assistant" names one thing. It isn't a variant of the plural term "AI assistants".
    if is_plural(term) and not is_plural(form):
        return None
    base = shape(term, company)
    allowed = {base}
    if start == 0 or SENTENCE_BREAK.search(text[:start]):
        allowed.add(base[:1].upper() + base[1:])
    if labels:
        allowed.add(title_case(base))
    lowered = {a.lower() for a in allowed}
    # "Pro Searches" loses only its "s" in shape(), leaving "Pro Searche".
    if written.endswith("e") and written[:-1].lower() in lowered:
        written = written[:-1]
    if written in allowed:
        return ""
    if written.lower() in lowered:
        return "capitalization"
    if squash(written) in {squash(a) for a in allowed}:
        return "spelling or spacing"
    return "other variant"
