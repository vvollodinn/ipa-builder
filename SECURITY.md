# Security

Use the latest 1.x release. Build only projects you trust. Swift package manifests, build plugins and Xcode scripts can execute code on the build host. Review CI changes before running them with credentials. The inspector performs structural checks only and does not establish that an IPA is safe to install.

## Reporting an issue

Use **Security → Report a vulnerability** on GitHub if private reporting is enabled. Otherwise open an issue asking the maintainer for a private contact channel without including exploit details. Include the affected release and platform in the private report.

Never post signing keys, Apple sessions, provisioning profiles, access tokens or private app bundles. Revoke exposed credentials at their provider.
