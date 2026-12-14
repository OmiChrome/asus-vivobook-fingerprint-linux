#!/bin/bash
# Build and install the asus-vivobook-fingerprint package from this repo
# (the same package as on the AUR). Run as your normal user:  ./setup.sh
# Afterwards add your fingers in System Settings > Users > Configure Fingerprint Authentication.
set -euo pipefail
[ "$(id -u)" -ne 0 ] || { echo "Run as your normal user, without sudo:  ./setup.sh"; exit 1; }
cd "$(dirname "$0")/packaging/arch"
sudo pacman -S --needed --noconfirm base-devel git
BUILD=$(mktemp -d)
cp PKGBUILD ./*.patch ./*.conf ./*.install pam-config "$BUILD/"
(cd "$BUILD" && makepkg -src --noconfirm)        # build tools are removed again afterwards
# --ask 4: answer "yes" to replacing the stock libfprint package
sudo pacman -U --noconfirm --ask 4 "$BUILD"/asus-vivobook-fingerprint-*.pkg.tar.zst
rm -rf -- "$BUILD"
