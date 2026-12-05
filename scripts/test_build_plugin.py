"""Ensure the submitted folder contains only the intended distribution files."""
from pathlib import Path
import shutil
import tempfile
import unittest

from build_plugin import ROOT, PLUGIN_REL, sync


class PluginPackagingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        shutil.copytree(ROOT / "skills", self.root / "skills")
        shutil.copyfile(ROOT / "LICENSE", self.root / "LICENSE")
        self.plugin = self.root / PLUGIN_REL
        shutil.copytree(ROOT / PLUGIN_REL, self.plugin)

    def test_distribution_matches_source_without_evals(self):
        self.assertEqual(sync(self.root, check=True), [])
        self.assertFalse(list(self.plugin.glob("skills/*/evals")))
        self.assertEqual(len(list(self.plugin.glob("skills/*/SKILL.md"))), 5)

    def test_detects_and_repairs_stale_skill(self):
        source = self.root / "skills/site-search/SKILL.md"
        source.write_text(source.read_text() + "\nUpdated source.\n")
        self.assertTrue(sync(self.root, check=True))
        self.assertEqual(sync(self.root), [])
        self.assertEqual(sync(self.root, check=True), [])

    def test_rejects_development_files_and_other_manifests(self):
        for relative in ("scripts/check.py", ".claude-plugin/marketplace.json",
                         "AGENTS.md", "gemini-extension.json", ".mcp.json"):
            path = self.plugin / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}")
        self.assertEqual(len(sync(self.root, check=True)), 5)

    def test_rejects_symlink_without_writing_through_it(self):
        target = self.plugin / "skills/site-search/SKILL.md"
        target.unlink()
        outside = self.root / "outside.md"
        outside.write_text("untouched")
        target.symlink_to(outside)
        self.assertTrue(sync(self.root))
        self.assertEqual(outside.read_text(), "untouched")


if __name__ == "__main__":
    unittest.main()
