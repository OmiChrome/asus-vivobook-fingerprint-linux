# ASUS VivoBook fingerprint reader on Linux

Fingerprint login for ASUS VivoBook laptops with the ELAN fingerprint reader in the
corner of the touchpad (e.g. **VivoBook 14 X413EA / X421EAY**). Without this, the reader
is detected, but enrolling fails with "Swipe too short" or times out.

**Do I have it?** Run this; if it prints a line, yes:

```bash
ls /sys/bus/hid/devices/ | grep -i 04F3:3128
```

## Install

Arch-based systems (Arch, CachyOS, EndeavourOS, Manjaro) with KDE Plasma.

**From the AUR:**

```bash
paru -S asus-vivobook-fingerprint
vivobook-fingerprint-setup
```

**Or from this repo:**

```bash
git clone https://github.com/OmiChrome/asus-vivobook-fingerprint-linux
cd asus-vivobook-fingerprint-linux
./setup.sh
```

The setup turns on fingerprint login for every account on the laptop. Then it
records your fingers: all 8 (no thumbs), 30 presses each, moving the finger a
little each time. You can stop after any finger and continue later.

**Other people on the laptop:** each person logs in to their own account and runs
`vivobook-fingerprint-setup` to add their own fingers. They don't need admin rights.

## What you get

- **Login screen:** leave the password empty, press Enter, then touch the sensor.
  Or type your password as usual.
- **Lock screen, `sudo`, admin pop-ups:** just touch the sensor.
- Any enrolled finger works. Passwords keep working everywhere.
- If a touch isn't recognised, just press again.

## Commands

| | |
|---|---|
| Add or redo your fingers | `vivobook-fingerprint-setup --enroll` |
| Only some fingers | `vivobook-fingerprint-setup --enroll --fingers "right-index left-index"` |
| Optional: log in at boot with only a touch* | `vivobook-fingerprint-setup --touch-login` |
| Turn that off | `vivobook-fingerprint-setup --no-touch-login` |
| Remove everything | `vivobook-fingerprint-setup --uninstall` |

\* The login screen can't read fingerprints itself. With this option the laptop logs
in automatically and locks the screen at once, and a touch unlocks it. KWallet then
stays locked until you type your password.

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
- Matcher fixes: sorting bug, sub-pixel points, contrast equalisation, 30 enrollment samples.

Measured on recorded presses: 16 of 22 genuine touches matched on the first try, and
0 of 22 touches by another finger matched. `scripts/` and `tools/` hold the test scripts
used to measure this.

## Credits and license

- elanspi driver by Matthew Mirvish ([elan-spi-fingerprint](https://github.com/mincrmatt12/elan-spi-fingerprint))
- SIGFM matcher: [goodix-fp-linux-dev/libfprint](https://github.com/goodix-fp-linux-dev/libfprint)
- eFSA80SC tuning and the SPI buffer finding: [pesoiq](https://github.com/pesoiq/asus-expertbook-elan322d-fingerprint-linux)
- Upstream issues: libfprint #514 (this hardware), #854, #877, #907

LGPL-2.1-or-later, like libfprint. Developed with the help of Claude (Anthropic).
