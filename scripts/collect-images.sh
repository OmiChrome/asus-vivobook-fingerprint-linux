#!/bin/bash
# Guided fingerprint test session. Run it whenever you like:
#     sudo ./scripts/collect-images.sh
# It uses the locally built (NOT installed) patched driver, collects press
# images, and puts the normal system fingerprint service back at the end.
set -u
[ "$(id -u)" -eq 0 ] || { echo "Please run with sudo:  sudo $0"; exit 1; }
USER_NAME="${SUDO_USER:-$(logname)}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIB="$ROOT/work/libfprint/build/libfprint"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$ROOT/work/session-$STAMP"
DUMPS="$OUT/images"
PRESSES=12
TMP_FINGER=left-little-finger      # used only to drive the sensor, deleted at the end
mkdir -p "$DUMPS"

bold() { printf '\n\033[1m%s\033[0m\n' "$*"; }
count() { ls "$DUMPS"/press-*.pgm 2>/dev/null | wc -l; }

cleanup() {
  pkill -x fprintd-enroll 2>/dev/null
  fprintd-delete "$USER_NAME" -f "$TMP_FINGER" >/dev/null 2>&1
  pkill -x fprintd 2>/dev/null      # the normal fprintd starts again by itself when needed
  chown -R "$USER_NAME" "$OUT"
}
trap cleanup EXIT

[ -d "$LIB" ] || { echo "Patched driver not built yet ($LIB missing)."; exit 1; }
systemctl stop fprintd.service 2>/dev/null; pkill -x fprintd 2>/dev/null; sleep 1
ELANSPI_DUMP_DIR="$DUMPS" LD_LIBRARY_PATH="$LIB" G_MESSAGES_DEBUG=all \
  /usr/lib/fprintd -t >"$OUT/fprintd.log" 2>&1 &
sleep 2

collect() {   # label, title
  local label=$1 start
  bold "$2"
  echo "  How:  press the finger FLAT on the sensor (top-right corner of the touchpad)"
  echo "        so it covers the whole little square, hold ~1 second, lift."
  echo "        Wait for the counter to go up, then press again. Shift the finger"
  echo "        slightly each time (a bit up/down/left/right)."
  echo "  No rush, there is no time limit."
  read -r -p "  Press ENTER to start this step... " _
  start=$(count)
  while [ $(( $(count) - start )) -lt $PRESSES ]; do
    # each enroll run keeps the sensor active; restart it whenever it stops
    fprintd-enroll -f "$TMP_FINGER" "$USER_NAME" >/dev/null 2>&1 &
    local ep=$! last=-1
    while kill -0 $ep 2>/dev/null && [ $(( $(count) - start )) -lt $PRESSES ]; do
      local n=$(( $(count) - start ))
      [ $n -ne $last ] && { printf '\r  captured %2d / %d ' $n $PRESSES; last=$n; }
      sleep 0.2
    done
    kill $ep 2>/dev/null; wait $ep 2>/dev/null
    fprintd-delete "$USER_NAME" -f "$TMP_FINGER" >/dev/null 2>&1
  done
  printf '\r  captured %2d / %d  - done!\n' $PRESSES $PRESSES
  for f in $(ls "$DUMPS"/press-*.pgm | tail -n +$((start + 1)) | head -n $PRESSES); do
    echo "$(basename "$f") $label" >> "$DUMPS/manifest.txt"
  done
}

bold "Fingerprint test session  (2 steps, about 3 minutes)"
collect enrolled "STEP 1 of 2:  your RIGHT INDEX finger, $PRESSES presses"
collect other    "STEP 2 of 2:  a DIFFERENT finger (left index, or right middle), $PRESSES presses"
bold "All done, thank you! Results saved in: work/session-$STAMP"
echo "  Your normal fingerprint service has been restored. Just tell Claude it's finished."
