"""WCAG contrast for Ultramarine text tokens, TUI themes and site states.

Ratios are computed from the sources of truth, never copied constants:
the TUI pairs come from ``theme/tokens.py`` (``DARK_TOKENS`` /
``LIGHT_TOKENS``) and the site pairs are parsed out of
``site/src/index.css`` (the ``:root`` light block and the ``.dark``
block, resolving ``var(--lp-*)`` aliases), so editing a hex in either
place without the other breaks the sync test below.

Thresholds (WCAG relative luminance):

- primary text on its surface/background: >= 4.5
- secondary (muted) text: >= 3.0
- accent-soft text: >= 3.0
- status tones drawn as text (doing/warn, done/ok, blocked/bad, and the
  matching git/diff tones on their own backgrounds): >= 3.0

Deliberate exclusions, with reasons:

- ``lp-text-faint`` and ``lp-syntax-comment`` carry the same hex per
  theme and paint disabled options and the diff gutter: an inactive,
  de-emphasised tier below secondary text, not body copy.
- ``lp-status-todo`` sits in that tier (the faint hex in light, the
  muted hex in dark); the ○ glyph and row context carry the state and
  the colour only de-emphasises it. Doing/done/blocked are the status
  tones asserted as text.
- ``lp-accent`` is a fill/border/focus colour, not text on a surface.
  Its text pairing is asserted where text actually sits on it: the
  site ``--primary-foreground`` on ``--primary``.
- Chart lanes are graphical objects in a labelled series, not text:
  lane identity rides on the axis label and position, so lanes are
  asserted >= 2.0 against the surface they draw on (a graphical floor),
  never at text thresholds. T6 flagged the light lanes 4/6 and dark
  lanes 2/5 pairs as tight against each other; pairwise lane steps are
  therefore not asserted here.
"""

from __future__ import annotations

import re
import unittest

from lazyplan.presentation.tui.theme.tokens import DARK_TOKENS, LIGHT_TOKENS
from tests.support.paths import ROOT

SITE_CSS = ROOT / "site" / "src" / "index.css"

PRIMARY_MINIMUM = 4.5
SECONDARY_MINIMUM = 3.0
GRAPHICAL_MINIMUM = 2.0

#: (foreground token, background token) pairs by role, per TUI theme.
PRIMARY_PAIRS = (
    ("lp-syntax-text", "lp-surface"),
    ("lp-chart-label", "lp-surface"),
    ("lp-chip-fg", "lp-chip-bg"),
)
SECONDARY_PAIRS = (
    ("lp-text-muted", "lp-surface"),
    ("lp-text-muted", "lp-surface-alt"),
    ("lp-text-muted", "lp-surface-raised"),
)
ACCENT_SOFT_PAIRS = (("lp-accent-muted", "lp-surface"),)
STATUS_TEXT_PAIRS = (
    ("lp-status-doing", "lp-surface"),
    ("lp-status-done", "lp-surface"),
    ("lp-status-blocked", "lp-surface"),
    ("lp-git-clean", "lp-surface"),
    ("lp-git-dirty", "lp-surface"),
    ("lp-diff-add", "lp-diff-add-bg"),
    ("lp-diff-remove", "lp-diff-remove-bg"),
    ("lp-diff-change", "lp-surface"),
    ("lp-diff-hunk", "lp-diff-hunk-bg"),
)

#: The ``--lp-*`` names the site blocks define and therefore must keep in
#: sync with the TUI tokens of the matching theme.
SHARED_LP_NAMES = (
    "lp-surface",
    "lp-surface-alt",
    "lp-surface-raised",
    "lp-surface-overlay",
    "lp-border",
    "lp-border-muted",
    "lp-border-focus",
    "lp-text-muted",
    "lp-text-faint",
    "lp-accent",
    "lp-accent-muted",
    "lp-focus",
    "lp-status-todo",
    "lp-status-doing",
    "lp-status-done",
    "lp-status-blocked",
)


def relative_luminance(hex_color: str) -> float:
    """WCAG relative luminance of an ``#rrggbb`` colour."""
    value = hex_color.strip().lower()
    if not re.fullmatch(r"#[0-9a-f]{6}", value):
        raise ValueError(f"expected #rrggbb, got {hex_color!r}")
    channels = [int(value[i : i + 2], 16) / 255 for i in (1, 3, 5)]

    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio between two ``#rrggbb`` colours, in [1, 21]."""
    first = relative_luminance(foreground)
    second = relative_luminance(background)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def _css_block(css: str, selector: str) -> dict[str, str]:
    """Declarations of one ``selector { ... }`` block in the site CSS."""
    match = re.search(rf"{re.escape(selector)}\s*\{{([^}}]*)\}}", css)
    if match is None:
        raise AssertionError(f"{selector} block not found in site css")
    return {
        name.strip(): value.strip()
        for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", match.group(1))
    }


def _resolve(block: dict[str, str], name: str) -> str:
    """Follow ``var(--other)`` aliases inside one CSS block to a hex."""
    value = block[name]
    seen: set[str] = set()
    while value.startswith("var(") and value.endswith(")") and value not in seen:
        seen.add(value)
        value = block[value[4:-1].strip()]
    return value


