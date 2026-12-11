import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (Path(__file__).resolve().parents[1] /
          "plugins/agent-refresh/skills/agent-refresh/scripts/read_settings.py")
SECRET = "sk-FAKE-credential-0123456789"


@unittest.skipUnless(os.name == "posix", "requires POSIX descriptor operations")
class SettingsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.home = self.base / SECRET
        self.home.mkdir()
        self.agents = self.home / "agents"
        self.agents.mkdir()
        self.config = self.home / "config.toml"

    def read(self, *projects, default_home=False):
        env = {"HOME": str(self.base), "CODEX_HOME": str(self.home)}
        if default_home:
            del env["CODEX_HOME"]
        args = [sys.executable, "-I", "-B", SCRIPT]
        for path in projects:
            args.extend(["--trusted-project", path])
        proc = subprocess.run(args, env=env, cwd=self.base, text=True,
                              capture_output=True, timeout=10)
        self.assertNotIn(SECRET, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.returncode, 0)
        return json.loads(proc.stdout)

    def test_output_is_allowlisted_and_references_are_inert(self):
        outside = self.base / "external.toml"
        outside.write_text('model = "gpt-4o"')
        self.config.write_text(f'''
model = "gpt-6.3-astra"
model_reasoning_effort = "medium"
api_key = "{SECRET}"
[agents.helper]
config_file = "{outside}"
[env]
TOKEN = "{SECRET}"
''')
        (self.agents / "review.toml").write_text(f'''
name = "deep-review"
model = "gpt-5.3-codex"
model_reasoning_effort = "high"
developer_instructions = "{SECRET}"
''')
        self.assertEqual(self.read(), [
            dict(layer="global", role=None, status="partial",
                 model="gpt-6.3-astra", model_reasoning_effort="medium"),
            dict(layer="global", role="deep-review", status="ok",
                 model="gpt-5.3-codex", model_reasoning_effort="high"),
        ])

    def test_profiles_and_unrecognized_values(self):
        self.config.write_text('profile = "work"\n[profiles.work]\nmodel = "o3"')
        (self.agents / "bad.toml").write_text(f'''
name = "{SECRET}"
model = "{SECRET}"
model_reasoning_effort = "{SECRET}"
''')
        (self.agents / "typed.toml").write_text("model = 1\nmodel_reasoning_effort = []")
        self.assertEqual(self.read(), [
            dict(layer="global", role=None, status="partial"),
            dict(layer="global", role="?", status="partial"),
            dict(layer="global", role="typed", status="partial"),
        ])

    def test_missing_malformed_oversized_and_non_regular_files(self):
        self.assertEqual(self.read(), [dict(layer="global", role=None, status="missing")])
        self.config.write_text(f'{SECRET} = [')
        (self.agents / "a.toml").write_bytes(b"\xff")
        (self.agents / "b.toml").write_bytes(b"#" * (256 * 1024 + 1))
        (self.agents / "c.toml").mkdir()
        os.mkfifo(self.agents / "d.toml")
        (self.agents / "e.toml").symlink_to(self.config)
        (self.agents / "f.txt").write_text('model = "o3"')
        self.assertEqual([row["status"] for row in self.read()],
                         ["invalid", "invalid", "too_large", "unsafe", "unsafe", "unsafe"])

    def test_uses_only_explicit_roots_and_home(self):
        child = self.base / "project" / "nested"
        for root, model in [(self.base, "o1"), (child.parent, "o3"), (child, "o4-mini")]:
            settings = root / ".codex"
            settings.mkdir(parents=True)
            (settings / "config.toml").write_text(f'model = "{model}"')
        self.assertEqual(self.read(default_home=True), [
            dict(layer="global", role=None, model="o1", status="ok"),
            dict(layer="global", role="*", status="missing"),
        ])
        rows = self.read(child, self.base)
        self.assertEqual([(r["layer"], r["model"]) for r in rows if "model" in r],
                         [("project:1", "o4-mini"), ("project:2", "o1")])

    def test_refuses_symlinked_directories_and_nonphysical_paths(self):
        self.agents.rmdir()
        self.agents.symlink_to(self.base, target_is_directory=True)
        (self.base / ".codex").symlink_to(self.home, target_is_directory=True)
        alias = self.base / "alias"
        alias.symlink_to(self.base, target_is_directory=True)
        rows = self.read(self.base, alias / SECRET, ".", self.home / "..")
        self.assertEqual([r["status"] for r in rows], ["missing"] + ["unsafe"] * 5)

    def test_bounded_agent_count(self):
        for i in range(129):
            (self.agents / f"role{i}.toml").touch()
        rows = self.read()
        self.assertEqual(sum(r["status"] == "ok" for r in rows), 128)
        self.assertIn(dict(layer="global", role="*", status="truncated"), rows)

    def test_cli_errors_do_not_echo_arguments(self):
        proc = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "--trusted", SECRET],
                              text=True, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn(SECRET, proc.stderr)


if __name__ == "__main__":
    unittest.main()
