"""Conservative source-only import and local toolchain configuration."""
import re
import shutil
import sys
import tempfile
from pathlib import Path

from ios_archive import require


def bundle_id(value):
    require(re.fullmatch(r"[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", value),
            "Use a reverse-DNS bundle identifier")
    return value


def convert(source, dest, name, identifier, sources=None):
    """Import one source folder. Do not interpret arbitrary project build settings."""
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name), "Use a simple Swift target name")
    bundle_id(identifier)
    require(not dest.exists() and not dest.is_symlink(), "Choose a new destination")
    require(source.exists(), "Source does not exist")
    is_project = source.suffix == ".xcodeproj"
    if is_project:
        require((source / "project.pbxproj").is_file(), "Expected an Xcode project")
        source = sources or source.parent / source.stem
        require(source.is_dir(), "Specify --sources with the app's Swift source folder")
    else:
        require(not sources, "--sources is for .xcodeproj inputs only")
    require(not source.is_symlink(), "Refusing a symlinked source")
    require(source.resolve() not in dest.resolve().parents, "Destination must be outside source")
    files = []
    skipped = []
    seen = set()
    entries = 0
    for path in sorted(source.rglob("*")) if source.is_dir() else [source]:
        rel = path.relative_to(source) if source.is_dir() else Path(path.name)
        if any(part.startswith(".") for part in rel.parts):
            continue
        require(not path.is_symlink(), f"Symlink in source: {rel}")
        if path.is_dir() and not path.suffix:
            continue
        if not path.is_file() or path.suffix != ".swift" or path.name == "Package.swift":
            skipped.append(str(rel))
            continue
        require(path.name.casefold() not in seen, f"Duplicate Swift filename: {rel}")
        seen.add(path.name.casefold())
        text = path.read_text(encoding="utf-8-sig")
        entries += len(re.findall(r"(?m)^\s*@main\b", text))
        require(not re.search(r"(?m)^\s*(?:@testable\s+)?import\s+(XCTest|Testing)\b", text),
                f"Test code in app source: {rel}")
        files.append((path, rel))
    require(not skipped, "Unsupported resources or project files: " + ", ".join(skipped[:5])
            + ". Use Xcode or pass a Swift-only folder")
    require(entries == 1, f"Expected exactly one @main declaration, found {entries}")
    package = f'''// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "{name}",
    platforms: [.iOS(.v17)],
    products: [.library(name: "{name}", targets: ["{name}"])],
    targets: [.target(name: "{name}")]
)
'''
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        folder = Path(tmp) / "project"
        for path, rel in files:
            target = folder / "Sources" / name / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        (folder / "Package.swift").write_text(package, encoding="utf-8")
        (folder / "xtool.yml").write_text(f"version: 1\nbundleID: {identifier}\n")
        folder.rename(dest)
    return {"project": str(dest.resolve()), "files": len(files), "bundle_id": identifier,
            "review": "iOS 17 Swift sources only. Check dependencies, entitlements and build settings."}


def setup(args, run, install, doctor):
    require(sys.platform.startswith("linux"), "Linux setup only. Use Xcode on macOS")
    if args.sdk_source:
        require(args.sdk_source.exists(), "SDK source missing")
    if args.swift_version:
        require(re.fullmatch(r"\d+\.\d+(?:\.\d+)?", args.swift_version), "Use a stable Swift version")
        require(shutil.which("swiftly"), "Install Swiftly from https://swift.org/install/linux/")
        run("swiftly", "install", args.swift_version)
        active = run("swift", "--version", capture=True)
        require(re.search(r"Swift version " + re.escape(args.swift_version) + r"(?:\s|\.|$)", active),
                "Swift installed. Select it with swiftly use " + args.swift_version + " and rerun setup")
    tool = install()["path"]
    if args.sdk_source:
        require(shutil.which("swift"), "Install Swift first")
        run(tool, "sdk", "install", "--slim", args.sdk_source.resolve(), xtool=True)
    return doctor()
