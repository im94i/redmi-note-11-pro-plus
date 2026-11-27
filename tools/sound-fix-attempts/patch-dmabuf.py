# libdmabufheap (A17 has no ION fallback): OpenDmabufHeap -> open("/dev/ion"); DmabufAlloc -> legacy ION alloc+share on that fd.
import sys, os
p = sys.argv[1]; here = os.path.dirname(os.path.abspath(__file__))
d = bytearray(open(p, 'rb').read())
for off, name, orig in ((0x8ae0, 'dmab-open.bin', '5f2403d5ff0303d1'), (0x9610, 'dmab-alloc.bin', '5f2403d5ff c301d1'.replace(' ', ''))):
    b = open(os.path.join(here, name), 'rb').read()
    assert d[off:off+8].hex() == orig, (hex(off), d[off:off+8].hex())
    d[off:off+len(b)] = b
open(p, 'wb').write(d); print('dmabufheap patched', p)
