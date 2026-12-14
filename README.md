# ELAN eFSA80SC fingerprint reader on Linux (ELAN7001 + touchpad 04F3:3128)

Working fingerprint login for the ELAN SPI fingerprint reader built into the touchpad of
laptops such as the **ASUS VivoBook 14 X413EA / X421EAY**, where stock `libfprint`
detects the reader but enrollment never works.

| | |
|---|---|
| ACPI ID | `ELAN7001` (SPI, bound to `spidev`) |
| Touchpad HID | `04F3:3128` (`ASUE1301`) |
| Sensor (as reported by the driver) | `eFSA80SC`, sensor ID 14, 80×80, "HV" type |
| Tested on | CachyOS (Arch), kernel 7.3, KDE Plasma 6.8, Plasma Login Manager, fprintd 1.94.5 |

Symptoms with stock libfprint 1.94.x: `fprintd-enroll` fails instantly with
`enroll-unknown-error` ("timed out waiting for image"), or, once that is worked around,
every attempt ends in `enroll-swipe-too-short`, or enrollment gets stuck after one stage.

## What was wrong, and what this changes

The work builds on the SIGFM fork of libfprint
([goodix-fp-linux-dev/libfprint](https://github.com/goodix-fp-linux-dev/libfprint), commit
`07306bb`) and on the eFSA80SC work by
[pesoiq](https://github.com/pesoiq/asus-expertbook-elan322d-fingerprint-linux) for a
related ASUS model. Everything is in one patch:
[`patches/0001-…patch`](patches/0001-elanspi-efsa80sc-press-mode-calibration-and-sigfm-fixes.patch).

1. **SPI buffer too small.** One frame from this sensor is ~16 KiB; `spidev`'s default
   buffer is 4 KiB, so calibration times out. Fix: `options spidev bufsiz=32768`
   (shipped as `/usr/lib/modprobe.d/spidev-elanspi.conf`).
2. **Calibration with a finger on the sensor.** The driver recalibrates every time the
   sensor is activated, including between enrollment stages. If the finger is still
   resting on it, the background reference contains the finger and every later frame is
   classified "100 % invalid", so no finger is ever detected again. Fix: the background
   frame must be flat (empty eFSA80SC frames have a raw stddev of ~80, a finger > 1000);
   otherwise wait 250 ms and recalibrate.
3. **Swipe vs. press.** The driver treats every ELAN SPI sensor as a swipe sensor and
   stitches strips. The eFSA80SC is 80×80 and covers a fingertip, and holding a finger
   still yields identical frames that the swipe logic discards ("swipe too short").
   New **press mode** (enabled for `04F3:3128`): wait for steady contact, pick the frame
   with the highest **ridge coverage** (share of 8×8 blocks with ridges; overall contrast
   is misleading because half-covered frames have the most), and submit the whole 80×80
   frame. Frames below 80 % coverage are rejected with "center your finger".
   15 enrollment presses cover more of the fingertip.
4. **SIGFM duplicate-match bug.** The `std::set` ordering in `sigfm.cpp` compared only the
   y coordinate, so matches on the same row were dropped as duplicates.
5. OpenCV 5 build fix (`opencv5` pkg-config name) and the `04F3:3128` device entry.

Matching uses SIGFM (SIFT keypoints plus geometric consistency) with threshold **50**.

### Measured results (one user, one laptop)

- **Enrollment:** 15 presses, about 16 seconds.
- **Your own finger:** 7 of 10 presses matched on the first try (best scores 55 to 11342).
  pam_fprintd allows 3 tries, so in practice it almost always succeeds within 2–3 presses.
- **A different finger:** 0 of 10 presses matched. Every score was 0, across 150 comparisons.

This is a small sample from one person. Small sensors are less discriminating than large ones,
so don't use this as your only protection for anything high-risk. Your password always works as a fallback.

## Install (Arch / CachyOS / Manjaro)

```bash
git clone https://github.com/OmiChrome/elan-efsa80sc-fingerprint-linux
cd elan-efsa80sc-fingerprint-linux/packaging/arch
makepkg -si          # replaces the stock "libfprint" package (answer y)
```

Then reboot (or `sudo modprobe -r spidev && sudo modprobe spidev` and
`sudo udevadm trigger`), and enroll:

```bash
fprintd-enroll -f right-index-finger    # press firmly ~1 s, lift, repeat 15 times
fprintd-verify
```

KDE's System Settings → Users → Configure Fingerprint Authentication works too.

**Uninstall** (go back to stock libfprint):

```bash
sudo pacman -S libfprint      # replaces libfprint-elan-efsa80sc
```

Fingerprints enrolled with this build use SIGFM data and won't load in stock libfprint.
After uninstalling, delete them with `fprintd-delete $USER`.

`pacman -Syu` will not replace this package. If a stock fprintd update ever breaks it,
rebuild with `makepkg -si`.

## Using it to log in (PAM)

- **sudo**: add `auth sufficient pam_fprintd.so` as the first `auth` line of
  `/etc/pam.d/sudo`. CachyOS does this automatically.
- **KDE lock screen**: works automatically once a finger is enrolled
  (`/usr/lib/pam.d/kde-fingerprint`).
- **Plasma Login Manager**: create `/etc/pam.d/plasmalogin` from `/usr/lib/pam.d/plasmalogin`
  with these two lines added before `auth include system-login`:
  ```
  auth  [success=1 new_authtok_reqd=1 default=ignore]  pam_unix.so try_first_pass likeauth nullok
  auth  sufficient  pam_fprintd.so
  ```
  To log in, type your password as usual, or leave it empty, press Enter and touch the sensor.
  A fingerprint login doesn't unlock KWallet.
- **Admin pop-ups (polkit)**: create `/etc/pam.d/polkit-1` with `auth sufficient pam_fprintd.so`
  first, followed by the contents of `/usr/lib/pam.d/polkit-1`.

## Other ELAN eFSA80SC laptops

Press mode is turned on per device in `libfprint/drivers/elanspi.h`:

```c
{ ..., .spi_acpi_id = "ELAN7001", .hid_id = {.vid = ELANSPI_TP_VID, .pid = 0x3128},
  .driver_data = ELANSPI_90LEFT_ROTATE | ELANSPI_PRESS_MODE },
```

Find your touchpad ID with `cat /sys/bus/i2c/devices/i2c-*/modalias` or by looking under
`/sys/bus/hid/devices/`. If the driver log says `found sensor ID 14 => [eFSA80SC]`, adding
`ELANSPI_PRESS_MODE` to your entry is a good place to start. Please open an issue with your results.

## Developer tools

These scripts need a development build. Nothing gets installed; fprintd runs temporarily
with the built library. They never store biometric data in the repository: the `work/`
folder is git-ignored.

```bash
scripts/build-dev.sh                    # clone fork + apply patch + build into work/
sudo scripts/collect-images.sh          # guided: 12 presses of 2 fingers -> work/session-*/
sudo scripts/measure-matching.sh        # guided: enroll (deletes existing prints!) + 10 genuine/10 other presses
uv run tools/press_sheet.py work/session-*/images sheet.png
uv run tools/match_eval.py  work/session-*/images     # leave-one-out matcher comparison
```

Debug environment variables for the driver: `ELANSPI_DUMP_DIR` saves every submitted press image,
`ELANSPI_DUMP_FRAMES_DIR` saves raw 16-bit frames, and `ELANSPI_SIGFM_THRESHOLD` overrides the match threshold.

## Credits and license

- [libfprint](https://gitlab.freedesktop.org/libfprint/libfprint) and the elanspi driver by
  Matthew Mirvish ([elan-spi-fingerprint](https://github.com/mincrmatt12/elan-spi-fingerprint))
- The SIGFM matcher: [goodix-fp-linux-dev/libfprint](https://github.com/goodix-fp-linux-dev/libfprint)
- eFSA80SC tuning and the spidev buffer finding:
  [pesoiq/asus-expertbook-elan322d-fingerprint-linux](https://github.com/pesoiq/asus-expertbook-elan322d-fingerprint-linux)
  (libfprint issue #867)
- Related upstream issues: libfprint #514 (this exact hardware), #854, #877, #907

LGPL-2.1-or-later, the same license as libfprint. Developed with the help of Claude (Anthropic).
