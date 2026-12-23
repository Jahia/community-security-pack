#!/usr/bin/env python3
"""Assemble target/lab/, the folder a test lab mounts at /opt/cortex-provisioning.

Usage: python3 -I tests/lab/prepare.py   (after 'mvn clean package')

It copies the package jar, provisioning.yaml and the test scripts, and writes
expected-modules.properties (symbolic name = version) from pom.xml.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_package  # noqa: E402

LAB = ROOT / "target" / "lab"
TEST_FILES = ("install-package.groovy", "verify-modules.groovy", "test-package.yaml", "test-provisioning.yaml")


def main() -> int:
    jar = verify_package.find_package_jar()
    LAB.mkdir(parents=True, exist_ok=True)
    for stale in LAB.glob("*-package.jar"):
        stale.unlink()
    shutil.copy2(jar, LAB / jar.name)
    shutil.copy2(ROOT / "provisioning.yaml", LAB / "provisioning.yaml")
    for name in TEST_FILES:
        shutil.copy2(Path(__file__).parent / name, LAB / name)
    _, coordinates = verify_package.read_pom()
    lines = [f"{artifact}={version}" for _, artifact, version in sorted(coordinates, key=lambda c: c[1])]
    (LAB / "expected-modules.properties").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{LAB}: {jar.name}, provisioning.yaml, {len(lines)} expected modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
