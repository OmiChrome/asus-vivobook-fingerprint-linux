#!/bin/bash
# Guided test session 2: real enrollment (kept) + unlock attempts.
#     sudo ./scripts/measure-matching.sh
# Uses the locally built (NOT installed) patched driver. During this test the
# driver never says "match": it only records how similar each press is, so the
# right match threshold can be chosen afterwards.
set -u
[ "$(id -u)" -eq 0 ] || { echo "Please run with sudo:  sudo $0"; exit 1; }
USER_NAME="${SUDO_USER:-$(logname)}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIB="$ROOT/work/libfprint/build/libfprint"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$ROOT/work/session2-$STAMP"
TRIES=10
mkdir -p "$OUT/images"

bold() { printf '\n\033[1m%s\033[0m\n' "$*"; }
mark() { echo "$(date +%H:%M:%S.%3N) $*" >> "$OUT/phases.txt"; }
cleanup() {
  pkill -x fprintd-verify 2>/dev/null; pkill -x fprintd-enroll 2>/dev/null
  pkill -x fprintd 2>/dev/null
  chown -R "$USER_NAME" "$OUT"
}
trap cleanup EXIT

[ -d "$LIB" ] || { echo "Patched driver not built yet ($LIB missing)."; exit 1; }
systemctl stop fprintd.service 2>/dev/null; pkill -x fprintd 2>/dev/null; sleep 1
ELANSPI_SIGFM_THRESHOLD=100000000 ELANSPI_DUMP_DIR="$OUT/images" LD_LIBRARY_PATH="$LIB" \
  G_MESSAGES_DEBUG=all /usr/lib/fprintd -t >"$OUT/fprintd.log" 2>&1 &
sleep 2

HOW="  How:  press the finger FLAT on the sensor so it covers the whole little square,
        hold ~1 second, lift. Shift the finger slightly each time.
        No rush, there is no time limit."

bold "Fingerprint test session 2  (3 steps, about 5 minutes)"
echo "  Step 1 saves your right index fingerprint for real (you keep it)."
echo "  Any fingerprints saved during earlier tests are deleted first."

# ---------------- step 1: enroll ----------------
bold "STEP 1 of 3:  ENROLL your RIGHT INDEX finger (15 presses)"
echo "$HOW"
read -r -p "  Press ENTER to start this step... " _
fprintd-delete "$USER_NAME" >/dev/null 2>&1
mark enroll-start
n=0
stdbuf -oL fprintd-enroll -f right-index-finger "$USER_NAME" 2>&1 | while read -r line; do
  case "$line" in
    *enroll-stage-passed*)     n=$((n+1)); echo "  ✔ press $n of 15 saved" ;;
    *enroll-remove-and-retry*) echo "  … lifted too soon, press again (hold ~1 s)" ;;
    *enroll-retry-center*|*enroll-retry-scan*) echo "  … not covering the sensor, press again more centered" ;;
    *enroll-completed*)        echo "  ✔ enrollment complete!" ;;
    *enroll-failed*|*enroll-unknown-error*|*enroll-disconnected*) echo "  ✖ problem: $line (you can just run the script again)";;
  esac
done
mark enroll-end
fprintd-list "$USER_NAME" 2>/dev/null | grep -q right-index-finger || { echo "  Enrollment did not finish; please run the script again."; exit 1; }

# ---------------- steps 2 and 3: unlock attempts ----------------
attempts() {   # label, title
  bold "$2"
  echo "$HOW"
  echo "  (During this test it always says 'recorded', never 'match' - that's expected.)"
  read -r -p "  Press ENTER to start this step... " _
  mark "$1-start"
  local i=0
  while [ $i -lt $TRIES ]; do
    if fprintd-verify -f right-index-finger "$USER_NAME" 2>&1 | grep -q "verify-no-match\|verify-match"; then
      i=$((i+1)); echo "  ✔ attempt $i of $TRIES recorded"
    fi
  done
  mark "$1-end"
}
attempts genuine  "STEP 2 of 3:  your RIGHT INDEX finger again, $TRIES presses"
attempts impostor "STEP 3 of 3:  a DIFFERENT finger (left index, or right middle), $TRIES presses"

bold "All done, thank you! Results saved in: work/session2-$STAMP"
echo "  Your right index finger stays enrolled. Just tell Claude it's finished."
