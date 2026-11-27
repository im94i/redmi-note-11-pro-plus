# libhwui: SmoothCorner::drawSmoothCorner (0x7eb2e0): if this==null, create the thread-local SmoothCorner
# (call lambda body 0xa63b50, read TLS via 0x56cbb0) instead of crashing. Stub lives in zero padding at 0xda8300.
import struct, sys, os
p = sys.argv[1]
stub = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stub.bin'), 'rb').read()
d = bytearray(open(p, 'rb').read())
CAVE = 0xda8300
assert d[0x7eb2e0:0x7eb2e8].hex() == '5f2403d5ef3bb66d', d[0x7eb2e0:0x7eb2e8].hex()
assert d[CAVE:CAVE+len(stub)] == bytes(len(stub))
d[CAVE:CAVE+len(stub)] = stub
d[0x7eb2e4:0x7eb2e8] = struct.pack('<I', 0x14000000 | (((CAVE - 0x7eb2e4) >> 2) & 0x3ffffff))
open(p, 'wb').write(d)
print('patched', p)
