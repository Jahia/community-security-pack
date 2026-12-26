#!/bin/bash
# Copies the pack into artifacts/, and builds the image that runs the tests. Run `mvn clean package` first.
set -euo pipefail
cd "$(dirname "$0")"
source ./set-env.sh

# The specs read the expected versions from pom.xml. The lab tests use the same ClamAV stub.
mkdir -p artifacts
packages=(../target/community-security-pack-*-package.jar)
if [[ ${#packages[@]} -ne 1 || ! -f "${packages[0]}" ]]; then
  echo "Expected one package jar in target/: run mvn clean package" >&2
  exit 1
fi
cp "${packages[0]}" artifacts/community-security-pack-package.jar
cp ../pom.xml ../provisioning.yaml lab/clamav-stub.groovy artifacts/

# The host network: with rootless Docker, name resolution in the default network can take longer
# than the 10 seconds that Corepack waits for Yarn.
docker build --network host -t "${TESTS_IMAGE}" .
