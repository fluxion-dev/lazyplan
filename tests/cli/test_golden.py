"""Golden outputs: byte-exact list/show/export snapshots.

Any refactoring that changes user-visible output must update these on
purpose, never by accident.
"""

import contextlib
import io
import os
import tempfile
import time
import unittest
from unittest import mock

from lazyplan import services
from lazyplan.core.entities import Status
from lazyplan.presentation.cli import main as lpui_main
from lazyplan.presentation.shared import render
from lazyplan.store import Store
from tests.support.home import sandbox_home

CLAIMED_AT = 4_000_000_000.0
CLAIM_UNTIL = time.strftime("%Y-%m-%d %H:%M", time.localtime(CLAIMED_AT + 1800))


def build_fixture(db_path: str) -> tuple[Store, int, int, int]:
    """Deterministic plan + milestone + task + criterion, task doing and claimed."""
    s = Store(db_path)
    p = s.add_plan("Website", "Marketing site", goal="Convert")
    m = s.add_milestone(p.id, "Homepage", "Hero work")
    t = s.add_task(m.id, "Design hero")
    s.add_criteria("plan", p.id, "Loads fast")
    services.set_status(s, "task", t.id, Status.DOING)
    s.claim_task(t.id, "human", ttl_seconds=1800, now=CLAIMED_AT)
    return s, p.id, m.id, t.id


class TestGoldenOutputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store, self.pid, self.mid, self.tid = build_fixture(
            os.path.join(self.tmp.name, "g.db")
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_tree_lines(self):
        self.assertEqual(
            render.tree_lines(self.store, None, None),
            [
                "◐ P1 Website · serial",
                "  ◐ M1 Homepage · w1 · implementer",
                "    ◐ T1 Design hero @human",
            ],
        )

    def test_render_full_plan(self):
        full = self.store.get_full("plan", self.pid)
        assert full is not None
        self.assertEqual(
            render.render_full("plan", full),
            "◐ P1 Website\n"
            "why: Convert\n"
            "\nwhat: Marketing site\n"
            "\nlanes: serial · max 1\n"
            "\nacceptance:\n"
            "  [ ] Loads fast\n"
            "\nworktrees (isolation required):\n"
            "  none registered\n"
            "\n  ◐ M1 Homepage · wave 1 · implementer",
        )

    def test_render_full_milestone(self):
        full = self.store.get_full("milestone", self.mid)
        assert full is not None
        self.assertEqual(
            render.render_full("milestone", full),
            f"◐ M1 Homepage (P1) · wave 1 · implementer\n\ndetails: Hero work\n"
            f"\n  ◐ T1 Design hero\n  claim: @human until {CLAIM_UNTIL}",
        )

    def test_render_markdown(self):
        data = services.export_all(self.store)
        text = render.render_markdown(data)
        self.assertIn("## ◐ P1 Website", text)
        self.assertIn("> why: Convert", text)
        self.assertIn("- [ ] Loads fast", text)
        self.assertIn("### ◐ M1 Homepage", text)
        self.assertIn("- [ ] T1 Design hero (doing)", text)

    def test_render_plan_markdown_full_fidelity(self):
        data = services.export_all(self.store)
        (entry,) = data["plans"]
        text = render.render_plan_markdown(entry)
        self.assertIn("## ◐ P1 Website", text)
        self.assertNotIn("priority", text)
        self.assertIn("- [ ] Loads fast", text)
        self.assertIn("### ◐ M1 Homepage", text)
        self.assertIn("Hero work", text)
        self.assertIn("- [ ] T1 Design hero (doing)", text)
        self.assertIn("Design hero", text)
        entry2 = services.export_plan(self.store, 1)
        assert entry2 is not None
        self.assertEqual(render.render_plan_markdown(entry2), text)
        self.assertIsNone(services.export_plan(self.store, 9999))

    def test_export_json_shape(self):
        data = services.export_all(self.store)
        self.assertEqual(data["lazyplan"], 1)
        (entry,) = data["plans"]
        self.assertEqual(entry["plan"]["name"], "Website")
        self.assertEqual(entry["plan"]["status"], "doing")
        self.assertEqual(entry["criteria"][0]["text"], "Loads fast")
        (mentry,) = entry["milestones"]
        self.assertEqual(mentry["milestone"]["title"], "Homepage")
        (tentry,) = mentry["tasks"]
        self.assertEqual(tentry["task"]["title"], "Design hero")
        self.assertEqual(tentry["task"]["status"], "doing")


def build_multi_status_fixture(db_path: str) -> tuple[Store, int, int, tuple[int, int, int]]:
    """One plan, one milestone, and one task per status (todo/doing/done).

    The doing task carries a claim pinned at a fixed epoch (the same trick
    as ``build_fixture`` above) so the ``@fixture`` suffix in its tree row
    never depends on the wall clock. The plan and milestone therefore read
    as doing (◐) with progress 1/3.
    """
    s = Store(db_path)
    p = s.add_plan("Website", "Marketing site", goal="Convert", actor="fixture")
    m = s.add_milestone(p.id, "Homepage", "Hero work", actor="fixture")
    todo = s.add_task(m.id, "Todo task", "Not started", actor="fixture")
    doing = s.add_task(m.id, "Doing task", "In progress", actor="fixture")
    done = s.add_task(m.id, "Done task", "Finished", actor="fixture")
    services.set_status(s, "task", doing.id, Status.DOING, actor="fixture")
    s.claim_task(doing.id, "fixture", ttl_seconds=1800, now=CLAIMED_AT)
    services.set_status(s, "task", done.id, Status.DONE, actor="fixture")
    return s, p.id, m.id, (todo.id, doing.id, done.id)


# Exact non-tty bytes for `lpui list` over the multi-status fixture. These
# pin the frozen plain grammar (○ todo / ◐ doing / ● done, P/M/T ids,
# two-space indents, progress counts) that scripts parse: the Ultramarine
# restyle may change ANSI sequences on a tty and help text, but piped
# output must stay byte-identical. Never pin the live plan DB here; it
# changes as tasks complete, so this fixture is built fresh per test.
PLAIN_SUMMARY = "◐ P1 Website 1/3\n"
PLAIN_TREE = (
    "◐ P1 Website · serial\n"
    "  ◐ M1 Homepage · w1 · implementer\n"
    "    ○ T1 Todo task\n"
    "    ◐ T2 Doing task @fixture\n"
    "    ● T3 Done task\n"
)
PORCELAIN_SUMMARY = "plan\t1\tdoing\tWebsite\t-\t1/3\n"
PORCELAIN_TREE = (
    "plan\t1\tdoing\tWebsite\t-\t1/3\n"
    "milestone\t1\tdoing\tHomepage\tplan:1\t1/3\n"
    "task\t1\ttodo\tTodo task\tmilestone:1\t-\n"
    "task\t2\tdoing\tDoing task\tmilestone:1\t-\n"
    "task\t3\tdone\tDone task\tmilestone:1\t-\n"
)


class TestPlainListGolden(unittest.TestCase):
    """Byte-exact piped `lpui list` output for every status glyph."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.work = os.path.join(self.root, "work")
        os.mkdir(self.work)
        self.home = os.path.join(self.root, "home")
        os.mkdir(self.home)
        sandbox_home(self, self.home)
        self.old_cwd = os.getcwd()
        self.old_setup = os.environ.get("LAZYPLAN_NO_SETUP")
        self.old_porcelain = os.environ.pop("LAZYPLAN_PORCELAIN", None)
        os.environ["LAZYPLAN_NO_SETUP"] = "1"
        self.db = os.path.join(self.root, "golden.db")
        self.store, self.pid, self.mid, self.tids = build_multi_status_fixture(self.db)

    def tearDown(self):
        os.chdir(self.old_cwd)
        for key, value in (
            ("LAZYPLAN_NO_SETUP", self.old_setup),
            ("LAZYPLAN_PORCELAIN", self.old_porcelain),
        ):
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def _run(self, *args: str, env: dict[str, str] | None = None) -> str:
        """Run the real CLI entrypoint with stdout piped (never a tty)."""
        buf = io.StringIO()
        os.chdir(self.work)
        try:
            with mock.patch.dict(os.environ, env or {}):
                with (
                    contextlib.redirect_stdout(buf),
                    contextlib.redirect_stderr(io.StringIO()),
                    mock.patch("sys.stdin", io.StringIO("")),
                ):
                    code = lpui_main(["--db", self.db, "--actor", "fixture", *args])
        finally:
            os.chdir(self.old_cwd)
        self.assertEqual(code, 0, args)
        return buf.getvalue()

    def test_list_summary_plain_bytes_are_pinned(self):
        out = self._run("list")
        self.assertEqual(out.encode("utf-8"), PLAIN_SUMMARY.encode("utf-8"))
        self.assertNotIn("\x1b", out)

    def test_list_tree_plain_bytes_are_pinned(self):
        out = self._run("list", "--tree")
        self.assertEqual(out.encode("utf-8"), PLAIN_TREE.encode("utf-8"))
        self.assertNotIn("\x1b", out)
        # Every status glyph survives: plan/milestone doing, one task each.
        for glyph in ("○ T1", "◐ T2", "● T3", "◐ P1", "◐ M1"):
            self.assertIn(glyph, out)

    def test_render_tree_lines_match_the_cli_bytes(self):
        # `lpui list --tree` prints render.tree_lines verbatim when piped
        # output stays plain; pin the shared row grammar at the render layer too.
        self.assertEqual(
            render.tree_lines(self.store, None, None),
            PLAIN_TREE.splitlines(),
        )
        self.assertEqual(
            render.summary_lines(self.store, None, None),
            PLAIN_SUMMARY.splitlines(),
        )

    def test_porcelain_rows_are_byte_and_shape_identical(self):
        summary = self._run("--porcelain", "list")
        tree = self._run("--porcelain", "list", "--tree")
        self.assertEqual(summary.encode("utf-8"), PORCELAIN_SUMMARY.encode("utf-8"))
        self.assertEqual(tree.encode("utf-8"), PORCELAIN_TREE.encode("utf-8"))
        for out in (summary, tree):
            self.assertNotIn("\x1b", out)
            for line in out.splitlines():
                fields = line.split("\t")
                self.assertEqual(len(fields), 6, line)
                self.assertEqual(fields[3], fields[3].strip(), line)

    def test_piped_output_has_no_ansi_and_no_color_is_identical(self):
        cases = (
            (("list",), PLAIN_SUMMARY),
            (("list", "--tree"), PLAIN_TREE),
            (("--porcelain", "list"), PORCELAIN_SUMMARY),
            (("--porcelain", "list", "--tree"), PORCELAIN_TREE),
        )
        for args, expected in cases:
            with self.subTest(args=args):
                plain = self._run(*args)
                no_color = self._run(*args, env={"NO_COLOR": "1", "CLICOLOR": "0"})
                self.assertEqual(plain.encode("utf-8"), expected.encode("utf-8"))
                self.assertEqual(no_color, plain)
                self.assertNotIn("\x1b", plain)
                self.assertNotIn("\x1b", no_color)


if __name__ == "__main__":
    unittest.main()
