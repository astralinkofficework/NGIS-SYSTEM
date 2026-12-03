import sys
from playwright.sync_api import sync_playwright
url = "http://127.0.0.1:8933/" + sys.argv[1]
w = int(sys.argv[2]) if len(sys.argv)>2 else 1440
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width":w,"height":900})
    pg.goto(url, wait_until="networkidle"); pg.wait_for_timeout(1200)
    print(pg.evaluate("""() => { const out=[]; let e=document.elementFromPoint(innerWidth/2,450);
      while(e){ const s=getComputedStyle(e); out.push([e.tagName+'#'+e.id+'.'+e.className.toString().slice(0,50), s.overflowX, s.overflowY, s.overscrollBehaviorY, e.scrollHeight-e.clientHeight, s.touchAction]); e=e.parentElement;} return out; }"""))
    b.close()
