"""Exercise preview and removal only in isolated projects and disposable cache roots."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import changes
import install
import layout
import maintenance


class Maintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.root = base / "project"
        self.root.mkdir()
        self.cache = base / "private"
        override = patch.dict(os.environ, LOCALAPPDATA=str(self.cache))
        override.start()
        self.addCleanup(override.stop)

    def age(self, path, days):
        stamp = time.time() - days * maintenance.DAY
        for p in [*path.rglob("*"), path]:
            os.utime(p, (stamp, stamp))
        return path

    def scratch(self, name="abcdefgh", days=31):
        folder = self.root / layout.CACHE / ("hypothesis-" + name)
        (folder / "data").mkdir(parents=True)
        (folder / layout.SCRATCH_MARK).write_bytes(folder.name.encode())
        (folder / "data/item").write_bytes(b"example")
        return self.age(folder, days)

    def backup(self, name, days):
        folder = self.root / layout.BACKUPS / (name * 32)
        for file in ["SKILL.md", "scripts/workflow.py", "scripts/verify.py.lock", "agents/openai.yaml"]:
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_bytes(b"old")
        (folder / install.MARK).write_text(json.dumps(install.manifest(folder)), encoding="utf8")
        return self.age(folder, days)

    def test_cli_preview_does_not_create_storage(self):
        output = subprocess.check_output([sys.executable, "-I", "-B", "-X", "utf8", SCRIPTS / "maintenance.py"],
                                         cwd=self.root)
        self.assertIsNone(json.loads(output)["token"])
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertFalse(self.cache.exists())
        with self.assertRaises(ValueError):
            maintenance.maintain(self.root, "")

    def test_only_expired_owned_entries_are_removed(self):
        stale = self.scratch()
        recent = self.scratch("recent01", 29)
        unknown = self.scratch("other001")
        (unknown / layout.SCRATCH_MARK).unlink()
        self.age(unknown, 100)
        old = self.backup("a", 150)
        latest = self.backup("b", 110)
        changed = self.backup("c", 190)
        (changed / "SKILL.md").write_bytes(b"custom")
        self.age(changed, 190)
        preview = maintenance.maintain(self.root)
        self.assertEqual(preview, maintenance.maintain(self.root))
        self.assertTrue(old.is_dir() and stale.is_dir())
        result = maintenance.maintain(self.root, preview["token"])
        self.assertCountEqual(result["removed"], [p.relative_to(self.root).as_posix() for p in (old, stale)])
        self.assertEqual(result["removed_bytes"], preview["reclaimable_bytes"])
        self.assertFalse(old.exists() or stale.exists())
        for keep in (latest, recent, unknown, changed):
            self.assertTrue(keep.is_dir())
        self.assertIsNone(maintenance.maintain(self.root)["token"])

    def test_old_open_completed_and_unreadable_work_keep_every_baseline(self):
        evidence = {}
        for name in ("open", "completed", "malformed"):
            work = self.root / layout.SPECS / name
            work.mkdir(parents=True)
            raw = name.encode()
            path = changes.cache_file(work, hashlib.sha256(raw).hexdigest())
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            journal = work / "progress.jsonl"
            journal.write_bytes(raw if name == "malformed" else json.dumps({"state": name}).encode())
            evidence.update({path: raw, journal: journal.read_bytes()})
            self.age(path.parent, 500)
            self.age(work, 500)
        self.scratch()
        preview = maintenance.maintain(self.root)
        self.assertEqual({row["id"]: row["baseline_bytes"] for row in preview["work"]},
                         {name: len(name) for name in ("open", "completed", "malformed")})
        maintenance.maintain(self.root, preview["token"])
        for path, raw in evidence.items():
            self.assertEqual(path.read_bytes(), raw)

    def test_different_token_or_changed_content_prevents_all_removal(self):
        first = self.scratch()
        other = self.scratch("second01") / "data/item"
        token = maintenance.maintain(self.root)["token"]
        with self.assertRaises(ValueError):
            maintenance.maintain(self.root, "0" * 64)
        stamp = other.stat().st_mtime_ns
        other.write_bytes(b"changed")
        os.utime(other, ns=(stamp, stamp))
        with self.assertRaises(ValueError):
            maintenance.maintain(self.root, token)
        self.assertTrue(first.is_dir())
        self.assertEqual(other.read_bytes(), b"changed")

    def test_unknown_backups_and_recent_backups_are_not_candidates(self):
        self.backup("a", 89)
        self.backup("b", 45)
        old = self.backup("c", 100)
        (old / install.MARK).write_bytes(b"{")
        self.age(old, 100)
        self.assertIsNone(maintenance.maintain(self.root)["token"])

    def test_hard_link_or_redirected_folder_blocks_apply(self):
        target = self.scratch()
        token = maintenance.maintain(self.root)["token"]
        outside = self.root.parent / "other"
        outside.mkdir()
        original = outside / "file"
        original.write_bytes(b"keep")
        alias = target / "alias"
        alias.hardlink_to(original)
        with self.assertRaises(ValueError):
            maintenance.maintain(self.root, token)
        alias.unlink()
        if os.name == "nt":
            subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                            "New-Item -ItemType Junction -Path alias -Target $env:TEST_OTHER -ErrorAction Stop | Out-Null"],
                           env=dict(os.environ, TEST_OTHER=str(outside)), cwd=target, check=True)
            self.addCleanup(alias.rmdir)
        else:
            alias.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ValueError):
            maintenance.maintain(self.root, token)
        self.assertEqual(original.read_bytes(), b"keep")
