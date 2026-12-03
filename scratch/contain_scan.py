import json, collections
from playwright.sync_api import sync_playwright
r=json.load(open('scratch/audit_before.json'))
fails=[x['page'] for x in r if not x['mobile'] and any(p.startswith('wheel') for p in x['problems'])]
JS = """() => { const res=[]; for (const [x,y] of [[innerWidth/2,450]]) { let e=document.elementFromPoint(x,y);
 while(e && e!==document.documentElement){ const s=getComputedStyle(e);
   if (['auto','scroll','hidden'].includes(s.overflowY) && s.overscrollBehaviorY!=='auto') { res.push(e.tagName+'.'+e.className.toString().split(' ').slice(0,3).join('.')+' ob='+s.overscrollBehaviorY+' ox='+s.overflowX+' oy='+s.overflowY+' room='+(e.scrollHeight-e.clientHeight)); break; }
   e=e.parentElement; } } return res; }"""
c=collections.Counter(); per={}
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":1440,"height":900})
    for pgn in fails:
        pg=ctx.new_page()
        try:
            pg.goto("http://127.0.0.1:8933/"+pgn, wait_until="domcontentloaded", timeout=20000)
            try: pg.wait_for_load_state("networkidle", timeout=6000)
            except: pass
            pg.wait_for_timeout(700)
            v=pg.evaluate(JS); per[pgn]=v
            for i in v: c[i.split(' room')[0]]+=1
            if not v: c['<none>']+=1
        except Exception as e: per[pgn]=str(e)[:80]
        pg.close()
    b.close()
for k,v in c.most_common(): print(v,k)
print([k for k,v in per.items() if not v][:40])
