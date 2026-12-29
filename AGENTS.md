# AGENTS.md

This file guides a developer or a coding agent who changes this repository. [README.md](README.md)
describes the pack for its users. This file gives the rules, the procedures and the traps that a
change must respect.

## What this repository builds

The repository builds two deliverables that must stay equivalent:

- **The package jar**, `target/community-security-pack-<version>-package.jar`. It is a Jahia
  package: a jar of module jars, with `Jahia-Package-*` headers in its manifest.
- **The provisioning script**, `provisioning.yaml`. It installs the same modules, at the same
  versions, with the Jahia provisioning API.

The repository has no Java code. Maven downloads the module jars and assembles the package.

## Layout

| Path | Content |
|---|---|
| `pom.xml` | The modules and their versions. The parent `org.jahia.packages:jahia-packages-parent` sets the `Jahia-Required-Version` of the package. |
| `.github/dependabot.yml` | The weekly updates of the test tools and of the GitHub actions. It does not update the modules, because `pom.xml` and `provisioning.yaml` must change together. |
| `provisioning.yaml` | One `installOrUpgradeBundle` operation that lists the same modules as `pom.xml`, as `mvn:` URLs. |
| `src/main/assembly/package.xml` | The assembly of the package jar: the module jars at the root, `LICENSE.txt` in `META-INF`. |
| `src/main/assembly/sources.xml` | The parent requires this file. The build does not use it, because `package.sources.skip=true`. |
| `scripts/verify_package.py` | The offline check of the jar and of `provisioning.yaml` against `pom.xml`. |
| `assets/` | The icon of the package for the Jahia Store: `icon.png`, 256 x 256 pixels, and its source `icon.svg`. The folder also has two customer videos. `Community Security Pack attack and defence.mp4` shows what each module protects against, and `Community Security Pack on screen in Jahia.mp4` shows the screens of the modules. The build does not use these files. |
| `tests/` | The Cypress suite: the harness that starts Jahia in Docker, and the specs in `tests/cypress/e2e/`. |
| `tests/lab/` | The lab tests: Groovy scripts and provisioning manifests that run inside a Jahia. |
| `.lab/` | The folder that `tests/lab/prepare.py` assembles for a lab. Git ignores it. |
| `.github/workflows/build.yml` | The GitHub build. It builds the package and runs `verify_package.py` on each pull request. It does not run the Cypress suite or the lab tests. |

## Rules that every change keeps

`scripts/verify_package.py` checks the first five rules. Run it after each build.
The GitHub build also runs it on each pull request.

1. `pom.xml` and `provisioning.yaml` pin the same modules, at the same versions, each one once.
2. The version of `jahia-packages-parent` is equal to the highest `Jahia-Required-Version` of the
   bundled modules. The parent version becomes the `Jahia-Required-Version` of the package.
3. The package contains `.jar` modules only. `org.jahia.data.templates.ModulesPackage` reads only
   the `*.jar` entries of a package and skips a `.tgz` JavaScript module without an error.
4. Each mandatory `Jahia-Depends` entry of a module is in the package, or in
   `DISTRIBUTION_MODULES` or `PREREQUISITE_MODULES` of `verify_package.py`, at a sufficient version.
   An entry with the `optional` flag, such as `osgi-configurations-manager=[1.3.0,2);optional`, is
   not mandatory.
   - `DISTRIBUTION_MODULES` contains only modules seen on the `jahia/jahia-ee:8.2.3.12` image, with
     the version of that image. Do not add a module to that list without a check on a lab.
   - `PREREQUISITE_MODULES` contains the modules that the administrator installs before the pack.
     The README states each one, and `tests/assets/prerequisites.yml` and the manifests of
     `tests/lab/` install it.
5. Each version is a release version from the Jahia public Maven repository. The Nexus files are
   the same as the files of the Jahia Store.
6. Ship the reviewed `provisioning.yaml`. Do not ship `target/community-security-pack.provisioning.yaml`:
   the parent generates it with `ignoreChecks: true`.
