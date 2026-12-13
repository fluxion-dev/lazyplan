"""One status language: single-cell glyph, label, and review semantics."""

from __future__ import annotations

import unittest

from lazyplan.core.entities import Status
from lazyplan.presentation.shared import design
from lazyplan.presentation.shared.design.status import RAIL_WIDTH


class StatusMapTest(unittest.TestCase):
    def test_every_state_has_a_glyph_and_label(self) -> None:
        expected = {
            "todo": ("○", "not-started"),
            "doing": ("◐", "doing"),
            "review": ("?", "review"),
            "blocked": ("!", "blocked"),
            "done": ("●", "done"),
        }
        for state, (glyph, label) in expected.items():
            with self.subTest(state=state):
                self.assertEqual(design.status_mark(state), glyph)
                self.assertEqual(design.status_label(state), label)
                self.assertEqual(design.STATUS_FALLBACK[state], glyph)
                self.assertEqual(design.STATUS_LABEL[state], label)

    def test_unknown_state_uses_the_review_mark(self) -> None:
        self.assertEqual(design.status_mark("mystery"), "?")

    def test_lifecycle_status_accepts_the_enum(self) -> None:
        self.assertEqual(design.status_mark(Status.DOING), "◐")
        self.assertEqual(design.status_mark(Status.DONE), "●")

    def test_glyphs_are_one_cell(self) -> None:
        for state in design.STATUS_FALLBACK:
            with self.subTest(state=state):
                self.assertEqual(len(design.status_mark(state)), 1)

    def test_glyphs_are_one_display_cell(self) -> None:
        try:
            from rich.cells import cell_len
        except ImportError:  # pragma: no cover - rich ships with the TUI venv only
            self.skipTest("rich not installed")

        for state in design.STATUS_FALLBACK:
            with self.subTest(state=state):
                self.assertEqual(cell_len(design.status_mark(state)), 1)

    def test_the_rail_is_one_cell(self) -> None:
        self.assertEqual(RAIL_WIDTH, 1)
        self.assertEqual(design.mark_width(), 1)


class StatusStateTest(unittest.TestCase):
    def test_plain_statuses_map_one_to_one(self) -> None:
        self.assertEqual(design.status_state(Status.TODO), "todo")
        self.assertEqual(design.status_state(Status.DOING), "doing")
        self.assertEqual(design.status_state(Status.DONE), "done")

    def test_blocked_wins_over_everything(self) -> None:
        self.assertEqual(design.status_state(Status.DONE, blocked=True), "blocked")
        self.assertEqual(design.status_state(Status.DOING, blocked=True, attention=True), "blocked")

    def test_plan_review_panel_makes_a_done_plan_review(self) -> None:
        self.assertEqual(design.status_state(Status.DONE, review=True), "review")
        self.assertEqual(design.status_state(Status.DOING, review=True), "review")

    def test_done_task_stays_done(self) -> None:
        self.assertEqual(design.status_state(Status.DONE, attention=True), "done")

    def test_attention_marks_open_work_as_review(self) -> None:
        self.assertEqual(design.status_state(Status.DOING, attention=True), "review")
        self.assertEqual(design.status_state(Status.TODO, attention=True), "review")

    def test_review_and_blocked_can_be_passed_as_states(self) -> None:
        self.assertEqual(design.status_state("review"), "review")
        self.assertEqual(design.status_state("blocked"), "blocked")


class CliStatusWordTest(unittest.TestCase):
    def test_plain_cli_glyph_map_is_unchanged(self) -> None:
        self.assertEqual(design.status_word("todo"), "○")
        self.assertEqual(design.status_word("doing"), "◐")
        self.assertEqual(design.status_word("done"), "●")
        self.assertEqual(design.STATUS_GLYPH, {"todo": "○", "doing": "◐", "done": "●"})


if __name__ == "__main__":
    unittest.main()
