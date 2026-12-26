import re, sys
from html.parser import HTMLParser
PAGES = ["principal","principal-student-profiles","principal-teacher-profiles","principal-classes","principal-departments","principal-teacher-class-assignment","principal-timetable-builder","principal-exams","principal-incident-reports","principal-services","principal-profile"]
class P(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth=0; self.inmain=0; self.out=[]; self.skip=0; self.mainfound=False
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag in ("script","style","svg","template"): self.skip+=1
        if tag=="main" and not self.mainfound:
            self.mainfound=True; self.inmain=1; self.out.append(("main", a.get("class",""), a.get("id",""), self.depth)); self.depth+=1; return
        if self.inmain:
            if tag not in ("script","style","svg","template","path","circle","line","rect","polyline","polygon","defs","g"):
                if self.depth<=5:
                    self.out.append((tag, (a.get("class","") or "")[:60], a.get("id",""), self.depth))
            self.depth+=1
    def handle_endtag(self, tag):
        if tag in ("script","style","svg","template"):
            if self.skip: self.skip-=1
        if self.inmain:
            self.depth-=1
            if tag=="main": self.inmain=0
for name in PAGES:
    src=open(f"pages/principal/{name}.html",encoding="utf-8").read()
    p=P(); p.feed(src)
    print("="*20, name, "="*20)
    for tag,cls,id_,d in p.out[:90]:
        print("  "*d + f"<{tag} .{cls}" + (f" #{id_}" if id_ else "") + ">")
    scripts = re.findall(r"<script(?![^>]*src)[^>]*>(.*?)</script>", src, re.S)
    inline = sum(len(s) for s in scripts)
    ext = re.findall(r'<script[^>]*src="([^"]+)"', src)
    print(f"  [inline scripts: {len(scripts)} blocks / {inline} chars; ext: {[e.split('/')[-1] for e in ext if 'http' not in e][-6:]}]")
