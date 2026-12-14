"""Theme precedence and memory: environment, then saved setup, then default."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from lazyplan.core.entities import Status
from lazyplan.presentation.setup.state import SetupState, load_state, save_state
from lazyplan.presentation.shared.design.status import RAIL_WIDTH, STATUS_FALLBACK, status_mark
from lazyplan.store import Store
from tests.support.home import sandbox_home
from tests.support.resize import inside, region_of
from tests.support.tui import settle_reflow

try:
    from rich.cells import cell_len
    from rich.text import Text
    from textual.widgets import Tree

    from lazyplan.presentation.tui import create_app
    from lazyplan.presentation.tui.theme import themes
except ImportError:  # pragma: no cover - textual not installed
    create_app = None  # type: ignore[assignment]
    themes = None  # type: ignore[assignment]
    Text = cell_len = Tree = None  # type: ignore[assignment,misc]

#: The pre-Ultramarine wide-terminal status emoji (see CHANGELOG v0.49.0).
#: No rendered line may carry any of these at any width.
RETIRED_EMOJI = ("📝", "🔨", "🔍", "🚧", "✅")

#: Every glyph the one-cell status rail may paint.
RAIL_GLYPHS = ("○", "◐", "?", "!", "●")


class FakeApp:
    """The two attributes ``register_themes`` uses."""

    def __init__(self) -> None:
        self.registered: list[str] = []
        self.theme = ""

    def register_theme(self, theme: object) -> None:
        self.registered.append(str(getattr(theme, "name", theme)))


@unittest.skipUnless(create_app is not None, "textual not installed")
class ThemeChoiceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        sandbox_home(self, self.home)
        self.old = os.environ.pop(themes.ENV_VAR, None)

    def tearDown(self) -> None:
        if self.old is None:
            os.environ.pop(themes.ENV_VAR, None)
        else:
            os.environ[themes.ENV_VAR] = self.old
        self.tmp.cleanup()

    def test_the_default_is_mocha(self) -> None:
        self.assertEqual(themes.choose_theme(), themes.DARK_NAME)

    def test_aliases_resolve_to_canonical_names(self) -> None:
        for raw, expected in (
            ("dark", themes.DARK_NAME),
            ("void", themes.DARK_NAME),
            ("oled", themes.DARK_NAME),
            ("latte", themes.LIGHT_NAME),
            ("lazyplan_light", themes.LIGHT_NAME),
            ("nope", themes.DARK_NAME),
        ):
            with self.subTest(raw=raw):
                self.assertEqual(themes.choose_theme(raw), expected)

    def test_a_remembered_theme_applies_without_the_environment(self) -> None:
        self.assertEqual(themes.choose_theme(themes.DARK_NAME), themes.DARK_NAME)
        self.assertEqual(themes.choose_theme("latte"), themes.LIGHT_NAME)

    def test_the_environment_beats_the_remembered_theme(self) -> None:
        with mock.patch.dict(os.environ, {themes.ENV_VAR: "latte"}):
            self.assertEqual(themes.choose_theme(themes.DARK_NAME), themes.LIGHT_NAME)

    def test_register_themes_activates_the_remembered_choice(self) -> None:
        app = FakeApp()
        selected = themes.register_themes(app, themes.LIGHT_NAME)
        self.assertEqual(selected, themes.LIGHT_NAME)
        self.assertEqual(app.theme, themes.LIGHT_NAME)
        self.assertEqual(app.registered, list(themes.THEME_NAMES))

    def test_the_environment_still_wins_at_registration(self) -> None:
        with mock.patch.dict(os.environ, {themes.ENV_VAR: "void"}):
            app = FakeApp()
            self.assertEqual(themes.register_themes(app, themes.LIGHT_NAME), themes.DARK_NAME)
        self.assertEqual(app.theme, themes.DARK_NAME)

    def test_remembering_writes_canonical_names_and_ignores_the_environment(self) -> None:
        with mock.patch.dict(os.environ, {themes.ENV_VAR: "void"}):
            stored = themes.remember_theme("latte", self.home)
        self.assertEqual(stored, themes.LIGHT_NAME)
        self.assertEqual(load_state(self.home).theme, themes.LIGHT_NAME)
        self.assertEqual(themes.remembered_theme(self.home), themes.LIGHT_NAME)

    def test_a_saved_theme_survives_a_state_round_trip(self) -> None:
        save_state(SetupState(theme=themes.DARK_NAME), self.home)
        self.assertEqual(themes.remembered_theme(self.home), themes.DARK_NAME)

    def test_an_old_state_file_without_a_theme_defaults_safely(self) -> None:
        path = Path(self.home) / ".lazyplan/setup.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"placement": "home"}', encoding="utf-8")
        self.assertEqual(themes.remembered_theme(self.home), "")
        self.assertEqual(themes.choose_theme(themes.remembered_theme(self.home)), themes.DARK_NAME)

    def test_the_wizard_prefills_the_saved_theme(self) -> None:
        from lazyplan.presentation.setup.session import SetupSession

        themes.remember_theme("latte", self.home)
        with mock.patch("lazyplan.infrastructure.host_models.discover_all", return_value={}):
            session = SetupSession.load(self.home, self.home, "1.0")
        self.assertEqual(session.draft.theme, themes.LIGHT_NAME)
        self.assertEqual(session.draft.theme, load_state(self.home).theme)


@unittest.skipUnless(create_app is not None, "textual not installed")
class ThemeCycleTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.home.mkdir()
        sandbox_home(self, self.home)
        self.old = os.environ.pop(themes.ENV_VAR, None)
        self.db = str(root / "plans.db")

    def tearDown(self) -> None:
        if self.old is not None:
            os.environ[themes.ENV_VAR] = self.old
        self.tmp.cleanup()

    async def test_the_cycle_saves_the_next_theme(self) -> None:
        app = create_app(self.db)
        self.assertEqual(app.theme, themes.DARK_NAME)
        async with app.run_test(size=(110, 40)) as pilot:
            await pilot.press("t")
            await pilot.pause()
        self.assertEqual(app.theme, themes.LIGHT_NAME)
        self.assertEqual(load_state(self.home).theme, themes.LIGHT_NAME)

    async def test_t_cycles_the_two_ultramarine_themes_and_returns(self) -> None:
        app = create_app(self.db)
        visited = [app.theme]
        async with app.run_test(size=(110, 40)) as pilot:
            for _ in range(2):
                await pilot.press("t")
                await pilot.pause()
                visited.append(app.theme)
                self.assertEqual(load_state(self.home).theme, app.theme)
        self.assertEqual(visited, ["ultramarine", "ultramarine-light", "ultramarine"])
        self.assertEqual(set(visited), set(themes.THEME_NAMES))
        self.assertEqual(themes.THEME_NAMES, ("ultramarine", "ultramarine-light"))

    async def test_legacy_environment_themes_land_in_the_pair_and_cycle_inside_it(
        self,
    ) -> None:
        for raw, expected in (
            ("void", themes.DARK_NAME),
            ("mocha", themes.DARK_NAME),
            ("dark", themes.DARK_NAME),
            ("oled", themes.DARK_NAME),
            ("black", themes.DARK_NAME),
            ("lazyplan_void", themes.DARK_NAME),
            ("latte", themes.LIGHT_NAME),
            ("light", themes.LIGHT_NAME),
            ("lazyplan_light", themes.LIGHT_NAME),
        ):
            with self.subTest(raw=raw), mock.patch.dict(os.environ, {themes.ENV_VAR: raw}):
                app = create_app(self.db)
                self.assertEqual(app.theme, expected)
                self.assertIn(app.theme, themes.THEME_NAMES)
                async with app.run_test(size=(110, 40)) as pilot:
                    visited = [app.theme]
                    for _ in range(2):
                        await pilot.press("t")
                        await pilot.pause()
                        visited.append(app.theme)
                self.assertEqual(visited, [expected, themes.next_theme(expected), expected])
                self.assertTrue(all(name in themes.THEME_NAMES for name in visited))

    async def test_the_saved_theme_opens_the_next_launch(self) -> None:
        save_state(SetupState(theme=themes.LIGHT_NAME), self.home)
        app = create_app(self.db)
        self.assertEqual(app.theme, themes.LIGHT_NAME)

    async def test_the_environment_beats_the_saved_theme_at_launch(self) -> None:
        save_state(SetupState(theme=themes.LIGHT_NAME), self.home)
        with mock.patch.dict(os.environ, {themes.ENV_VAR: "void"}):
            app = create_app(self.db)
        self.assertEqual(app.theme, themes.DARK_NAME)


@unittest.skipUnless(create_app is not None, "textual not installed")
class PlanScreenSizePilotTest(unittest.IsolatedAsyncioTestCase):
    """The plan screen at 60 and 200 columns: no emoji, one-cell rail.

    One mounted app is resized live (200 -> 60 -> 200) so the pilot proves
    the reflow path, not just fresh mounts at each width.
    """

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        sandbox_home(self, Path(self.tmp.name) / "home")
        self.old = os.environ.pop(themes.ENV_VAR, None)
        self.addCleanup(self._restore_theme_env)
        self.store = Store(os.path.join(self.tmp.name, "resize.db"))
        self.plan = self.store.add_plan("Pilot plan", worktree_required=False)
        self.milestone = self.store.add_milestone(self.plan.id, "Pilot slice")
        self.todo = self.store.add_task(self.milestone.id, "Todo work")
        self.doing = self.store.add_task(self.milestone.id, "Doing work")
        self.store.set_status_raw("task", self.doing.id, Status.DOING)
        self.done = self.store.add_task(self.milestone.id, "Done work")
        self.store.set_status_raw("task", self.done.id, Status.DONE)

    def _restore_theme_env(self) -> None:
        if self.old is not None:
            os.environ[themes.ENV_VAR] = self.old

    def _row(self, app: Any, key: tuple[str, int]) -> str:
        return Text.from_markup(app._row_labels[key]).plain

    def _node_labels(self, app: Any) -> list[str]:
        labels: list[str] = []

        def walk(node: Any) -> None:
            label = node.label
            labels.append(label.plain if hasattr(label, "plain") else str(label))
            for child in node.children:
                walk(child)

        walk(app.query_one("#tree", Tree).root)
        return labels

    def _widget_text(self, app: Any, selector: str) -> str:
        try:
            widget = app.query_one(selector)
        except Exception:  # noqa: BLE001 - a hidden pane may be unmounted content
            return ""
        parts: list[str] = []
        for attr in ("content", "source"):
            value = getattr(widget, attr, None)
            if isinstance(value, str) and value:
                parts.append(value)
        try:
            rendered = widget.render()
        except Exception:  # noqa: BLE001 - containers render Blank, not text
            rendered = None
        if rendered is not None and type(rendered).__name__ != "Blank":
            text = rendered.plain if hasattr(rendered, "plain") else str(rendered)
            if text:
                parts.append(text)
        return "\n".join(parts)

    def _rendered_lines(self, app: Any) -> list[str]:
        lines = [self._row(app, key) for key in sorted(app._row_labels)]
        lines.extend(self._node_labels(app))
        for selector in (
            "#preview-head",
            "#preview-strip",
            "#preview-body",
            "#agents-body",
            "#git-body",
            "#hints",
        ):
            text = self._widget_text(app, selector)
            if text:
                lines.append(text)
        return lines

    def _assert_composed_at(self, app: Any, width: int) -> None:
        height = 40
        self.assertEqual((app.size.width, app.size.height), (width, height))
        tree = app.query_one("#tree", Tree)

        # Key widgets exist and paint inside the terminal at both widths.
        # Below 100 columns the shell hides the side column by design, so
        # the preview pane must exist (and return at wide widths) rather
        # than paint; the tree stays present and visible either way.
        preview = app.query_one("#preview")
        self.assertIsNotNone(preview)
        for selector in ("#main", "#left", "#plans-active", "#tree"):
            with self.subTest(width=width, widget=selector):
                region = region_of(app.query_one(selector))
                self.assertIsNotNone(region, f"{selector} missing at {width}")
                assert region is not None
                self.assertTrue(inside(region, (width, height)), f"{selector} {region}")
        if width >= 100:
            preview_region = region_of(preview)
            self.assertIsNotNone(preview_region, f"preview missing at {width}")
            assert preview_region is not None
            self.assertTrue(inside(preview_region, (width, height)))

        # No horizontal overflow: rendered tree lines fit the tree widget.
        self.assertLessEqual(
            tree.virtual_size.width,
            tree.size.width,
            f"tree content wider than its widget at {width}",
        )

        # The status rail is the single-cell glyph family at both widths:
        # exact task marks, each one display cell, at the end of a row that
        # is exactly as wide as the controller budgeted for its depth, and
        # the rendered node label agrees with the cached row.
        self.assertEqual(RAIL_WIDTH, 1)
        for state, glyph in STATUS_FALLBACK.items():
            with self.subTest(width=width, state=state):
                self.assertEqual(status_mark(state), glyph)
                self.assertEqual(cell_len(glyph), 1)
        for key, mark in (
            (("task", self.todo.id), "○"),
            (("task", self.doing.id), "◐"),
            (("task", self.done.id), "●"),
        ):
            with self.subTest(width=width, key=key):
                plain = self._row(app, key)
                self.assertTrue(plain.endswith(mark), plain)
                self.assertEqual(cell_len(plain[-1]), 1)
                self.assertEqual(cell_len(plain), app.tree_controller.row_width(tree, 11))
                node = app._row_nodes[key]
                node_plain = node.label.plain if hasattr(node.label, "plain") else str(node.label)
                self.assertEqual(node_plain, plain)
        for key in app._row_labels:
            plain = self._row(app, key)
            self.assertIn(plain[-1], RAIL_GLYPHS, f"{key} rail at {width}: {plain!r}")
            self.assertEqual(cell_len(plain[-1]), 1, f"{key} rail wider than 1 at {width}")

        # No retired emoji anywhere on the rendered plan screen, and the
        # preview of the doing task carries the single-cell mark.
        for line in self._rendered_lines(app):
            for emoji in RETIRED_EMOJI:
                self.assertNotIn(emoji, line, f"retired emoji at {width}: {line!r}")
        self.assertIn("◐", self._widget_text(app, "#preview-head"))

    async def test_the_plan_screen_composes_at_200_and_60_columns(self) -> None:
        app = create_app(str(self.store.path))
        async with app.run_test(size=(200, 40)) as pilot:
            await pilot.pause()
            app._expanded.update({("plan", self.plan.id), ("milestone", self.milestone.id)})
            app.refresh_all()
            await settle_reflow(app, pilot)
            app.select_row("task", self.doing.id)
            await pilot.pause()
            self._assert_composed_at(app, 200)

            await pilot.resize_terminal(60, 40)
            await settle_reflow(app, pilot)
            self._assert_composed_at(app, 60)

            await pilot.resize_terminal(200, 40)
            await settle_reflow(app, pilot)
            self._assert_composed_at(app, 200)


if __name__ == "__main__":
    unittest.main()
