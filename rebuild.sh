#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
blender_bin=${BLENDER:-blender}

printf '%s\n' 'Validating extension manifest...'
"$blender_bin" --factory-startup --command extension validate extension

printf '%s\n' 'Running Blender smoke tests...'
"$blender_bin" -b -t 1 --factory-startup --python-exit-code 1 --python tests/blender_smoke.py

# The validated manifest is the single source for the release version.
version=$(sed -nE 's/^[[:space:]]*version[[:space:]]*=[[:space:]]*"([0-9]+\.[0-9]+\.[0-9]+)"[[:space:]]*(#.*)?$/\1/p' extension/blender_manifest.toml)
if [[ ! $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    printf '%s\n' 'Expected a single numeric MAJOR.MINOR.PATCH version in extension/blender_manifest.toml.' >&2
    exit 1
fi

mkdir -p build
tmp_dir=$(mktemp -d build/.jdc-tools-build.XXXXXX)
trap 'rm -rf -- "$tmp_dir"' EXIT
package="build/jdc-tools-${version}.zip"
printf '%s\n' 'Building extension package...'
"$blender_bin" --factory-startup --command extension build --source-dir extension --output-file "$tmp_dir/jdc-tools-${version}.zip"
mv -f -- "$tmp_dir/jdc-tools-${version}.zip" "$package"
printf 'Package ready: %s\n' "$package"
