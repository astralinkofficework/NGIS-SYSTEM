import glob, re
from collections import Counter
files = sorted(glob.glob("pages/**/*.html", recursive=True))
print("TOTAL HTML:", len(files))
# Extract direct body children tags/ids/classes roughly
shell_ids = {"sidebar","scrim","ngisGlobalNavbar","ngisNavbarHeader","ngisChipDock","mobBottomNav","bottomnav","toasts","ngisProgress","ngisQuickDeptModal","ngisUniversalDialogBackdrop","ngisLogoutModalBackdrop"}
outside = Counter()
samples = {}
for f in files:
    txt = open(f, encoding="utf-8", errors="ignore").read()
    m = re.search(r"<body\b([^>]*)>([\s\S]*)</body>", txt, re.I)
    if not m: continue
    body = m.group(2)
    # find top-level elements using a simple depth scanner
    depth = 0; i = 0; top = []
    tag_re = re.compile(r"<(/?)([a-zA-Z0-9-]+)([^>]*?)(/?)>")
    for tm in tag_re.finditer(body):
        closing, tag, attrs, selfclose = tm.group(1), tm.group(2).lower(), tm.group(3), tm.group(4)
        if tag in ("script","style","link","meta","br","img","input","hr","source","path","circle","rect","line","polyline","polygon","use","stop","svg"):
            if closing: depth = max(0, depth-1)
            continue
        if closing:
            depth = max(0, depth-1)
        else:
            if depth == 0:
                idm = re.search(r'\bid\s*=\s*["\']([^"\']+)["\']', attrs)
                clm = re.search(r'\bclass\s*=\s*["\']([^"\']+)["\']', attrs)
                eid = idm.group(1) if idm else ""
                cls = clm.group(1).strip() if clm else ""
                top.append((tag, eid, cls))
            if not selfclose: depth += 1
    for tag, eid, cls in top:
        if tag in ("script","style","link"): continue
        if eid in shell_ids: continue
        key = (tag, eid, cls[:50])
        outside[key] += 1
        samples.setdefault(key, []).append(f)
print("\n=== Non-shell top-level body children (potential DETACHED duplicates) ===")
for k,v in outside.most_common(40):
    print(f"{v:>4}  <{k[0]} id='{k[1]}' class='{k[2]}'>   e.g. {samples[k][0]}")
