#!/bin/bash
# Publish / update the AUR package "asus-vivobook-fingerprint" from packaging/arch.
# One-time preparation (by you): AUR account + SSH key, see README "Publishing to the AUR".
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/packaging/arch"
PKG=$(sed -n 's/^pkgname=//p' "$SRC/PKGBUILD")
DEST="$ROOT/work/aur-$PKG"

# keep checksums and .SRCINFO in step with the files
(cd "$SRC" && updpkgsums 2>/dev/null || true; makepkg --printsrcinfo > .SRCINFO)

if [ ! -d "$DEST/.git" ]; then
  git clone "ssh://aur@aur.archlinux.org/$PKG.git" "$DEST"
fi
git -C "$DEST" pull --ff-only 2>/dev/null || true
cp "$SRC"/{PKGBUILD,.SRCINFO,*.patch,*.conf,*.install,vivobook-fingerprint-setup} "$DEST/"
# use the same (private no-reply) identity as this GitHub repo
git -C "$DEST" config user.name  "$(git -C "$ROOT" config user.name)"
git -C "$DEST" config user.email "$(git -C "$ROOT" config user.email)"
git -C "$DEST" add -A
if git -C "$DEST" diff --cached --quiet; then
  echo "AUR is already up to date."; exit 0
fi
VER=$(sed -n 's/^pkgver=//p' "$SRC/PKGBUILD")-$(sed -n 's/^pkgrel=//p' "$SRC/PKGBUILD")
git -C "$DEST" commit -q -m "Update to $VER"
git -C "$DEST" push origin HEAD:master
echo "Published: https://aur.archlinux.org/packages/$PKG"
