import re, collections
L = "/home/monster/pissarro-port-lab/work/qemu-stage.log"
d = collections.defaultdict(lambda: collections.Counter())
for l in open(L, errors="replace"):
    if "avc:" in l and "denied" in l:
        m = re.search(r"denied\s+\{([^}]*)\}.*?scontext=u:(?:r|object_r):(\S+?):s0 tcontext=u:(?:r|object_r):(\S+?):s0 tclass=(\S+)", l)
        if m:
            perm, s, t, c = m.groups()
            d[(c, s)][(t, perm.strip())] += 1
cats = collections.Counter()
for (c, s), v in d.items():
    cats[c] += sum(v.values())
print("by class:", dict(cats.most_common()))
out = []
for (c, s), v in sorted(d.items(), key=lambda kv: (kv[0][0], kv[0][1])):
    for (t, p), n in v.items():
        out.append("allow %s %s:%s { %s };  # x%d" % (s, t, c, p, n))
open("/home/monster/pissarro-port-lab/work/denials-125.te", "w").write("\n".join(out) + "\n")
print(len(out), "rules written")
print("by source domain:")
bd = collections.Counter()
for (c, s), v in d.items(): bd[s] += sum(v.values())
for s, n in bd.most_common(15): print(n, s)
