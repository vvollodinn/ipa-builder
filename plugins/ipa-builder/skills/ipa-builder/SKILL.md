---
name: ipa-builder
description: Build an iOS device .ipa from SwiftPM with xtool or from an Xcode project on macOS, package an existing .app, or inspect a .ipa. Use for requests like собери IPA, проверь IPA or export an iPhone archive.
---

Use Python 3.9+ and the absolute path to `scripts/ipa.py` next to this SKILL.md.

## Workflow

Run commands in the user's working directory. Resolve `SCRIPT` to the absolute path of this skill's `scripts/ipa.py`, inside the installed plugin or standalone skill. Keep generated files outside the plugin. Do not fetch the plugin again.

1. Run `python3 "$SCRIPT" doctor`. Identify the input below. A missing SDK does not block inspection or packaging. Use only a trusted project, since Swift manifests, plugins and Xcode build phases execute code.
2. Select **one** route for the requested artifact.
   - SwiftPM app with Package.swift and a library product containing @main, preferably with xtool.yml. Run `python3 "$SCRIPT" build "/path/to/project" -o dist/App.ipa`. Build uses xtool dev build without --sign. For a new SwiftUI app, start with `python3 "$SCRIPT" init MyApp --bundle-id org.example.myapp`, then edit MyApp/Sources/Pulse/Pulse.swift. Change the product and target names consistently if renaming Pulse. Never replace an existing project with the sample.
   - Xcode on macOS with iPhoneOS SDK. Use `python3 "$SCRIPT" build App.xcodeproj --scheme App -o dist/App.ipa` or pass an .xcworkspace. On Linux, explain that the pinned version supports SwiftPM. Offer a separate SwiftPM port for compatible sources or use the supplied macOS workflow with authorization.
   - Existing device .app. Use `python3 "$SCRIPT" pack App.app -o dist/App.ipa`. Existing signatures are preserved as files and are not verified.
   - Existing .ipa. Run `python3 "$SCRIPT" inspect App.ipa`.
   - Only for a requested smoke test, `python3 "$SCRIPT" demo -o dist/Tap.ipa` builds the bundled Objective-C sample on Linux with clang + ld64.lld. This does not build user projects or SwiftUI.
3. On success, check the exact output path in the JSON report and provide a download link if supported, bundle ID, target, SHA-256 and signing status. On failure report the blocker. Never present an old output or sample as the requested app. Use a new output name unless replacement was requested.

## Setup and boundaries

- Linux requires Swift and a compatible Darwin SDK for SwiftUI. For setup, `python3 "$SCRIPT" install-xtool` downloads a pinned, SHA-256 checked Linux AppImage. When the user requests installation of their licensed SDK, run `python3 "$SCRIPT" sdk /absolute/path/Xcode.xip`. It changes the local SDK installation. Never request Apple passwords, session cookies, certificates or private keys in chat.
- The builder never requests distribution signing. A binary may contain ad hoc signature metadata. An IPA is not proof of installation, launch, valid signing, entitlements or App Store acceptance. A SwiftUI web preview is not a native device build.
- Do not upload source, IPA or credentials to a remote service without user authorization.
