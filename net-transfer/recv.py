import socket,sys,os
OUT=sys.argv[1] if len(sys.argv)>1 else "./flash-backup"; os.makedirs(OUT,exist_ok=True)
srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
srv.bind(("0.0.0.0",9000)); srv.listen(1); srv.settimeout(120)
print("listening 9000",flush=True)
for i in range(8):
    c,a=srv.accept()
    n=0
    with open(f"{OUT}/mtd{i}.bin","wb") as f:
        while True:
            d=c.recv(65536)
            if not d: break
            f.write(d); n+=len(d)
    c.close()
    print(f"mtd{i}.bin {n} bytes from {a[0]}",flush=True)
srv.close(); print("done",flush=True)
