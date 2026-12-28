#!/bin/sh
set -eu
umask 077
cd "$(git rev-parse --show-toplevel)"
revision=$(git rev-parse --verify HEAD)
target=artifacts/review-$revision
mkdir -p artifacts
mkdir "$target"
git archive --format=tar.gz --prefix=AgentGuard/ -o "$target/source.tar.gz" "$revision"
cd "$target"
printf '%s\n' "$revision" > REVISION
sha256sum source.tar.gz REVISION > SHA256SUMS
sha256sum -c SHA256SUMS
