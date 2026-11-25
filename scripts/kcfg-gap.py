import re, sys, xml.etree.ElementTree as ET, os
W = os.path.expanduser("~/pissarro-port-lab/work")
cfg = {}
for l in open(W + "/kcmp/stock.config"):
    m = re.match(r"(CONFIG_\w+)=(.*)", l.strip())
    if m: cfg[m.group(1)] = m.group(2).strip('"')
    m = re.match(r"# (CONFIG_\w+) is not set", l.strip())
    if m: cfg[m.group(1)] = "n"
def check(path, ver):
    root = ET.parse(path).getroot()
    blocks = [k for k in root.iter("kernel") if k.get("version", "").startswith(ver)]
    # first block per version is the unconditional one (no <conditions>)
    res = []
    for k in blocks:
        cond = k.find("conditions")
        if cond is not None: continue
        for c in k.findall("config"):
            key = c.find("key").text; val = c.find("value").text
            want = val.strip('"')
            have = cfg.get(key, "<absent>")
            ok = (have == want) or (want == "y" and have == "y")
            res.append((key, want, have, ok))
    return res
for path, ver in ((W + "/vintf/compatibility_matrix.7.xml", "5.10"),
                  (W + "/vintf/compatibility_matrix.8.xml", "5.15"),
                  (W + "/vintf/compatibility_matrix.202604.xml", "6.18")):
    r = check(path, ver)
    bad = [x for x in r if not x[3]]
    print(os.path.basename(path), ver, "required", len(r), "missing/mismatch vs stock 4.14:", len(bad))
    if ver == "5.10":
        for key, want, have, ok in bad[:60]:
            print("  ", key, "want", want, "have", have)
