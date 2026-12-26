#!/bin/sh
# Install a checksum-pinned compiler into a project-local prefix.
set -eu
version=0.0.24
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) platform=linux-x86_64 ;;
  Linux-aarch64|Linux-arm64) platform=linux-arm64 ;;
  Darwin-arm64) platform=macos-arm64 ;;
  *) echo "Unsupported Blood host" >&2; exit 1 ;;
esac
root="$PWD/.tools"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
archive=blood-$version-$platform.tar.gz
curl -fsSL --retry 3 "https://github.com/anomalyco/blood/releases/download/v$version/$archive" -o "$tmp/$archive"
grep -F "  $archive" scripts/checksums.txt > "$tmp/check"
(cd "$tmp" && shasum -a 256 -c check)
mkdir -p "$root"
tar -xzf "$tmp/$archive" -C "$root"
"$root/blood" --version
