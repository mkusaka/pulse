#!/bin/sh
# Run during the network-enabled environment setup phase.
set -eu
if [ -n "${SSL_CERT_FILE:-}" ]; then export GIT_SSL_CAINFO="$SSL_CERT_FILE"; fi
if ! command -v zsh >/dev/null || ! command -v clang >/dev/null || ! command -v ld.lld >/dev/null; then
  apt-get update
  apt-get install -y zsh clang lld
fi
sh scripts/setup.sh
reference="$(dirname "$PWD")/atuin"
if [ ! -d "$reference/.git" ]; then
  git clone --depth 1 https://github.com/atuinsh/atuin.git "$reference"
fi
git -C "$reference" rev-parse HEAD
