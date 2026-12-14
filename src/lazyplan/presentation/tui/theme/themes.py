"""Register and select the lazyplan Textual themes."""

from __future__ import annotations

import os
from pathlib import Path

from textual.app import App
from textual.theme import Theme

from ...setup.state import load_state, save_state
from .tokens import DARK_TOKENS, LIGHT_TOKENS

DARK_NAME = "ultramarine"
LIGHT_NAME = "ultramarine-light"
ENV_VAR = "LAZYPLAN_THEME"

LAZYPLAN_DARK = Theme(
    name=DARK_NAME,
    primary="#2735ff",
    secondary="#8f99ff",
    accent="#2735ff",
    warning="#e0b25a",
    error="#ee8d9b",
    success="#9fd8b4",
    foreground="#f4f4f1",
    background="#050507",
    surface="#101019",
    panel="#0a0a10",
    boost="#1c1c28",
    dark=True,
    variables=dict(DARK_TOKENS),
)

LAZYPLAN_LIGHT = Theme(
    name=LIGHT_NAME,
    primary="#2735ff",
    secondary="#505bfd",
    accent="#2735ff",
    warning="#946f1f",
    error="#c21f30",
    success="#2f7d4e",
    foreground="#141419",
    background="#f4f4f1",
    surface="#e2e2de",
    panel="#ececea",
    boost="#ffffff",
    dark=False,
    variables=dict(LIGHT_TOKENS),
)

#: Registration and cycling order: ultramarine, ultramarine-light.
THEMES: tuple[Theme, ...] = (LAZYPLAN_DARK, LAZYPLAN_LIGHT)
THEME_NAMES: tuple[str, ...] = tuple(theme.name for theme in THEMES)

_ALIASES = {
    "ultramarine": DARK_NAME,
    "ultramarine-light": LIGHT_NAME,
    "dark": DARK_NAME,
    "mocha": DARK_NAME,
    "lazyplan-dark": DARK_NAME,
    "lazyplan_dark": DARK_NAME,
    "void": DARK_NAME,
    "oled": DARK_NAME,
    "black": DARK_NAME,
    "lazyplan-void": DARK_NAME,
    "lazyplan_void": DARK_NAME,
    "light": LIGHT_NAME,
    "latte": LIGHT_NAME,
    "lazyplan-light": LIGHT_NAME,
    "lazyplan_light": LIGHT_NAME,
}


def _resolve(raw: str | None) -> str:
    """Canonical theme name for a stored value, or an empty string."""
    return _ALIASES.get((raw or "").strip().lower(), "")


def choose_theme(remembered: str = "", explicit: str | None = None) -> str:
    """Resolve a theme: ``LAZYPLAN_THEME`` first, then memory, then the default."""
    for candidate in (os.environ.get(ENV_VAR, ""), remembered if explicit is None else explicit):
        name = _resolve(candidate)
        if name:
            return name
    return DARK_NAME


def remembered_theme(home: Path | None = None) -> str:
    """The theme the last cycle or wizard apply saved."""
    return load_state(home).theme


def remember_theme(name: str, home: Path | None = None) -> str:
    """Save the theme the screen shows so the next launch opens with it."""
    state = load_state(home)
    state.theme = _resolve(name) or DARK_NAME
    save_state(state, home)
    return state.theme


def next_theme(current: str) -> str:
    """Return the next theme in register/cycle order."""
    try:
        index = THEME_NAMES.index(current)
    except ValueError:
        return THEME_NAMES[0]
    return THEME_NAMES[(index + 1) % len(THEME_NAMES)]


def register_themes(app: App, remembered: str = "") -> str:
    """Register every theme and activate the selected one."""
    for theme in THEMES:
        app.register_theme(theme)
    selected = choose_theme(remembered)
    app.theme = selected
    return selected
