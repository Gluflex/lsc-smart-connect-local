import socket,sys
path=sys.argv[1]; port=int(sys.argv[2])
srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
srv.bind(("0.0.0.0",port)); srv.listen(1); srv.settimeout(180)
data=open(path,"rb").read()
print(f"serving {path} ({len(data)} bytes) on {port}",flush=True)
c,a=srv.accept(); c.sendall(data); c.close(); srv.close()
print(f"sent {len(data)} to {a[0]}",flush=True)
