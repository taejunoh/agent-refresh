import json
import shutil
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.package import OUTPUT, PLUGIN, ROOT, build

EXPECTED = {
    "plugin.json",
    "assets/icon.png",
    "skills/sync-context/SKILL.md",
    "skills/sync-context/agents/openai.yaml",
    "skills/sync-context/scripts/read_settings.py",
}


class PackageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.output = self.root / "dist/sync-context.zip"

    def test_archive_layout_and_reproducibility(self):
        self.assertEqual(OUTPUT, ROOT / "dist/sync-context.zip")
        build(output=self.output)
        first = self.output.read_bytes()
        with ZipFile(self.output) as archive:
            self.assertCountEqual(archive.namelist(), EXPECTED)
            for name in EXPECTED:
                self.assertEqual(archive.read(name), (PLUGIN / name).read_bytes())
        build(output=self.output)
        self.assertEqual(self.output.read_bytes(), first)

    def test_private_files_and_symlinks(self):
        plugin = self.root / "plugin"
        for name in EXPECTED:
            path = plugin / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PLUGIN / name, path)
        for name in (".env", ".git/config", "skills/sync-context/settings.json",
                     "skills/sync-context/scripts/__pycache__/private.pyc"):
            path = plugin / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("private-test-marker")
        build(plugin, self.output)
        with ZipFile(self.output) as archive:
            self.assertCountEqual(archive.namelist(), EXPECTED)
            for name in EXPECTED:
                self.assertNotIn(b"private-test-marker", archive.read(name))
        icon = plugin / "assets/icon.png"
        icon.unlink()
        icon.symlink_to(plugin / ".env")
        with self.assertRaises(ValueError):
            build(plugin, self.output)

    def test_plugin_and_marketplace(self):
        manifest = json.loads((PLUGIN / "plugin.json").read_bytes())
        self.assertEqual(manifest["name"], "sync-context")
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertIs(manifest["extensions"]["com.openai"]["requires_local_executor"], True)
        marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
        self.assertEqual(marketplace["name"], "taejunoh-plugins")
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], manifest["name"])
        self.assertEqual(entry["source"]["path"], "./plugins/sync-context")
        self.assertEqual(ROOT / entry["source"]["path"], PLUGIN)
