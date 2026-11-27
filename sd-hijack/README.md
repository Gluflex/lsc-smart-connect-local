# SD boot-hijack (minimal root shell)

Put these files on the **root of a FAT32 microSD card**, insert it, power the camera on.
In factory/AP mode the firmware runs `hostapd`, which here is a stub that calls `hack.sh`.
`hack.sh` overlays a known root password and makes sure telnet is up. Nothing is written to
flash. You then log in with `root` / `anyka`.

| file | what it is |
|------|------------|
| `_ht_ap_mode.conf` | empty marker; triggers the firmware's AP-mode boot path |
| `_ak39_factory.ini` | triggers factory-test mode (telnet + RTSP) and sets Wi-Fi + a static IP. **Copy `_ak39_factory.ini.example` to `_ak39_factory.ini` and fill in your own values.** |
| `hostapd` | one-line stub the firmware launches; it calls `/mnt/hack.sh` |
| `hack.sh` | overlays `shadow` (root login) and starts telnet. All overlays, no flash writes. |
| `shadow` | `root` / `anyka`. This is the **public community default**, not a secret. It is bind-mounted over the real shadow so you get a known login without touching the read-only image. |

Notes:

- The camera does **not** do DHCP in this mode. Set `ip`, `netmask`, `gateway` in
  `_ak39_factory.ini` to a free static address on your LAN.
- 2.4 GHz Wi-Fi only.
- Keep all scripts **LF** line endings. On Windows, check they are not saved as CRLF.
- This is the minimal card for getting a shell. The fuller community package also bundles an
  ONVIF bridge and a web UI; this one leaves those out on purpose.

Credit: the SD boot-hijack method comes from the Anyka / LSC community
([thingino discussion](https://github.com/themactep/thingino-firmware), npcosta96-tech and
others).
