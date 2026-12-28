#!/usr/bin/env bash
# Lean, exactly the version in core/lean-toolchain, checked against its checksum. Prints the folder with its programs.
set -euo pipefail
version=4.24.0
sum=b14f5e5159219dd1a1956c3b806813319f5e94ccd5bdfd56f54520609a5bb5ec
to="${1:-$HOME/lean}"
grep -q "v$version$" core/lean-toolchain || { echo "core/lean-toolchain names another version" >&2; exit 1; }
if [ ! -x "$to/lean-$version-linux/bin/lake" ]; then
  mkdir -p "$to"
  curl -fsSL "https://github.com/leanprover/lean4/releases/download/v$version/lean-$version-linux.tar.zst" -o "$to/lean.tar.zst"
  echo "$sum  $to/lean.tar.zst" | sha256sum -c - >&2
  tar --zstd -xf "$to/lean.tar.zst" -C "$to"
  rm "$to/lean.tar.zst"
fi
echo "$to/lean-$version-linux/bin"
