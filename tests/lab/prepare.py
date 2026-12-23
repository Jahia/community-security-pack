#!/usr/bin/env python3
"""Assemble .lab/, the folder a test lab mounts at /opt/cortex-provisioning.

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

# Outside target/, so that "mvn clean" never deletes a folder that a running lab mounts.
LAB = ROOT / ".lab"
TEST_FILES = (
    "clamav-stub.groovy", "install-package.groovy", "verify-modules.groovy",
    "test-package.yaml", "test-provisioning.yaml", "test-clamav-blocks.yaml",
)
# Modules that start only on a clustered Jahia: on a standalone one, the test expects them
# installed at their pinned version, but not started. README.md states why.
CLUSTER_ONLY = ("brute-force-login-protection", "distributed-sessions")
# The EICAR antivirus test file, built from parts so that this repository never holds the signature.
EICAR = "X5O!P%@AP[4\\PZX54(P^)7CC)7}$" + "EICAR-STANDARD-ANTIVIRUS" + "-TEST-FILE!$H+H*"


def main() -> int:
    jar = verify_package.find_package_jar()
    LAB.mkdir(parents=True, exist_ok=True)
    for stale in LAB.glob("*-package.jar"):
        stale.unlink()
    shutil.copy2(jar, LAB / jar.name)
    shutil.copy2(ROOT / "provisioning.yaml", LAB / "provisioning.yaml")
    for name in TEST_FILES:
        shutil.copy2(Path(__file__).parent / name, LAB / name)
    (LAB / "eicar.txt").write_text(EICAR, encoding="ascii")
    (LAB / "cluster-only-modules.txt").write_text("\n".join(CLUSTER_ONLY) + "\n", encoding="ascii")
    _, coordinates = verify_package.read_pom()
    lines = [f"{artifact}={version}" for _, artifact, version in sorted(coordinates, key=lambda c: c[1])]
    (LAB / "expected-modules.properties").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Jahia runs as another user in its container: it needs read access to the mounted folder.
    LAB.chmod(0o755)
    for path in LAB.iterdir():
        path.chmod(0o644)
    print(f"{LAB}: {jar.name}, provisioning.yaml, {len(lines)} expected modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
