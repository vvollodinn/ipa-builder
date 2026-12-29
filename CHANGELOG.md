# Changelog

## 2.0.0

- Build committed apps in GitHub Actions on macOS and download checked IPAs through GitHub CLI.
- Connect terminal agents with the optional stdio MCP server.
- Import simple SwiftUI sources into a fresh SwiftPM package.
- Automate local installation with Swiftly and a user-provided SDK.
- Opt in to xtool device signing with existing credentials.
- Verify a bundle ID or SHA-256, inspect versions and view local build prerequisites.

## 1.0.0

- Install the same IPA Builder skill in Codex CLI or Claude Code, or run the Python CLI directly.
- Build SwiftPM apps through [xtool](https://github.com/xtool-org/xtool) and Xcode projects or workspaces on macOS.
- Package a device app and inspect its ZIP, Info.plist, ARM64 platform and signature metadata.
- Try the SwiftUI Pulse starter or compile the standalone Objective-C Tap counter with LLVM on Linux.

The release contains no Apple SDK, signing credentials or pre-signed app. The Linux smoke test covers Tap. SwiftUI builds and device installation need separate verification.
