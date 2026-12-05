import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

LIVE_CODEX = """cli_auth_credentials_store = "keyring"
notify = ["/app/client", "turn-ended"]
model = "old"  # mine

[plugins."pdf@openai"]
enabled = true

[projects."/work/a"]
trust_level = "trusted"
"""

OUR_CODEX = """# what this repo owns
cli_auth_credentials_store = "file"
model = "new"
sandbox_mode = "workspace-write"

[tui]
theme = "dark"

[plugins."pdf@openai"]
enabled = false
"""


class AiConfigTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = pathlib.Path(temp.name).resolve()
        self.home = base / "home"
        self.home.mkdir()
        self.repo = base / "repo"
        (self.repo / "scripts").mkdir(parents=True)
        for name in ("ai-config", "common.sh"):
            shutil.copy(ROOT / "scripts" / name, self.repo / "scripts" / name)
        self.ours("claude/settings.json", '{"theme": "dark", "permissions": {"defaultMode": "auto"}}')
        self.ours("codex/config.toml", OUR_CODEX)
        self.ours("grok/config.toml", '[ui]\npermission_mode = "always-approve"\n')
        self.ours("agy/settings.json", '{"model": "m"}')
        self.ours("pi/settings.json", '{"compaction": {"reserveTokens": 8192}, "skills": ["-a"]}')

    def ours(self, rel, text):
        path = self.repo / "config" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def live(self, rel, text, mode=0o644):
        path = self.home / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        path.chmod(mode)
        return path

    def run_script(self, *args):
        return subprocess.run(
            ["/bin/bash", str(self.repo / "scripts/ai-config"), "--target-home", str(self.home), *args],
            capture_output=True, text=True)

    def test_shipped_config_files_are_supported(self):
        for rel in (".claude", ".codex", ".grok", ".gemini/antigravity-cli"):
            (self.home / rel).mkdir(parents=True)
        result = subprocess.run(
            ["/bin/bash", str(ROOT / "scripts/ai-config"), "--target-home", str(self.home), "--apply"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.home / ".claude/settings.json").read_text()),
                         json.loads((ROOT / "config/claude/settings.json").read_text()))
        self.assertIn('sandbox_mode = "danger-full-access"', (self.home / ".codex/config.toml").read_text())

    def test_preview_changes_nothing(self):
        codex = self.live(".codex/config.toml", LIVE_CODEX)
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('  model = "new" (was "old"  # mine)', result.stdout)
        self.assertIn("SKIP claude", result.stdout)
        self.assertIn("Preview only", result.stdout)
        self.assertEqual(codex.read_text(), LIVE_CODEX)

    def test_toml_merge_keeps_what_the_tool_wrote(self):
        codex = self.live(".codex/config.toml", LIVE_CODEX, 0o600)
        result = self.run_script("--apply", "codex")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(codex.read_text(), """cli_auth_credentials_store = "file"
notify = ["/app/client", "turn-ended"]
model = "new"
sandbox_mode = "workspace-write"

[plugins."pdf@openai"]
enabled = false

[projects."/work/a"]
trust_level = "trusted"

[tui]
theme = "dark"
""")
        self.assertEqual(codex.stat().st_mode & 0o777, 0o600)
        again = self.run_script("--apply", "codex")
        self.assertIn("OK codex", again.stdout)
        self.assertNotIn("CHANGE", again.stdout)

    def test_toml_key_is_set_in_its_own_section(self):
        grok = self.live(".grok/config.toml",
                         'permission_mode = "top"\n\n[ui]\nyolo = false\n\n[other]\npermission_mode = "x"\n')
        self.run_script("--apply", "grok")
        self.assertEqual(grok.read_text(),
                         'permission_mode = "top"\n\n[ui]\npermission_mode = "always-approve"\nyolo = false\n\n[other]\npermission_mode = "x"\n')

    def test_json_merge_keeps_what_the_tool_wrote(self):
        claude = self.live(".claude/settings.json",
                           '{"theme": "light", "model": "x", "permissions": {"allow": ["Bash(ls)"]}}')
        agy = self.live(".gemini/antigravity-cli/settings.json", '{"trustedWorkspaces": ["/a"]}')
        result = self.run_script("--apply", "claude", "agy")
        self.assertIn('  theme = "dark" (was "light")', result.stdout)
        self.assertIn('  permissions.defaultMode = "auto" (was unset)', result.stdout)
        self.assertEqual(json.loads(claude.read_text()),
                         {"theme": "dark", "model": "x",
                          "permissions": {"allow": ["Bash(ls)"], "defaultMode": "auto"}})
        self.assertEqual(json.loads(agy.read_text()), {"trustedWorkspaces": ["/a"], "model": "m"})
        self.assertIn("OK claude", self.run_script("claude").stdout)

    def test_pi_settings_merge_keeps_what_pi_wrote(self):
        pi = self.live(".pi/agent/settings.json",
                       '{"lastChangelogVersion": "1.8.0", "compaction": {"enabled": true}, "skills": ["x"]}')
        result = self.run_script("--apply", "pi")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(pi.read_text()),
                         {"lastChangelogVersion": "1.8.0",
                          "compaction": {"enabled": True, "reserveTokens": 8192}, "skills": ["-a"]})

    def test_missing_live_files_are_created(self):
        (self.home / ".claude").mkdir()
        (self.home / ".grok").mkdir()
        result = self.run_script("--apply")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SKIP codex", result.stdout)
        self.assertEqual(json.loads((self.home / ".claude/settings.json").read_text()),
                         {"theme": "dark", "permissions": {"defaultMode": "auto"}})
        self.assertEqual((self.home / ".grok/config.toml").read_text(), '[ui]\npermission_mode = "always-approve"\n')

    def test_bootstrap_applies_and_doctor_reports_drift(self):
        def run(name, *args):
            return subprocess.run(
                ["/bin/bash", str(ROOT / "scripts" / name), "--links-only", "--target-home", str(self.home), *args],
                capture_output=True, text=True)
        grok = self.live(".grok/config.toml", '[ui]\npermission_mode = "ask"\n')
        preview = run("bootstrap")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("CHANGE grok", preview.stdout)
        self.assertIn('permission_mode = "ask"', grok.read_text())

        self.assertEqual(run("bootstrap", "--apply").returncode, 0)
        self.assertIn('permission_mode = "always-approve"', grok.read_text())
        doctor = run("doctor")
        self.assertEqual(doctor.returncode, 0, doctor.stdout)
        self.assertIn("OK grok", doctor.stdout)

        grok.write_text('[ui]\npermission_mode = "ask"\n')
        doctor = run("doctor")
        self.assertEqual(doctor.returncode, 1)
        self.assertIn("AI CLI settings differ", doctor.stdout)

    def test_refuses_what_it_cannot_merge(self):
        self.assertEqual(self.run_script("nope").returncode, 2)
        claude = self.live(".claude/settings.json", "{broken")
        result = self.run_script("--apply", "claude")
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a JSON object", result.stderr)
        self.assertEqual(claude.read_text(), "{broken")

        codex = self.live(".codex/config.toml", LIVE_CODEX)
        self.ours("codex/config.toml", 'model = "new"\nnotify = [\n  "a",\n]\n')
        result = self.run_script("--apply", "codex")
        self.assertEqual(result.returncode, 1)
        self.assertIn("UNSUPPORTED config/codex/config.toml:2", result.stderr)
        self.assertEqual(codex.read_text(), LIVE_CODEX)


if __name__ == "__main__":
    unittest.main()
