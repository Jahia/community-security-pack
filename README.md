# Community Security Pack

A Jahia package that installs, in one upload, the Jahia modules that harden or monitor the
security of a Jahia platform, availability included, as ISO 27001 defines information
security: confidentiality, integrity and availability.

Most modules are community modules: Jahia does not check their quality or support them. The
pack also carries five supported modules: `request-safety-patch`, `server-availability-manager`,
`distributed-sessions`, `richtext-ckeditor5` and `user-password-authentication-api`. Each module
keeps its own documentation on the Jahia Store.

## Content

| Module | Version | What it does |
|---|---|---|
| `brute-force-login-protection` | 3.1.4 | Detects and blocks brute-force login attempts, by IP address (IPv4 and IPv6). **Starts only on a clustered Jahia**: see [Requirements](#requirements). |
| `clamav-filter` | 1.1.1 | Scans uploaded files with a ClamAV daemon and blocks files that contain malware. |
| `csp-editor` | 1.0.2 | Adds a dedicated field in jContent to edit a Content Security Policy. |
| `jcr-account-creation-notification` | 2.0.3 | Sends an email each time a JCR user account is created. |
| `prevent-cross-sites-access` | 2.0.0 | Stops a request from reading one site's live content through another site's host name. |
| `root-login-notification` | 2.0.6 | Sends an email each time the `root` account logs in. |
| `securitytxt` | 2.0.6 | Generates the `security.txt` file of each site. |
| `security-updates` | 1.2.0 | Lists the installed components for which the Jahia Store publishes security updates. |
| `content-integrity` | 4.1.3 | Scans the JCR for integrity errors, such as broken references, orphan nodes and invalid access control entries, and reports them. **A fix changes the JCR and can't be undone**: back up the repository first. |
| `request-safety-patch` | 1.20.0 | Temporary request filters from Jahia, until the matching fixes ship in the core: it rejects malformed URLs, invalid session cookies and unsafe parameters with `400 Bad Request`. Each block is logged with `[REQUEST-SAFETY-BLOCK]`. |
| `server-availability-manager` | 3.7.0 | Health checks and probes of the server, for monitoring and load balancers. Jahia 8.2.3 already ships it: see [Requirements](#requirements). |
| `distributed-sessions` | 5.0.1 | Shares HTTP sessions between cluster nodes, so a user keeps their session when a node goes down. **Starts only on a clustered Jahia.** |
| `richtext-ckeditor5` | 1.1.0 | CKEditor 5 rich-text editor, needed by the two notification modules for their email body. |
| `user-password-authentication-api` | 0.2.0 | User Password Authentication (UPA) API, needed by the MFA factors. |
| `mfa-factors-extensions` | 0.4.1 | Shared base of the community MFA factors: login gate, IP allow list, backup codes. |
| `mfa-factors-totp` | 0.4.1 | Time-based one-time password factor (authenticator apps). |
| `mfa-factors-webauthn` | 0.4.1 | WebAuthn / FIDO2 factor (passkeys, security keys). |

The versions are the latest ones on the Jahia Store on 2026-12-23. The pack resolves them
from the Jahia public Maven repository, which serves the same files as the Store.

## Requirements

- Jahia 8.2.3.2 or later. This is the highest version that a bundled module requires.
- A mail server configured in Jahia, for the notification modules.
- **A ClamAV daemon that Jahia can reach, before you install the pack.** `clamav-filter` is
  fail-closed: while no daemon answers, it rejects every upload with HTTP 503. That includes
  module uploads in **Administration → Modules** and multipart calls to the provisioning API.
  Its default daemon address is `localhost:3310`. Set the address in
  `karaf/etc/org.jahia.community.clamav.cfg` before the pack starts.
- **A clustered Jahia for `brute-force-login-protection` and `distributed-sessions`.** They
  require Hazelcast packages, and `brute-force-login-protection` also needs Karaf Cellar. Only a
  clustered Jahia provides them. On a standalone Jahia the two modules stay installed but not
  started. The package upload then reports a resolution error for each one, and the other
  modules start as usual.
- **`server-availability-manager` is part of Jahia.** Jahia 8.2.3.12 ships version 3.7.0, the
  version of the pack. The provisioning script never downgrades it: `installOrUpgradeBundle`
  skips a module when a more recent version is installed. The package upload installs an older
  version next to a newer one, but does not start it.

The other module dependencies (`default`, `graphql-dxm-provider`, `jcontent`, `serverSettings`,
`siteSettings`) are part of the Jahia distribution.

Installing `richtext-ckeditor5` changes no editor: its default configuration has
`enabledByDefault=false`, so every site keeps CKEditor 4 until an administrator enables
CKEditor 5 for it.

`content-integrity` also ships scripts for the Extended Groovy Console. One of them,
`makeDigitallInconsistent.groovy`, corrupts the `digitall` demo site on purpose: it is a fixture
for the tests of the module. The pack does not include the Extended Groovy Console, so the
scripts do not run unless an administrator installs it and starts one.

`request-safety-patch` acts on every site as soon as it starts. A front-end that emits URLs that
it rejects, such as URLs with a `;`, gets `400 Bad Request`. Each rule can be turned off in the
OSGi configuration of its filter: read the documentation of the module before you install the
pack in production.

## Not in the pack

| Module | Why |
|---|---|
| `mfa-factors-login-ui` | It is a JavaScript module (`.tgz`). A Jahia package carries only `.jar` modules. Install it from the Jahia Store to get the MFA login screens. |
| `security-filter` 2.0.0 | It targets Jahia 8.0. Jahia 8.2 already ships a newer version. |
| `access-rights-utils` | It depends on `extended-groovy-console`. |
| `content-sharing` | It gives people without a Jahia account access to content. |

## Installation

Choose one of the two methods. Both install and start the same modules.

### With the package

1. Build the package, or download it.
2. In Jahia, go to **Administration → Server settings → System components → Modules**.
3. Upload `community-security-pack-<version>-package.jar`.

Jahia installs and starts the modules in dependency order.

### With the provisioning script

[`provisioning.yaml`](provisioning.yaml) installs the same modules with the Jahia
provisioning API. Jahia downloads them from the Jahia public Maven repository, so the
server needs access to `devtools.jahia.com`.

On a running Jahia (curl asks for the `root` password):

```bash
curl -u root -X POST http://localhost:8080/modules/api/provisioning \
     --form script="@provisioning.yaml;type=text/yaml"
```

At startup, set the `executeProvisioningScript` system property to the URL of the file.
In the Jahia Docker image, use the `EXECUTE_PROVISIONING_SCRIPT` environment variable.

The script uses `installOrUpgradeBundle`. If an older version of a module is installed,
the script upgrades it and keeps its started or stopped state.

After either method, configure each module. Several modules do nothing until you
configure them, for example the ClamAV host or the notification recipients.

## Build

```bash
mvn clean package
python3 -I scripts/verify_package.py
```

The build writes `target/community-security-pack-<version>-package.jar`.

The build also writes `target/community-security-pack.provisioning.yaml`, generated by
`jahia-packages-parent`. It sets `ignoreChecks: true`, so Jahia skips its install checks.
Prefer the reviewed `provisioning.yaml` at the root of the repository.

`scripts/verify_package.py` checks the built jar and `provisioning.yaml` against `pom.xml`:

- the package manifest has every `Jahia-Package-*` header, and its name, ID and version match `pom.xml`;
- the jar holds exactly the modules and versions that `pom.xml` declares, each once, and no `.tgz`;
- the package requires exactly the highest Jahia version that a bundled module requires;
- every `Jahia-Depends` entry is in the package or in the standard distribution;
- `provisioning.yaml` installs exactly the modules and versions that `pom.xml` pins, each once.

## Lab test

The lab test installs the pack on a running Jahia and checks that every module of `pom.xml` is
installed once at its pinned version, `ACTIVE` in OSGi and `STARTED` as a Jahia module. On a
standalone Jahia, it expects `brute-force-login-protection` and `distributed-sessions` installed
but not started. It uses
the `cortex-lab` and `jahia-provisioning` tools of the Cortex harness.

```bash
mvn clean package
python3 -I tests/lab/prepare.py        # assembles .lab/
cortex-lab up --name secpack-pkg --conf jahia --set JAHIA_IMAGE=jahia/jahia-ee:<version> \
    --set JAHIA_PROVISIONING_DIR=$PWD/.lab
jahia-provisioning apply .lab/test-package.yaml --lab secpack-pkg
```

- `test-package.yaml` installs the package jar with the handler of the **Modules** screen,
  with the defaults of its upload form, then runs `verify-modules.groovy`.
- `test-provisioning.yaml` runs `provisioning.yaml`, then runs `verify-modules.groovy`. Run it on
  a new lab to test a first install, and a second time to check that a second run changes
  nothing.
- `test-clamav-blocks.yaml` attaches the EICAR test file. Once the pack is installed,
  `clamav-filter` must refuse the call, so `apply` must **fail**.

Each test manifest first runs `clamav-stub.groovy`. It starts a minimal ClamAV daemon inside the
Jahia JVM, on `127.0.0.1:3310`, for the lab only. It reports every scan as clean, except a file
that holds the EICAR test string. Without it, `clamav-filter` would reject every later call of
the test.

`prepare.py` writes `.lab/` outside `target/`, so a build does not delete it under a running lab.

## Update a module

1. Change its `<version>` in `pom.xml` and in `provisioning.yaml`.
2. If its `Jahia-Required-Version` is higher than the parent version, raise the
   `jahia-packages-parent` version to match. The parent version is the package's
   `Jahia-Required-Version`.
3. Build and run the check again.

## License

MIT. See [LICENSE](LICENSE). Each bundled module keeps its own license.
