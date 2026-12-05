"""Regression checks for bundle identity, discovery, and credential configuration."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import validate_skills as validator


class BundleValidationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        for name in validator.MANIFESTS + [str(validator.PLUGIN_REL / ".claude-plugin/icon.png")]:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(validator.ROOT / name, target)
        self.addCleanup(patch.stopall)
        patch.object(validator, "ROOT", self.root).start()
        patch.object(validator, "errors", []).start()

    def mutate(self, name, change):
        path = self.root / name
        data = json.loads(path.read_text())
        change(data)
        path.write_text(json.dumps(data))

    def findings(self):
        validator.check_manifests({"warpsearch", "full-text-search"})
        return "\n".join(validator.errors)

    def test_combined_bundle_uses_default_discovery(self):
        self.assertEqual(self.findings(), "")

    def test_rejects_previous_conflicting_marketplace(self):
        def conflict(data):
            data["plugins"][0].update(strict=False, skills=["./skills/warpsearch"])
        self.mutate(".claude-plugin/marketplace.json", conflict)
        self.assertIn("strict manifest", self.findings())
        self.assertIn("not the marketplace", "\n".join(validator.errors))

    def test_rejects_identity_and_release_drift(self):
        self.mutate(".claude-plugin/marketplace.json", lambda d: d["plugins"][0].update(name="old-name"))
        self.mutate("gemini-extension.json", lambda d: d.update(version="0.0.0"))
        findings = self.findings()
        self.assertIn("permanent name", findings)
        self.assertIn("version must match", findings)

    def test_rejects_bearer_header_that_blocks_registration(self):
        self.mutate(validator.PLUGIN_MANIFEST, lambda d: d["mcpServers"]["warpsearch"].update(
            headers={"Authorization": "Bearer ${user_config.api_key}"}))
        self.assertIn("empty Bearer header", self.findings())

    def test_requires_secure_optional_key(self):
        self.mutate(validator.PLUGIN_MANIFEST, lambda d: d["userConfig"]["api_key"].update(
            sensitive=False, required=True, default="example-key"))
        findings = self.findings()
        self.assertIn("sensitive string", findings)
        self.assertIn("optional and empty", findings)

    def test_rejects_icon_outside_bundle(self):
        self.mutate(validator.PLUGIN_MANIFEST, lambda d: d.update(icon="../outside.png"))
        self.assertIn("inside the plugin", self.findings())


if __name__ == "__main__":
    unittest.main()
