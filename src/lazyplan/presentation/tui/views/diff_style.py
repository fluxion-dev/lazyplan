"""Palette and display switches shared by the unified and split renderers."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

FOLD_AFTER = 6
FOLD_KEEP = 3

ACTION_GLYPH = {"add": "+", "remove": "-", "change": "~", "move": "→"}
ACTION_SLOT = {
    "add": "add",
    "remove": "remove",
    "change": "change",
    "move": "move",
}

_DEFAULT_SYNTAX: dict[str, str] = {
    "comment": "italic #484858",
    "keyword": "bold #8f99ff",
    "string": "#9fd8b4",
    "number": "#c9862f",
    "function": "#f4f4f1",
    "class": "#e0b25a",
    "builtin": "#ee8d9b",
    "decorator": "#ee8d9b",
    "operator": "#7f7f8f",
    "punct": "#7f7f8f",
    "text": "",
}


@dataclass(frozen=True)
class DiffPalette:
    """Colours and syntax styles for one theme."""

    add: str = "#9fd8b4"
    remove: str = "#ee8d9b"
    add_bg: str = "#212b26"
    remove_bg: str = "#2f1d22"
    hunk: str = "#8f99ff"
    hunk_bg: str = "#0c0f39"
    change: str = "#e0b25a"
    move: str = "#f4f4f1"
    file: str = "#2735ff"
    file_bg: str = "#101019"
    gutter: str = "#484858"
    context: str = "#7f7f8f"
    emphasis_add: str = "bold #9fd8b4 on #4a6455"
    emphasis_remove: str = "bold #ee8d9b on #6e424a"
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
                f"on {theme.get('lp-diff-emphasis-add', '#4a6455')}"
            ),
            emphasis_remove=(
                f"bold {theme.get('lp-diff-remove', cls.remove)} "
                f"on {theme.get('lp-diff-emphasis-remove', '#6e424a')}"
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
