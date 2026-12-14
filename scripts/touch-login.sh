#!/bin/bash
# Optional: "touch-to-login". The login screen can't read fingerprints by itself, so
# this logs you in automatically at boot and locks the screen at once; a touch
# unlocks it. KWallet then stays locked until you type your password.
#     ./scripts/touch-login.sh on      ./scripts/touch-login.sh off
set -euo pipefail
ME=$(id -un)
case "${1:-}" in
  on)
    SESSION=plasma
    [ -f /usr/share/wayland-sessions/plasma.desktop ] || SESSION=$(basename "$(ls /usr/share/wayland-sessions/*.desktop | head -1)" .desktop)
    sudo touch /etc/plasmalogin.conf
    if grep -q '^\[Autologin\]' /etc/plasmalogin.conf; then echo "/etc/plasmalogin.conf already has [Autologin]; not changed"; exit 1; fi
    sudo cp /etc/plasmalogin.conf /etc/plasmalogin.conf.touch-login-backup
    printf '\n[Autologin]\nUser=%s\nSession=%s\n' "$ME" "$SESSION" | sudo tee -a /etc/plasmalogin.conf >/dev/null
    kwriteconfig6 --file kscreenlockerrc --group Daemon --key LockOnStart true
    echo "touch-to-login on for $ME (from the next boot)" ;;
  off)
    [ -f /etc/plasmalogin.conf.touch-login-backup ] && sudo mv /etc/plasmalogin.conf.touch-login-backup /etc/plasmalogin.conf
    kwriteconfig6 --file kscreenlockerrc --group Daemon --key LockOnStart --delete
    echo "touch-to-login off" ;;
  *) echo "usage: $0 on|off"; exit 1 ;;
esac
