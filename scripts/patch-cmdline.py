import sys
src, dst = sys.argv[1], sys.argv[2]
b = bytearray(open(src, "rb").read())
cmd = bytes(b[64:576]).split(b"\0")[0]
extra = bytes(b[608:1632]).split(b"\0")[0]
print("cmdline:", cmd.decode("latin1"))
print("extra  :", extra.decode("latin1"))
add = (b" ramoops.mem_address=0x48090000 ramoops.mem_size=0xe0000 ramoops.pmsg_size=0x10000"
       b" ramoops.console_size=0x40000 ramoops.record_size=0 ramoops.ftrace_size=0"
       b" ignore_loglevel earlycon=uart8250,mmio32,0x11002000 printk.time=1")
new_extra = (extra + add).strip()
assert len(new_extra) < 1024
b[608:1632] = new_extra.ljust(1024, b"\0")
open(dst, "wb").write(b)
print("new extra:", new_extra.decode("latin1"))
