#!/bin/sh
set -eu
for path in health ready; do
  curl --noproxy 127.0.0.1 --max-time 5 -fsS "http://127.0.0.1:8765/$path"
done
