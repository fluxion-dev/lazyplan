"""Status presentation: one single-cell glyph language.

The TUI renders one status mark per row at every terminal width. Tone and
row context carry the meaning; the mark itself never changes width, so tree,
preview, and git rows stay aligned at 60 and 200 columns. The CLI draws
the same glyphs.

Mapping:

    state         glyph  label
    todo          ○       not-started
    doing         ◐       doing
    review        ?       review
    blocked       !       blocked
    done          ●       done

Review semantics: a completed plan shown in the plan review panel reads
``review``; a completed task reads ``done``. Blocking wins over every other
state, so a blocked row never claims to be doing or done.
"""

from __future__ import annotations

from dataclasses import dataclass

from ....core.entities import Status

#: The tree row rail reserves exactly one cell for the status mark, matching
#: the one-cell rail in the tree CSS.
RAIL_WIDTH = 1


@dataclass(frozen=True)
class StatusMark:
    """One state's full presentation: single-cell glyph and label."""

    glyph: str
    label: str


STATUS_MARKS: dict[str, StatusMark] = {
    "todo": StatusMark("○", "not-started"),
    "doing": StatusMark("◐", "doing"),
    "review": StatusMark("?", "review"),
    "blocked": StatusMark("!", "blocked"),
    "done": StatusMark("●", "done"),
}

STATUS_FALLBACK = {state: mark.glyph for state, mark in STATUS_MARKS.items()}
STATUS_LABEL = {state: mark.label for state, mark in STATUS_MARKS.items()}

#: CLI labels keep the three lifecycle glyphs they have always used.
STATUS_GLYPH = {state: STATUS_FALLBACK[state] for state in ("todo", "doing", "done")}
#: CLI tty colours follow the Ultramarine status gradient: ink grey for
#: todo, bright cobalt for doing, cobalt for done. The glyphs themselves
#: are unchanged, so plain (pipe) rows stay byte-identical.
STATUS_ANSI = {"todo": "90", "doing": "94", "done": "34"}
STATUS_RICH = {"todo": "dim", "doing": "yellow", "done": "green"}


def status_key(value: Status | str) -> str:
    """The plain status value for an enum or string."""
    return value.value if isinstance(value, Status) else str(value)


def status_state(
    status: Status | str,
    *,
    blocked: bool = False,
    review: bool = False,
    attention: bool = False,
) -> str:
    """Resolve one row to exactly one presentation state.

    Priority: blocked, explicit plan-review, done, attention (review), doing,
    todo. Done outranks attention so a completed task stays ``done``; the
    plan review panel passes ``review=True`` for completed plans instead.
    """
    name = status_key(status)
    if blocked or name == "blocked":
        return "blocked"
    if review:
        return "review"
    if name == "done":
        return "done"
    if attention or name == "review":
        return "review"
    if name == "doing":
        return "doing"
    return "todo"


def status_mark(state: Status | str) -> str:
    """The single-cell glyph for one presentation state."""
    mark = STATUS_MARKS.get(status_key(state), STATUS_MARKS["review"])
    return mark.glyph


def status_label(state: Status | str) -> str:
    """Plain word for one presentation state, for docs and tests."""
    return STATUS_MARKS.get(status_key(state), STATUS_MARKS["review"]).label


def mark_width() -> int:
    """Cells reserved by one status mark before the separating space."""
    return RAIL_WIDTH


def cell_width(text: str) -> int:
    """Display cells for status-aware row math.

    Rich owns the width table; the fallback keeps this module usable on a
    stdlib-only interpreter where only the CLI's plain labels render.
    """
    try:
        from rich.cells import cell_len
    except ImportError:  # pragma: no cover - stdlib-only interpreter
        return len(text)
    return cell_len(text)


__all__ = [
    "RAIL_WIDTH",
    "STATUS_ANSI",
    "STATUS_FALLBACK",
    "STATUS_GLYPH",
    "STATUS_LABEL",
    "STATUS_MARKS",
    "STATUS_RICH",
    "StatusMark",
    "cell_width",
    "mark_width",
    "status_key",
    "status_label",
    "status_mark",
    "status_state",
]
