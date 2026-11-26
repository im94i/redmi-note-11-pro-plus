import struct, sys

def varint(b, i):
    r = 0; s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7f) << s; s += 7
        if not c & 0x80: return r, i

def fields(b):
    i = 0
    while i < len(b):
        k, i = varint(b, i)
        f, w = k >> 3, k & 7
        if w == 0: v, i = varint(b, i)
        elif w == 2:
            l, i = varint(b, i); v = b[i:i+l]; i += l
        elif w == 1: v = b[i:i+8]; i += 8
        elif w == 5: v = b[i:i+4]; i += 4
        else: raise ValueError(w)
        yield f, v

d = open(sys.argv[1], 'rb').read()
assert d[:4] == b'CrAU'
ver, msz = struct.unpack('>QQ', d[4:20])
mss = struct.unpack('>I', d[20:24])[0] if ver >= 2 else 0
man = d[24:24+msz]
print('payload version', ver, 'manifest', msz, 'bytes (file head', len(d), ')')
for f, v in fields(man):
    if f == 13:  # partitions
        name = size = None
        for pf, pv in fields(v):
            if pf == 1: name = pv.decode()
            if pf == 7:  # new_partition_info
                for qf, qv in fields(pv):
                    if qf == 1: size = qv
        print('partition', name, size)
    if f == 15:  # dynamic_partition_metadata
        for pf, pv in fields(v):
            if pf == 1:
                g = {}
                names = []
                for qf, qv in fields(pv):
                    if qf == 1: g['name'] = qv.decode()
                    if qf == 2: g['size'] = qv
                    if qf == 3: names.append(qv.decode())
                print('group', g, names)
            else:
                print('dpm field', pf, pv if isinstance(pv, int) else '...')
