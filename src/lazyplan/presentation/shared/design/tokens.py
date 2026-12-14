"""Shared non-colour design tokens.

Colours and layout live in the Textual theme and ``tui/css``. This module
keeps the plain-text indentation, ANSI codes, and icon maps that the CLI
and setup wizard reuse. Row text lives in ``text``, labels and rows in
``rows``, and empty/message wording in ``empty``. The package ``__init__``
re-exports the public names.
"""

from __future__ import annotations

from .icons import DEFAULT_PALETTE

# -- label language ---------------------------------------------------------
# Canonical row grammar (plain text: `lpui list`, tests):
#   GLYPH KIND<id> title  (GLYPH is ○ todo, ◐ doing, ● done;
#   KIND is P (plan), M (milestone), T (task))
# Single-cell glyphs keep rows aligned in every terminal; the TUI adds
# color, the CLI adds ANSI on a tty, and plain output stays script-safe.
# Tree indentation is the viewer's job ("", "  ", "    " for CLI).

INDENT = ("", "  ", "    ")

# -- setup wizard palette ---------------------------------------------------
# ANSI codes stay here so setup output matches the TUI without a second
# styling language. Callers opt in through color_enabled().
#
# Ultramarine: one cobalt accent does the work of the old five hues. The
# legacy key names stay so setup call sites keep their meaning (accent,
# success, notice, error, current choice) while every value moves to the
# cobalt family; emphasis is carried by bold/dim at the call site and by
# the glyph and words, not by a rainbow. Plain (non-tty) output never
# reaches this map, so row grammar stays byte-identical.
ANSI = {
    "reset": "\x1b[0m",
    "bold": "\x1b[1m",
    "dim": "\x1b[2m",
    # Legacy names -> cobalt family (bright blue 94 is the accent).
    "cyan": "\x1b[94m",
    "green": "\x1b[34m",
    "yellow": "\x1b[94m",
    "red": "\x1b[1;34m",
    "white": "\x1b[94m",
}

# The live maps start on the classic palette and ``apply_icons`` rewrites them
# in place when the choice changes. Palette data lives in ``icons``.
ICONS = dict(DEFAULT_PALETTE.icons)

# -- TUI icon language ------------------------------------------------------
# One cell each, so rows, preview headings, and the git pane stay aligned in
# any terminal. Kind icons label a breadcrumb; section icons head the git
# pane; state icons mark a checkout. The CLI keeps the plain label grammar.
KIND_ICON = dict(DEFAULT_PALETTE.kind)
SECTION_ICON = dict(DEFAULT_PALETTE.section)
STATE_ICON = dict(DEFAULT_PALETTE.state)

ASCII_ICONS = {
    "setup": "*",
    "check": "[x]",
    "circle": "[ ]",
    "arrow": "->",
    "warn": "!",
    "dot": "-",
}
