"""Tests for DESIGN.md, the viewer's design language in the DESIGN.md format
(github.com/google-labs-code/design.md). Its colors must match viewer.css, its token
references must resolve, its sections must be in the spec's order, and the content
section must be the one `content skill` generates."""

import re
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
TEXT = (REPO_ROOT / "DESIGN.md").read_text(encoding="utf-8")
FRONT, BODY = TEXT.removeprefix("---\n").split("\n---\n", 1)
TOKENS = yaml.safe_load(FRONT)
# The spec's section order. A file can leave sections out, but not reorder them.
ORDER = [
    "Overview", "Colors", "Typography", "Layout", "Elevation & Depth", "Shapes",
    "Motion & Micro-interaction", "Voice & Content Strategy", "Components", "Do's and Don'ts",
]
START = "<!-- generated from pplx-content/design-md-section.md by `content skill`: start -->\n"
END = "\n<!-- generated from pplx-content/design-md-section.md by `content skill`: end -->"


def luminance(hex_color: str) -> float:
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_the_sections_are_in_the_specs_order() -> None:
    headings = re.findall(r"(?m)^## (.+)$", BODY)
    assert len(headings) == len(set(headings))
    assert [ORDER.index(h) for h in headings] == sorted(ORDER.index(h) for h in headings)


def test_every_token_reference_resolves() -> None:
    for name, component in TOKENS["components"].items():
        for value in component.values():
            match = re.fullmatch(r"\{(\w+)\.([\w-]+)\}", str(value))
            if match:
                assert match.group(2) in TOKENS[match.group(1)], f"{name}: {value}"


def test_the_colors_match_the_viewer() -> None:
    css = (REPO_ROOT / "src" / "content" / "viewer.css").read_text(encoding="utf-8")
    for name, value in TOKENS["colors"].items():
        css_name = "chip-bg" if name == "chip" else name
        assert f"--{css_name}: {value};" in css, name


def test_component_text_meets_contrast() -> None:
    colors = TOKENS["colors"]
    for name, component in TOKENS["components"].items():
        background = colors[component["backgroundColor"].strip("{}").split(".")[1]]
        text = colors[component["textColor"].strip("{}").split(".")[1]]
        assert contrast(background, text) >= 4.5, name


def test_the_content_section_is_the_one_the_skill_generates() -> None:
    generated = (REPO_ROOT / "pplx-content" / "design-md-section.md").read_text(encoding="utf-8")
    assert START + generated.rstrip() + END in BODY
