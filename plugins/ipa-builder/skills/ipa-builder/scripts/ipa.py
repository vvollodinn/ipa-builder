#!/usr/bin/env python3
"""IPA Builder. Local unsigned builds by default. Explicit signing and hosted builds."""
import argparse
import json
import os
import platform
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from xml.parsers.expat import ExpatError

from ios_archive import check_output, digest, inspect, package, require
from projects import bundle_id, convert, setup
from cloud import workflow, cloud, collect

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
RELEASE = "1.27.0"
PIN = {
    "x86_64": "7cab2f13ae19225909b64b3a82db4018f360ce54dd75f59de6865e64ea025ef3",
    "aarch64": "61cc885a6c7bf89850f7a3d16713da3a772afa06a091cf381b94d15bdfb5ce33",
}
LOCAL = Path.home() / ".local/share/ipa-builder" / RELEASE / "xtool"


def run(*cmd, cwd=None, capture=False, xtool=False):
    env = os.environ.copy()
    if xtool and platform.system() == "Linux":
        env.setdefault("APPIMAGE_EXTRACT_AND_RUN", "1")
    proc = subprocess.run(cmd, check=True, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE if capture else sys.stderr, text=True)
    return proc.stdout


def xtool_path():
    if LOCAL.is_file() and platform.system() == "Linux":
        require(not LOCAL.is_symlink() and digest(LOCAL) == PIN.get(platform.machine()),
                "Unexpected xtool checksum. Check the IPA Builder installation")
        return str(LOCAL)
    return shutil.which("xtool")


def install():
    arch = platform.machine()
    require(platform.system() == "Linux" and arch in PIN, "Requires Linux x86_64 or aarch64")
    if not LOCAL.exists():
        url = f"https://github.com/xtool-org/xtool/releases/download/{RELEASE}/xtool-{arch}.AppImage"
        LOCAL.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=LOCAL.parent) as tmp:
            image = Path(tmp) / "xtool"
            with urllib.request.urlopen(url, timeout=90) as response, image.open("wb") as f:
                shutil.copyfileobj(response, f)
            require(digest(image) == PIN[arch], "xtool SHA-256 mismatch")
            image.chmod(0o755)
            os.link(image, LOCAL)
    require(not LOCAL.is_symlink() and digest(LOCAL) == PIN[arch], "Invalid local xtool")
    return {"path": str(LOCAL), "version": run(LOCAL, "--version", capture=True, xtool=True).strip()}


def llvm(name):
    for suffix in [""] + [f"-{version}" for version in range(23, 14, -1)]:
        path = shutil.which(name + suffix)
        if path:
            return path
    return None


def doctor():
    tools = {"host": f"{platform.system()} {platform.machine()}",
             "python": platform.python_version(), "xtool": xtool_path(),
             "swift": shutil.which("swift"), "xcodebuild": shutil.which("xcodebuild"),
             "clang": llvm("clang"), "ld64.lld": llvm("ld64.lld")}
    checks = {"swift_version": [tools["swift"], "--version"],
              "xtool_version": [tools["xtool"], "--version"],
              "darwin_sdk": [tools["xtool"], "sdk", "status"],
              "iphoneos_sdk": [shutil.which("xcrun"), "--sdk", "iphoneos", "--show-sdk-path"]}
    for key, cmd in checks.items():
        tools[key] = None
        if cmd[0]:
            try:
                tools[key] = run(*cmd, capture=True, xtool=key in
                                 ("xtool_version", "darwin_sdk")).strip()
            except (subprocess.CalledProcessError, OSError) as exc:
                tools[key + "_error"] = str(exc)
    tools["swiftly"] = shutil.which("swiftly")
    tools["gh"] = shutil.which("gh")
    darwin_sdk = "Darwin SDK is installed" in (tools["darwin_sdk"] or "")
    mac = platform.system() == "Darwin"
    tools["available"] = {
        "demo": bool(tools["clang"] and tools["ld64.lld"]),
        "xcode": bool(mac and tools["iphoneos_sdk"] and tools["xcodebuild"]),
        "swiftpm": bool(tools["swift_version"] and tools["xtool_version"] and
                        (tools["iphoneos_sdk"] if mac else darwin_sdk)),
        "pack": True, "inspect": True,
    }
    return tools


