import struct, sys
p = sys.argv[1]
pc, tgt = 0x7eb2e0, 0x7eb13c
f = open(p, 'r+b')
f.seek(pc); old = f.read(4)
f.seek(tgt); ret = f.read(4)
assert old == bytes.fromhex('5f2403d5'), old.hex()
assert ret == bytes.fromhex('c0035fd6'), ret.hex()
w = 0xB4000000 | (((tgt - pc) // 4) & 0x7FFFF) << 5
print("new insn", struct.pack("<I", w).hex())
f.seek(pc); f.write(struct.pack('<I', w)); f.close()
print('patched', p)
