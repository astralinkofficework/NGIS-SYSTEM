import time
from playwright.sync_api import sync_playwright
URL="http://127.0.0.1:3000/pages/student/student-lost-found.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    pg = b.new_context(viewport={"width":1440,"height":900}).new_page()
    errs=[]
    pg.on("console", lambda m: errs.append(("console."+m.type, m.text)) if m.type in ("error","warning") else None)
    pg.on("pageerror", lambda e: errs.append(("pageerror", str(e))))
    for i in range(4):
        try:
            pg.goto(URL, wait_until="domcontentloaded", timeout=20000); break
        except Exception as e:
            print("retry", i, str(e)[:80]); time.sleep(2)
    pg.wait_for_timeout(2500)
    print("ERRORS:")
    for e in errs[:30]: print(" ", e[0], e[1][:400])
    print("mount html len:", pg.evaluate("document.querySelector('[data-ngis-lost-found-view]')?.innerHTML.length"))
    print("main html len:", pg.evaluate("document.querySelector('.main')?.innerHTML.length"))
    print("body children:", pg.evaluate("[...document.body.children].map(c=>c.tagName+'.'+(c.className||'').toString().slice(0,40))"))
    b.close()
