#!/bin/sh
set -eu
data=${AG_DATA:-artifacts/private}
exec .venv/bin/python -m agentguard.monitor --require-existing --db "$data/monitor.db" --tokens-file "$data/tokens.json"
