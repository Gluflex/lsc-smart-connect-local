#!/usr/bin/env python3
# Prove the camera cannot reach the internet. Run on a Linux box on the same LAN as
# the camera. It spoofs an ICMP echo "from" an internet IP to the camera, which forces
# the camera to route a reply via its default gateway. If the gateway is the camera
# itself (the lockdown) or a host that does not forward, nothing leaves the LAN.
#
#   sudo python3 egress_sniff.py <camera-ip> <camera-mac> [seconds] [iface-ip-to-watch]
#
# Reports: which gateway the camera ARPs for, and any packet it sends toward a non-LAN
# address that reaches this host (i.e. is being dropped here rather than routed out).
import socket, struct, time, sys

if len(sys.argv) < 3:
    sys.exit("usage: sudo python3 egress_sniff.py <camera-ip> <camera-mac> [seconds]")
CAM_IP = sys.argv[1]
CAM_MAC = sys.argv[2].lower()
DUR = int(sys.argv[3]) if len(sys.argv) > 3 else 75
LAN = CAM_IP.rsplit(".", 1)[0] + "."

def mac(b): return ":".join("%02x" % x for x in b)
def ips(b): return ".".join(str(x) for x in b)
def cksum(b):
    if len(b) % 2: b += b"\x00"
    s = sum(struct.unpack("!%dH" % (len(b)//2), b))
    s = (s >> 16) + (s & 0xffff); s += (s >> 16)
    return (~s) & 0xffff

def provoke(src_fake="1.1.1.1", n=4):
    try:
        raw = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_RAW)
    except Exception as e:
        print("provoke unavailable (%s); passive sniff only" % e); return
    for i in range(n):
        icmp = struct.pack("!BBHHH", 8, 0, 0, 0x4242, i)
        icmp = icmp[:2] + struct.pack("!H", cksum(icmp)) + icmp[4:]
        tot = 20 + len(icmp)
        iph = struct.pack("!BBHHHBBH4s4s", 0x45, 0, tot, 0x1234+i, 0, 64, 1, 0,
                          socket.inet_aton(src_fake), socket.inet_aton(CAM_IP))
        iph = iph[:10] + struct.pack("!H", cksum(iph)) + iph[12:]
        try: raw.sendto(iph + icmp, (CAM_IP, 0))
        except Exception as e: print("send err:", e); break
        time.sleep(0.3)
    raw.close()

try:
    s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(0x0003))
except Exception as e:
    sys.exit("need root / AF_PACKET: %s" % e)
s.settimeout(1.0)
cam_mac_b = bytes(int(x, 16) for x in CAM_MAC.split(":"))
arp_gw = {}; egress = []; local = 0
end = time.time() + DUR
print("sniffing for %ds (camera %s)..." % (DUR, CAM_IP))
provoke(); nextp = time.time() + 20
while time.time() < end:
    if time.time() > nextp: provoke(); nextp = time.time() + 20
    try: pkt, _ = s.recvfrom(65535)
    except socket.timeout: continue
    if len(pkt) < 14: continue
    dst, src, eth = pkt[0:6], pkt[6:12], struct.unpack("!H", pkt[12:14])[0]
    if eth == 0x0806 and src == cam_mac_b:
        a = pkt[14:42]
        if len(a) >= 28 and struct.unpack("!H", a[6:8])[0] == 1:
            arp_gw[ips(a[24:28])] = arp_gw.get(ips(a[24:28]), 0) + 1
    elif eth == 0x0800:
        ip = pkt[14:]
        if len(ip) < 20: continue
        srcip, dstip = ips(ip[12:16]), ips(ip[16:20])
        if srcip == CAM_IP and not dstip.startswith(LAN):
            egress.append((dstip, ip[9], mac(dst)))
        elif srcip == CAM_IP or dstip == CAM_IP:
            local += 1

print("\n=== RESULT ===")
print("camera ARP 'who-has' (its gateway):", arp_gw or "none this window")
print("LAN packets involving camera:", local)
print("camera -> NON-LAN packets reaching this host:", len(egress))
for e in egress[:10]:
    print("   dst=%s proto=%d l2dst=%s" % e)
print("\nSelf-gateway + no such packets routed out = the camera has no path to the internet.")
