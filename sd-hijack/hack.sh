#!/bin/sh
# Minimal boot-hijack: give a known root password and open telnet, nothing else.
# Invoked by the /mnt/hostapd stub in factory/AP mode. All overlays, no flash writes.
SD_DIR=/tmp/sd
mkdir -p "$SD_DIR"
mount /dev/mmcblk0p1 "$SD_DIR" 2>/dev/null || mount /dev/mmcblk0 "$SD_DIR" 2>/dev/null || true

# root password 'anyka' via bind-overlay (service.sh resets /etc/config/shadow each boot)
touch /etc/config/shadow
mount --bind "$SD_DIR/shadow" /etc/config/shadow 2>/dev/null || true

# make sure telnet is up even if factory mode is slow to start it
( sleep 12; pidof telnetd >/dev/null 2>&1 || telnetd ) &
( sleep 30; pidof telnetd >/dev/null 2>&1 || telnetd ) &
sync
