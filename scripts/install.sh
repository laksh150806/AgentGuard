#!/bin/sh
set -eu
umask 077
python3 -m venv .venv
.venv/bin/python -m pip install --no-deps .
data=${AG_DATA:-artifacts/private}
mkdir -p "$(dirname "$data")"
if [ ! -e "$data" ]; then
  .venv/bin/python -m agentguard.admin init "$data"
fi
