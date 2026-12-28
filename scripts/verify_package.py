#!/usr/bin/env python3
"""Check a built Community Security Pack jar and provisioning.yaml against pom.xml.

Usage: python3 -I scripts/verify_package.py [path/to/package.jar]

With no argument, the script checks the one *.jar in target/ that is not a sources jar.
It also checks that provisioning.yaml installs exactly the modules that pom.xml pins.
It exits with status 1 and lists every problem when a check fails.
"""
import io
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POM_NS = {"m": "http://maven.apache.org/POM/4.0.0"}
EXPECTED_PACKAGE_NAME = "Community Security Pack"
EXPECTED_PACKAGE_ID = "community-security-pack"
PROVISIONING_FILE = ROOT / "provisioning.yaml"
MVN_URL = re.compile(r"mvn:([^/\s'\"]+)/([^/\s'\"]+)/([^/\s'\"]+)")
NUMERIC_VERSION = re.compile(r"^\d+(\.\d+)*$")
# Splits "a,b=1.0,c=[1.0,2.0)" on the commas that sit outside a version range.
DEPENDS_SEPARATOR = re.compile(r",(?![^\[(]*[\])])")
# The flag of a Jahia-Depends entry that Jahia does not need to start the module.
OPTIONAL_FLAG = "optional"
REQUIRED_PACKAGE_HEADERS = (
    "Jahia-Package-ID",
    "Jahia-Package-Name",
    "Jahia-Package-Version",
    "Jahia-Required-Version",
    "Jahia-Package-License",
    "Jahia-Package-Description",
)
# Modules that the Jahia distribution already provides, so the pack need not ship them, with the
# version of the jahia/jahia-ee:8.2.3.12 image. That image ships none of jahia-pack's
# additional-modules, such as richtext-ckeditor5, so a module listed here must be a core module.
DISTRIBUTION_MODULES = {
    "default": "8.11.0",
    "graphql-dxm-provider": "3.12.1",
    "jahia-administration": "1.13.0",
    "serverSettings": "10.0.0",
    "siteSettings": "8.15.0",
}

# Modules that the administrator installs before the pack, at the version that README.md states.
# jahia-session-manager, security-event-log, hardening-report, security-updates and
# module-management-community need app-shell 4.1, and Jahia 8.2.3.12 ships app-shell 3.4.1.
# module-management-community also needs jcontent 3.7, and Jahia 8.2.3.12 ships jcontent 3.6.2.
PREREQUISITE_MODULES = {"app-shell": "4.1.0", "jcontent": "3.8.2"}


def parse_manifest(data: bytes) -> dict:
    """Return the main attributes of a MANIFEST.MF, with continuation lines joined."""
    text = data.decode("utf-8").replace("\r\n", "\n").replace("\n ", "")
    headers = {}
    for line in text.split("\n"):
        if not line:
            break
        key, _, value = line.partition(": ")
        headers[key] = value
    return headers


def version_tuple(version: str) -> tuple:
    """Return a comparable tuple for a purely numeric version; raise ValueError otherwise."""
    if not NUMERIC_VERSION.match(version or ""):
        raise ValueError(f"not a numeric version: {version!r}")
    return tuple(int(part) for part in version.split("."))


def osgi_version(maven_version: str) -> str:
    """Return the Bundle-Version that the bundle plugin derives from a Maven version."""
    return maven_version.replace("-", ".")


def accepts(version_range: str, version: str) -> bool:
    """Tell whether a version range accepts a version. A bare "3.7.0" means 3.7.0 or later, as in OSGi."""
    if not version_range:
        return True
    actual = version_tuple(version)
    if version_range[0] not in "[(":
        return actual >= version_tuple(version_range)
    lowest, _, highest = (part.strip() for part in version_range[1:-1].partition(","))
    if version_tuple(lowest) > actual or (version_range[0] == "(" and version_tuple(lowest) == actual):
        return False
    highest = highest or (lowest if "," not in version_range else "")
    if not highest:
        return True
    return actual < version_tuple(highest) or (version_range[-1] == "]" and actual == version_tuple(highest))


def mandatory_dependencies(value: str) -> dict:
    """Return the mandatory modules of a Jahia-Depends header, each with its version range or "".

    An entry can carry a version range and the ";optional" flag, as in "a=[1.3.0,2);optional".
    Jahia starts a module without its optional dependencies, so the pack need not provide them.
    """
    entries = [entry.strip() for entry in DEPENDS_SEPARATOR.split(value or "") if entry.strip()]
    mandatory = [e for e in entries if OPTIONAL_FLAG not in (flag.strip() for flag in e.split(";")[1:])]
    pairs = [entry.split(";")[0].partition("=") for entry in mandatory]
    return {name.strip(): version_range.strip() for name, _, version_range in pairs}


def read_pom() -> tuple:
    """Return (project version, [(groupId, artifactId, version)]) read from pom.xml."""
    root = ET.parse(ROOT / "pom.xml").getroot()
    deps = root.findall("m:dependencies/m:dependency", POM_NS)
    coordinates = [
        tuple(d.findtext(f"m:{field}", namespaces=POM_NS) for field in ("groupId", "artifactId", "version"))
        for d in deps
    ]
    return root.findtext("m:version", namespaces=POM_NS), coordinates


def find_package_jar() -> Path:
    candidates = [p for p in (ROOT / "target").glob("*.jar") if not p.name.endswith("-sources.jar")]
    if len(candidates) != 1:
        sys.exit(f"Expected one package jar in target/, found {len(candidates)}: run 'mvn clean package' first.")
    return candidates[0]


