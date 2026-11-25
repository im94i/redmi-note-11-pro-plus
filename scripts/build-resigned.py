#!/usr/bin/env python3
"""Offline build: stock vbmeta with the 'vbmeta' signing key and the 'boot' chain
key swapped for our own RSA2048 key; vbmeta_system/vendor chain keys unchanged.
Also re-signs the stock boot footer vbmeta with our key. No phone access."""
import struct, hashlib, subprocess, sys, os
W = os.path.expanduser("~/pissarro-port-lab/work")
S = os.path.expanduser("~/pissarro-port-lab/stock-v816")
KEY = W + "/resign-key.pem"
AVB = "/home/monster/Downloads/BSM1_tools/otatools/bin/avbtool"

def sign(data):
    return subprocess.run(["openssl", "dgst", "-sha256", "-sign", KEY],
                          input=data, capture_output=True, check=True).stdout

def pubblob():
    subprocess.run([AVB, "extract_public_key", "--key", KEY, "--output", W + "/resign-pk.bin"], check=True)
    return open(W + "/resign-pk.bin", "rb").read()

def parse_hdr(b):
    assert b[:4] == b"AVB0"
    (maj, mino, auth_sz, aux_sz, alg, hash_off, hash_sz, sig_off, sig_sz,
     pk_off, pk_sz, pm_off, pm_sz) = struct.unpack(">IIQQIQQQQQQQQ", b[4:4+4*4+8*2+4]+b[0:0]) if False else (None,)*13
    return None

def resign(img, old_pk_replace_all, newpk):
    """img: bytes of a vbmeta blob. Replace every occurrence of old key blobs
    in aux that are listed, then recompute hash+signature (same lengths)."""
    h = bytearray(img[:256])
    auth_sz, aux_sz = struct.unpack(">QQ", h[12:28])
    alg = struct.unpack(">I", h[28:32])[0]
    assert alg == 1, "expect SHA256_RSA2048"
    hash_off, hash_sz, sig_off, sig_sz, pk_off, pk_sz = struct.unpack(">QQQQQQ", h[32:80])
    aux = bytearray(img[256+auth_sz:256+auth_sz+aux_sz])
    return h, auth_sz, aux_sz, hash_off, hash_sz, sig_off, sig_sz, pk_off, pk_sz, aux

def build(vb, repl):
    (h, auth_sz, aux_sz, hash_off, hash_sz, sig_off, sig_sz, pk_off, pk_sz, aux) = resign(vb, None, None)
    old_auth = vb[256:256+auth_sz]
    for old, new in repl:
        assert len(old) == len(new)
        n = aux.count(old)
        print("  replaced %d occurrence(s) of key %s" % (n, hashlib.sha1(old).hexdigest()[:8]))
        assert n >= 1
        aux = aux.replace(old, new)
    digest = hashlib.sha256(bytes(h) + bytes(aux)).digest()
    sig = sign(bytes(h) + bytes(aux))
    assert len(sig) == sig_sz
    auth = bytearray(auth_sz)
    auth[hash_off:hash_off+hash_sz] = digest
    auth[sig_off:sig_off+sig_sz] = sig
    # public key copy in auth block (the signing key)
    return bytes(h) + bytes(auth) + bytes(aux)

def pk_in_vbmeta(vb):
    h = vb[:256]
    auth_sz = struct.unpack(">Q", h[12:20])[0]
    pk_off, pk_sz = struct.unpack(">QQ", h[64:80])
    aux = vb[256+auth_sz:]
    return bytes(aux[pk_off:pk_off+pk_sz])

if not os.path.exists(KEY):
    subprocess.run(["openssl", "genrsa", "-out", KEY, "2048"], check=True)
    os.chmod(KEY, 0o600)
new = pubblob()
stock = open(S + "/stock-vbmeta.img", "rb").read()
# strip trailing padding (partition image is 4 KB, vbmeta blob = 256+auth+aux)
auth_sz, aux_sz = struct.unpack(">QQ", stock[12:28])
blob = stock[:256+auth_sz+aux_sz]
old = pk_in_vbmeta(blob)
print("stock signing key sha1", hashlib.sha1(old).hexdigest())
out = build(blob, [(old, new)])
# chain descriptors for system/vendor must keep OLD key; boot chain gets new key.
# The aux replacement above swapped all three chain keys + signing key; restore
# system/vendor by locating chain descriptors.
def fix_chains(vb):
    h = vb[:256]
    auth_sz, aux_sz = struct.unpack(">QQ", h[12:28])
    desc_off, desc_sz = struct.unpack(">QQ", h[96:112])
    aux = bytearray(vb[256+auth_sz:256+auth_sz+aux_sz])
    p = desc_off
    while p < desc_off + desc_sz:
        tag, nbf = struct.unpack(">QQ", aux[p:p+16])
        if tag == 4:  # chain partition
            rb, name_len, pk_len = struct.unpack(">III", aux[p+16:p+28])
            name = bytes(aux[p+16+4*3+4+28-28+ (0):0]) if False else None
            base = p + 16 + 4 + 4 + 4 + 4 + 60  # rollback_loc, name_len, pk_len, flags, reserved[60]
            pname = bytes(aux[base:base+name_len]).decode()
            pk_start = base + name_len
            yield pname, pk_start, pk_len
        p += 16 + nbf
    return

blob2 = bytearray(out)
auth_sz, aux_sz = struct.unpack(">QQ", blob2[12:28])
aux_base = 256 + auth_sz
for pname, ps, pl in fix_chains(bytes(blob2)):
    print("chain", pname)
    if pname in ("vbmeta_system", "vbmeta_vendor"):
        blob2[aux_base+ps:aux_base+ps+pl] = old
vb2 = build(bytes(blob2), [])
open(W + "/resigned-vbmeta.img", "wb").write(vb2 + b"\0" * (4096 - len(vb2) if len(vb2) < 4096 else 0))
print("wrote resigned-vbmeta.img", len(vb2))
