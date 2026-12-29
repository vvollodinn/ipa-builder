import io
import json
import os
import plistlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins/ipa-builder/skills/ipa-builder/scripts'))
import ipa
from ios_archive import inspect, package, device_binary


def header(platform=2):
    # Minimal header fixture, never shipped as a demo IPA.
    return (struct.pack("<8I", 0xfeedfacf, 0x0100000c, 0, 2, 2, 48, 0, 0)
            + struct.pack("<6I", 0x32, 24, platform, 0, 0, 0)
            + struct.pack("<IIQQ", 0x80000028, 24, 0, 0))


class BuilderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "app with spaces"
        self.app = self.root / "Test.app"
        self.app.mkdir(parents=True)
        self.out = self.root / "result.ipa"
        self.exe = self.app / "Test"
        self.exe.write_bytes(header())
        self.exe.chmod(0o755)
        self.plist = self.app / "Info.plist"
        self.plist.write_bytes(plistlib.dumps(dict(CFBundleExecutable="Test",
                               CFBundleIdentifier="io.example.test"), fmt=plistlib.FMT_BINARY))

    def test_roundtrip(self):
        (self.app / "A.txt").write_text("test")
        report = package(self.app, self.out)
        self.assertEqual(inspect(self.out), report)
        self.assertFalse(report["signing_verified"])
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(z.read("Payload/Test.app/A.txt"), b"test")
        with self.assertRaises(FileExistsError):
            package(self.app, self.out)

    def test_fat(self):
        raw = struct.pack(">7I", 0xcafebabe, 1, 0x0100000c, 0, 28, len(header()), 0) + header()
        self.assertFalse(device_binary(io.BytesIO(raw), len(raw)))

    def test_simulator_and_failed_replace(self):
        self.exe.write_bytes(header(7))
        self.out.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "simulator"):
            package(self.app, self.out, True)
        self.assertEqual(self.out.read_bytes(), b"old")

    def test_non_executable(self):
        self.exe.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "permission"):
            package(self.app, self.out)

    def test_bad_executable(self):
        self.exe.write_bytes(b"not an executable" * 10)
        with self.assertRaisesRegex(ValueError, "Mach-O"):
            package(self.app, self.out)

    def test_symlink(self):
        (self.app / "secret").symlink_to(self.plist)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            package(self.app, self.out)

    def test_path_escape(self):
        package(self.app, self.out)
        with zipfile.ZipFile(self.out, "a") as z:
            z.writestr("../escape", "bad")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            inspect(self.out)

    def test_multiple_payloads(self):
        package(self.app, self.out)
        with zipfile.ZipFile(self.out, "a") as z:
            z.writestr("Payload/Other.app/x", "bad")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            inspect(self.out)

    def test_init(self):
        target = self.root / "A new project"
        cmd = [sys.executable, ROOT / "ipa.py", "init", target, "--bundle-id", "org.test.mine"]
        report = json.loads(subprocess.check_output(cmd))
        self.assertEqual(Path(report["project"]), target.resolve())
        self.assertIn("org.test.mine", (target / "xtool.yml").read_text())
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    @patch.object(ipa.platform, "system", return_value="Linux")
    @patch.object(ipa.shutil, "which", return_value="/bin/swift")
    @patch.object(ipa, "xtool_path", return_value="/bin/xtool")
    def test_xtool_invocation_and_stale_output(self, *_):
        (self.root / "Package.swift").touch()
        folder = self.root / "xtool"
        folder.mkdir()
        (folder / "Old.app").mkdir()

        def run(*cmd, **kwargs):
            if "status" in cmd:
                return "Darwin SDK is installed"
            self.assertEqual(cmd, ("/bin/xtool", "dev", "build", "--configuration", "release"))
            self.assertEqual(kwargs["cwd"], self.root)
            self.app.rename(folder / self.app.name)
        with patch.object(ipa, "run", side_effect=run):
            self.assertEqual(ipa.swiftpm(self.root, "release"), folder / self.app.name)
        with patch.object(ipa, "run", return_value="Darwin SDK is installed"):
            with self.assertRaisesRegex(ValueError, "fresh"):
                ipa.swiftpm(self.root, "release")

    @patch.object(ipa.platform, "system", return_value="Darwin")
    @patch.object(ipa.shutil, "which", return_value="xcodebuild")
    def test_xcode_device_options(self, *_):
        def run(*cmd, **kwargs):
            self.assertIn("generic/platform=iOS", cmd)
            self.assertIn("CODE_SIGNING_ALLOWED=NO", cmd)
            self.assertIn("-workspace", cmd)
            (self.root / "products/Test.app").mkdir(parents=True)
        project = self.root / "Test.xcworkspace"
        project.mkdir()
        with patch.object(ipa, "run", side_effect=run):
            self.assertEqual(ipa.xcode(project, "Test", "release", self.root).name, "Test.app")

    @unittest.skipUnless(sys.platform == "linux" and ipa.llvm("clang") and ipa.llvm("ld64.lld"), "needs LLVM on Linux")
    def test_real_demo(self):
        env = dict(os.environ)
        subprocess.run([sys.executable, ROOT / "ipa.py", "demo", "-o", self.out],
                       check=True, stdout=subprocess.PIPE, env=env)
        self.assertEqual(inspect(self.out)["bundle_id"], "org.example.ipabuilder.tap")


if __name__ == "__main__":
    unittest.main()
