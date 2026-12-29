"""Conservative structural checks for modern iPhone device archives."""
import hashlib
import os
import plistlib
import shutil
import stat
import struct
import tempfile
import zipfile
import unicodedata
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def device_binary(stream, size):
    """Check the main Mach-O header and load commands, including fat arm64."""
    start = 0
    magic = stream.read(4)
    if magic in (b'\xca\xfe\xba\xbe', b'\xca\xfe\xba\xbf'):
        wide = magic[-1] == 191
        count, = struct.unpack(">I", stream.read(4))
        require(0 < count <= 64, "Invalid fat header")
        for _ in range(count):
            cpu, _, pos, length, *_ = struct.unpack(
                ">IIQQII" if wide else ">IIIII", stream.read(32 if wide else 20))
            if cpu == 0x0100000C:
                require(pos + length <= size, "Truncated ARM64 slice")
                start, size = pos, length
                break
        else:
            raise ValueError("No ARM64 slice")
    stream.seek(start)
    magic, cpu, _, kind, count, total, _, _ = struct.unpack("<8I", stream.read(32))
    require((magic, cpu, kind) == (0xfeedfacf, 0x0100000c, 2),
            "Expected an ARM64 Mach-O executable")
    require(0 < count <= 8192 and total <= min(8 << 20, size - 32),
            "Invalid load command table")
    commands = stream.read(total)
    offset = 0
    platforms = []
    main = signature = False
    for _ in range(count):
        cmd, length = struct.unpack_from("<II", commands, offset)
        require(length >= 8 and offset + length <= total, "Invalid load command")
        if cmd == 0x32:  # LC_BUILD_VERSION
            require(length >= 24, "Invalid build version")
            platforms.append(struct.unpack_from("<I", commands, offset + 8)[0])
        elif cmd == 0x25:  # LC_VERSION_MIN_IPHONEOS, pre-ARM64 simulator
            platforms.append(2)
        elif cmd == 0x80000028:  # LC_MAIN
            main = length >= 24
        elif cmd == 0x1d:
            signature = True
        offset += length
    require(offset == total and main, "Missing entry point or invalid Mach-O table")
    require(platforms == [2], "Expected iOS device platform, not simulator or macOS")
    return signature


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect(path, *, expected_hash=None, expected_id=None, signed=False):
    with zipfile.ZipFile(path) as z:
        seen, roots = set(), set()
        size = 0
        for item in z.infolist():
            name = unicodedata.normalize("NFC", item.orig_filename.removesuffix("/"))
            parts = name.split("/")
            require(not ({"", ".", ".."} & set(parts)) and "\\" not in name
                    and "\0" not in name and not stat.S_ISLNK(item.external_attr >> 16),
                    "Unsafe ZIP entry")
            require(len(seen) < 100000, "Too many ZIP entries")
            require(name.casefold() not in seen, "Duplicate ZIP path")
            seen.add(name.casefold())
            size += item.file_size
            require(size <= 4 << 30 and not item.flag_bits & 1,
                    "Archive encrypted or over 4 GiB expanded")
            if len(parts) >= 2 and parts[0] == "Payload" and parts[1].endswith(".app"):
                roots.add(parts[1])
        require(len(roots) == 1, "Expected exactly one Payload/*.app")
        root = "Payload/" + roots.pop() + "/"
        plist = z.getinfo(root + "Info.plist")
        require(plist.file_size <= 4 << 20, "Oversize Info.plist")
        info = plistlib.loads(z.read(plist))
        require(isinstance(info, dict), "Invalid Info.plist")
        exe = info.get("CFBundleExecutable")
        bundle = info.get("CFBundleIdentifier")
        require(isinstance(exe, str) and exe and "/" not in exe and
                isinstance(bundle, str) and bundle, "Missing executable or bundle identifier")
        require(info.get("CFBundlePackageType", "APPL") == "APPL" and
                info.get("CFBundleSupportedPlatforms", ["iPhoneOS"]) == ["iPhoneOS"],
                "Info.plist is not for an iOS device app")
        binary = z.getinfo(root + exe)
        require((binary.external_attr >> 16) & 0o111, "Missing executable permission")
        require(binary.file_size <= 512 << 20, "Main executable exceeds 512 MiB")
        with z.open(binary) as f:
            signature = device_binary(f, binary.file_size)
        profile = root + "embedded.mobileprovision" in z.namelist()
        if signed:
            require(signature and profile, "Expected signature metadata and a provisioning profile")
        if expected_id:
            require(bundle == expected_id, f"Unexpected bundle identifier: {bundle}")
        require(z.testzip() is None, "ZIP checksum failed")
        actual_hash = digest(path)
        if expected_hash is not None:
            require(actual_hash == expected_hash.lower(), "IPA SHA-256 mismatch")
        return {"path": str(path.resolve()), "bytes": path.stat().st_size,
                "version": info.get("CFBundleShortVersionString"),
                "build_number": info.get("CFBundleVersion"),
                "minimum_ios": info.get("MinimumOSVersion"), "bundle_id": bundle, "executable": exe,
                "target": "arm64-apple-ios", "signature_command_present": signature,
                "profile_present": profile,
                "signing_verified": False, "sha256": actual_hash}


def check_output(output, force):
    require(output.suffix == ".ipa", "Output filename must end in .ipa")
    require(not output.is_symlink(), "Refusing symlink output")
    if not force and output.exists():
        raise FileExistsError(f"{output} exists, use --force to replace it")


def package(app, output, force=False, *, signed=False):
    require(app.suffix == ".app" and app.is_dir() and not app.is_symlink(),
            "Provide an existing .app directory")
    check_output(output, force)
    require(app.resolve() not in output.resolve().parents, "Output inside .app")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "staged.ipa"
        with zipfile.ZipFile(staged, "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(app.rglob("*")):
                require(not path.is_symlink() and (path.is_dir() or path.is_file()),
                        f"Symlink or special file in app: {path}")
                z.write(path, "Payload/" + path.relative_to(app.parent).as_posix())
        return publish(staged, output, force, signed=signed)


def publish(staged, output, force=False, **checks):
    """Validate a temporary file on the destination volume before publishing."""
    check_output(output, force)
    result = inspect(staged, **checks)
    if force:
        os.replace(staged, output)
    else:
        try:
            os.link(staged, output)
        except FileExistsError:
            raise
        except OSError:
            with staged.open("rb") as src, output.open("xb") as dest:
                try:
                    shutil.copyfileobj(src, dest)
                except BaseException:
                    output.unlink()
                    raise
    result["path"] = str(output.resolve())
    return result
