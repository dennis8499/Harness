"""Test release guards with temporary archives, independent of the build directory."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_release
from verify_code_logic import package_skill


class ReleaseIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / package_skill.ARCHIVE.name
        self.enterContext(patch.object(verify_release, "DIST", self.root))
        self.enterContext(patch.multiple(package_skill, ARCHIVE=self.archive, SUM=self.archive.with_suffix(".sha256")))

    def test_bootstrap_lock_covers_supported_platforms(self):
        lock = (verify_release.SKILL / "scripts/uv-bootstrap.lock").read_bytes()
        names = re.findall(rb"^# (uv-\S+\.whl)$", lock, re.M)
        hashes = re.findall(rb"--hash=sha256:([0-9a-f]{64})\b", lock)
        self.assertEqual(len(names), len(set(hashes)))
        self.assertEqual(len(names), len(hashes))
        for platform in (b"win_amd64", b"manylinux", b"macosx"):
            self.assertTrue(any(platform in name for name in names))

    def test_offline_pip_rejects_wheel_with_matching_name_and_wrong_digest(self):
        lock = verify_release.SKILL / "scripts/uv-bootstrap.lock"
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

    def test_skill_entries_and_documentation(self):
        for parent, names in (("skills", ("harness", "verify-code-logic", "html-presentation-design")),
                              (".agents/skills", ("skill-optimizer", "writing-for-agents"))):
            for name in names:
                entry = verify_release.ROOT / parent / name / "SKILL.md"
                self.assertRegex(entry.read_text("utf8"), rf"^---\nname: {re.escape(name)}\ndescription: \S")
        verify_release.check_links()

    def test_harness_requires_both_packages(self):
        (self.root / verify_release.ZIP).touch()
        with self.assertRaisesRegex(AssertionError, "harness-workflow"):
            verify_release.check_archives()

    def test_vsix_media_must_match_source_even_with_valid_checksum(self):
        sums = ""
        for name, (files, extra) in verify_release.payloads().items():
            path = self.root / name
            with ZipFile(path, "w") as bundle:
                for entry in extra:
                    bundle.writestr(entry, b"metadata")
                for entry, source in files.items():
                    data = b"changed" if entry == "extension/media/intake.html" else source.read_bytes()
                    bundle.writestr(entry, data)
            sums += f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n"
        (self.root / "SHA256SUMS.txt").write_text(sums, encoding="ascii")
        with self.assertRaisesRegex(AssertionError, "intake.html"):
            verify_release.check_archives()

    def test_logic_upgrade_and_backup(self):
        package_skill.build()
        with ZipFile(self.archive) as bundle:
            bundle.extractall(self.root)
        package_skill.upgrade_smoke(self.root)

    def test_logic_source_order_is_platform_independent(self):
        package_skill.build()
        expected = package_skill.files()
        with patch.object(package_skill, "files", return_value=dict(reversed(expected.items()))):
            package_skill.verify(smoke=False)

    def test_logic_checksum_mismatch(self):
        package_skill.build()
        package_skill.SUM.write_text("invalid", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            package_skill.verify(smoke=False)

    def test_logic_duplicate_members_are_rejected(self):
        with ZipFile(self.archive, "w") as z:
            z.writestr("file", b"example")
            with self.assertWarns(UserWarning):
                z.writestr("file", b"example")
        package_skill.SUM.write_text(package_skill.checksum(self.archive), encoding="ascii")
        with patch.object(package_skill, "files", return_value={"file": b"example"}):
            with self.assertRaisesRegex(ValueError, "zip mismatch"):
                package_skill.verify(smoke=False)


if __name__ == "__main__":
    unittest.main()
