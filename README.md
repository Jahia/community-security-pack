# Community Security Pack

A Jahia package that installs, in one upload, the Jahia community modules that harden or
monitor the security of a Jahia platform.

The modules are community modules: Jahia does not check their quality or support them.
Each one keeps its own documentation on the Jahia Store.

## Content

| Module | Version | What it does |
|---|---|---|
| `brute-force-login-protection` | 3.1.4 | Detects and blocks brute-force login attempts, by IP address (IPv4 and IPv6). |
| `clamav-filter` | 1.1.1 | Scans uploaded files with a ClamAV daemon and blocks files that contain malware. |
| `csp-editor` | 1.0.2 | Adds a dedicated field in jContent to edit a Content Security Policy. |
| `jcr-account-creation-notification` | 2.0.3 | Sends an email each time a JCR user account is created. |
| `prevent-cross-sites-access` | 2.0.0 | Stops a request from reading one site's live content through another site's host name. |
| `root-login-notification` | 2.0.6 | Sends an email each time the `root` account logs in. |
| `securitytxt` | 2.0.6 | Generates the `security.txt` file of each site. |
| `security-updates` | 1.2.0 | Lists the installed components for which the Jahia Store publishes security updates. |
| `user-password-authentication-api` | 0.2.0 | User Password Authentication (UPA) API, needed by the MFA factors. |
| `mfa-factors-extensions` | 0.4.1 | Shared base of the community MFA factors: login gate, IP allow list, backup codes. |
| `mfa-factors-totp` | 0.4.1 | Time-based one-time password factor (authenticator apps). |
| `mfa-factors-webauthn` | 0.4.1 | WebAuthn / FIDO2 factor (passkeys, security keys). |

The versions are the latest ones on the Jahia Store on 2026-12-23. The pack resolves them
from the Jahia public Maven repository, which serves the same files as the Store.

## Requirements

- Jahia 8.2.3.2 or later. This is the highest version that a bundled module requires.
- A mail server configured in Jahia, for the notification modules.
- A ClamAV daemon that Jahia can reach, for `clamav-filter`.

All other module dependencies (`graphql-dxm-provider`, `richtext-ckeditor5`, `jcontent`,
`serverSettings`, `siteSettings`) are part of the standard Jahia distribution.

## Not in the pack

| Module | Why |
|---|---|
| `mfa-factors-login-ui` | It is a JavaScript module (`.tgz`). A Jahia package carries only `.jar` modules. Install it from the Jahia Store to get the MFA login screens. |
| `security-filter` 2.0.0 | It targets Jahia 8.0. Jahia 8.2 already ships a newer version. |
| `access-rights-utils` | It depends on `extended-groovy-console`. |
| `content-sharing` | It gives people without a Jahia account access to content. |

## Installation

1. Build the package, or download it.
2. In Jahia, go to **Administration → Server settings → System components → Modules**.
3. Upload `community-security-pack-<version>-package.jar`.

Jahia installs and starts the modules in dependency order.

Then configure each module. Several modules do nothing until you configure them, for
example the ClamAV host or the notification recipients.

To install the pack with Jahia provisioning instead, use the provisioning file that the
build writes to `target/community-security-pack.provisioning.yaml`.

## Build

```bash
mvn clean package
python3 -I scripts/verify_package.py
```

The build writes `target/community-security-pack-<version>-package.jar`.

`scripts/verify_package.py` checks the built jar against `pom.xml`:

- the package manifest has every `Jahia-Package-*` header, and its name, ID and version match `pom.xml`;
- the jar holds exactly the modules and versions that `pom.xml` declares, each once, and no `.tgz`;
- the package requires exactly the highest Jahia version that a bundled module requires;
- every `Jahia-Depends` entry is in the package or in the standard distribution.

## Update a module

1. Change its `<version>` in `pom.xml`.
2. If its `Jahia-Required-Version` is higher than the parent version, raise the
   `jahia-packages-parent` version to match. The parent version is the package's
   `Jahia-Required-Version`.
3. Build and run the check again.

## License

MIT. See [LICENSE](LICENSE). Each bundled module keeps its own license.
