"""Draft document rows: a label over each block rendered as Markdown."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Markdown, Static

from ....services.draft_content import DraftBlock


class DraftBlockBody(Markdown):
    """One draft block rendered as Markdown; the annotation target on focus."""

    can_focus = True

    def __init__(self, block: DraftBlock) -> None:
        super().__init__(block.text, classes="draft-block-body", open_links=False)
        self.block = block


class DraftBlockView(Vertical):
    """One labelled draft block with a focusable body."""

    def __init__(self, block: DraftBlock) -> None:
        super().__init__(classes=f"draft-block level-{block.level}")
        self.block = block

    def compose(self) -> ComposeResult:
        yield Static(
            f"{self.block.label} [{self.block.kind}]",
            markup=False,
            classes="draft-block-label",
        )
        yield DraftBlockBody(self.block)
