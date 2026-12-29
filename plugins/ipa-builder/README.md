# IPA Builder

Build an unsigned iPhone archive from an xtool SwiftPM app on Linux, or from an Xcode project on macOS. You can also package an existing device .app or inspect an IPA with only Python 3.9+. Ask the agent to “check the build environment and export my app to dist/App.ipa”. The agent will use the bundled skill and CLI.

Run `python3 skills/ipa-builder/scripts/ipa.py doctor` from this plugin folder. SwiftUI builds need Swift and an iOS SDK. On Linux use the CLI's `install-xtool` command, then `sdk /path/to/Xcode.xip` with an authorized archive. The optional `demo` command requires clang and ld64.lld and builds only the included Objective-C counter. No Apple credentials are collected. A device installation needs separate signing and provisioning.

## Install from GitHub

```bash
claude plugin marketplace add vvollodinn/ipa-builder
claude plugin install ipa-builder@ipa-tools
```

For Codex, run `codex plugin marketplace add vvollodinn/ipa-builder` followed by `codex plugin add ipa-builder@ipa-tools`. See the [full guide](https://github.com/vvollodinn/ipa-builder) and the [xtool documentation](https://github.com/xtool-org/xtool) for SwiftPM builds.

## Version 2

Use `workflow` and `cloud` for explicitly requested macOS jobs in a GitHub repository. The optional MCP server starts in read-only mode. See the [hosted build guide](https://github.com/vvollodinn/ipa-builder/blob/main/docs/CLOUD.md) and [MCP guide](https://github.com/vvollodinn/ipa-builder/blob/main/docs/MCP.md). Locally, `build --sign` delegates device signing to preconfigured xtool credentials only when requested.
