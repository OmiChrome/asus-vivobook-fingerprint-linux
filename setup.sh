#!/bin/bash
# Install fingerprint login on an ASUS VivoBook with the ELAN SPI reader, from this repo.
#   ./setup.sh             build + install the driver package, then run the setup
#                          (other options are passed on: ./setup.sh --help)
#   ./setup.sh --uninstall undo everything
# (Same result as installing "asus-vivobook-fingerprint" from the AUR and running
#  vivobook-fingerprint-setup.)  Run as your normal user, not with sudo.
set -euo pipefail
cd "$(dirname "$0")/packaging/arch"
[ "$(id -u)" -ne 0 ] || { echo "Run as your normal user, without sudo:  ./setup.sh"; exit 1; }

if [ "${1:-}" = "--uninstall" ]; then
  exec bash ./vivobook-fingerprint-setup --uninstall
fi

PKG=$(sed -n 's/^pkgname=//p' PKGBUILD)
WANT=$(sed -n 's/^pkgver=//p' PKGBUILD)-$(sed -n 's/^pkgrel=//p' PKGBUILD)
if [ "$(pacman -Q "$PKG" 2>/dev/null | awk '{print $2}')" = "$WANT" ]; then
  echo "==> $PKG $WANT is already installed"
else
  echo "==> Building $PKG (takes a few minutes)"
  sudo pacman -S --needed --noconfirm base-devel git fprintd
  BUILD=$(mktemp -d)
  cp PKGBUILD ./*.patch ./*.conf ./*.install vivobook-fingerprint-setup "$BUILD/"
  (cd "$BUILD" && makepkg -src --noconfirm)        # build tools are removed again afterwards
  # --ask 4: answer "yes" to replacing the stock libfprint package
  sudo pacman -U --noconfirm --ask 4 "$BUILD"/"$PKG"-*.pkg.tar.zst
  rm -rf -- "$BUILD"
fi
exec vivobook-fingerprint-setup "$@"
