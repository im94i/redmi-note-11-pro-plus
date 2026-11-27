import os, sys, hashlib
a, b = sys.argv[1], sys.argv[2]
def walk(r):
    out = {}
    for d, ds, fs in os.walk(r):
        for n in ds + fs:
            out[os.path.relpath(os.path.join(d, n), r)] = 1
    return out
A, B = walk(a), walk(b)
print('entries', len(A), len(B))
bad = 0
diffcontent = []
for k in sorted(set(A) | set(B)):
    if k not in A or k not in B:
        print('MISSING', k); bad += 1; continue
    pa, pb = os.path.join(a, k), os.path.join(b, k)
    sa, sb = os.lstat(pa), os.lstat(pb)
    if (sa.st_mode, sa.st_uid, sa.st_gid) != (sb.st_mode, sb.st_uid, sb.st_gid):
        print('META', k, oct(sa.st_mode), sa.st_uid, sa.st_gid, oct(sb.st_mode), sb.st_uid, sb.st_gid); bad += 1
    xa = {x: os.getxattr(pa, x, follow_symlinks=False) for x in os.listxattr(pa, follow_symlinks=False)}
    xb = {x: os.getxattr(pb, x, follow_symlinks=False) for x in os.listxattr(pb, follow_symlinks=False)}
    if xa != xb:
        print('XATTR', k, xa, xb); bad += 1
    if os.path.islink(pa):
        if os.readlink(pa) != os.readlink(pb):
            print('LINK', k); bad += 1
    elif os.path.isfile(pa):
        if sa.st_size != sb.st_size or hashlib.md5(open(pa, 'rb').read()).digest() != hashlib.md5(open(pb, 'rb').read()).digest():
            diffcontent.append(k)
print('content-diff', diffcontent)
print('PROBLEMS', bad)
