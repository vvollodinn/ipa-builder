# Contributing

Start with a small reproducer. Tell us which host, Python version, agent and toolchain you used. Redact local paths and keep credentials out of issues and logs.

## Run locally

```bash
python3 -m unittest discover -s tests -v
python3 ipa.py doctor
```

Linux with LLVM clang and ld64.lld also runs the native Tap test. On other hosts it can be skipped. A test double verifies command arguments only. Label the toolchain and hardware used for any claims about a device build or launch.

## Submit changes

- Keep runtime dependencies within the Python standard library. The standalone skill must work when copied without the repository root.
- Test failure cases and preserve existing archives on errors.
- Update both README files and the skill instructions for changes to commands. Keep versions aligned in both plugin manifests and the CLI.
- For an xtool upgrade, verify both upstream AppImage digests, the SDK setup instructions and the CLI flags.
- Keep generated apps, private paths, credentials and Apple SDKs out of commits.

See [SECURITY.md](SECURITY.md) for security reports.

For all tests, create an isolated Python 3.13 environment and install `plugins/ipa-builder/skills/ipa-builder/requirements-mcp.txt`. The two MCP integration tests start a stdio subprocess with the official Python SDK. Linux CI also compiles Tap. The separate Native iOS tests workflow builds the Pulse SwiftUI source through both SwiftPM and an Xcode fixture on GitHub macOS runners. Use only a trusted revision when running native checks.