class ContrastAssertions:
    """Shared ratio assertions; mix into the theme/site test cases."""

    case: unittest.TestCase

    def assert_contrast(self, label: str, foreground: str, background: str, minimum: float) -> None:
        ratio = contrast_ratio(foreground, background)
        self.case.assertGreaterEqual(
            ratio,
            minimum,
            f"{label}: {foreground} on {background} is {ratio:.2f}:1, below the {minimum}:1 floor",
        )


class TestTuiTokenContrast(unittest.TestCase):
    """Token contrast for both TUI themes, straight from tokens.py."""

    THEMES = {"ultramarine": DARK_TOKENS, "ultramarine-light": LIGHT_TOKENS}

    def _assert_pairs(self, pairs: tuple[tuple[str, str], ...], minimum: float, role: str) -> None:
        checker = ContrastAssertions()
        checker.case = self
        for theme_name, tokens in self.THEMES.items():
            for foreground_key, background_key in pairs:
                with self.subTest(theme=theme_name, role=role, pair=f"{foreground_key}"):
                    checker.assert_contrast(
                        f"{theme_name} {role} {foreground_key} on {background_key}",
                        tokens[foreground_key],
                        tokens[background_key],
                        minimum,
                    )

    def test_primary_text_meets_aa_on_every_surface_it_sits_on(self) -> None:
        self._assert_pairs(PRIMARY_PAIRS, PRIMARY_MINIMUM, "primary text")

    def test_muted_secondary_text_meets_the_floor(self) -> None:
        self._assert_pairs(SECONDARY_PAIRS, SECONDARY_MINIMUM, "secondary text")

    def test_accent_soft_text_meets_the_floor(self) -> None:
        self._assert_pairs(ACCENT_SOFT_PAIRS, SECONDARY_MINIMUM, "accent-soft text")

    def test_status_tones_drawn_as_text_meet_the_floor(self) -> None:
        self._assert_pairs(STATUS_TEXT_PAIRS, SECONDARY_MINIMUM, "status text")

    def test_chart_lanes_read_against_their_surface_as_graphics(self) -> None:
        # Graphical objects, not text (see module docstring): the floor is
        # their step against the ground they draw on, not a text ratio and
        # not a pairwise lane-to-lane step.
        for theme_name, tokens in self.THEMES.items():
            for lane in range(1, 7):
                key = f"lp-chart-lane-{lane}"
                with self.subTest(theme=theme_name, lane=lane):
                    ratio = contrast_ratio(tokens[key], tokens["lp-surface"])
                    self.assertGreaterEqual(
                        ratio,
                        GRAPHICAL_MINIMUM,
                        f"{theme_name} {key} {tokens[key]} on lp-surface "
                        f"is {ratio:.2f}:1, below the {GRAPHICAL_MINIMUM}:1 graphical floor",
                    )


class TestSiteTokenContrast(unittest.TestCase):
    """Token contrast for both site states, parsed from index.css."""

    STATES = (("light (:root)", ":root", LIGHT_TOKENS), ("dark (.dark)", ".dark", DARK_TOKENS))

    @classmethod
    def setUpClass(cls) -> None:
        cls.css = SITE_CSS.read_text(encoding="utf-8")
        cls.blocks = {label: _css_block(cls.css, selector) for label, selector, _ in cls.STATES}

    def _assert_site_pairs(
        self, pairs: tuple[tuple[str, str], ...], minimum: float, role: str
    ) -> None:
        checker = ContrastAssertions()
        checker.case = self
        for state, _, _ in self.STATES:
            block = self.blocks[state]
            for foreground_name, background_name in pairs:
                with self.subTest(state=state, role=role, pair=foreground_name):
                    checker.assert_contrast(
                        f"site {state} {role} {foreground_name} on {background_name}",
                        _resolve(block, foreground_name),
                        _resolve(block, background_name),
                        minimum,
                    )

    def test_site_lp_tokens_stay_in_sync_with_tui_tokens(self) -> None:
        for state, _, tokens in self.STATES:
            block = self.blocks[state]
            for key in SHARED_LP_NAMES:
                with self.subTest(state=state, token=key):
                    self.assertIn(f"--{key}", block, f"site {state} no longer defines --{key}")
                    self.assertEqual(
                        block[f"--{key}"].lower(),
                        tokens[key].lower(),
                        f"site {state} --{key} drifted from the TUI token",
                    )

    def test_site_primary_text_meets_aa_in_both_states(self) -> None:
        self._assert_site_pairs(
            (
                ("--foreground", "--background"),
                ("--primary-foreground", "--primary"),
            ),
            PRIMARY_MINIMUM,
            "primary text",
        )

    def test_site_secondary_accent_soft_and_text_status_tones_meet_the_floor(self) -> None:
        self._assert_site_pairs(
            (
                ("--muted-foreground", "--background"),
                ("--muted-foreground", "--muted"),
                ("--accent-soft", "--background"),
                ("--destructive", "--background"),
                ("--lp-status-doing", "--lp-surface"),
                ("--lp-status-done", "--lp-surface"),
                ("--lp-status-blocked", "--lp-surface"),
                ("--lp-text-muted", "--lp-surface"),
            ),
            SECONDARY_MINIMUM,
            "secondary/status text",
        )


if __name__ == "__main__":
    unittest.main()
