#!/bin/sh
set -eu
export PATH="$PWD/.tools:$PATH"
blood check
blood test
blood build --release -o pulse
zsh -n shell/pulse.zsh
python3 tests/test_pulse.py -v
