#!/bin/bash
# Build a development copy of the patched libfprint in work/libfprint (nothing is installed).
# Needed only for scripts/collect-images.sh and scripts/measure-matching.sh.
# Build tools: sudo pacman -S --needed git meson ninja gobject-introspection glib2-devel doctest opencv
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
COMMIT=07306bbc9256942595e31fb0f407b364ffa24d07
SRC="$ROOT/work/libfprint"
mkdir -p "$ROOT/work"
if [ ! -d "$SRC/.git" ]; then
  git clone https://github.com/goodix-fp-linux-dev/libfprint.git "$SRC"
  git -C "$SRC" checkout -q "$COMMIT"
  git -C "$SRC" apply "$ROOT"/packaging/arch/*.patch
fi
meson setup "$SRC/build" "$SRC" --buildtype=release -Ddrivers=elanspi -Dudev_rules=disabled -Ddoc=false -Dgtk-examples=false
ninja -C "$SRC/build"
echo "Built: $SRC/build/libfprint/libfprint-2.so"
