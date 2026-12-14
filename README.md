# ASUS VivoBook fingerprint reader on Linux

Fingerprint login for ASUS VivoBook laptops with the ELAN fingerprint reader in the
corner of the touchpad (e.g. **VivoBook 14 X413EA / X421EAY**). Without this, the reader
is detected, but enrolling fails with "Swipe too short" or times out.

**Do I have it?** Run this; if it prints a line, yes:

```bash
ls /sys/bus/hid/devices/ | grep -i 04F3:3128
```

## Install

Arch-based systems (Arch, CachyOS, EndeavourOS, Manjaro).

```bash
paru -S asus-vivobook-fingerprint
```

Or without the AUR, from this repo:

```bash
git clone https://github.com/OmiChrome/asus-vivobook-fingerprint-linux && cd asus-vivobook-fingerprint-linux && ./setup.sh
```

## Add your fingers

**System Settings → Users → (your account) → Configure Fingerprint Authentication.**
Add as many fingers as you like. Each one takes 20 presses: press flat, hold about 1 second,
lift, and shift the finger a little each time. Every user adds their own fingers in
their own account. Without KDE, run `fprintd-enroll -f right-index-finger` instead.

## What you get

Set up automatically by the package, for every user:

- **Lock screen, `sudo`, admin pop-ups:** touch the sensor.
- **Login screen** (Plasma Login Manager or SDDM): leave the password empty, press
  Enter, then touch. Typing the password works as usual.
- Passwords keep working everywhere. Users without fingerprints notice no change.
- If a touch isn't recognised, just press again.

Removing the package (`sudo pacman -S libfprint`) undoes all of this.

**Optional, touch-to-login at boot:** run `./scripts/touch-login.sh on`. The laptop then
logs in by itself and locks the screen at once, and a touch unlocks it. KWallet stays
locked until you type your password. Turn it off with `./scripts/touch-login.sh off`.

## Other laptops

Other laptops with an ELAN SPI reader (`ELAN7001` / `ELAN70A1` in `ls /sys/bus/acpi/devices/`)
use the same driver. Tested only on touchpad `04F3:3128`. If yours differs, open an
issue with the output of `ls /sys/bus/hid/devices/`.

## Publishing to the AUR (maintainer)

**You do once:**

1. Create an account at <https://aur.archlinux.org/register>.
2. Make an SSH key: `ssh-keygen -t ed25519 -f ~/.ssh/aur`
3. Paste the contents of `~/.ssh/aur.pub` into *My Account → SSH Public Key* on the AUR.
4. Add to `~/.ssh/config`:
   ```
   Host aur.archlinux.org
     IdentityFile ~/.ssh/aur
     User aur
   ```

**Then, every time:** `./scripts/publish-aur.sh`. It creates the package on first use.
For updates, raise `pkgver` or `pkgrel` in `packaging/arch/PKGBUILD` first.

## How it works

The package is [libfprint](https://gitlab.freedesktop.org/libfprint/libfprint) with the
SIGFM matcher, plus [one patch](packaging/arch/0001-elanspi-efsa80sc-press-mode-calibration-and-sigfm-fixes.patch):

- Larger SPI buffer (32 KiB) so a full image fits; this fixes the "timed out" errors.
- **Press mode**: one touch is one sample. The sensor is an 80×80 square, too small for swipes.
- Recalibrates if a finger was on the sensor during calibration (enrollment used to freeze).
- Picks the frame where the finger covers the most of the sensor.
- Matcher fixes: sorting bug, sub-pixel points, matching tuned on 8 fingers × 2 people,
  20 samples per finger, and "press" reported to KDE's enrollment dialog.

Measured on 416 recorded touches (8 fingers + thumbs, 2 people), with natural
everyday touches: 73% / 58% recognised on the first touch and about 97% within
three. No touch of the other person was ever accepted: their best score was 23,
and the threshold is 40. The test scripts are in `scripts/` and `tools/`.

## Credits and license

- elanspi driver by Matthew Mirvish ([elan-spi-fingerprint](https://github.com/mincrmatt12/elan-spi-fingerprint))
- SIGFM matcher: [goodix-fp-linux-dev/libfprint](https://github.com/goodix-fp-linux-dev/libfprint)
- eFSA80SC tuning and the SPI buffer finding: [pesoiq](https://github.com/pesoiq/asus-expertbook-elan322d-fingerprint-linux)
- Upstream issues: libfprint #514 (this hardware), #854, #877, #907

LGPL-2.1-or-later, like libfprint. Developed with the help of Claude (Anthropic).
