#!/usr/bin/env python3
"""Check a built Community Security Pack jar against pom.xml.

Usage: python3 -I scripts/verify_package.py [path/to/package.jar]

With no argument, the script checks the one *.jar in target/ that is not a sources jar.
It exits with status 1 and lists every problem when a check fails.
"""
import io
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POM_NS = {"m": "http://maven.apache.org/POM/4.0.0"}
EXPECTED_PACKAGE_NAME = "Community Security Pack"
REQUIRED_PACKAGE_HEADERS = (
    "Jahia-Package-ID",
    "Jahia-Package-Name",
    "Jahia-Package-Version",
    "Jahia-Required-Version",
    "Jahia-Package-License",
    "Jahia-Package-Description",
)
# Modules that the standard Jahia 8.2.3 distribution already provides
# (jahia-pack core-modules and additional-modules), so the pack need not ship them.
DISTRIBUTION_MODULES = frozenset({
    "default", "graphql-dxm-provider", "serverSettings", "siteSettings",
    "jcontent", "app-shell", "richtext-ckeditor5",
})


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
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def pom_dependencies() -> dict:
    """Return {artifactId: version} for every dependency declared in pom.xml."""
    root = ET.parse(ROOT / "pom.xml").getroot()
    deps = root.findall("m:dependencies/m:dependency", POM_NS)
    return {d.findtext("m:artifactId", namespaces=POM_NS): d.findtext("m:version", namespaces=POM_NS) for d in deps}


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
            headers = parse_manifest(module.read("META-INF/MANIFEST.MF"))
        name = headers.get("Bundle-SymbolicName", "").split(";")[0]
        if not name:
            problems.append(f"{entry}: no Bundle-SymbolicName, not a valid bundle")
            continue
        bundles[name] = headers
    return bundles


def check_package_headers(headers: dict, problems: list) -> None:
    for key in REQUIRED_PACKAGE_HEADERS:
        if not headers.get(key):
            problems.append(f"package manifest: missing {key}")
    if headers.get("Jahia-Package-Name") != EXPECTED_PACKAGE_NAME:
        problems.append(f"package manifest: Jahia-Package-Name is {headers.get('Jahia-Package-Name')!r}")


def check_bundles(bundles: dict, expected: dict, required: str, problems: list) -> None:
    for artifact, version in expected.items():
        found = bundles.get(artifact)
        if found is None:
            problems.append(f"{artifact}: declared in pom.xml but missing from the package")
        elif found.get("Bundle-Version") != version and found.get("Bundle-Version") != f"{version}.0":
            problems.append(f"{artifact}: packaged {found.get('Bundle-Version')}, pom.xml pins {version}")
    for name, headers in bundles.items():
        if name not in expected:
            problems.append(f"{name}: in the package but not declared in pom.xml")
        needs = headers.get("Jahia-Required-Version", "0")
        if version_tuple(needs) > version_tuple(required):
            problems.append(f"{name}: requires Jahia {needs}, the package declares {required}")
        for dep in filter(None, headers.get("Jahia-Depends", "").split(",")):
            dep_name = dep.split("=")[0].strip()
            if dep_name not in bundles and dep_name not in DISTRIBUTION_MODULES:
                problems.append(f"{name}: depends on {dep_name}, which neither the package nor the distribution provides")


def main() -> int:
    jar = Path(sys.argv[1]) if len(sys.argv) > 1 else find_package_jar()
    problems = []
    with zipfile.ZipFile(jar) as package:
        headers = parse_manifest(package.read("META-INF/MANIFEST.MF"))
        check_package_headers(headers, problems)
        bundles = read_bundles(package, problems)
    check_bundles(bundles, pom_dependencies(), headers.get("Jahia-Required-Version", "0"), problems)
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
