# Security

Use the latest 2.x release. Build only projects you trust. Swift package manifests, build plugins and Xcode scripts can execute code on the build host. Review CI changes before running them with credentials. The inspector performs structural checks only and does not establish that an IPA is safe to install.

## Reporting an issue

Use **Security → Report a vulnerability** on GitHub if private reporting is enabled. Otherwise open an issue asking the maintainer for a private contact channel without including exploit details. Include the affected release and platform in the private report.

Never post signing keys, Apple sessions, provisioning profiles, access tokens or private app bundles. Revoke exposed credentials at their provider.

## Local integrations

The optional MCP server runs over stdio. Its default tools inspect local archives and probe installed tools. Enabling builds gives trusted project code the same operating system access as the server. Project path checks are not a process sandbox.

Only use `build --sign` with preconfigured, trusted xtool credentials. The signing service can change identifiers, certificates or provisioning state. Never approve unexpected certificate revocation. Cloud jobs and MCP tools cannot request signing. A matching checksum protects against accidental transfer corruption, not a malicious publisher.

Keep Actions permissions minimal, avoid exposing secrets to project code, and pin third-party actions to reviewed immutable commits where required. The hosted builder uses the selected checkout, which may contain arbitrary build scripts.