def read_bundles(package: zipfile.ZipFile, problems: list) -> dict:
    """Return {symbolicName: manifest headers} for every module jar in the package."""
    bundles = {}
    for entry in package.namelist():
        if entry.endswith(".tgz"):
            problems.append(f"{entry}: Jahia's package installer ignores .tgz entries")
        if not entry.endswith(".jar"):
            continue
        with zipfile.ZipFile(io.BytesIO(package.read(entry))) as module:
            if "META-INF/MANIFEST.MF" not in module.namelist():
                problems.append(f"{entry}: no META-INF/MANIFEST.MF, not a valid bundle")
                continue
            headers = parse_manifest(module.read("META-INF/MANIFEST.MF"))
        name = headers.get("Bundle-SymbolicName", "").split(";")[0].strip()
        if not name:
            problems.append(f"{entry}: no Bundle-SymbolicName, not a valid bundle")
            continue
        if name in bundles:
            problems.append(f"{entry}: a second jar for bundle {name}")
            continue
        bundles[name] = headers
    return bundles


def check_package_headers(headers: dict, project_version: str, problems: list) -> None:
    for key in REQUIRED_PACKAGE_HEADERS:
        if not headers.get(key):
            problems.append(f"package manifest: missing {key}")
    expected = {
        "Jahia-Package-Name": EXPECTED_PACKAGE_NAME,
        "Jahia-Package-ID": EXPECTED_PACKAGE_ID,
        "Jahia-Package-Version": project_version,
    }
    for key, value in expected.items():
        if headers.get(key) != value:
            problems.append(f"package manifest: {key} is {headers.get(key)!r}, expected {value!r}")


def check_versions(bundles: dict, expected: dict, problems: list) -> None:
    for artifact, version in expected.items():
        found = bundles.get(artifact)
        if found is None:
            problems.append(f"{artifact}: declared in pom.xml but missing from the package")
            continue
        packaged = found.get("Bundle-Version")
        if packaged not in (osgi_version(version), f"{osgi_version(version)}.0"):
            problems.append(f"{artifact}: packaged {packaged}, pom.xml pins {version}")
    for name in bundles:
        if name not in expected:
            problems.append(f"{name}: in the package but not declared in pom.xml")


def check_required_version(bundles: dict, required: str, problems: list) -> None:
    """The package must require exactly the highest Jahia version that a bundled module requires."""
    try:
        highest = max(
            (version_tuple(h.get("Jahia-Required-Version", "0")), name) for name, h in bundles.items()
        ) if bundles else None
        declared = version_tuple(required)
    except ValueError as error:
        problems.append(f"Jahia-Required-Version: {error}")
        return
    if highest and highest[0] != declared:
        shown = ".".join(map(str, highest[0]))
        problems.append(
            f"package requires Jahia {required}, but the highest module requirement is {shown} ({highest[1]}): "
            "set the jahia-packages-parent version to it")


def check_dependencies(bundles: dict, problems: list) -> None:
    packaged = {name: headers.get("Bundle-Version", "") for name, headers in bundles.items()}
    available = {**DISTRIBUTION_MODULES, **PREREQUISITE_MODULES, **packaged}
    for name, headers in bundles.items():
        for dep_name, version_range in mandatory_dependencies(headers.get("Jahia-Depends", "")).items():
            if dep_name not in available:
                problems.append(f"{name}: depends on {dep_name}, which is not in the package, the distribution or the prerequisites")
            elif not accepts(version_range, available[dep_name]):
                problems.append(f"{name}: depends on {dep_name}={version_range}, but the pack relies on {available[dep_name]}")


def check_provisioning(coordinates: list, problems: list) -> None:
    """provisioning.yaml must install exactly the modules and versions that pom.xml pins."""
    if not PROVISIONING_FILE.is_file():
        problems.append(f"{PROVISIONING_FILE.name}: missing")
        return
    lines = [line.split("#", 1)[0] for line in PROVISIONING_FILE.read_text(encoding="utf-8").splitlines()]
    urls = [match.groups() for line in lines for match in MVN_URL.finditer(line)]
    for duplicate in sorted({url for url in urls if urls.count(url) > 1}):
        problems.append(f"{PROVISIONING_FILE.name}: installs {'/'.join(duplicate)} more than once")
    for group, artifact, version in sorted(set(coordinates) - set(urls)):
        problems.append(f"{PROVISIONING_FILE.name}: does not install {group}/{artifact}/{version} from pom.xml")
    for group, artifact, version in sorted(set(urls) - set(coordinates)):
        problems.append(f"{PROVISIONING_FILE.name}: installs {group}/{artifact}/{version}, which pom.xml does not pin")


def main() -> int:
    jar = Path(sys.argv[1]) if len(sys.argv) > 1 else find_package_jar()
    problems = []
    with zipfile.ZipFile(jar) as package:
        headers = parse_manifest(package.read("META-INF/MANIFEST.MF"))
        project_version, coordinates = read_pom()
        check_package_headers(headers, project_version, problems)
        bundles = read_bundles(package, problems)
    check_versions(bundles, {artifact: version for _, artifact, version in coordinates}, problems)
    check_required_version(bundles, headers.get("Jahia-Required-Version", "0"), problems)
    check_dependencies(bundles, problems)
    check_provisioning(coordinates, problems)
    if problems:
        print(f"FAIL {jar.name}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"OK {jar.name}: {len(bundles)} modules, requires Jahia {headers['Jahia-Required-Version']}")
    for name in sorted(bundles):
        print(f"  - {name} {bundles[name].get('Bundle-Version')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
