#!/bin/bash
set -euo pipefail
cd "$SRCROOT/.."
out="$TARGET_BUILD_DIR/$UNLOCALIZED_RESOURCES_FOLDER_PATH"
mkdir -p "$out"
export COPYFILE_DISABLE=1
tar -cf "$out/sources.tar" build.sh tools/arm64-profile tools/pulsar-package tools/pontis-boot config artwork/splash.png artwork/splash.svg
cp Mac/guest.sh artwork/pulsar/logo/P1-noir.png "$out/"
