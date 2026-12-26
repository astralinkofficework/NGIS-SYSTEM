import glob, re
from html.parser import HTMLParser
from collections import Counter
VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.inbody=False; self.depth=0; self.top=[]
    def handle_starttag(self, tag, attrs):
        if tag=="body": self.inbody=True; return
        if not self.inbody: return
        d=dict(attrs)
        if self.depth==0: self.top.append((tag, d.get("id",""), d.get("class","")[:60]))
        if tag not in VOID: self.depth+=1
    def handle_endtag(self, tag):
        if tag=="body": self.inbody=False; return
        if not self.inbody: return
        if tag not in VOID: self.depth=max(0,self.depth-1)
shell_ids={"sidebar","scrim","ngisGlobalNavbar","ngisNavbarHeader","ngisChipDock","mobBottomNav","bottomnav","toasts","ngisProgress","ngisQuickDeptModal","ngisUniversalDialogBackdrop","ngisLogoutModalBackdrop"}
files=sorted(glob.glob("pages/**/*.html",recursive=True))
c=Counter(); samples={}
for f in files:
    txt=open(f,encoding="utf-8",errors="ignore").read()
    p=P(); p.feed(txt)
    for tag,eid,cls in p.top:
        if tag in ("script","style","link"): continue
        if eid in shell_ids: continue
        key=(tag,eid,cls)
        c[key]+=1; samples.setdefault(key,[]).append(f)
print("=== Non-shell direct body children (become DETACHED nodes on SPA nav) ===")
for k,v in c.most_common(60):
    print(f"{v:>3}  <{k[0]} id='{k[1]}' class='{k[2]}'>   e.g. {samples[k][0]}")