7. Keep internal security finding identifiers, such as `SEC-NNN`, out of every file of this
   repository.

## Add or update a module

1. Read the module list of the Jahia Store,
   <https://store.jahia.com/contents/modules-repository.moduleList.json>, and take the latest
   version of the module. The `downloadUrl` path gives the `groupId`: `.../mavenproxy/store/org/jahia/community/<name>/...`
   means `org.jahia.community`.
2. Check whether the Jahia distribution ships the module. `core-modules/pom.xml` of
   `Jahia/jahia-pack` lists the distribution, and a Groovy script on a fresh lab lists the
   installed bundles. Example: Jahia 8.2.3.12 ships `server-availability-manager` 3.7.0.
3. Add the module to `pom.xml` and to `provisioning.yaml`, under the comment of its security
   property: confidentiality, integrity, availability or vulnerability management. In
   `pom.xml`, exclude the dependencies of the module, as the other modules do.
4. Build with `mvn clean package`, then read the manifest of the module jar in
   `target/dependency/`:
   - `Jahia-Required-Version`: if it is higher than the parent version, raise the parent version.
   - `Jahia-Depends`: each mandatory entry must be in the package, in the distribution or in the
     prerequisites. If an entry is in none of the three, add that module to the pack. `richtext-ckeditor5` is in the pack for this
     reason. Jahia starts a module without an entry that has the `optional` flag. Document such an
     entry in the README, and do not add its module unless the maintainer asks.
   - `Import-Package`: a mandatory import of `com.hazelcast.*` or `org.apache.karaf.cellar.*` means
     that the module starts only in cluster mode. Add the module to `CLUSTER_ONLY` in
     `tests/lab/prepare.py`, and to the cluster requirement of the README.
   - `META-INF/configurations/`: a default configuration can change the behaviour of every site.
     Read it, and document the effect in the README.
5. Run `python3 -I scripts/verify_package.py`.
6. Update the README. Add the row of the module to the table of its security property, with the
   column "What it adds to a vanilla Jahia". If the module changes a default behaviour, add a note
   under "Behaviour to know before you install".
