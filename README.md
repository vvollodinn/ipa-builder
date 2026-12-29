![IPA Builder — build and inspect iOS archives with a coding agent](docs/banner.svg)

<p align="center">
  <a href="README.ru.md">Русский</a> ·
  <a href="#install-from-github">Install</a> ·
  <a href="#build-an-ipa">Build an IPA</a> ·
  <a href="CHANGELOG.md">Releases</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-91edd0?style=flat-square"></a>
  <a href="https://www.python.org/"><img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-82baff?style=flat-square"></a>
  <a href="https://github.com/xtool-org/xtool/releases/tag/1.27.0"><img alt="xtool 1.27.0" src="https://img.shields.io/badge/xtool-1.27.0-afa2ff?style=flat-square"></a>
  <a href="plugins/ipa-builder/skills/ipa-builder/SKILL.md"><img alt="Agent Skills" src="https://img.shields.io/badge/Agent_Skills-SKILL.md-e2d9ff?style=flat-square"></a>
</p>

**IPA Builder** gives Codex, Claude Code and terminal-based agents the same commands to build iPhone device apps, package an existing `.app`, and inspect a resulting `.ipa`. It prints a JSON report with the output path, bundle ID, architecture and SHA-256 digest.

> [!IMPORTANT]
> **Unsigned by default.** A device build needs a compatible toolchain. SwiftUI on Linux needs Swift, [xtool](https://github.com/xtool-org/xtool) and an authorized Darwin SDK. Installing on a stock iPhone requires valid signing and provisioning.

**[Hosted macOS builds](docs/CLOUD.md)** · **[MCP configuration](docs/MCP.md)** · **[Native iOS checks](https://github.com/vvollodinn/ipa-builder/actions/workflows/native.yml)**

## Install from GitHub

[![CI](https://github.com/vvollodinn/ipa-builder/actions/workflows/ci.yml/badge.svg)](https://github.com/vvollodinn/ipa-builder/actions/workflows/ci.yml) · [v2.0.0](https://github.com/vvollodinn/ipa-builder/releases/latest)

**Codex CLI**

```bash
codex plugin marketplace add vvollodinn/ipa-builder
codex plugin add ipa-builder@ipa-tools
```

**Claude Code**

```bash
claude plugin marketplace add vvollodinn/ipa-builder
claude plugin install ipa-builder@ipa-tools
```

## Install from a local folder

As an alternative to the GitHub commands, download and extract the source ZIP with hidden directories intact, or clone this repository. Open a terminal in the folder containing `ipa.py`. Use Python 3.9+ on Linux or macOS, or Linux under WSL2. The core CLI has no pip dependencies. The optional MCP server uses a separate SDK.

| Client | Register the local marketplace | Install the plugin |
| --- | --- | --- |
| Codex CLI | `codex plugin marketplace add "$PWD"` | `codex plugin add ipa-builder@ipa-tools` |
| Claude Code | `claude plugin marketplace add "$PWD"` | `claude plugin install ipa-builder@ipa-tools` |

Keep the source folder and start a fresh agent session in your app directory. In Claude Code, use `/ipa-builder:ipa-builder`. In Codex, select `ipa-builder` or ask in plain language.

> Use IPA Builder to check my environment, build the SwiftPM app in this folder and save it to dist/App.ipa. Tell me the target and SHA-256. If anything is missing, tell me which requirement blocked the build.

**Other agents** can use the entire [standalone skill folder](plugins/ipa-builder/skills/ipa-builder) or invoke `python3 /path/to/ipa.py` from a shell. The agent must have permission to run local commands.

## Build on GitHub without a local Mac

Run from the IPA Builder checkout with an authenticated GitHub CLI. You need write access to your application repository. The first command creates one workflow file. Review it and commit it on the default branch before running the second command.

```bash
python3 ipa.py workflow /path/to/app-repo
# After publishing that workflow and the app sources to your repo:
python3 ipa.py cloud App.xcodeproj --scheme App --repo OWNER/REPO -o dist/App.ipa
```

For SwiftPM, pass the directory containing Package.swift and omit the scheme. Use `--ref` to select a remote branch. The command builds the **committed** version on a GitHub Mac. It checks the device binary and checksum before saving the IPA. A job may consume billable minutes. Public repository artifacts may be visible to others. See the [walkthrough](docs/CLOUD.md) for private repositories, repeated downloads and direct use as a GitHub Action.

| Task | Command after `python3 ipa.py` |
| --- | --- |
| Start a remote SwiftPM build and return the run ID | `cloud . --repo OWNER/REPO --no-wait` |
| Resume a build or download after closing the terminal | `cloud --repo OWNER/REPO --run-id 12345` |
| Verify an Actions ZIP you downloaded separately | `collect unsigned-ipa.zip --expect-id com.example.app` |
| Create a local MCP client snippet | `mcp-config cursor --root /path/to/app` |

## Build an IPA

Choose one route based on your input. Run `python3 ipa.py doctor` to see which tools and SDKs are available.

| Input | Requirements | Command |
| --- | --- | --- |
| Existing IPA | Python | `python3 ipa.py inspect App.ipa` |
| Device app bundle | Python | `python3 ipa.py pack App.app -o dist/App.ipa` |
| SwiftPM application | Swift, xtool and Darwin SDK on Linux | `python3 ipa.py build Pulse` |
| Xcode project | macOS, Xcode and a shared scheme | `python3 ipa.py build App.xcodeproj --scheme App` |
| Xcode workspace | macOS, Xcode and a shared scheme | `python3 ipa.py build App.xcworkspace --scheme App` |
| Built-in Tap demo | Linux, clang and ld64.lld | `python3 ipa.py demo` |

By default, builds use Release configuration and write to `dist/<app>.ipa` in the current directory. Use `-c debug` for debugging. Use `--force` to replace an existing IPA after validation. Run builds only on trusted projects. Package manifests, plugins and build phases can execute code.

### Try it without an Apple SDK

With LLVM clang and lld installed on Linux, build the included [Tap counter](plugins/ipa-builder/skills/ipa-builder/examples/Tap) for iOS 15+.

```bash
python3 ipa.py demo -o dist/Tap.ipa
python3 ipa.py inspect dist/Tap.ipa
```

Tap uses a small set of handwritten Objective-C declarations and linker symbol lists for this one example. Its successful compilation does not establish that SwiftUI is configured.

### SwiftUI on Linux with xtool

Follow [xtool's versioned setup guide](https://github.com/xtool-org/xtool/blob/1.27.0/Documentation/xtool.docc/Installation-Linux.md) for the matching Swift and Xcode versions. Install [Swift](https://swift.org/install/linux/) and obtain the [Xcode archive from Apple](https://developer.apple.com/download/all/?q=Xcode) under applicable license terms. Skip the first two commands if your tools and SDK are already configured.

```bash
python3 ipa.py install-xtool
python3 ipa.py sdk "/path/to/Xcode.xip"
python3 ipa.py doctor
python3 ipa.py init Pulse --bundle-id org.example.pulse
python3 ipa.py build Pulse -o dist/Pulse.ipa
python3 ipa.py inspect dist/Pulse.ipa
```

`install-xtool` downloads the pinned upstream AppImage for x86_64 or aarch64 and verifies its SHA-256. The copy in `~/.local/share/ipa-builder/1.27.0/` takes priority over PATH. The SDK command modifies xtool's local SDK installation. It runs `xtool sdk install --slim`.

For an existing app, use a SwiftPM library product containing the app entry point and configure `xtool.yml`. See [Pulse](plugins/ipa-builder/skills/ipa-builder/examples/Pulse) and [upstream examples](https://github.com/xtool-org/xtool/tree/1.27.0/Examples). The builder invokes `xtool dev build`, identifies the fresh app bundle in `xtool/` and packages it locally.

### Import SwiftUI sources

```bash
python3 ipa.py convert App.xcodeproj MyPackage --sources App --name MyApp --bundle-id com.example.myapp
python3 ipa.py build MyPackage
```

The importer also accepts one Swift file or folder directly, without `--sources`. It copies a Swift-only app with one `@main` to a new iOS 17 package. It does not interpret Xcode targets, package dependencies, asset catalogs, entitlements or custom build phases. For a full Xcode project, use the Xcode or hosted route. The importer refuses unsupported files in the chosen source tree.

### Setup, signing and MCP

- On Linux with [Swiftly](https://www.swift.org/install/linux/) already initialized, `python3 ipa.py setup --swift-version 6.4.0 --sdk-source /path/to/Xcode.xip` requests a verified Swift install, installs xtool and imports your SDK. The version and SDK arguments are optional. If a different Swift is active, select the requested toolchain with Swiftly. Never redistribute SDK files.
- For a trusted local project only, `python3 ipa.py build MyPackage --sign` asks xtool to sign with an existing Apple developer login. This may contact Apple and change provisioning state. If xtool needs additional interaction, finish setup directly with xtool. The builder requires signature metadata and a profile before saving the result. Cloud and MCP builds remain unsigned.
- [Connect MCP](docs/MCP.md) to Cursor, Gemini CLI, OpenCode, Codex or Claude Code. The server exposes diagnostics and inspection by default. Enable builds explicitly for trusted folders.

## What the report tells you

To verify a known result, use `python3 ipa.py inspect App.ipa --expect-id com.example.app --sha256 HASH`. The inspector checks ZIP entries and CRC, a single Payload app, Info.plist, executable permissions and the main Mach-O ARM64 iOS device header. It rejects symlinks, duplicate paths and archives over 4 GiB expanded. Limits include 100,000 entries and a 512 MiB main executable. It does not evaluate nested libraries, device compatibility or App Store eligibility.

`signature_command_present` and `profile_present` report metadata. An existing app can contain ad hoc or other signatures. `signing_verified: false` means the signature was never validated. The tool does not collect Apple credentials. Only the local SwiftPM option `--sign` requests developer signing.

**Test coverage for 2.0.0.** Linux CI builds the native Tap example and exercises the MCP server over stdio. The [native workflow](.github/workflows/native.yml) builds the same Pulse SwiftUI sources through SwiftPM and an Xcode fixture. [Both paths produced ARM64 device archives](https://github.com/vvollodinn/ipa-builder/actions/runs/52532279597) on macOS. Device launch, signing with Apple credentials and Linux builds with a licensed SDK require independent verification.

## Credits and license

The SwiftPM build route depends on **[xtool](https://github.com/xtool-org/xtool)** by [Kabir Oberai](https://github.com/kabiroberai) and the xtool contributors. They provide the cross-platform build tools and Darwin SDK support. IPA Builder adds agent integrations, build orchestration, packaging and inspection. This is an independent project. See [third-party credits](THIRD_PARTY.md) and the [MIT license](LICENSE).