def tap(tmp):
    """Build only our small standalone UIKit sample using LLVM on Linux."""
    clang, linker = llvm("clang"), llvm("ld64.lld")
    require(clang and linker, "Install LLVM clang and lld (ld64.lld), tested with 19")
    source = EXAMPLES / "Tap"
    app = tmp / "Tap.app"
    app.mkdir()
    obj = tmp / "Tap.o"
    run(clang, "-target", "arm64-apple-ios15.0", "-Oz", "-Wall",
        "-c", source / "Tap.m", "-o", obj)
    run(linker, "-arch", "arm64", "-platform_version", "ios", "15.0", "15.0",
        "-no_adhoc_codesign", "-o", app / "Tap", obj, *sorted(source.glob("*.tbd")))
    icons = []
    for path in sorted(source.glob("TapIcon*.png")):
        shutil.copyfile(path, app / path.name)
        icons.append(path.stem)
    info = dict(CFBundleIdentifier="org.example.ipabuilder.tap", CFBundleName="Tap",
                CFBundleDisplayName="Tap", CFBundleExecutable="Tap", CFBundleVersion="1",
                CFBundleShortVersionString="1.0", CFBundlePackageType="APPL",
                CFBundleInfoDictionaryVersion="6.0", CFBundleDevelopmentRegion="en",
                CFBundleSupportedPlatforms=["iPhoneOS"], MinimumOSVersion="15.0",
                LSRequiresIPhoneOS=True, UIDeviceFamily=[1], UILaunchScreen={},
                UIRequiredDeviceCapabilities=["arm64"], CFBundleIconFiles=icons,
                UISupportedInterfaceOrientations=["UIInterfaceOrientationPortrait"])
    (app / "Info.plist").write_bytes(plistlib.dumps(info))
    return app


def artifact(folder, before):
    apps = [p for p in folder.glob("*.app") if not p.is_symlink() and p.is_dir()
            and before.get(p) != stamp(p)]
    require(len(apps) == 1, f"Expected one fresh .app in {folder}, found {len(apps)}")
    return apps[0]


def stamp(path):
    st = path.stat()
    return st.st_ino, st.st_mtime_ns, st.st_ctime_ns


def swiftpm(project, config, sign=False):
    require((project / "Package.swift").is_file(), "Expected a SwiftPM project with Package.swift")
    tool = xtool_path()
    require(tool, "xtool missing. On Linux run install-xtool first")
    require(shutil.which("swift"), "Swift missing. Install Swift from https://swift.org/install/")
    if platform.system() == "Linux":
        status = run(tool, "sdk", "status", capture=True, xtool=True)
        require("Darwin SDK is installed" in status,
                "Darwin SDK missing. Run sdk /path/to/Xcode.xip with your licensed SDK")
    folder = project / "xtool"
    require(not folder.is_symlink(), "Refusing a symlinked xtool output directory")
    before = {p: stamp(p) for p in folder.glob("*.app")}
    run(tool, "dev", "build", "--configuration", config, *(["--sign"] if sign else []),
        cwd=project, xtool=True)
    return artifact(folder, before)


