# Community Security Pack

The Community Security Pack is a Jahia package that installs 24 security modules in one upload.
The modules protect the confidentiality, the integrity and the availability of the information in
a Jahia platform.

Use the pack to add multi-factor authentication, sudo, malware scanning of uploads, login
protection, security alerts and content checks to a standard Jahia 8.2 installation. The pack
also adds a session manager and a review of the access rights. A security event log for a SIEM and a
report on the security configuration complete it. Upload the package jar in
**Administration → Modules**, or run [`provisioning.yaml`](provisioning.yaml) with the Jahia
provisioning API: [Installation](#installation) gives both methods.

Most modules are community modules: Jahia does not check their quality or support them. Five
modules are supported by Jahia: `request-safety-patch`, `server-availability-manager`,
`distributed-sessions`, `richtext-ckeditor5` and `user-password-authentication-api`. Each module
keeps its own documentation on the Jahia Store.

## Contents

- [The modules by security property](#the-modules-by-security-property)
- [Requirements](#requirements)
- [Behaviour to know before you install](#behaviour-to-know-before-you-install)
- [Not in the pack](#not-in-the-pack)
- [Installation](#installation)
- [Build](#build)
- [End-to-end tests](#end-to-end-tests)
- [Lab test](#lab-test)
- [Update a module](#update-a-module)
- [License](#license)

## The modules by security property

ISO 27001 defines information security as three properties:

- **Confidentiality**: only authorized people can read the information.
- **Integrity**: the information is correct and complete, and only authorized changes occur.
- **Availability**: authorized people can use the information when they need it.

The tables below put each module under the property that it serves first. The column "What it
adds to a vanilla Jahia" compares the module with a Jahia 8.2.3.12 that has only the modules of
the Jahia distribution. The last column gives the related control of ISO 27001:2022, Annex A.

Installing the pack does not make a platform compliant with ISO 27001. A module gives a technical
measure, and the organization must still configure it, operate it and keep a record of it.

### Confidentiality

| Module | Version | What it adds to a vanilla Jahia | Annex A |
|---|---|---|---|
| `mfa-factors-extensions` | 0.5.0 | A vanilla Jahia authenticates a user with a password only. This module adds the base of multi-factor authentication: the login gate, the backup codes and an IP allow list. It also adds an enforcement policy per site or for the whole server. | 8.5 |
| `mfa-factors-totp` | 0.5.0 | This module adds a time-based one-time password as a second factor. The user enrolls with an authenticator application, and Jahia stores the secret encrypted. | 8.5 |
| `mfa-factors-webauthn` | 0.5.0 | This module adds WebAuthn as a second factor: passkeys, hardware security keys and the fingerprint or face readers of a device. A WebAuthn credential works only on the origin that registered it, so a phishing site cannot use it. | 8.5 |
| `jahia-sudo` | 1.0.0 | In a vanilla Jahia, a person who needs the rights of the `root` account signs in with the password of that account. With this module, a named user proves their identity again, then acts as another account, such as `root`. The elevation ends at its time limit, which is 15 minutes by default. The module can also refuse the direct login of `root`. It writes each elevation to an audit log, with the name of the real user. | 8.2 |
| `jahia-session-manager` | 1.0.1 | A vanilla Jahia has no screen that shows who is signed in. This module lists the HTTP sessions of the signed-in users. An administrator can end one session, or all the sessions of a user, for example after an account compromise. The module needs `app-shell` 4.1 or later: see [Requirements](#requirements). | 5.15, 8.5 |
| `content-reports-react` | 2.3.0 | A vanilla Jahia has no screen that shows all the rights of a user, or the accounts that nobody uses. This module adds an access review, for one site or for the whole server. The review shows the roles of each user, the users who have a role, the API tokens to review and the unused accounts. Each view has a CSV export, which you can keep as a record of the review. The module also adds reports on the content of a site. | 5.18, 8.2 |
| `brute-force-login-protection` | 3.1.4 | The Jahia distribution has no module that bans an IP address after repeated failed logins. This module counts the failed logins of each IP address in a time window and bans the address, with longer bans for a repeat offender. It covers the login form, the SSO valves, HTTP Basic and personal API tokens. | 8.5 |
| `prevent-cross-sites-access` | 2.0.0 | In a vanilla Jahia, a request to the host name of one site can read the live content of another site of the same server. This module rejects that request. | 8.3 |
| `root-login-notification` | 2.0.6 | A vanilla Jahia sends no alert when the `root` account logs in. This module sends an email each time the `root` account logs in. | 8.16 |
| `jcr-account-creation-notification` | 2.0.3 | A vanilla Jahia sends no alert when a user account is created. This module sends an email each time a JCR user account (`jnt:user`) is created. | 8.16 |

The MFA modules need `user-password-authentication-api`: see [Dependencies](#dependencies).
`jahia-sudo` accepts two proofs of identity: the password of the user, or a TOTP code. The TOTP
proof needs `mfa-factors-extensions` and `mfa-factors-totp` 0.5.0 or later, which are in the pack.
The login and enrollment screens of the MFA factors are in `mfa-factors-login-ui`, which the pack
cannot carry: see [Not in the pack](#not-in-the-pack).

### Integrity

| Module | Version | What it adds to a vanilla Jahia | Annex A |
|---|---|---|---|
| `clamav-filter` | 1.1.1 | A vanilla Jahia stores an uploaded file without a malware scan. This module sends each uploaded file to a ClamAV daemon and rejects a file that contains malware. | 8.7 |
| `content-integrity` | 4.1.3 | This module scans the JCR for integrity errors, such as broken references, orphan nodes and invalid access control entries. It reports the errors in the administration and in Karaf shell commands, and it can fix some of them. | – |
| `request-safety-patch` | 1.20.0 | This module adds request filters from Jahia that protect a Jahia version until the matching fixes ship in the core. It rejects malformed URLs, invalid session cookies and unsafe parameters with `400 Bad Request`. It also protects confidentiality: for example, it limits the provisioning API to users with a provisioning grant. | 8.8 |
| `csp-editor` | 1.0.2 | A vanilla Jahia 8.2.3.12 ships `content-security-policy`, which sends a Content Security Policy for a site or a page. The policy is edited in a plain text area. This module replaces the text area with an editor that highlights the syntax of the directives. A correct policy limits the scripts that a page can load. | 8.26 |

### Availability

| Module | Version | What it adds to a vanilla Jahia | Annex A |
|---|---|---|---|
| `server-availability-manager` | 3.7.0 | This module gives the health checks and probes that a monitoring tool or a load balancer calls. Jahia 8.2.3.12 ships the same version, so the pack changes nothing on that version. The pack sets 3.7.0 as the minimum version. | 8.16 |
| `distributed-sessions` | 5.0.1 | In a vanilla Jahia cluster, the HTTP session of a user exists on one node only. When that node stops, the user loses the session. This module shares the sessions between the nodes, so the user keeps the session. | 8.14 |

### Vulnerability and configuration management

These four modules support the three properties together. They help you find a vulnerability or an
unsafe setting, report it and correct it.

| Module | Version | What it adds to a vanilla Jahia | Annex A |
|---|---|---|---|
| `security-updates` | 1.3.0 | A vanilla Jahia does not show which installed components have a security update. This module lists, in the administration, the installed components for which the Jahia Store publishes a security update, with the recommended version. The module needs `app-shell` 4.1 or later: see [Requirements](#requirements). | 8.8 |
| `securitytxt` | 2.0.6 | A vanilla Jahia serves no `security.txt` file. This module generates the `security.txt` file of each site, which tells a security researcher how to report a vulnerability. | 8.8 |
| `hardening-report` | 0.2.0 | A vanilla Jahia does not report its unsafe settings in one place. This module runs 14 checks on the security configuration of the running Jahia. Examples are the operating mode, the CSRF protection and the login of `root`. Each check is a probe of `server-availability-manager`, so a monitoring tool that reads the health check gets the result. A screen of the administration and a GraphQL field give the whole report, with a fix for each finding. The module needs `app-shell` 4.1 or later: see [Requirements](#requirements). | 8.9 |
| `module-management-community` | 1.1.0 | The **Modules** screen of a vanilla Jahia does not show which modules are out of date. This module shows the available update of each installed module, and installs it from the Jahia Store. It can also preview an update, go back to the previous version of a module, and export the installed modules as a provisioning script. A schedule, off by default, can install all the updates, or only the updates that fix a known security issue. The module needs `app-shell` 4.1 and `jcontent` 3.7 or later: see [Requirements](#requirements). | 8.8, 8.19 |

### Logging

This module supports the three properties together: its log shows who did what, so you can detect
an incident and investigate it.

| Module | Version | What it adds to a vanilla Jahia | Annex A |
|---|---|---|---|
| `security-event-log` | 2.0.1 | A vanilla Jahia has no single log of its security events. This module writes one JSON line for each security event to the file `security-events.log`. The file collector of a SIEM reads that file. The module records the logins, the failed logins and the logouts. It records the changes of users, groups, roles, access rights and personal API tokens. It also records the changes of modules and OSGi configurations, and the calls to the provisioning API and to the Groovy console. A screen of the administration changes the settings of the log, and the log records each change. The module needs `app-shell` 4.1 or later: see [Requirements](#requirements). | 8.15, 8.16 |

### Administration menu

This module gives no security measure of its own. It helps an administrator find the screens of the
other modules.

| Module | Version | What it adds to a vanilla Jahia |
|---|---|---|
| `security-menu` | 0.1.0 | The security modules put their screens in different menus of the administration. This module adds the entry **Security**, which groups 11 of these screens in three categories: **Access**, **Alerts and logs**, and **Protection and updates**. |

### Dependencies

These modules give no security measure. Other modules of the pack need them, and the Jahia
8.2.3.12 image does not ship them.

| Module | Version | Needed by |
|---|---|---|
| `user-password-authentication-api` | 0.2.0 | The three MFA modules. It is the User Password Authentication (UPA) API of Jahia. |
| `richtext-ckeditor5` | 1.1.0 | `root-login-notification` and `jcr-account-creation-notification`, for the body of their email. |

The versions are the latest ones on the Jahia Store on 2026-12-23, except for seven modules with a more
recent release:

- `jahia-session-manager` 1.0.1, of 2026-12-25.
- `hardening-report` 0.2.0, of 2026-12-26.
- `security-updates` 1.3.0 and `module-management-community` 1.1.0, of 2026-12-27.
- `security-event-log` 2.0.1 and `security-menu` 0.1.0, of 2026-12-28.
- `content-reports-react` 2.3.0, of 2026-12-29.

The pack resolves the modules from the Jahia public Maven repository, which serves the same files as
the Store.

## Requirements

- Jahia 8.2.3.11 or later. `jahia-session-manager`, `security-updates`, `security-menu` and
  `module-management-community` require this version, which is the highest one that a bundled module
  requires.
- **`app-shell` 4.1.0 or later, for `jahia-session-manager`, `security-event-log`, `hardening-report`,
  `security-updates` and `module-management-community`.** Jahia 8.2.3.12 ships `app-shell` 3.4.1, and
  the pack does not include `app-shell`. Install `app-shell` 4.1.0 before you install the pack. The Jahia public Maven
  repository has it, and the provisioning API installs it with
  `installOrUpgradeBundle: 'mvn:org.jahia.modules/app-shell/4.1.0'`.
  - Without `app-shell` 4.1, these five modules stay installed but not started, and the package
    upload reports a resolution error for each one. The other modules start as usual.
  - `security-event-log` 2.0.0, `hardening-report` 0.1.0, `security-updates` 1.2.0 and
    `module-management-community` 1.0.3 had no such requirement. If you upgrade them without
    `app-shell` 4.1, the four modules stop until you install `app-shell` 4.1.0. **During that time, the security
    log records no event.** The probes of `hardening-report` also disappear from the health check, and
    no screen lists the updates.
  - If you install `app-shell` 4.1.0 after the pack, the five modules then start by themselves.
  - `app-shell` is the base of the Jahia interfaces, and version 4 is a major version. If you
    maintain a custom UI extension, read the
    [release notes of `app-shell` 4.0.0](https://github.com/Jahia/app-shell/releases/tag/4_0_0)
    and test the extension first.
- **`jcontent` 3.7.0 or later, for `module-management-community`.** Jahia 8.2.3.12 ships `jcontent`
  3.6.2, and the pack does not include `jcontent`. Install `jcontent` 3.8.2 before you install the
  pack: this is the version of the tests. The provisioning API installs it with
  `installOrUpgradeBundle: 'mvn:org.jahia.modules/jcontent/3.8.2'`.
  - Without `jcontent` 3.7, `module-management-community` stays installed but not started, and the
    package upload reports a resolution error for it. The other modules start as usual.
  - If you install `jcontent` 3.8.2 after the pack, `module-management-community` then starts by
    itself.
  - `jcontent` is the interface that the editors use every day. Test the new version with your
    editors first.
- A mail server configured in Jahia, for the two notification modules.
- **A ClamAV daemon that Jahia can reach, before you install the pack.** `clamav-filter` rejects
  every upload with HTTP 503 while no daemon answers. That includes module uploads in
  **Administration → Modules** and multipart calls to the provisioning API. The default daemon
  address is `localhost:3310`. Set the address in `karaf/etc/org.jahia.community.clamav.cfg`
  before the pack starts.
- **Cluster mode, for `brute-force-login-protection` and `distributed-sessions`.** The two modules
  import Hazelcast packages, and `brute-force-login-protection` also imports Karaf Cellar
  packages. Jahia exports these packages only when cluster mode is on.
  - To switch cluster mode on, set `cluster.activated=true` in `jahia.node.properties`, or set
    `CLUSTER_ENABLED=true` in the Jahia Docker image.
  - The documentation of `brute-force-login-protection` states that one node with cluster mode
    on is enough for that module.
  - When cluster mode is off, the two modules stay installed but not started. The package upload
    reports a resolution error for each one, and the other modules start as usual. The health check
    then answers 503: see [Behaviour to know before you install](#behaviour-to-know-before-you-install).
- **On a cluster, the same TOTP encryption key on every node, before the first enrollment.**
  `mfa-factors-totp` encrypts the TOTP secrets with a key. Set `secret.encryption.key` in
  `karaf/etc/org.jahia.modules.totp.cfg` to the same value on every node. The documentation of
  the module states that a cluster node without that key does not generate one, and that TOTP
  then stays unavailable. A standalone Jahia generates its key at the first start of the module.
- **On a cluster, synchronized clocks, and sticky sessions or `distributed-sessions`, for
  `jahia-sudo`.** An elevation follows the session of its user on every node.
- **On a cluster, a value of `cluster.node.serverId` for each node, for `jahia-session-manager`.**
  Open the Hazelcast port to the cluster nodes only, because the module trusts the messages of the
  cluster.

The other module dependencies (`default`, `graphql-dxm-provider`, `jahia-administration`, `serverSettings`, `siteSettings`) are part of the Jahia distribution.

## Behaviour to know before you install

- **`request-safety-patch` acts on every site as soon as it starts.** A front-end that emits a URL
  that the module rejects, such as a URL with a `;`, gets `400 Bad Request`. Jahia 8.2.3.12 already
  rejects that URL without the module, but not a `jahia.ui.theme` parameter with unsafe characters. Each block is logged
  with `[REQUEST-SAFETY-BLOCK]`, so `grep -F '[REQUEST-SAFETY-BLOCK]'` lists every blocked request.
  Each rule can be switched off in the OSGi configuration of its filter. Read the documentation of
  the module before you install the pack in production.
- **A fix of `content-integrity` changes the JCR, and you cannot undo it.** A scan only reads the
  content. Back up the repository before you fix an error in production.
- **`content-integrity` ships scripts for the Extended Groovy Console.** One of them,
  `makeDigitallInconsistent.groovy`, corrupts the `digitall` demo site on purpose: it is a fixture
  for the tests of the module. The pack does not include the Extended Groovy Console, so the
  scripts do not run unless an administrator installs it and starts one.
- **`richtext-ckeditor5` changes no editor.** Its default configuration has
  `enabledByDefault=false`, so every site keeps CKEditor 4 until an administrator enables CKEditor 5
  for it.
- **`csp-editor` needs a site setting.** Enable `content-security-policy` and `csp-editor` on a site
  to get the editor in jContent.
- **`server-availability-manager` is never downgraded by the provisioning script.**
  `installOrUpgradeBundle` skips a module when the same or a more recent version is installed. The
  package upload installs an older version next to a newer one, but it does not start it.

- **The MFA modules 0.5.0 keep the MFA state of users in a new place.** Each factor module keeps
  the enrollments, the backup codes and the events in trees below `/settings`. Release 0.4 kept
  them on the user nodes. At its first start, a 0.5.0 module copies the state of release 0.4 into
  its tree. An upgrade from 0.4 has these consequences:
  - A downgrade to 0.4 is not supported after the copy.
  - The pack upgrades only the three `.jar` modules. Upgrade `mfa-factors-login-ui` to 0.5.0 from
    the Jahia Store at the same time.
  - On a cluster, upgrade all the nodes at once.
  - The first start removes the MFA events older than 180 days. To keep every event, set
    `eventRetentionDays=0` in `karaf/etc/org.jahia.modules.mfa.extensions.cfg` before the upgrade.
  - After the upgrade, set `clearCopiedUserNodeState=true` in the same file. The modules then
    remove the copied state from the user nodes.

  Read [Upgrade from 0.4](https://github.com/Jahia/mfa-community-parent/blob/0_5_0/README.md#upgrade-from-04)
  in the documentation of the MFA modules before you upgrade.
- **`jahia-sudo` gives no access until an administrator adds a rule.** Its default configuration
  has no rule, so nobody can start an elevation. A rule in
  `karaf/etc/org.jahia.community.sudo.cfg` names users or groups, a target account and the
  accepted proofs. Know these points before you add a rule:
  - The module creates the permission `adminSudo`, which gives the settings page of the module.
    This permission is as strong as `root`. The module attaches it to no role.
  - A change of the configuration ends every elevation.
  - Before you set `rootLogin = deny`, check that one user can start an elevation to `root`.

  Read [the documentation of the module](https://github.com/Jahia/jahia-sudo/blob/1_0_0/README.md)
  before you add a rule.
- **`security-updates` can show a banner at the top of the Jahia interface.** Each Jahia node reads the
  security feed of the Jahia Store over HTTPS, about one minute after the start and then every 24
  hours. Know these points before you install the pack:
  - The banner appears when an installed component has a security update of severity high or critical.
    Only the users with the permission `adminTemplates` see it.
  - With the default settings, a user cannot hide the banner. It disappears after the update of the
    component. On 2026-12-27, a new Jahia 8.2.3.12 with the pack shows it for `jcrestapi` 3.4.0, and
    the feed recommends version 3.4.1.
  - The tab **Settings** of the screen **Security updates** changes or switches off the banner. The
    module also has an email, which is off by default.
- **`security-event-log` records events from its first start, with no configuration.** It writes
  `security-events.log` in the log folder of Jahia, and only the user of Jahia can read the file.
  Know these points before you install the pack:
  - The module sends nothing over the network. Configure the file collector of your SIEM to read
    the file. If the collector runs as another user of the same group, set
    `filePermissions = rw-r-----` in `karaf/etc/org.jahia.community.securityeventlog.cfg`.
  - The module rotates the file itself, so do not rotate it with another tool, such as
    `logrotate`. When the rotated files take more than 2048 MB, the module deletes the oldest
    ones. Collect the file continuously, or change `maxTotalSizeMb` in the same file.
  - A failed login records the user name that the client sent. Set `logFailedLoginName = false`
    if your users sometimes type a password in the user name field.
  - On a cluster, each node writes its own file. Collect the file of every node, and synchronize
    the clocks of the nodes.
  - `jahia-session-manager` sends its events to this log. The other modules of the pack do not
    send their own events. For example, the log has no line for an MFA challenge or for a ban of
    `brute-force-login-protection`.
  - Version 2.0.0 changes the format of a line, and its field `schemaVersion` is `2.0`. If your SIEM
    already reads the file of version 1.0.0, change its parser before you upgrade the pack. The file
    then contains lines of the two formats. The
    [release notes](https://github.com/Jahia/security-event-log/releases/tag/2_0_0) list the changes.
  - Some proxies ask for a `Basic` credential of their own and send its header on to Jahia. Each
    request of a signed-in user then gives a `LOGIN_FAILURE` event. Configure the proxy so that it
    removes its `Authorization` header.

  - Version 2.0.1 adds a screen for the settings, in **Administration → Configuration → Security event
    log**. The module also adds the server role `security-event-log-administrator`. A user with this
    role can turn the log off, so give the role to few users. The log records each change.
  - Version 2.0.1 ignores some rules of `watchedRequests` that version 2.0.0 accepted. Examples are a
    rule whose event type is `LOGIN_SUCCESS`, and a rule whose path contains `//`. If you added your
    own rules, read the first `AUDIT_LOG_STARTED` event after the upgrade. Its field
    `detail.invalidKeys` lists the settings with a value that is not valid.

  Read [the documentation of the module](https://github.com/Jahia/security-event-log/blob/2_0_1/README.md)
  for the list of the events and the fields of a line.
- **`jahia-session-manager` gives its page to `root` only, until you give its role.** The module
  adds the server role `session-manager-administrator`. The role `server-administrator` of Jahia
  does not give access to the page. Know these points before you use the module:
  - The list is empty at first. A session appears after the first request that its user sends once
    the module is started.
  - The end of one session does not cancel a "remember me" cookie, so the browser can sign the user
    in again. The action **End all sessions of the user** also cancels that cookie.
  - The module does not lock an account and does not cancel a personal API token. After an account
    compromise, also lock the account or change its password, and delete its tokens.
  - On a cluster, the end of a session of another node gives two `SESSION_TERMINATED` events. The
    first event means that the request was sent. `security-event-log` writes it with the outcome
    `unknown`, and with `requested` in `detail.outcomeRaw`. Only the second event, with the field
    `detail.relayed`, shows whether the session ended.
  - A refused request to end a session also gives an event, with the outcome `failure`.

  Read [the documentation of the module](https://github.com/Jahia/jahia-session-manager/blob/1_0_1/README.md)
  before you give the role.
- **`content-reports-react` records the last login of each user from its first start.** The access
  review uses these dates to find the unused accounts. Know these points before you install the pack:
  - The dates are personal data. The module keeps the day of the last login of each user, without the
    time, below `/settings/contentReportsLoginHistory`. It deletes a date after 24 months. To change this
    time, set `loginHistoryMonths` in `karaf/etc/org.jahia.modules.contentreports.accessreview.cfg`.
  - **Remove `contentReportReact` 1.1.0 before you install the pack.** It is the first version of the
    module, under another name, so neither installation method replaces it. With the two modules, the
    GraphQL API of Jahia loses the fields of the modules, and the interface no longer works. To repair
    it, send this script to the provisioning API. Jahia then works again without a restart:

    ```yaml
    - uninstallBundle: 'contentReportReact/1.1.0'
    ```

    The older module `content-reports` 2.2.1 can stay installed.
  - An account is "too early to tell" until the history covers 90 days, so the list of the unused
    accounts is not useful before that time.
  - The module does not record the logins through HTTP Basic, personal API tokens, CAS and SPNEGO. Check
    how an account is used before you lock it.
  - The access review needs the permission `admin`. The screen of the whole server is in
    **Administration → Users and Roles → Access review**. The screen of one site is in jContent, in
    **Content Reports**, after you enable the module on that site.
  - When the module cannot read some data, the page shows a warning, and the name of the CSV file ends
    with `-incomplete`. Do not use such a file as evidence.
  - The report on the users and groups is another page, and it needs the permission `adminUsers`. A
    nightly job can write this report below `/sites/systemsite/files`. The job is off by default.

  Read [the documentation of the module](https://github.com/Jahia/content-reports-react/blob/2_3_0/README.md)
  before your first review.
- **The health check answers 503 while a module of the pack is not started.** The probe
  `ModuleState` of `server-availability-manager` is then `RED`, and a load balancer that reads
  `/modules/healthcheck` can take the server out. A new Jahia 8.2.3.12 without the pack answers 200.

  Two cases lead to this state:
  - `app-shell` 4.1 or `jcontent` 3.7 is missing. Install them before the pack.
  - Cluster mode is off, so `brute-force-login-protection` and `distributed-sessions` never start.
    Switch cluster mode on, or exclude the two modules from the probe before you install the pack.
    To exclude them, run this provisioning script:

    ```yaml
    - editConfiguration: 'org.jahia.modules.sam.healthcheck.ProbesRegistry'
      properties:
        probes.ModuleState.blacklist: 'brute-force-login-protection,distributed-sessions'
    ```

    The setting replaces an earlier value of `probes.ModuleState.blacklist`, so add the modules that
    you already exclude.
- **`hardening-report` reports findings as soon as the pack is installed.** The checks change no
  setting. On a new Jahia 8.2.3.12 with the pack, these checks give a warning:
  - `RootDirectLogin` and `RootSecondFactor` warn until you configure `jahia-sudo` and the MFA
    modules for `root`. The pack installs these modules, but it does not configure them.
  - `ClusterOnlyModules` warns when cluster mode is off, because `brute-force-login-protection` and
    `distributed-sessions` are then installed but not started.
  - `SessionCookieSecure` and `KarafSshConsole` warn because Jahia cannot see a reverse proxy or a
    firewall.

  - `OperatingMode` warns with the severity HIGH when Jahia is in development mode, which is the
    default of the Jahia Docker image. Set `OPERATING_MODE=production` in production.

  The five other checks have the severity LOW, and the health check hides this severity by default. To see
  them, call `/modules/healthcheck?severity=LOW`. Know these points before you use the module:
  - A probe is `YELLOW` at most by default. Do not set `maxHealth = RED` in
    `karaf/etc/org.jahia.community.hardeningreport.cfg` if a load balancer reads the status of the
    health check. The load balancer can then take every node out.
  - The messages of the probes describe the configuration of the server. Limit the access to the
    health check and to the monitoring data.
  - On a cluster, each node gives its own report.
  - The report is also in **Administration → Server → Configuration → Hardening report**. The
    **Settings** tab of this screen can disable a check, and it needs the permission `admin`.

  Read [the documentation of the module](https://github.com/Jahia/hardening-report/blob/0_2_0/README.md)
  for the list of the checks.
- **`module-management-community` can change the modules of the whole server.** Its two screens are in
  **Administration → Server → Modules and Extensions**. Know these points before you use the module:
  - The actions on modules need the permission `admin`. The upload, the import and the export need
    `provisioningAccess`. Each of the two permissions lets a user install code on the server, so give
    them to the administrators of the platform only.
  - The module updates nothing by itself with its default configuration. `updateOnModuleStartup` is
    `false`, and the schedule `updateModulesInBackgroundCron` is empty.
  - Jahia downloads the list of modules from `https://store.jahia.com`. Without that access, the
    module uses the list of its own release, so it does not show later updates.
  - Before you update a module of the pack, read [Requirements](#requirements), because a new version
    can need more. Preview the update first with the dry run.

  To install the security updates on a schedule, set these two values in
  `karaf/etc/org.jahia.support.modulemanagement.services.ModuleManagementCommunityService.cfg`:

  ```properties
  # Every Sunday at 3 AM, in the time zone of the server
  updateModulesInBackgroundCron = 0 0 3 ? * SUN
  updateModulesInBackgroundSecurityOnly = true
  ```

  - The job reads the report of `security-updates`. It installs the lowest version that fixes the
    known issues of a module, not the latest version. These issues include the issues that the owner
    of a module reports, which Jahia has not reviewed.
  - The job skips a module that is not in the module list of the Jahia Store, and writes a warning in
    the log. On 2026-12-27, this is the case of `jcrestapi`. Install `jcrestapi` 3.4.1 yourself, with
    `- installOrUpgradeBundle: 'mvn:org.jahia.modules/jcrestapi/3.4.1'` in the provisioning API.
  - The job does not install the modules itself. It writes a provisioning script, and Jahia runs this
    script within 5 minutes. The log line `sent to provisioning` therefore does not show that the
    installation succeeded. Check the versions in the **Modules management** screen.
  - The job installs nothing when it finds more updates than `maxModulesToUpdate`, which is 10 by
    default. It also installs nothing without a recent report of `security-updates`.
  - On a cluster, only the processing node runs the job.
  - Without `updateModulesInBackgroundSecurityOnly = true`, the job installs every update, major
    versions included. It then also updates `app-shell`, `jcontent` and the modules of the pack to
    versions that the tests of the pack do not cover. List in `excludedModules` the modules that you
    update by hand.

  Read [the documentation of the module](https://github.com/Jahia/module-management-community/blob/1_1_0/README.md)
  before you give the permission.
- **`security-menu` copies the entries of the administration menu, and moves none.** The entry
  **Security** is in **Administration → Server**, and each original entry stays in its menu. A copy
  keeps the permission of the original entry, so it gives no new access. Know these points:
  - The menu shows the screens of the started modules only. Without `app-shell` 4.1, four screens are
    missing from it.
  - The two screens of `module-management-community`, the access review of `content-reports-react` and
    the screens of a site, such as the one of `securitytxt`, are not in this menu.
  - Load the administration page again in the browser after the installation to see the menu.

  Read [the documentation of the module](https://github.com/Jahia/security-menu/blob/0_1_0/README.md)
  for the list of the entries.
- **On a cluster, the package upload can sign you out.** `distributed-sessions` replaces the session
  store when it starts, so you can see the login page in place of the result of the upload. The
  installation continues. Sign in again, and check the modules in the **Modules** screen.

- **`mfa-factors-totp` has an optional dependency on `osgi-configurations-manager`.** The pack does
  not include that module, and `mfa-factors-totp` starts without it. With version 1.3.0 or later of
  that module, an administrator can keep the TOTP encryption key encrypted in the configuration.

## Not in the pack

| Module | Why |
|---|---|
| `mfa-factors-login-ui` | It is a JavaScript module (`.tgz`), and a Jahia package carries only `.jar` modules. Install it from the Jahia Store to get the MFA login and enrollment screens. |
| `app-shell` 4.1.0 | It changes the interface of the whole Jahia, so each administrator decides when to upgrade it. `jahia-session-manager`, `security-event-log`, `hardening-report`, `security-updates` and `module-management-community` need it: see [Requirements](#requirements). |
| `jcontent` 3.8.2 | It changes the interface of the editors, so each administrator decides when to upgrade it. `module-management-community` needs `jcontent` 3.7 or later: see [Requirements](#requirements). |
| `security-filter` 2.0.0 | It targets Jahia 8.0. Jahia 8.2 already ships a newer version. |
| `access-rights-utils` | It depends on `extended-groovy-console`. |
| `content-sharing` | It gives people without a Jahia account access to content. |
| `content-security-policy`, `jahia-csrf-guard`, `personal-api-tokens`, `security-filter-tools` | They are part of the Jahia distribution. |

## Installation

Choose one of the two methods. Both methods install and start the same modules.

### With the package

1. Download `community-security-pack-<version>-package.jar` from the
   [releases](https://github.com/Jahia/community-security-pack/releases), or build it.
2. In Jahia, go to **Administration → Server settings → System components → Modules**.
3. Select the file of the package.
4. Select **Start automatically after upload**. Jahia selects this option by default in development
   mode only. Without it, Jahia installs the modules but does not start them.
5. Click **Upload**.

Jahia installs and starts the modules in dependency order.

### With the provisioning script

[`provisioning.yaml`](provisioning.yaml) installs the same modules with the Jahia provisioning API.
Jahia downloads the modules from the Jahia public Maven repository, so the server needs access to
`devtools.jahia.com`.

On a running Jahia, send the script with curl. Curl asks for the `root` password:

```bash
curl -u root -X POST http://localhost:8080/modules/api/provisioning \
     --form script="@provisioning.yaml;type=text/yaml"
```

At startup, set the `executeProvisioningScript` system property to the URL of the file. In the
Jahia Docker image, use the `EXECUTE_PROVISIONING_SCRIPT` environment variable.

The script uses `installOrUpgradeBundle`. If an older version of a module is installed, the script
upgrades it and keeps its started or stopped state. If a download fails, Jahia logs
`Cannot install mvn:<module> = java.io.IOException` and continues with the next module. Run the
script again until the log shows no such error: it skips the modules that are already installed.

After either method, configure each module. Several modules do nothing until you configure them,
for example the ClamAV address or the recipients of the notifications.

## Build

```bash
mvn clean package
python3 -I scripts/verify_package.py
```

The build writes `target/community-security-pack-<version>-package.jar`.

The build also writes `target/community-security-pack.provisioning.yaml`, which
`jahia-packages-parent` generates. That file sets `ignoreChecks: true`, so Jahia skips its install
checks. Use the reviewed `provisioning.yaml` at the root of the repository instead.

`scripts/verify_package.py` checks the built jar and `provisioning.yaml` against `pom.xml`:

- The package manifest has every `Jahia-Package-*` header, and its name, ID and version match
  `pom.xml`.
- The jar contains exactly the modules and versions that `pom.xml` declares, each one once, and no
  `.tgz`.
- The package requires exactly the highest Jahia version that a bundled module requires.
- Every mandatory `Jahia-Depends` entry is in the package, in the Jahia distribution or in the
  prerequisites of the pack, at a sufficient version. The check skips an entry with the `optional`
  flag.
- `provisioning.yaml` installs exactly the modules and versions that `pom.xml` pins, each one once.

## End-to-end tests

The folder `tests/` has a Cypress suite. It starts a new Jahia in Docker, installs the prerequisites
and the pack, then checks the result in a browser. You need Docker and a Jahia license:

```bash
mvn clean package
cp <your license file> /tmp/license.xml   # or set JAHIA_LICENSE to the license in base64
cd tests
./ci.build.sh                             # builds the image that runs the tests
./ci.startup.sh                           # starts Jahia, then runs the tests
docker compose down
```

By default, the first test uploads the package in the **Modules** screen, as an administrator does.
To test the provisioning script instead, run `INSTALL_WITH=script ./ci.startup.sh` on a new Jahia.
The exit code is the result of the tests, and the report is `tests/results/reports/report.html`.

| Spec | What it checks |
|---|---|
| `01-install` | Every module of `pom.xml` is started, at the version of `pom.xml`. |
| `02-administration` | The screens that the modules add to the server administration open, and the menu **Security** groups them. It does not open the screens of a site. |
| `03-protections` | `clamav-filter` refuses a file with malware, and accepts a clean file. `request-safety-patch` refuses an unsafe parameter. `security-event-log` records a failed login. `hardening-report` gives its 14 probes, with the findings that this document announces. `content-reports-react` reads the whole access review and records a login. `securitytxt` serves the file of a site. |

The suite runs one Jahia node in cluster mode, with a ClamAV stub in place of a real antivirus. It
does not test the bans of `brute-force-login-protection`, the MFA login or a cluster of several
nodes. The suite of each module covers its own functions in more detail.

`tests/set-env.sh` lists the settings with their defaults. To change one, such as `JAHIA_IMAGE` or
`JAHIA_HOST_PORT`, set the variable before the call, or write it in the file `tests/.env`.

## Lab test

The lab test installs the pack on a running Jahia. It checks that every module of `pom.xml` is
installed once at its pinned version, `ACTIVE` in OSGi and `STARTED` as a Jahia module. When
cluster mode is off, the test expects `brute-force-login-protection` and `distributed-sessions`
installed but not started. The test uses the `cortex-lab` and `jahia-provisioning` tools of the
Cortex harness.

```bash
mvn clean package
python3 -I tests/lab/prepare.py        # assembles .lab/
cortex-lab up --name secpack-pkg --conf jahia --set JAHIA_IMAGE=jahia/jahia-ee:<version> \
    --set JAHIA_PROVISIONING_DIR=$PWD/.lab
jahia-provisioning apply .lab/test-package.yaml --lab secpack-pkg
```

The folder `tests/lab/` has three test manifests:

- `test-package.yaml` installs `app-shell` 4.1.0 and `jcontent` 3.8.2, then the package jar with the handler of the **Modules** screen, with
  the defaults of its upload form. Then it runs `verify-modules.groovy`.
- `test-provisioning.yaml` installs the same two modules and runs `provisioning.yaml`, then runs `verify-modules.groovy`. Run it on a
  new lab to test a first install. Run it a second time to check that a second run changes
  nothing.
- `test-clamav-blocks.yaml` attaches the EICAR test file. Once the pack is installed,
  `clamav-filter` must refuse the call, so `apply` must fail.

Each test manifest first runs `clamav-stub.groovy`. The stub starts a minimal ClamAV daemon inside
the Jahia JVM, on `127.0.0.1:3310`, for the lab only. The stub reports every scan as clean, except
a file that contains the EICAR test string. Without the stub, `clamav-filter` rejects every later
call of the test.

To test cluster mode, start a cluster lab with `--conf jahia/cluster` and run
`test-provisioning.yaml` on it. On a cluster, `verify-modules.groovy` expects all 24 modules
started.

`prepare.py` writes `.lab/` outside `target/`, so a build does not delete the folder under a
running lab.

## Update a module

1. Change its `<version>` in `pom.xml` and in `provisioning.yaml`.
2. If its `Jahia-Required-Version` is higher than the parent version, raise the
   `jahia-packages-parent` version to match. The parent version is the
   `Jahia-Required-Version` of the package.
3. Build and run the check again.
4. Run the lab test.

[`AGENTS.md`](AGENTS.md) gives the full procedure to add or update a module.

## License

MIT. See [LICENSE.txt](LICENSE.txt). Each bundled module keeps its own license.
