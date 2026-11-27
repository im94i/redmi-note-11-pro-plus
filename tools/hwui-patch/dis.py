import sys, struct
from capstone import *
d = open('/dev/shm/hw/libhwui.so','rb').read()
phoff = struct.unpack_from('<Q', d, 0x20)[0]
phentsize, phnum = struct.unpack_from('<HH', d, 0x36)
loads = []
for i in range(phnum):
    p_type, p_flags, p_off, p_va, p_pa, p_fsz, p_msz, p_al = struct.unpack_from('<IIQQQQQQ', d, phoff + i*phentsize)
    if p_type == 1:
        loads.append((p_va, p_off, p_fsz, p_flags))
def off(va):
    for v, o, s, f in loads:
        if v <= va < v + s:
            return o + va - v
    raise Exception('no map %x' % va)
md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
a, b = int(sys.argv[1], 16), int(sys.argv[2], 16)
for i in md.disasm(d[off(a):off(b)], a):
    print('%x:\t%s\t%s\t%s' % (i.address, i.bytes.hex(), i.mnemonic, i.op_str))
print('loads', [(hex(v), hex(o), hex(s), f) for v, o, s, f in loads], file=sys.stderr)