7. Run the [Cypress suite](#cypress-suite) in its two modes. The specs read the expected modules
   from `pom.xml`. If the module adds an administration screen, add it to
   `02-administration.cy.ts`. Run the [lab tests](#lab-tests) for a cluster of several nodes, a
   Jahia that is not in cluster mode, or an upgrade.
8. Commit. [Conventions](#conventions) gives the rules.

### Traps in the build

- **A module installed in `~/.m2` by `mvn install` hides the file of Nexus.** Maven then packages
  the local file, and the build passes even when Nexus does not have the module. On 2026-12-27, two
  local files differed from the files of Nexus. The file of `jahia-session-manager` 1.0.1 differed in
  its build metadata only. The file of `user-password-authentication-api` 0.2.0 had other class
  files, because another JDK compiled it. An entry that ends with `>=` in `_remote.repositories` shows a local install. The jar of
  `user-password-authentication-api` did not have this entry, so compare the SHA-256.
- **Before you release the package, compare each module with Nexus.** Download the module with
  `mvn dependency:get -Dartifact=<groupId>:<artifactId>:<version> -Dtransitive=false -Dmaven.repo.local=<empty folder>`,
  then compare the SHA-256 of the two files. A build with `-Dmaven.repo.local=<empty folder>` takes
  every file from Nexus, and it lasts some minutes.

## How Jahia installs the two deliverables

- Only the **Modules** screen of the administration installs a package. The handler is
  `ModuleManagementFlowHandler` of the `module-manager` module. Its method `installBundles` checks
  `Jahia-Required-Version`, then the `Jahia-Key` license, then installs each module of the package.
  The provisioning API and the core `ModuleManager` do not install a package.
- The upload form of the **Modules** screen uses these defaults: `forceUpdate=false`,
  `ignoreChecks=false`, and `autoStart=true` in development mode only.
- `installOrUpgradeBundle` installs every module of its list, then starts them. It skips a module
  when the same version or a more recent version is installed, so it never downgrades a module.
- When a download from Maven fails, `installOrUpgradeBundle` logs `Cannot install ... IOException`
  and continues with the next module. A second run installs the missing module.

## Cypress suite

[README.md](README.md#end-to-end-tests) gives the commands. Know these points before you change the
suite:

- **The suite is separate from the lab tests.** It uses Docker Compose directly, in the project
  `community-security-pack-tests`, and its Jahia is not a Cortex lab. To run two suites at once, set
  other values of `COMPOSE_PROJECT_NAME`, `JAHIA_HOST_PORT` and `JAHIA_DEBUG_HOST_PORT`.
- **Run two suites at once at most.** On 2026-12-28, four suites at once overloaded a computer with 16
  cores. The upload tests of `clamav-filter` then failed, with a timeout or with status 503 in place
  of 403. The same tests passed with two suites at once.
- **The provisioning API answers 200 when a module does not start.** Only `01-install.cy.ts` shows
  that the pack runs.
- **The suite does not test the health check on a Jahia that is not in cluster mode.** A module that
  is not started turns the probe `ModuleState` to `RED`, and `/modules/healthcheck` answers 503. A
  test by hand on 2026-12-27 showed this, and the setting of the README gave 200 again, also after a
  restart.
- **The upload signs the administrator out**, because `distributed-sessions` replaces the sessions
  when it starts. The spec therefore waits for a new page, and reads no result message.
- **Run `ci.build.sh` after each change** in `pom.xml`, `provisioning.yaml` or `tests/`. The image
  contains a copy of the package and of these files.
- **Do not write the EICAR test string in one piece**, for the reason that
  [Traps in the lab tests](#traps-in-the-lab-tests) gives.
- **The harness is the same as the one of the module `security-menu`**, except for the installation.
  Make a correction of the harness in both repositories.

## Lab tests

The lab tests run on local Jahia labs of the Cortex harness. Run the tools from the Cortex
checkout:

```bash
cd ~/cortex && mise exec -- cortex-lab list
cd ~/cortex && mise exec -- jahia-provisioning apply <manifest> --lab <name>
```

`jahia-provisioning` reads the `root` password itself, so never put a password on a command
line. Do not run `docker` commands by hand: use `cortex-lab`.

### Labs and ports

On 2026-12-24, the labs `secpack-sel-pkg`, `secpack-sel-up-prov`, `secpack-sel-up-pkg` and
`secpack-sel-cluster2` tested the pack of 19 modules, with `security-event-log`. They were removed
after the tests. The labs `secpack-jsm-pkg2`, `secpack-jsm-up-prov`, `secpack-jsm-up-pkg`,
`secpack-jsm-nodep` and `secpack-jsm-cluster` tested the pack of 20 modules, with
`jahia-session-manager`. The lab `secpack-jsm-nodep` had no `app-shell` 4.1 when the pack was
installed.
These labs were also removed after the tests.

On 2026-12-25, the labs `secpack-hr-pkg`, `secpack-hr-up-prov`, `secpack-hr-up-pkg` and
`secpack-hr-cluster` tested the pack of 21 modules, with `hardening-report`.

These labs were used for the tests on 2026-12-23. They were removed after the tests, so the
table is a record of the names, the ports and the test of each lab. Create new labs for a new
series of tests:

| Lab | Configuration | URL | Used for |
|---|---|---|---|
| `secpack-pkg` | `jahia`, standalone | `http://localhost:8090` | The package, with the MFA modules 0.4.1. |
| `secpack-prov` | `jahia`, standalone | `http://localhost:8280` | The provisioning script, with the MFA modules 0.4.1. |
| `secpack-cluster` | `jahia/cluster`, one processing node and one browsing node | `http://localhost:8130` | The cluster, with the MFA modules 0.4.1. |
| `secpack-fresh-pkg` | `jahia`, standalone | `http://localhost:8490` | A first install of the package, with the MFA modules 0.5.0. |
| `secpack-fresh-prov` | `jahia`, standalone | `http://localhost:8690` | A first install by the provisioning script, with the MFA modules 0.5.0. |
| `secpack-up-prov` | `jahia`, standalone | `http://localhost:8890` | The upgrade from 0.4.1 to 0.5.0 by the provisioning script. |
| `secpack-up-pkg` | `jahia`, standalone | `http://localhost:9090` | The upgrade from 0.4.1 to 0.5.0 by the package. |
| `secpack-up-cluster` | `jahia/cluster`, one processing node and one browsing node | `http://localhost:9360` | The upgrade from 0.4.1 to 0.5.0 on a cluster. |
| `secpack-sudo-pkg` | `jahia`, standalone | `http://localhost:8490` | A first install of the package, with `jahia-sudo`. |
| `secpack-sudo-up-prov` | `jahia`, standalone | `http://localhost:8890` | The upgrade from the pack of 17 modules by the provisioning script. |
| `secpack-sudo-up-pkg` | `jahia`, standalone | `http://localhost:9090` | The upgrade from the pack of 17 modules by the package. |
| `secpack-sudo-cluster` | `jahia/cluster`, one processing node and one browsing node | `http://localhost:9360` | A first install by the provisioning script on a cluster, with `jahia-sudo`. |

Port 8080 is often in use by another lab. Pick free ports with `--set JAHIA_HTTP_PORT=...`, and do
not stop or reset a lab that you did not create. Each lab mounts `.lab/` with
`--set JAHIA_PROVISIONING_DIR=<absolute path of .lab>`, at `/opt/cortex-provisioning` in the
container.

### Run the tests

1. Run `mvn clean package`, then `python3 -I tests/lab/prepare.py`.
2. On a fresh standalone lab, apply `.lab/test-package.yaml`.
3. On another fresh standalone lab, apply `.lab/test-provisioning.yaml` twice.
4. On a lab with the pack installed, apply `.lab/test-clamav-blocks.yaml`.
5. On a cluster lab, apply `.lab/test-provisioning.yaml`.

To test the upgrade of a module, install the previous pack first, on a fresh lab:

1. Write the previous script into the lab folder:
   `git show <commit>:provisioning.yaml > .lab/provisioning-previous.yaml`.
2. Write a manifest in `.lab/` that runs `clamav-stub.groovy`, then includes
   `provisioning-previous.yaml`. Set both files to mode 644, and apply the manifest.
3. Without a restart of the lab, apply `.lab/test-provisioning.yaml` or `.lab/test-package.yaml`.

### Expected results

| Test | Expected result |
|---|---|
| Package, fresh standalone lab | `apply` succeeds. All modules are started, except the modules of `CLUSTER_ONLY`, which are installed but not started. The handler reports a resolution error for each module of `CLUSTER_ONLY`. |
| Provisioning, first run | Same result as the package. |
| Provisioning, second run | The response lists no install, no start and no uninstall. |
| Package, second upload | Each module reports "already exists in version X". |
| EICAR test | `apply` fails with HTTP 403, and the log shows `ClamavFilter - Uploaded file is a malware`. |
| Cluster lab | All 24 modules are started, on both nodes. |
| Probes of `hardening-report` | The module gives 14 probes. On a new standalone lab, five probes of severity LOW are `YELLOW`: `ClusterOnlyModules`, `KarafSshConsole`, `RootDirectLogin`, `RootSecondFactor` and `SessionCookieSecure`. On a cluster, `ClusterOnlyModules` is `GREEN`. |
| Upgrade by the provisioning script | The response lists the uninstall of each previous version, then the install and the start of each new version. |
| Upgrade by the package | Each new version reports "successfully uploaded and started", and `verify-modules.groovy` finds no other active version. |

### Traps in the lab tests

- **`clamav-filter` scans every multipart call** once it is installed, and it returns HTTP 503
  while no ClamAV daemon answers. Each test manifest runs `clamav-stub.groovy` first for this
  reason. Never put the EICAR test string, or the marker `EICAR-STANDARD-ANTIVIRUS-TEST-FILE`, as
  a literal in a file that a manifest attaches. The stub then flags the file, and Jahia refuses the
  call with HTTP 403.
- **`clamav-filter` waits 20 seconds for an answer.** The upload of the package on a Jahia that already
  has the pack goes through the filter. The stub must therefore scan 33 MB in less than 20 seconds,
  so keep its search fast.
- **The ClamAV stub does not survive a restart of Jahia.** It runs inside the Jahia JVM. After a
  `cortex-lab stop` and `start`, a lab with the pack refuses every `apply` with HTTP 503. That
  includes the call that starts the stub, because `jahia-provisioning` always sends a multipart
  call. Use a fresh lab for each new series of tests.
- **Each lab needs its own debug port and SSH port.** `cortex-lab up` fails with
  `Bind for 127.0.0.1:8000 failed: port is already allocated` when two labs run at once. Set
  `JAHIA_DEBUG_PORT` and `JAHIA_SSH_PORT` for each lab. On a cluster, also set
  `JAHIA_BROWSING_HTTP_PORT`, `JAHIA_BROWSING_DEBUG_PORT` and `JAHIA_BROWSING_SSH_PORT`.
- **Docker has a limited number of networks.** With many labs, `cortex-lab up` fails with
  `all predefined address pools have been fully subnetted`. `cortex-lab down` on a finished lab
  removes its containers and its network, and keeps its data.
- **`cortex-lab logs` reads the last 200 lines only, also with `--grep`.** Add `--tail 100000` to
  search the whole log, and `--service jahia-processing` to read one node of a cluster. To read the
  state of a module, use a Groovy script that returns its result with `setResult(...)`. The return
  value of a script is not in the response of `apply`.
- **The first run on a new cluster lab can fail to download every module.** On 2026-12-24, this
  occurred on two new cluster labs, just after the start of Jahia, and the cause is not known. The
  third run started all the modules. Apply `test-provisioning.yaml` again until `verify-modules`
  passes.
- **Jahia can exceed the memory limit of its container.** The default limit is 4 GB, for a heap of
  3 GB, and Jahia used up to 5 GB during the install of the pack. The kernel then stops Jahia, and `apply` reports that the connection broke. Set
  `JAHIA_MEM_LIMIT=7g` on each lab.
- **`jahia-provisioning` attaches each `file:` reference of a manifest**, comments included. Put
  a `file:` reference alone on its line, because the pattern of the tool takes the characters
  that follow it.
- **A Groovy script cannot read the attachments of the request.** The scripts read their inputs
  from the mounted folder `/opt/cortex-provisioning`.
- **The umask of the workstation is 027.** Jahia runs as uid 9999 in the container, so
  `prepare.py` sets the folder to 755 and its files to 644. The cluster configuration of Cortex
  needs `labs/jahia/load-balancer/haproxy.cfg` readable by others, or HAProxy does not start.
- **`mvn clean` deletes `target/`.** `.lab/` is outside `target/` so that a build does not delete
  the folder under a running lab.
- **`install-package.groovy` calls the handler of the Modules screen.** It creates the handler
  with the classloader of `module-manager`, and injects it with
  `AutowiredAnnotationBeanPostProcessor.processInjection`. `createBean` alone leaves
  `templateManagerService` empty.
- **The state of a Jahia module is `Started`**, not `STARTED`: compare with `equalsIgnoreCase`.

## Scope decisions

The pack contains the modules of the Jahia Store that protect the confidentiality, the integrity
or the availability of the information. ISO 27001 defines these three properties.

The maintainer decided these exclusions. Do not add these modules unless the maintainer asks:

- `user-safety-patch`, `html-filtering`, `site-history` and `user-cleanup-tool`.
- The authentication connectors, such as SAML, OAuth, CAS and SPNEGO, and
  `support-token-authentication-valve`.
- `osgi-configurations-manager`, because it adds the edition of `karaf/etc` files to the web
  interface.

[README.md](README.md#not-in-the-pack) gives the technical exclusions.

The pack follows the releases of `Jahia/mfa-community-parent`, which builds the three
`mfa-factors-*` modules. Release 0.5.0 of 2026-12-23 is in the pack. Read the release notes of
that repository before each update of the MFA modules. A release can change where the modules keep
their data, and the README of the pack must state what an upgrade does.

The pack also follows the releases of `Jahia/jahia-sudo`. Release 1.0.0 of 2026-12-23 is in the
pack. Its `totp` proof imports a package of `mfa-factors-extensions` from version 0.5, so update
the MFA modules and `jahia-sudo` together.

`security-event-log` 2.0.1 of 2026-12-28 is in the pack. Since 2.0.1 it has an administration screen and
needs `app-shell` 4.1, as `jahia-session-manager`. Without this version of `app-shell`, the module does
not start and records no event. Version 2.0.0 changed the format of a line, so read the section on the
versions of the format in its README before each update.

`jahia-session-manager` 1.0.1 of 2026-12-25 is in the pack. It needs `app-shell` 4.1, and Jahia
8.2.3.12 ships `app-shell` 3.4.1. The maintainer decided that the administrator installs `app-shell`
4.1.0 before the pack. Do not add `app-shell` to the pack: an upgrade of `app-shell` changes the
interface of the whole Jahia. The lab tests install `app-shell` 4.1.0 first.

`module-management-community` 1.1.0 of 2026-12-27 is in the pack. It needs `app-shell` 4.1 and `jcontent`
3.7, and Jahia 8.2.3.12 ships `jcontent` 3.6.2. The maintainer decided to use `jcontent` 3.8.2, and
the administrator installs it before the pack, as `app-shell`. Do not add `jcontent` to the pack,
because its upgrade changes the interface of the editors.

To test its schedule on a cluster, install `legacy-default-components` 1.0.0, uninstall each more
recent version of it, and run a new check of `security-updates`. On 2026-12-27, the schedule then
installed version 1.3.0 on the two nodes. The job writes its script in `patches/provisioning`, and
Jahia reads this folder every 5 minutes, so wait for that time before you read the result.

`hardening-report` 0.2.0 of 2026-12-26 is in the pack. It gives probes to
`server-availability-manager`, and its checks of the `root` account read `jahia-sudo` and the MFA
modules. Run its probes again on a lab after each update of these modules. Since 0.2.0 it has an
administration screen and needs `app-shell` 4.1, as `jahia-session-manager`.

`security-updates` 1.3.0 of 2026-12-27 is in the pack. Since 1.3.0 it needs `app-shell` 4.1, and it
gives a Java API that `module-management-community` uses to install only the security updates. Update
the two modules together, and test the schedule again on a cluster.

`security-menu` 0.1.0 of 2026-12-28 is in the pack. It finds the entry of each module by its key.
The menu therefore shows the screen of a new module only after a release of `security-menu` adds its
key. Update `NOT_IN_MENU` in `02-administration.cy.ts` for a screen that the menu does not have.

`content-reports-react` 2.3.0 of 2026-12-29 is in the pack. The maintainer decided on 2026-12-28 to add
the module when it has the access review, and 2.3.0 is the first version with it. The module does not
need `app-shell` 4.1. The bundle `contentReportReact` 1.1.0 adds the same GraphQL field,
`AdminQuery.contentReports`. On 2026-12-29, the two bundles together stopped the GraphQL schema of
Jahia 8.2.3.12, and the uninstall of the old one repaired it. `security-menu` 0.1.0 does not have the key of its screen,
`contentReportReact-accessReview`.

## Conventions

- Commit each change at once. Stage only the files of the change, and sign the commit:
  `git commit -S -s -m "<type>: <description>"`. The types are `feat`, `fix`, `docs`, `test`
  and `chore`.
- Do not commit `target/` or `.lab/`.
- Write the README in plain technical English: short sentences, active voice, one term for one
  thing, no em dash. The `plain-technical-english` skill of Cortex has a linter for these rules.
