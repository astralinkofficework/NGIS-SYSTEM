import sys
from playwright.sync_api import sync_playwright
url = "http://127.0.0.1:8933/" + (sys.argv[1] if len(sys.argv) > 1 else "pages/teacher/teacher-roster.html")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width":1440,"height":900})
    pg.goto(url, wait_until="networkidle"); pg.wait_for_timeout(1200)
    pg.evaluate("""() => { window.__wh = []; addEventListener('wheel', e => { setTimeout(()=>window.__wh.push({dp:e.defaultPrevented, t:e.target.tagName+'.'+e.target.className.toString().slice(0,40)}),0) }, {capture:true, passive:true}); }""")
    info = pg.evaluate("""() => ({sh: document.scrollingElement.scrollHeight, ch: innerHeight,
      sb: getComputedStyle(document.documentElement).scrollBehavior, bsb: getComputedStyle(document.body).scrollBehavior,
      el: (()=>{const e=document.elementFromPoint(720,450); return e && (e.tagName+'#'+e.id+'.'+e.className.toString().slice(0,60))})()})""")
    print(info)
    pg.mouse.move(720,450); pg.mouse.wheel(0,600)
    for t in (100,400,1000):
        pg.wait_for_timeout(t); print(t, pg.evaluate("[scrollY, document.scrollingElement.scrollTop]"), pg.evaluate("window.__wh"))
    pg.evaluate("scrollTo(0,500)"); pg.wait_for_timeout(200); print('scrollTo', pg.evaluate("scrollY"))
    pg.keyboard.press("PageDown"); pg.wait_for_timeout(600); print('pgdn', pg.evaluate("scrollY"))
    b.close()
