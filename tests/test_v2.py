import importlib.util
import os
import plistlib
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock

from test_builder import ROOT, header

import cloud
import ipa
import projects
from ios_archive import package, inspect


class NewFeatures(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.target = self.root / "Converted"
        self.src = self.root / "MyApp"
        self.src.mkdir()
        (self.src / "App.swift").write_text("import SwiftUI\n@main struct MyApp: App {}")
        self.bundle = self.root / "Example.app"
        self.bundle.mkdir()
        binary = self.bundle / "Example"
        binary.write_bytes(header())
        binary.chmod(0o755)
        (self.bundle / "Info.plist").write_bytes(plistlib.dumps({
            "CFBundleExecutable": "Example", "CFBundleIdentifier": "org.example.test",
            "MinimumOSVersion": "17.0", "CFBundleShortVersionString": "1.5"}))
        self.ipa = self.root / "Input.ipa"
        self.report = package(self.bundle, self.ipa)

    def convert(self):
        return projects.convert(self.src, self.target, "Converted", "io.example.hello")

    def test_import_xcode(self):
        project = self.src.with_suffix(".xcodeproj")
        project.mkdir()
        (project / "project.pbxproj").touch()
        (self.src / "Views").mkdir()
        view = self.src / "Views/Another.swift"
        view.write_text("import SwiftUI")
        result = projects.convert(project, self.target, "Converted", "org.example.app")
        self.assertEqual(result["files"], 2)
        self.assertEqual(view.read_bytes(), (self.target / "Sources/Converted/Views/Another.swift").read_bytes())
        self.assertIn("org.example.app", (self.target / "xtool.yml").read_text())
        with self.assertRaises(ValueError):
            self.convert()

    def test_import_refuses_resources(self):
        (self.src / "Assets.xcassets").mkdir()
        with self.assertRaisesRegex(ValueError, "Unsupported resources"):
            self.convert()
        self.assertFalse(self.target.exists())

    def test_import_multiple_mains(self):
        (self.src / "More.swift").write_text("@main struct Second {}")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.convert()

    def test_import_rejects_bad_names(self):
        for name in ("../Foo", "A-B", 'bad"name', ""):
            with self.assertRaises(ValueError):
                projects.convert(self.src, self.target, name, "org.example.app")

    def test_inspect_assertions(self):
        result = inspect(self.ipa, expected_hash=self.report["sha256"].upper(), expected_id="org.example.test")
        self.assertEqual((result["version"], result["minimum_ios"]), ("1.5", "17.0"))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            inspect(self.ipa, expected_hash="0" * 64)
        with self.assertRaisesRegex(ValueError, "identifier"):
            inspect(self.ipa, expected_id="com.example.incorrect")

    def test_collect_real_payload_only(self):
        archive = self.root / "artifact.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.write(self.ipa, "App.ipa")
            z.writestr("SHA256SUMS.txt", self.report["sha256"] + "  App.ipa\n")
            z.writestr("../unwanted", "ignored")
        output = self.root / "App.ipa"
        report = cloud.collect(archive, output, False, "org.example.test")
        self.assertEqual(self.report["sha256"], report["sha256"])
        self.assertFalse((self.root / "unwanted").exists())

    def test_collect_mismatch(self):
        archive = self.root / "artifact.zip"
        with zipfile.ZipFile(archive, "w") as z:
            z.write(self.ipa, "App.ipa")
            z.writestr("SHA256SUMS.txt", "a" * 64 + "  App.ipa\n")
        output = self.root / "App.ipa"
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            cloud.collect(archive, output, False, None)
        self.assertFalse(output.exists())

    def test_signing_cannot_silently_return_unsigned(self):
        with self.assertRaisesRegex(ValueError, "signature metadata"):
            package(self.bundle, self.target.with_suffix(".ipa"), signed=True)
        self.assertFalse(self.target.with_suffix(".ipa").exists())

    @patch.object(ipa, "xtool_path", return_value="xtool")
    @patch.object(ipa.shutil, "which", return_value="swift")
    def test_explicit_xtool_sign(self, *_):
        (self.root / "Package.swift").touch()
        def run(*cmd, **kwargs):
            if "status" in cmd:
                return "Darwin SDK is installed"
            self.assertEqual(cmd[-1], "--sign")
            (self.root / "xtool/Example.app").mkdir(parents=True)
        with patch.object(ipa, "run", side_effect=run):
            self.assertEqual(ipa.swiftpm(self.root, "release", True).name, "Example.app")

    @patch.object(projects.sys, "platform", "linux")
    @patch.object(projects.shutil, "which", return_value="swiftly")
    def test_setup_opt_in(self, _):
        run = Mock(return_value="Swift version 6.4.0 (swift-6.4-RELEASE)")
        opts = SimpleNamespace(sdk_source=self.root, swift_version="6.4.0")
        projects.setup(opts, run, lambda: {"path": "xtool"}, dict)
        run.assert_any_call("swiftly", "install", "6.4.0")
        run.assert_any_call("xtool", "sdk", "install", "--slim", self.root.resolve(), xtool=True)

    def test_workflow_no_overwrite(self):
        destination = Path(cloud.workflow(self.root)["workflow"])
        template = destination.read_text()
        self.assertIn("vvollodinn/ipa-builder@v2.0.0", template)
        with self.assertRaises(FileExistsError):
            cloud.workflow(self.root)

    def test_cloud_match_request(self):
        def api(*args, payload=None):
            if payload:
                self.assertEqual(payload["inputs"]["project"], "App Name.xcodeproj")
                self.assertEqual(payload["ref"], "stable")
                self.request = payload["inputs"]["request"]
                return {}
            return {"workflow_runs": [
                {"id": 40, "display_title": "IPA Builder / other"},
                {"id": 41, "display_title": "IPA Builder / " + self.request}]}
        with patch.object(cloud, "gh", side_effect=api):
            self.assertEqual(cloud.dispatch("me/repo", "stable", "App Name.xcodeproj", "App"), 41)

    def fake_download(self, *args):
        if args[0] == "api":
            return {"status": "completed", "event": "workflow_dispatch", "conclusion": "success",
                    "path": ".github/workflows/ipa-builder.yml", "head_sha": "abc"}
        self.assertIn("download", args)
        folder = Path(args[-1])
        shutil.copyfile(self.ipa, folder / "App.ipa")
        (folder / "SHA256SUMS.txt").write_text(self.report["sha256"] + "  App.ipa\n")

    def resume(self):
        with patch.object(cloud.shutil, "which", return_value="gh"), \
                patch.object(cloud, "gh", side_effect=self.fake_download):
            return cloud.cloud("me/repo", "main", ".", None, self.root / "out.ipa", True, 42)

    def test_status_only_does_not_download(self):
        with patch.object(cloud.shutil, "which", return_value="gh"), \
                patch.object(cloud, "gh", side_effect=self.fake_download) as mock:
            response = cloud.cloud("me/repo", "main", ".", None, self.ipa, False, 42, no_wait=True)
            self.assertEqual(mock.call_count, 1)
            self.assertEqual(response["run_id"], 42)

    def test_client_snippets(self):
        from mcp_server import config
        for client in ["claude", "cursor", "gemini"]:
            args = config(client, self.root, False)["mcpServers"]["ipa-builder"]["args"]
            self.assertNotIn("--allow-build", args)
            self.assertEqual(args[-1], str(self.root.resolve()))
        self.assertIn("--allow-build", config("opencode", self.root, True)["mcp"]["ipa-builder"]["command"])
        self.assertIn("[mcp_servers.ipa-builder]", config("codex", self.root, False))

    def test_cloud_resume(self):
        report = self.resume()
        self.assertEqual(report["commit"], "abc")
        self.assertEqual(report["sha256"], self.report["sha256"])

    def test_cloud_no_clobber_on_mismatch(self):
        self.report["sha256"] = "0" * 64
        output = self.root / "out.ipa"
        output.write_bytes(b"old")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.resume()
        self.assertEqual(output.read_bytes(), b"old")


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK missing")
class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def session(self, allow_build):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        with tempfile.TemporaryDirectory() as work:
            args = [str(ROOT / "ipa.py"), "mcp", "--root", work]
            if allow_build:
                args.append("--allow-build")
            params = StdioServerParameters(command=sys.executable, args=args, env=dict(os.environ))
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    names = {t.name for t in (await session.list_tools()).tools}
                    expected = {"ipa_doctor", "ipa_inspect"}
                    if allow_build:
                        expected.update(["ipa_pack", "ipa_build"])
                    self.assertEqual(names, expected)
                    self.assertFalse((await session.call_tool("ipa_doctor", {})).isError)
                    Path(work, "external").symlink_to(ROOT)
                    result = await session.call_tool("ipa_inspect", {"path": "external/README.md"})
                    self.assertTrue(result.isError)
                    self.assertIn("outside project root", result.content[0].text)
                    if allow_build:
                        result = await session.call_tool("ipa_build", {"filename": "../escape.ipa"})
                        self.assertTrue(result.isError)

    async def test_stdio_read_only(self):
        await self.session(False)

    async def test_stdio_explicit_build(self):
        await self.session(True)
