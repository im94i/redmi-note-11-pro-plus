import re, glob, collections
def load(files):
    u = collections.Counter(); p = collections.Counter()
    for f in files:
        for l in open(f, errors="replace"):
            if "avc:" in l and "denied" in l:
                m = re.search(r"denied\s+\{([^}]*)\}.*?scontext=(\S+) tcontext=(\S+) tclass=(\S+)", l)
                if m: u[tuple(x.strip() for x in m.groups())] += 1
                q = re.search(r"permissive=(\d)", l)
                if q: p[q.group(1)] += 1
    return u, p
L = "/home/monster/pissarro-port-lab/"
old, op = load(glob.glob(L + "stage2-*.log"))
new, npm = load([L + "work/qemu-pad-long.log"])
print("old unique", len(old), "lines", sum(old.values()), dict(op))
print("new unique", len(new), "lines", sum(new.values()), dict(npm))
gone = set(old) - set(new); added = set(new) - set(old); both = set(old) & set(new)
print("gone", len(gone), "added", len(added), "both", len(both))
print("-- added (top 25)")
for k in sorted(added, key=lambda k: -new[k])[:25]: print(new[k], k)
print("-- gone sample")
for k in sorted(gone, key=lambda k: -old[k])[:8]: print(old[k], k)
t = open(L + "work/qemu-pad-long.log", errors="replace").read().splitlines()
print("-- last init lines")
for l in [x for x in t if " init: " in x][-4:]: print(l[:170])
print("lines", len(t))
for l in [x for x in t if "Fatal signal" in x or "SIGABRT" in x or "InitFatalReboot" in x or "panic" in x.lower()][:5]: print(l[:170])
