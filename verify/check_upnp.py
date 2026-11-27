#!/usr/bin/env python3
# Read-only: ask the LAN router (UPnP IGD) whether any port-forward mappings exist
# (which would expose a LAN device to the internet), and report the WAN/public IP.
import socket, re, urllib.request, sys

def ssdp():
    msg = ("M-SEARCH * HTTP/1.1\r\nHOST:239.255.255.250:1900\r\n"
           'MAN:"ssdp:discover"\r\nMX:2\r\n'
           "ST:urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.settimeout(3)
    s.sendto(msg.encode(), ("239.255.255.250", 1900))
    locs = set()
    try:
        while True:
            data, _ = s.recvfrom(4096)
            m = re.search(r"LOCATION:\s*(\S+)", data.decode(errors="replace"), re.I)
            if m: locs.add(m.group(1))
    except socket.timeout:
        pass
    return locs

def get(url, timeout=4):
    return urllib.request.urlopen(url, timeout=timeout).read().decode(errors="replace")

def soap(ctrl, svc, action, body=""):
    env = ('<?xml version="1.0"?>'
           '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
           's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
           '<s:Body><u:%s xmlns:u="%s">%s</u:%s></s:Body></s:Envelope>'
           % (action, svc, body, action))
    req = urllib.request.Request(ctrl, data=env.encode(),
          headers={"Content-Type": 'text/xml; charset="utf-8"',
                   "SOAPAction": '"%s#%s"' % (svc, action)})
    return urllib.request.urlopen(req, timeout=5).read().decode(errors="replace")

locs = ssdp()
if not locs:
    print("NO_UPNP_IGD: router did not answer UPnP discovery (good: no UPnP surface).")
    sys.exit(0)
print("UPnP IGD found at:", ", ".join(locs))
for loc in locs:
    try:
        xml = get(loc)
    except Exception as e:
        print("  desc fetch failed:", e); continue
    base = re.match(r"(https?://[^/]+)", loc).group(1)
    # Find WANIPConnection/WANPPPConnection control URL
    svcs = re.findall(r"<service>(.*?)</service>", xml, re.S)
    ctrl = svc_type = None
    for s in svcs:
        if "WANIPConnection" in s or "WANPPPConnection" in s:
            t = re.search(r"<serviceType>(.*?)</serviceType>", s).group(1)
            c = re.search(r"<controlURL>(.*?)</controlURL>", s).group(1)
            ctrl = c if c.startswith("http") else base + c
            svc_type = t
            break
    if not ctrl:
        print("  no WAN connection service in", loc); continue
    try:
        r = soap(ctrl, svc_type, "GetExternalIPAddress")
        ip = re.search(r"<NewExternalIPAddress>(.*?)</", r)
        print("  public/WAN IP:", ip.group(1) if ip else "?")
    except Exception as e:
        print("  GetExternalIPAddress failed:", e)
    print("  --- port-forward mappings ---")
    found = 0
    for i in range(0, 40):
        try:
            r = soap(ctrl, svc_type, "GetGenericPortMappingEntry",
                     "<NewPortMappingIndex>%d</NewPortMappingIndex>" % i)
        except Exception:
            break
        ext = re.search(r"<NewExternalPort>(.*?)</", r)
        int = re.search(r"<NewInternalPort>(.*?)</", r)
        host = re.search(r"<NewInternalClient>(.*?)</", r)
        proto = re.search(r"<NewProtocol>(.*?)</", r)
        if not ext: break
        found += 1
        print("    ext %s/%s -> %s:%s" % (ext.group(1),
              proto.group(1) if proto else "?",
              host.group(1) if host else "?",
              int.group(1) if int else "?"))
    if found == 0:
        print("    none (no UPnP port-forwards configured).")
