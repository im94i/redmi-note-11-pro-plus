"""Rebuild vbmeta_system: take OLD vbmeta (signed by resign-key), replace the HASHTREE descriptor of
partition 'system' with the one from NEW system image footer, re-sign with resign-key.pem (SHA256_RSA2048).
usage: mkvbmeta.py old_vbmeta new_system_img key.pem out_vbmeta
"""
import struct, sys, hashlib, subprocess

old_p, img_p, key_p, out_p = sys.argv[1:5]
old = open(old_p, 'rb').read()

def hdr(b):
    assert b[:4] == b'AVB0'
    f = struct.unpack_from('>IIQQIQQQQQQQQQQQII', b, 4)
    keys = ['maj', 'min', 'auth_sz', 'aux_sz', 'algo', 'hash_off', 'hash_sz', 'sig_off', 'sig_sz', 'pk_off', 'pk_sz',
            'pkm_off', 'pkm_sz', 'desc_off', 'desc_sz', 'rollback', 'flags', 'rb_loc']
    # careful: layout is maj,min,auth(Q),aux(Q),algo(I),hash_off..: re-parse explicitly
    return None

def parse_header(b):
    d = {}
    d['maj'], d['min'] = struct.unpack_from('>II', b, 4)
    d['auth_sz'], d['aux_sz'] = struct.unpack_from('>QQ', b, 12)
    d['algo'] = struct.unpack_from('>I', b, 28)[0]
    (d['hash_off'], d['hash_sz'], d['sig_off'], d['sig_sz'], d['pk_off'], d['pk_sz'],
     d['pkm_off'], d['pkm_sz'], d['desc_off'], d['desc_sz'], d['rollback']) = struct.unpack_from('>QQQQQQQQQQQ', b, 32)
    d['flags'], d['rb_loc'] = struct.unpack_from('>II', b, 120)
    return d

def split_desc(blob):
    out = []
    o = 0
    while o < len(blob):
        tag, n = struct.unpack_from('>QQ', blob, o)
        out.append((tag, blob[o:o + 16 + n]))
        o += 16 + n
    return out

def ht_name(desc):
    pl, sl, dl = struct.unpack_from('>III', desc, 104)
    return desc[180:180 + pl].decode()

H = parse_header(old)
aux_start = 256 + H['auth_sz']
aux = old[aux_start:aux_start + H['aux_sz']]
descs = split_desc(aux[H['desc_off']:H['desc_off'] + H['desc_sz']])
pubkey = aux[H['pk_off']:H['pk_off'] + H['pk_sz']]
pkmeta = aux[H['pkm_off']:H['pkm_off'] + H['pkm_sz']]

# new system image footer
img = open(img_p, 'rb')
img.seek(-64, 2)
foot = img.read(64)
assert foot[:4] == b'AVBf'
orig_size, vbm_off, vbm_size = struct.unpack_from('>QQQ', foot, 12)
img.seek(vbm_off)
nv = img.read(vbm_size)
NH = parse_header(nv)
naux = nv[256 + NH['auth_sz']:256 + NH['auth_sz'] + NH['aux_sz']]
ndescs = split_desc(naux[NH['desc_off']:NH['desc_off'] + NH['desc_sz']])
new_ht = [d for t, d in ndescs if t == 1 and ht_name(d) == 'system']
assert len(new_ht) == 1
new_ht = new_ht[0]

out_desc = []
replaced = 0
for t, d in descs:
    if t == 1 and ht_name(d) == 'system':
        out_desc.append(new_ht)
        replaced += 1
    else:
        out_desc.append(d)
assert replaced == 1, replaced
dblob = b''.join(out_desc)
print('descriptors', len(descs), 'old/new bytes', H['desc_sz'], len(dblob))

def pad(b, n=64):
    return b + b'\0' * ((-len(b)) % n)

auxn = pad(dblob + pubkey + pkmeta)
n_desc_off = 0
n_pk_off = len(dblob)
n_pkm_off = len(dblob) + len(pubkey)
# header
h = bytearray(old[:256])
auth_hash_sz, sig_sz = H['hash_sz'], H['sig_sz']
auth_sz = len(pad(b'\0' * (auth_hash_sz + sig_sz)))
struct.pack_into('>Q', h, 12, auth_sz)
struct.pack_into('>Q', h, 20, len(auxn))
struct.pack_into('>QQQQ', h, 32, 0, auth_hash_sz, auth_hash_sz, sig_sz)
struct.pack_into('>QQQQ', h, 64, n_pk_off, len(pubkey), n_pkm_off, len(pkmeta))
struct.pack_into('>QQ', h, 96, n_desc_off, len(dblob))
to_sign = bytes(h) + auxn
digest = hashlib.sha256(to_sign).digest()
sig = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', key_p], input=to_sign, capture_output=True, check=True).stdout
assert len(sig) == sig_sz, (len(sig), sig_sz)
authb = pad(digest + sig)
res = bytes(h) + authb + auxn
res = res + b'\0' * ((-len(res)) % 4096)
open(out_p, 'wb').write(res)
print('wrote', out_p, len(res), 'new_ht digest-related desc bytes', len(new_ht))
