import re, collections
W = "/home/monster/pissarro-port-lab/work/"
def load(f):
    u = collections.Counter()
    for l in open(W + f, errors="replace"):
        if "avc:" in l and "denied" in l:
            m = re.search(r"denied\s+\{([^}]*)\}.*?scontext=(\S+) tcontext=(\S+) tclass=(\S+)", l)
            if m: u[tuple(x.strip() for x in m.groups())] += 1
    return u
a = load("qemu-stage-noextra.log"); b = load("qemu-stage.log")
print("before", len(a), "after", len(b))
print("gone:")
for k in sorted(set(a) - set(b)): print(" ", k)
print("new:")
for k in sorted(set(b) - set(a)): print(" ", k)
t = open(W + "qemu-stage.log", errors="replace").read()
print("second stage:", "init second stage started" in t, " vdc wait:", "prepareCheckpoint" in t)
