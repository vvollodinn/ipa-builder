# Third-party credits

## xtool

[xtool](https://github.com/xtool-org/xtool) provides SwiftPM app builds, Darwin SDK tooling and other iOS development features. Its [MIT license](https://github.com/xtool-org/xtool/blob/1.27.0/LICENSE.md) credits Kabir Oberai, copyright 2024. Thanks to Kabir and all contributors.

IPA Builder invokes the CLI as a separate program. The optional installer fetches [upstream version 1.27.0](https://github.com/xtool-org/xtool/releases/tag/1.27.0) directly from GitHub and checks the published digest. This repository does not redistribute the AppImage.

## Toolchains

- [LLVM](https://llvm.org/) provides Clang and LLD for the standalone Tap example. Its hand-written declaration and symbol files list the interfaces this example uses.
- [Swift](https://www.swift.org/) and [Swift Package Manager](https://github.com/swiftlang/swift-package-manager) are installed separately.
- Xcode, iOS frameworks and Apple SDKs are provided by Apple under their own terms. They are not bundled.

This project is independent of xtool, Apple, OpenAI and Anthropic. Names identify compatible tools and imply no endorsement.

## Optional integrations

[MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) provides the optional stdio interface. [GitHub CLI](https://cli.github.com/) authenticates remote jobs. Hosted builds use GitHub's checkout and artifact actions, plus a checksum-verified upstream xtool macOS package for SwiftPM builds. No toolchain or SDK is included in release archives.
