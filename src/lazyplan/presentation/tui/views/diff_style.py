"""Palette and display switches shared by the unified and split renderers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from ..theme.tokens import DARK_TOKENS

FOLD_AFTER = 6
FOLD_KEEP = 3

ACTION_GLYPH = {"add": "+", "remove": "-", "change": "~", "move": "→"}
ACTION_SLOT = {
    "add": "add",
    "remove": "remove",
    "change": "change",
    "move": "move",
}

#: Fallback syntax styles are the dark palette's syntax tokens; ``text``
#: stays unstyled so plain context lines carry no colour of their own.
_DEFAULT_SYNTAX: dict[str, str] = {
    "comment": f"italic {DARK_TOKENS['lp-syntax-comment']}",
    "keyword": f"bold {DARK_TOKENS['lp-syntax-keyword']}",
    "string": DARK_TOKENS["lp-syntax-string"],
    "number": DARK_TOKENS["lp-syntax-number"],
    "function": DARK_TOKENS["lp-syntax-function"],
    "class": DARK_TOKENS["lp-syntax-class"],
    "builtin": DARK_TOKENS["lp-syntax-builtin"],
    "decorator": DARK_TOKENS["lp-syntax-decorator"],
    "operator": DARK_TOKENS["lp-syntax-operator"],
    "punct": DARK_TOKENS["lp-syntax-punct"],
    "text": "",
}


@dataclass(frozen=True)
class DiffPalette:
    """Colours and syntax styles for one theme.

    Field defaults are the dark Ultramarine tokens, so a theme that omits
    a key still paints the poster-black cut.
    """

    add: str = DARK_TOKENS["lp-diff-add"]
    remove: str = DARK_TOKENS["lp-diff-remove"]
    add_bg: str = DARK_TOKENS["lp-diff-add-bg"]
    remove_bg: str = DARK_TOKENS["lp-diff-remove-bg"]
    hunk: str = DARK_TOKENS["lp-diff-hunk"]
    hunk_bg: str = DARK_TOKENS["lp-diff-hunk-bg"]
    change: str = DARK_TOKENS["lp-diff-change"]
    move: str = DARK_TOKENS["lp-diff-move"]
    file: str = DARK_TOKENS["lp-accent"]
    file_bg: str = DARK_TOKENS["lp-surface-raised"]
    gutter: str = DARK_TOKENS["lp-text-faint"]
    context: str = DARK_TOKENS["lp-text-muted"]
    emphasis_add: str = (
        f"bold {DARK_TOKENS['lp-diff-add']} on {DARK_TOKENS['lp-diff-emphasis-add']}"
    )
    emphasis_remove: str = (
        f"bold {DARK_TOKENS['lp-diff-remove']} on {DARK_TOKENS['lp-diff-emphasis-remove']}"
    )
    syntax: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def from_theme(cls, theme: Mapping[str, str]) -> DiffPalette:
        """Build a palette from ``lp-*`` theme variables."""
        return cls(
            add=theme.get("lp-diff-add", cls.add),
            remove=theme.get("lp-diff-remove", cls.remove),
            add_bg=theme.get("lp-diff-add-bg", cls.add_bg),
            remove_bg=theme.get("lp-diff-remove-bg", cls.remove_bg),
            hunk=theme.get("lp-diff-hunk", cls.hunk),
            hunk_bg=theme.get("lp-diff-hunk-bg", cls.hunk_bg),
            change=theme.get("lp-diff-change", cls.change),
            move=theme.get("lp-diff-move", cls.move),
            file=theme.get("lp-accent", cls.file),
            file_bg=theme.get("lp-surface-raised", cls.file_bg),
            gutter=theme.get("lp-text-faint", cls.gutter),
            context=theme.get("lp-text-muted", cls.context),
            emphasis_add=(
                f"bold {theme.get('lp-diff-add', cls.add)} "
                f"on {theme.get('lp-diff-emphasis-add', DARK_TOKENS['lp-diff-emphasis-add'])}"
            ),
            emphasis_remove=(
                f"bold {theme.get('lp-diff-remove', cls.remove)} "
                f"on {theme.get('lp-diff-emphasis-remove', DARK_TOKENS['lp-diff-emphasis-remove'])}"
            ),
            syntax={
                kind: theme.get(f"lp-syntax-{kind}", default)
                for kind, default in _DEFAULT_SYNTAX.items()
            },
        )


@dataclass(frozen=True)
class DiffOptions:
    """Display switches for one rendered diff."""

    fold: bool = True
    wrap: bool = True
    fold_after: int = FOLD_AFTER
    fold_keep: int = FOLD_KEEP


def palette_from_theme(theme: Mapping[str, object]) -> DiffPalette:
    """Build a diff palette from an app's theme-variable mapping."""
    return DiffPalette.from_theme({name: str(value) for name, value in theme.items()})
