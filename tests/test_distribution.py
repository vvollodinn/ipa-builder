import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/ipa-builder"
SKILL = PLUGIN / "skills/ipa-builder"


class DistributionTests(unittest.TestCase):
    def test_marketplace_sources(self):
        for file in [".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"]:
            data = json.loads((ROOT / file).read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "ipa-tools")
            p, = data["plugins"]
            source = p["source"]
            if isinstance(source, dict):
                source = source["path"]
            self.assertEqual(ROOT / source, PLUGIN)
            self.assertEqual(p["name"], PLUGIN.name)

    def test_plugin_versions(self):
        version = subprocess.check_output(
            [sys.executable, ROOT / "ipa.py", "--version"], text=True).split()[-1]
        for folder in [".codex-plugin", ".claude-plugin"]:
            data = json.loads((PLUGIN / folder / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(data["version"], version)
            self.assertEqual(data["name"], PLUGIN.name)
        self.assertIn(f"## {version}", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_standalone_skill(self):
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (SKILL / "LICENSE").read_bytes())
        self.assertIn("name: ipa-builder", (SKILL / "SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue((SKILL / "scripts/ipa.py").is_file())
        self.assertTrue((SKILL / "examples/Pulse/Package.swift").is_file())

    def test_document_links(self):
        for doc in ROOT.glob("*.md"):
            for href in re.findall(r"\]\(([^ )]+)\)", doc.read_text(encoding="utf-8")):
                if not href.startswith(("https://", "#")):
                    self.assertTrue((ROOT / href.split("#")[0]).exists(), (doc.name, href))


if __name__ == "__main__":
    unittest.main()
