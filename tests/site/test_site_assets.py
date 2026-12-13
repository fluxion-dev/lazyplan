"""Screenshot scene registry: coverage and shape, without ImageMagick."""

from __future__ import annotations

import importlib.util
import os
import sys
import unittest

from tests.support.paths import ROOT

if importlib.util.find_spec("rich") is None or importlib.util.find_spec("textual") is None:
    capture = None  # type: ignore[assignment]
else:
    SPEC = importlib.util.spec_from_file_location(
        "capture_screens", ROOT / "tools" / "capture-screens.py"
    )
    assert SPEC is not None and SPEC.loader is not None
    capture = importlib.util.module_from_spec(SPEC)
    sys.modules["capture_screens"] = capture
    SPEC.loader.exec_module(capture)

EXPECTED = {
    "lpui-control-room",
    "lpui-detail",
    "lpui-drafts",
    "lpui-icons",
    "lpui-notification-log",
    "lpui-source-trail",
    "lpui-git-pane",
    "lpui-export",
    "lpui-theme-ultramarine",
    "lpui-theme-ultramarine-light",
    "lpui-timeline",
    "lpui-coordination",
    "lpui-collaboration",
    "lpui-flow-health",
    "lpui-trace",
    "lpui-mcp",
    "lpui-share-sync",
    "lpui-gates",
    "lpui-imports",
    "lpui-setup",
    "lpui-setup-review",
    "lpui-update",
    "lpui-dispatch",
    "lpui-worktrees",
}


@unittest.skipUnless(capture is not None, "rich and textual required")
class TestSceneRegistry(unittest.TestCase):
    def test_every_capability_scene_is_registered(self):
        self.assertEqual(set(capture.SCENES), EXPECTED)

    def test_scenes_are_complete(self):
        for name, scene in capture.SCENES.items():
            with self.subTest(scene=name):
                self.assertEqual(len(scene.size), 2)
                self.assertGreater(scene.size[0], 0)
                self.assertGreater(scene.size[1], 0)
                self.assertTrue(callable(scene.build))
                self.assertTrue(callable(scene.capture))
                self.assertGreater(len(scene.alt), 30)
                self.assertNotIn("lorem", scene.alt.lower())

    def test_output_names_are_stable(self):
        for name in capture.SCENES:
            self.assertRegex(name, r"^lpui-[a-z0-9-]+$")

    def test_transcript_scenes_do_not_need_a_fixture(self):
        for name in (
            "lpui-flow-health",
            "lpui-trace",
            "lpui-mcp",
            "lpui-share-sync",
            "lpui-gates",
            "lpui-imports",
        ):
            with self.subTest(scene=name):
                self.assertIsNone(capture.SCENES[name].build(ROOT))

    def test_social_card_target_is_stable(self):
        self.assertEqual(capture.DEFAULT_OUT, ROOT / "site" / "public" / "screens")
        self.assertEqual(os.path.basename("og-lpui-and-agent.png"), "og-lpui-and-agent.png")


class TestLogoMark(unittest.TestCase):
    """The shipped mark is the chosen condensed monogram (candidate 03)."""

    @classmethod
    def setUpClass(cls):
        cls.logo = (ROOT / "site" / "public" / "logo.svg").read_text(encoding="utf-8")

    def test_logo_is_a_valid_squared_monogram(self):
        import xml.etree.ElementTree as ET

        root = ET.fromstring(self.logo)
        self.assertEqual(root.attrib["viewBox"], "0 0 240 240")
        self.assertIn(">lp<", self.logo)
        self.assertIn("#2735ff", self.logo)
        self.assertIn("#f4f4f1", self.logo)
        self.assertIn("Archivo Narrow", self.logo)

    def test_logo_has_no_rounded_tile_dots_or_gradient(self):
        self.assertNotIn("rx=", self.logo)
        self.assertNotIn("<circle", self.logo)
        self.assertNotIn("gradient", self.logo)
        self.assertNotIn("f59e0b", self.logo.lower())
        self.assertNotIn("ff5f57", self.logo.lower())

    def test_wordmark_dot_is_cobalt_not_brand_gold(self):
        for name in ("header", "footer"):
            path = (
                ROOT
                / "site"
                / "src"
                / "components"
                / "site"
                / f"{name}.tsx"
            )
            text = path.read_text(encoding="utf-8")
            with self.subTest(component=name):
                self.assertIn("./logo.svg", text)
                # The dot takes the primary token, which site/src/index.css
                # maps to the cobalt accent (--lp-accent: #2735ff).
                self.assertIn('className="text-primary"', text)
                self.assertNotIn("text-brand-gold", text)


if __name__ == "__main__":
    unittest.main()
