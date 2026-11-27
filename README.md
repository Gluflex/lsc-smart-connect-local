# LSC Smart Connect indoor camera: local, no cloud, no SD card

A tested walkthrough for turning a **LSC Smart Connect 1080p indoor IP camera**
(Action, **Art. No. 3215672.3**, Anyka AK3918AV130 / TuyaOS) into a fully local
camera: its own RTSP stream to a server on your LAN, the Tuya cloud removed, and
**no microSD card left in the camera**.

This repo is a how-to plus the helper scripts I used. The core firmware patch and
the build/flash tooling are **not reinvented here**: they come from
[`bigpopslevv-art/lsc-smart-connect-detuya`](https://github.com/bigpopslevv-art/lsc-smart-connect-detuya),
which this guide walks you through. What this repo adds:

- A **no-UART, network-only** procedure. Everything runs over telnet and `nc` from a
  separate Linux box. You never open the case or solder.
- A **minimal SD boot-hijack** card (just enough to get a root shell).
- **Verification scripts** that prove the camera cannot reach the internet.

> **This worked on firmware that was a byte-for-byte match for the toolkit above.**
> Check your own md5s (below) before you flash. If they do not match, stop.

---

## Warning

- For **your own camera** only.
- **Only Art. No. 3215672.3** (Anyka AK3918AV130). A different article number can be a
  different chip. Check first.
- This **writes the internal flash**. A mistake can brick the camera. There is **no UART
  fallback** in this guide, so your recovery is an SD card that restores the stock image.
  **Back up all flash partitions first** and keep the stock image.
- No vendor firmware is distributed here. You dump and patch **your own** binary.
- Never put your Wi-Fi password, flash dumps, or the `anyka_ipc` binary in a public repo.

---

## What you need

- The camera (Anyka AK3918AV130, check with `cat /proc/cpuinfo`).
- A **FAT32 microSD card** (only needed during the procedure; the camera runs without it
  afterwards).
- A **Linux box on the same LAN** (a Raspberry Pi, an old laptop, anything) with
  `python3`, `squashfs-tools` (`mksquashfs`/`unsquashfs`), and the `capstone` Python
  package. This is where you rebuild the firmware image and talk to the camera.
- No UART adapter, no soldering.

The camera has `nc` in its busybox, which is how the Linux box moves files to and from it.

---

## How it works, in one paragraph

The stock firmware starts a built-in RTSP server and opens telnet when it finds a factory
file (`_ak39_factory.ini`) on an SD card at boot. The community SD "boot hijack" rides that
path to drop you a root shell. From there you dump the flash, patch four bytes in
`anyka_ipc` so it never starts the Tuya cloud client, rebuild the APP partition, and flash
it back. One line in the firmware's own `service.sh` is changed so that, with no SD card,
it reads the factory config from internal flash instead. A small lockdown script pins a
static IP, points the default gateway at the camera itself, and empties DNS, so the camera
has no route off your LAN.

---

## Steps

### 0. Identify your camera

```sh
cat /proc/cpuinfo        # Hardware : AK3918AV130
cat /proc/mtd            # note the APP partition (usually mtd7, 0x500000)
```

### 1. Get a root shell (SD boot-hijack)

Put the files from [`sd-hijack/`](./sd-hijack) on the FAT32 card root and fill in
`_ak39_factory.ini` with your Wi-Fi and a **static IP** for the camera (it does not do
DHCP in this mode). Insert the card, power on, wait ~60 s. The camera plays a short voice
prompt and joins your Wi-Fi. Log in:

```sh
telnet <camera-ip>      # login: root  /  password: anyka
```

The `shadow` file in `sd-hijack/` is the community default (`root` / `anyka`); it is not a
secret, it is overlaid at boot so you have a known login. See
[`sd-hijack/README.md`](./sd-hijack/README.md).

### 2. Full backup (do not skip)

From the Linux box, run the receiver in [`net-transfer/recv.py`](./net-transfer/recv.py),
then on the camera stream every partition to it:

```sh
# on the camera (over telnet):
for i in 0 1 2 3 4 5 6 7; do nc <linux-box-ip> 9000 < /dev/mtdblock$i; sleep 1; done
```

Keep the resulting `mtd*.bin` somewhere safe. **`mtd7.bin` is your stock APP image**; it is
your recovery lifeline.

### 3. Patch, build, flash

Clone the toolkit and follow its steps with your own dumped image:

```sh
git clone https://github.com/bigpopslevv-art/lsc-smart-connect-detuya
```

1. Extract your `anyka_ipc` from the APP dump and run `patch/patch_notuya.py`. It asserts
   the exact instruction it replaces, so it refuses to touch a firmware it does not
   recognise. Compare the resulting md5 against the toolkit's reference; a match means your
   firmware is the supported build.
2. Edit the network constants in `firmware/lsc_lockdown.sh` and `firmware/lsc_led.sh` to
   your camera's static IP.
3. Run `firmware/build.sh` to repack the APP partition (`usr_new.sqsh`). **Test-unpack it**
   with `unsquashfs` before flashing, to be sure the squashfs is valid.
4. Push `usr_new.sqsh` and `firmware/flash.sh` to the camera (over `nc`, see
   [`net-transfer/`](./net-transfer)), then flash. `flash.sh` writes the partition, reads it
   back, and **only reboots if the md5 matches**.

### 4. Card-free config

Before you remove the card, copy your working factory file into internal flash so the
camera finds it with no card:

```sh
# on the camera:
cp /mnt/_ak39_factory.ini /etc/config/lsc_factory.ini   # path where the firmware mounts the SD
sync
```

The patched `service.sh` falls back to this file when no SD card is present.

### 5. Remove the card and verify

Power off, remove the card, power on. The camera should come up at its static IP with RTSP
on `rtsp://<camera-ip>:554/main_ch`, no card needed.

Prove it cannot reach the internet, two ways:

```sh
# from the camera (over telnet): both should be 100% loss
ping -c2 8.8.8.8
ping -c2 1.1.1.1
```

And from your server, watch that the camera never sends anything off-LAN, with
[`verify/egress_sniff.py`](./verify/egress_sniff.py). Optionally confirm your router exposes
nothing with [`verify/check_upnp.py`](./verify/check_upnp.py).

---

## Recovery

If the camera does not boot right after a flash, insert an SD card carrying your stock
`mtd7.bin` and a restore script, and power on. The stock boot hook runs before the broken
app, writes the known-good image back, and reboots. `flash.sh`'s verify-before-reboot makes
a bad write very unlikely in the first place, but keep the stock image until you are sure.

---

## Credits

- [`bigpopslevv-art/lsc-smart-connect-detuya`](https://github.com/bigpopslevv-art/lsc-smart-connect-detuya)
  for the four-byte Tuya-removal patch and the build/flash toolkit.
- [`berobloom/LSC-1080p-Anyka-Decloud`](https://github.com/berobloom/LSC-1080p-Anyka-Decloud)
  and the [thingino](https://github.com/themactep/thingino-firmware) community for the
  hardware map and the SD boot-hijack.

## License

MIT, for the scripts in this repo only. Vendor firmware is not covered and is not included.
