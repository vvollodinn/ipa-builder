---
name: ipa-builder
description: Build, package or inspect iPhone .ipa archives with SwiftPM, xtool, Xcode or GitHub Actions. Import simple SwiftUI sources, diagnose toolchains and export a device app. Use for requests like собери IPA or проверь IPA.
---

Use the absolute path of this skill's `scripts/ipa.py` as `$SCRIPT`. Run from the user's directory with Python 3.9+. Do not modify the installed plugin. Build only trusted projects. Swift manifests, plugins and Xcode build phases can run code.

## Select the input

Start with `python3 "$SCRIPT" doctor`. Inspect the project files. Use the available route that matches the user's request.

- **Existing IPA** — `python3 "$SCRIPT" inspect App.ipa`. To compare known values, append `--expect-id org.example.app --sha256 HASH`.
- **Existing device .app** — `python3 "$SCRIPT" pack App.app -o dist/App.ipa`. Preserves signature files. Neither packing nor inspection needs a compiler.
- **SwiftPM** — `python3 "$SCRIPT" build MyApp -o dist/App.ipa`. Expect Package.swift with an app library product and preferably xtool.yml. To start a new SwiftUI app, use `init MyApp --bundle-id org.example.myapp` and edit MyApp/Sources/Pulse/Pulse.swift.
- **Swift sources** — `python3 "$SCRIPT" convert Sources/App MyPackage --name MyApp --bundle-id org.example.myapp`, then build MyPackage. This creates a separate iOS 17 package from Swift-only sources. Check resources, dependencies, entitlements and deployment requirements. Do not silently drop unsupported files.
- **Xcode on macOS** — `python3 "$SCRIPT" build App.xcodeproj --scheme App -o dist/App.ipa` or use an .xcworkspace.
- **Demo only** — `python3 "$SCRIPT" demo -o dist/Tap.ipa` uses clang and ld64.lld on Linux for the bundled Objective-C counter. Never present it as a build of the user's project.

## When the SDK is missing

Local Linux SwiftUI builds need Swift, xtool and a compatible licensed Darwin SDK. For requested setup, `setup` installs the pinned Linux xtool AppImage with checksum verification. Add `--swift-version 6.4.0` to install Swift through existing Swiftly, or `--sdk-source /path/to/Xcode.xip` to change the local SDK. Do not request private credentials in chat.

For an authorized hosted build, use `workflow /path/to/repo` to write the workflow once. It must be committed to the default branch and present on the selected ref. The command does not push code. Run `cloud App.xcodeproj --scheme App --repo OWNER/REPO --ref main -o dist/App.ipa` or pass a SwiftPM directory without --scheme. It builds the remote commit, not local edits. Public repo artifacts may be accessible to others. Hosted runs may consume paid minutes. Never choose a different repository or submit source without authorization. Use `--no-wait` for a status report or `cloud --repo OWNER/REPO --run-id ID` to resume. If the artifact redirect is blocked, use the authorized GitHub connector to download unsigned-ipa and run `collect unsigned-ipa.zip`. A job ID alone is not a successful build.

## Reporting and signing

Builds are unsigned by default. Only for explicit local signing requests with preconfigured xtool credentials, use `build MyApp --sign`. This contacts Apple and may change provisioning state. Never request a password, token, certificate or private key in chat. Do not approve revocation of any certificate.

On success report the exact returned path, bundle identifier, target, SHA-256, signing status and run link if available. Signature metadata does not prove validity, launch or App Store eligibility. On failure report the blocker. Never present stale output as a successful result. Specify a new output name unless replacement was requested.
