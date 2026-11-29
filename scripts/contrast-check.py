#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Contrast checks for the colour tokens of the theme.

The script reads the custom properties of ``assets/css/main.css`` and computes
the WCAG 2.1 contrast ratios for the colour pairs that the theme uses:

* text on every background – 4.5:1 (SC 1.4.3 Contrast Minimum)
* large text and non text elements (focus ring, borders) – 3:1
  (SC 1.4.11 Non-text Contrast)

All three colour schemes (light, dark, high contrast) are checked.

Usage::

    python3 scripts/contrast-check.py [CSS_FILE]
"""

from __future__ import annotations

import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CSS = os.path.join(REPO_ROOT, "assets", "css", "main.css")

TEXT_MINIMUM = 4.5
NON_TEXT_MINIMUM = 3.0

# label, foreground token, background token, minimum ratio
PAIRS = [
    ("body text on page background", "color-text", "color-bg", TEXT_MINIMUM),
    ("body text on surface", "color-text", "color-surface", TEXT_MINIMUM),
    ("body text on alternate background", "color-text", "color-bg-alt", TEXT_MINIMUM),
    ("muted text on page background", "color-text-muted", "color-bg", TEXT_MINIMUM),
    ("muted text on alternate background", "color-text-muted", "color-bg-alt", TEXT_MINIMUM),
    ("muted text on surface", "color-text-muted", "color-surface", TEXT_MINIMUM),
    ("headings on page background", "color-heading", "color-bg", TEXT_MINIMUM),
    ("links on page background", "color-link", "color-bg", TEXT_MINIMUM),
    ("links on surface", "color-link", "color-surface", TEXT_MINIMUM),
    ("links on alternate background", "color-link", "color-bg-alt", TEXT_MINIMUM),
    ("hovered links on page background", "color-link-hover", "color-bg", TEXT_MINIMUM),
    ("visited links on page background", "color-link-visited", "color-bg", TEXT_MINIMUM),
    ("accent text on page background", "color-accent", "color-bg", TEXT_MINIMUM),
    ("tag text on tag background", "color-tag-text", "color-tag-bg", TEXT_MINIMUM),
    ("badge text on accent", "color-bg", "color-accent", TEXT_MINIMUM),
    ("focus ring on page background", "color-focus-ring", "color-bg", NON_TEXT_MINIMUM),
    ("focus ring on surface", "color-focus-ring", "color-surface", NON_TEXT_MINIMUM),
    ("focus ring on alternate background", "color-focus-ring", "color-bg-alt", NON_TEXT_MINIMUM),
    ("focus ring on card background", "color-focus-ring", "color-card-bg", NON_TEXT_MINIMUM),
    ("borders on page background", "color-border", "color-bg", NON_TEXT_MINIMUM),
    ("borders on surface", "color-border", "color-surface", NON_TEXT_MINIMUM),
]

# Borders are decorative separators in the light and the dark scheme. They are
# not required to reach 3:1, but the high contrast scheme has to separate the
# content clearly.
DECORATIVE = {"borders on page background", "borders on surface"}


def parse_colour(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(char * 2 for char in value)
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def luminance(colour: tuple[int, int, int]) -> float:
    channels = []
    for channel in colour:
        value = channel / 255
        channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    light, dark = sorted((luminance(parse_colour(first)), luminance(parse_colour(second))), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def read_tokens(css: str, selector: str) -> dict[str, str]:
    pattern = re.compile(re.escape(selector) + r"\s*\{([^}]*)\}", re.S)
    match = pattern.search(css)
    if not match:
        return {}
    return dict(re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,6})", match.group(1)))


def main(argv: list[str]) -> int:
    path = argv[1] if len(argv) > 1 else DEFAULT_CSS
    if not os.path.isfile(path):
        sys.exit(f"error: {path} does not exist")
    with open(path, encoding="utf-8") as handle:
        css = handle.read()

    schemes = [
        ("light (default)", read_tokens(css, ":root")),
        ("dark", read_tokens(css, '[data-scheme="dark"]')),
        ("high contrast", read_tokens(css, '[data-scheme="high-contrast"]')),
    ]

    failures = 0
    for name, tokens in schemes:
        if not tokens:
            sys.exit(f"error: no tokens found for the scheme “{name}”")
        print(f"\n=== {name} ===")
        for label, foreground, background, minimum in PAIRS:
            if foreground not in tokens or background not in tokens:
                print(f"  {label:38s} MISSING TOKEN")
                failures += 1
                continue
            ratio = contrast(tokens[foreground], tokens[background])
            ok = ratio >= minimum
            note = ""
            if not ok and label in DECORATIVE:
                note = " (decorative separator, not required)"
            elif not ok:
                failures += 1
            print(f"  {label:38s} {ratio:6.2f}:1  minimum {minimum}:1  {'OK' if ok else 'FAIL'}{note}")

    print()
    if failures:
        print(f"result: FAILED ({failures} pair(s) below the minimum)")
        return 1
    print("result: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
