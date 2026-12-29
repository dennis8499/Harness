"""Exercise the release checks against disposable files, never the published archives."""

import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_reference_paths
import verify_release
from verify_code_logic import package_skill


class ReleaseIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_actions_use_consistent_full_commits_in_ci_and_templates(self):
        root = verify_release.ROOT
        pins = {}
        for folder, pattern in ((".github/workflows", "*"), ("docs", "ci-gate-v*")):
            files = [p for p in (root / folder).glob(pattern) if p.suffix in (".yml", ".yaml")]
            self.assertTrue(files, folder)
            for path in files:
                for line in path.read_text("utf-8").splitlines():
                    if not re.match(r"^\s*(?:-\s*)?uses\s*:", line):
                        continue
                    pin = re.fullmatch(r"\s*(?:-\s*)?uses:\s+([\w./-]+)@([a-f0-9]{40})\s+# (v\d+\.\d+\.\d+)", line)
                    self.assertIsNotNone(pin, f"{path.name}: {line}")
                    action, sha, version = pin.groups()
                    self.assertEqual(pins.setdefault((action, version), sha), sha, path.name)
        self.assertTrue(pins)

    def test_bootstrap_lock_matches_both_standalone_installers(self):
        root = verify_release.ROOT
        lock = (root / "skills/harness/scripts/uv-bootstrap.lock").read_bytes()
        self.assertEqual(lock, (root / "legacy/verify-requirements/scripts/uv-bootstrap.lock").read_bytes())
        names = re.findall(rb"^# (uv-\S+\.whl)$", lock, re.M)
        hashes = re.findall(rb"--hash=sha256:([0-9a-f]{64})\b", lock)
        self.assertEqual(len(names), len(set(hashes)))
        self.assertEqual(len(names), len(hashes))
        for platform in (b"win_amd64", b"manylinux", b"macosx"):
            self.assertTrue(any(platform in name for name in names))

    def test_offline_pip_rejects_wheel_with_matching_name_and_wrong_digest(self):
        lock = verify_release.ROOT / "skills/harness/scripts/uv-bootstrap.lock"
        name = re.search(r"^# (uv-\S+-win_amd64\.whl)$", lock.read_text("ascii"), re.M).group(1)
        wheel = self.root / name
        wheel.write_bytes(b"unapproved wheel")
        actual = hashlib.sha256(wheel.read_bytes()).hexdigest()
        proc = subprocess.run(
            [sys.executable, "-I", "-B", "-m", "pip", "--isolated", "download", "--no-index",
             "--no-cache-dir", "--no-deps", "--only-binary=:all:", "--require-hashes",
             "--platform", "win_amd64", "--find-links", self.root, "-d", self.root / "out", "-r", lock],
            env=dict(os.environ, PIP_CONFIG_FILE=os.devnull), capture_output=True, timeout=45)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn(actual.encode(), proc.stderr)
        self.assertFalse((self.root / "out" / name).exists())

    def test_profile_paths_in_index_and_worktree(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        folder = self.root / "Reference"
        folder.mkdir()
        paths = [r"C:\Users\Example User\file", r"D:\\Users\\Example\\file",
                 "c:/users/example/file", "/home/example/file", "/Users/example/file"]
        for i, path in enumerate(paths):
            (folder / f"{i}.md").write_text(path, encoding="utf8")
        subprocess.run(["git", "add", "Reference"], cwd=self.root, check=True)
        for file in folder.iterdir():
            file.write_text("Megin/tests/file %TEMP%/file /Users/, /home/ or /users/{}",
                            encoding="utf8")
        self.assertEqual(check_reference_paths.personal_paths(self.root), [])
        self.assertCountEqual(check_reference_paths.personal_paths(self.root, staged=True),
                              [f"Reference/{i}.md" for i in range(len(paths))])

    def harness_files(self):
        for file in verify_release.DIST.glob(f"harness-*-{verify_release.VERSION}.*"):
            shutil.copyfile(file, self.root / file.name)

    def write_sums(self):
        sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                       for p in sorted(self.root.glob("harness-*")))
        (self.root / "SHA256SUMS.txt").write_text(sums, encoding="ascii")

    def test_retained_releases_survive_checksum_regeneration(self):
        # Baseline at 40730d9. A rebuilt index alone cannot detect a removed archive.
        harness = ("1.0.0 2.0.0 3.0.0 3.1.0 3.2.0 4.0.0 5.0.0 6.0.0 "
                   "6.1.0 6.2.0 6.2.1 6.3.0 6.4.0 6.5.0 7.0.0 7.0.1").split()
        required = set()
        for version in harness:
            required.add(f"harness-skill-{version}.zip")
            required.add(f"harness-workflow-{version}.vsix")
            if version not in ("3.1.0", "3.2.0"):
                required.add(f"harness-example-{version}.zip")
        for version in ("1.0.0", "2.0.0", "2.1.0", "2.2.0", "2.3.0"):
            required.add(f"verify-code-logic-{version}.zip")
        present = {p.name for p in verify_release.DIST.iterdir() if p.is_file()}
        self.assertEqual(sorted(required - present), [])

    def test_missing_example_even_with_regenerated_manifest(self):
        self.harness_files()
        (self.root / f"harness-example-{verify_release.VERSION}.zip").unlink()
        self.write_sums()
        with patch.object(verify_release, "DIST", self.root):
            with self.assertRaisesRegex(AssertionError, "harness-example"):
                verify_release.check_archives()

    def test_vsix_media_must_match_source_even_with_valid_checksum(self):
        self.harness_files()
        vsix = self.root / f"harness-workflow-{verify_release.VERSION}.vsix"
        with ZipFile(verify_release.DIST / vsix.name) as source, ZipFile(vsix, "w") as changed:
            for name in source.namelist():
                data = b"changed" if name == "extension/media/intake.html" else source.read(name)
                changed.writestr(name, data)
        self.write_sums()
        with patch.object(verify_release, "DIST", self.root):
            with self.assertRaisesRegex(AssertionError, "intake.html"):
                verify_release.check_archives()

    def test_historical_logic_archive_needs_matching_checksum(self):
        archive = self.root / "verify-code-logic-1.0.0.zip"
        with ZipFile(archive, "w") as z:
            z.writestr("file", b"example")
        with self.assertRaisesRegex(ValueError, "1.0.0"):
            package_skill.check_history(self.root)
        archive.with_suffix(".sha256").write_text("0" * 64 + "  " + archive.name + "\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "1.0.0"):
            package_skill.check_history(self.root)

    def test_logic_source_order_is_platform_independent(self):
        expected = package_skill.files()
        with patch.object(package_skill, "files", return_value=dict(reversed(expected.items()))):
            package_skill.verify(smoke=False)

    def test_logic_duplicate_members_are_rejected(self):
        archive = self.root / "duplicate.zip"
        with ZipFile(archive, "w") as z:
            z.writestr("file", b"example")
            with self.assertWarns(UserWarning):
                z.writestr("file", b"example")
        receipt = archive.with_suffix(".sha256")
        receipt.write_text(package_skill.checksum(archive), encoding="ascii")
        with patch.multiple(package_skill, ARCHIVE=archive, SUM=receipt), \
                patch.object(package_skill, "files", return_value={"file": b"example"}):
            with self.assertRaisesRegex(ValueError, "zip mismatch"):
                package_skill.verify(smoke=False)


if __name__ == "__main__":
    unittest.main()
