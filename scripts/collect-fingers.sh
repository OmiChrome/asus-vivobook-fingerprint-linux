#!/bin/bash
# Self-paced fingerprint data session: 8 fingers (+ both thumbs) for calibration.
#
#     sudo ./scripts/collect-fingers.sh            # you
#     sudo ./scripts/collect-fingers.sh guest      # optional: someone else's fingers
#                                                  # (any label; makes the test stricter)
# You can stop after any finger (type q) and run it again later: it continues
# where you stopped. Nothing is enrolled or changed; it only records press images.
# Your normal fingerprint service is restored at the end.
set -u
[ "$(id -u)" -eq 0 ] || { echo "Please run with sudo:  sudo $0"; exit 1; }
USER_NAME="${SUDO_USER:-$(logname)}"
PERSON="${1:-me}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="$ROOT/work/fingers/$PERSON"
STAGE="$ROOT/work/fingers/.staging"
mkdir -p "$DATA" "$STAGE"
find "$STAGE" -maxdepth 1 -name 'press-*.pgm' -delete

# a finger slot that is not enrolled, used only to keep the sensor reading
SLOT=""
for f in left-thumb right-thumb left-little-finger; do
  fprintd-list "$USER_NAME" 2>/dev/null | grep -q -- "$f" || { SLOT=$f; break; }
done
[ -n "$SLOT" ] || { echo "No free finger slot to record with."; exit 1; }

bold() { printf '\n\033[1m%s\033[0m\n' "$*"; }
staged() { find "$STAGE" -maxdepth 1 -name 'press-*.pgm' | wc -l; }
have() { find "$DATA" -maxdepth 1 -name "$1-*.pgm" | wc -l; }

cleanup() {
  pkill -x fprintd-enroll 2>/dev/null
  fprintd-delete "$USER_NAME" -f "$SLOT" >/dev/null 2>&1
  pkill -x fprintd 2>/dev/null      # the normal fprintd starts again by itself when needed
  chown -R "$USER_NAME" "$ROOT/work/fingers"
}
trap cleanup EXIT

systemctl stop fprintd.service 2>/dev/null; pkill -x fprintd 2>/dev/null; sleep 1
ELANSPI_DUMP_DIR="$STAGE" G_MESSAGES_DEBUG=all /usr/lib/fprintd -t >>"$DATA/fprintd.log" 2>&1 &
sleep 2

# collect ROUND FINGER COUNT HOWTO
collect() {
  local round=$1 finger=$2 want=$3 how=$4 key="$1-$2" got msg=""
  got=$(have "$key")
  [ "$got" -ge "$want" ] && return 0
  bold "$(echo "$finger" | tr '-' ' ' | tr a-z A-Z)   ($((want - got)) presses)"
  echo "  $how"
  local a; read -r -p "  ENTER = start,  q = stop for now: " a
  [ "$a" = q ] && { bold "Stopped. Run the same command again later to continue."; exit 0; }
  find "$STAGE" -maxdepth 1 -name 'press-*.pgm' -delete
  while [ $(( got + $(staged) )) -lt "$want" ]; do
    stdbuf -oL fprintd-enroll -f "$SLOT" "$USER_NAME" >"$STAGE/enroll.out" 2>&1 &
    local ep=$! last=-1
    while kill -0 $ep 2>/dev/null && [ $(( got + $(staged) )) -lt "$want" ]; do
      local n=$(( got + $(staged) ))
      case "$(tail -n1 "$STAGE/enroll.out" 2>/dev/null)" in
        *remove-and-retry*)       msg="lifted too soon, hold ~1 s" ;;
        *retry-center*|*retry-scan*) msg="cover the whole sensor" ;;
        *stage-passed*)           msg="" ;;
      esac
      if [ $n -ne $last ] || [ -n "$msg" ]; then
        printf '\r  recorded %2d / %d   %-30s' $n "$want" "$msg"; last=$n
      fi
      sleep 0.2
    done
    kill $ep 2>/dev/null; wait $ep 2>/dev/null
    fprintd-delete "$USER_NAME" -f "$SLOT" >/dev/null 2>&1
  done
  local i=$got
  for f in $(find "$STAGE" -maxdepth 1 -name 'press-*.pgm' | sort | head -n $((want - got))); do
    mv "$f" "$DATA/$key-$(printf %02d $i).pgm"; i=$((i + 1))
  done
  printf '\r  recorded %2d / %d   done!%-25s\n' "$want" "$want" ""
}

CAREFUL="Press FLAT, cover the whole square, hold ~1 s, lift. Shift a little each time (up/down/left/right, tip, sides)."
NATURAL="Touch the way you would to unlock - quick and natural, don't aim carefully. Hold until it records."
FINGERS="right-index right-middle right-ring right-little left-index left-middle left-ring left-little"

bold "Fingerprint data session  ($PERSON)"
echo "  The sensor is the small square in the top-right corner of the touchpad."
echo "  Part 1: 8 fingers x 16 careful presses.  Part 2: 10 fingers x 8 natural touches."
echo "  About 12 minutes in total. You can stop after any finger and continue later."

bold "PART 1 of 2 - careful presses"
for f in $FINGERS; do collect careful "$f" 16 "$CAREFUL"; done
bold "PART 2 of 2 - natural touches (thumbs included)"
for f in $FINGERS right-thumb left-thumb; do collect natural "$f" 8 "$NATURAL"; done

bold "All done, thank you! Data saved in work/fingers/$PERSON"
echo "  Your normal fingerprint service has been restored. Just tell Claude it's finished."