def xcode(project, scheme, config, tmp):
    require(project.is_dir() and project.suffix in (".xcodeproj", ".xcworkspace"),
            "Provide an .xcodeproj or .xcworkspace")
    require(scheme, "Specify --scheme NAME for Xcode")
    require(platform.system() == "Darwin" and shutil.which("xcodebuild"),
            "Xcode project builds require macOS and Xcode. Use SwiftPM + xtool on Linux")
    kind = "-workspace" if project.suffix == ".xcworkspace" else "-project"
    products = tmp / "products"
    run("xcodebuild", kind, project, "-scheme", scheme, "-configuration", config.title(),
        "-destination", "generic/platform=iOS", "-sdk", "iphoneos",
        "-derivedDataPath", tmp / "derived", f"CONFIGURATION_BUILD_DIR={products}",
        "CODE_SIGNING_ALLOWED=NO", "CODE_SIGNING_REQUIRED=NO", "build", cwd=project.parent)
    return artifact(products, {})


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="IPA Builder 2.0.0")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("doctor", help="Report available tools and SDKs as JSON")
    sub.add_parser("install-xtool", help="Download and verify the pinned Linux AppImage")
    bootstrap = sub.add_parser("setup", help="Linux: install pinned xtool and optionally Swift and SDK")
    bootstrap.add_argument("--swift-version", help="Install a stable Swift version with Swiftly")
    bootstrap.add_argument("--sdk-source", type=Path, help="Local authorized Xcode.xip or .xtoolsdk")
    importer = sub.add_parser("convert", help="Copy a simple SwiftUI source tree to a new SwiftPM app")
    importer.add_argument("path", type=Path, help="Swift file, folder or .xcodeproj")
    importer.add_argument("destination", type=Path)
    importer.add_argument("--name", required=True)
    importer.add_argument("--bundle-id", required=True)
    importer.add_argument("--sources", type=Path, help="Source folder for the Xcode app target")
    sub.add_parser("workflow", help="Install the Actions workflow in a local repository").add_argument(
        "path", type=Path, nargs="?", default=Path.cwd())
    artifact_zip = sub.add_parser("collect", help="Verify and unpack an Actions artifact ZIP")
    artifact_zip.add_argument("path", type=Path)
    artifact_zip.add_argument("--expect-id")
    remote = sub.add_parser("cloud", help="Run a committed project on GitHub macOS using gh")
    remote.add_argument("project", nargs="?", default=".", help="Path inside the remote repository")
    remote.add_argument("--repo", required=True, help="OWNER/REPO")
    remote.add_argument("--ref", default="main")
    remote.add_argument("--scheme")
    remote.add_argument("--run-id", type=int, help="Resume a dispatched run without starting a new one")
    remote.add_argument("--expect-id")
    remote.add_argument("--no-wait", action="store_true", help="Print run ID and status without downloading")
    mcp = sub.add_parser("mcp", help="Start a local stdio MCP server (optional dependency)")
    mcp.add_argument("--root", required=True, type=Path)
    mcp.add_argument("--allow-build", action="store_true", help="Allow local trusted project builds and packing")
    snippet = sub.add_parser("mcp-config", help="Print configuration without editing agent settings")
    snippet.add_argument("client", choices=["cursor", "claude", "codex", "gemini", "opencode"])
    snippet.add_argument("--root", required=True, type=Path)
    snippet.add_argument("--allow-build", action="store_true")
    sdk = sub.add_parser("sdk", help="Install a slim xtool SDK from your Xcode.xip")
    sdk.add_argument("path", type=Path)
    init = sub.add_parser("init", help="Copy SwiftUI sample to a new directory")
    init.add_argument("path", type=Path)
    init.add_argument("--bundle-id", default="org.example.pulse")
    verify = sub.add_parser("inspect", help="Check an IPA without extracting it")
    verify.add_argument("path", type=Path)
    verify.add_argument("--sha256")
    verify.add_argument("--expect-id")
    build = sub.add_parser("build", help="Compile SwiftPM or Xcode and package an IPA")
    build.add_argument("path", type=Path, nargs="?", default=Path.cwd())
    build.add_argument("--scheme")
    build.add_argument("--sign", action="store_true",
                       help="Explicitly request xtool device signing with existing local credentials")
    build.add_argument("-c", "--configuration", choices=["debug", "release"], default="release")
    pack = sub.add_parser("pack", help="Package an existing iPhoneOS .app")
    pack.add_argument("path", type=Path)
    demo = sub.add_parser("demo", help="Compile the bundled Tap example with clang + ld64.lld")
    for p in [build, pack, demo, remote, artifact_zip]:
        p.add_argument("-o", "--output", type=Path, help="Default: dist/<app>.ipa")
        p.add_argument("--force", action="store_true", help="Replace the IPA after validation")
    args = parser.parse_args()
    action = args.action
    if action == "mcp-config":
        from mcp_server import config
        return config(args.client, args.root, args.allow_build)
    if action == "mcp":
        from mcp_server import server
        server(args.root, args.allow_build).run(transport="stdio")
        return None
    if action == "convert":
        return convert(args.path, args.destination, args.name, args.bundle_id, args.sources)
    if action == "setup":
        return setup(args, run, install, doctor)
    if action == "workflow":
        return workflow(args.path)
    if action == "collect":
        return collect(args.path, args.output or Path("dist/App.ipa"), args.force, args.expect_id)
    if action == "cloud":
        return cloud(args.repo, args.ref, args.project, args.scheme,
                     args.output or Path("dist/App.ipa"), args.force, args.run_id, args.expect_id, args.no_wait)
    if action == "doctor":
        return doctor()
    if action == "install-xtool":
        return install()
    if action == "sdk":
        tool = xtool_path()
        require(tool and shutil.which("swift"), "Install xtool and Swift first")
        require(args.path.exists(), "SDK source missing")
        run(tool, "sdk", "install", "--slim", args.path.resolve(), xtool=True)
        return {"sdk": run(tool, "sdk", "status", xtool=True, capture=True).strip()}
    if action == "init":
        bundle_id(args.bundle_id)
        shutil.copytree(EXAMPLES / "Pulse", args.path, ignore=shutil.ignore_patterns(
            ".build", "xtool", ".swiftpm", "dist"))
        (args.path / "xtool.yml").write_text(f"version: 1\nbundleID: {args.bundle_id}\n")
        return {"project": str(args.path.resolve())}
    if action == "inspect":
        return inspect(args.path, expected_hash=args.sha256, expected_id=args.expect_id)
    if args.output:
        check_output(args.output, args.force)
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        if action == "demo":
            app = tap(tmp)
        elif action == "pack":
            app = args.path
        elif args.path.suffix in (".xcodeproj", ".xcworkspace"):
            require(not args.sign, "--sign is available only for xtool SwiftPM builds")
            app = xcode(args.path.resolve(), args.scheme, args.configuration, tmp)
        else:
            require(not args.scheme, "Pass the .xcodeproj or .xcworkspace path with --scheme")
            app = swiftpm(args.path.resolve(), args.configuration, args.sign)
        return package(app, args.output or Path("dist") / (app.stem + ".ipa"), args.force,
                       signed=action == "build" and args.sign)


if __name__ == "__main__":
    try:
        result = cli()
        if result is not None:
            print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, OSError, subprocess.SubprocessError, zipfile.BadZipFile,
            struct.error, plistlib.InvalidFileException, ExpatError, RuntimeError, EOFError) as error:
        sys.exit(f"ipa-builder: {error}")
