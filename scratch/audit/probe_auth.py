import time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width":1440,"height":900})
    pg = ctx.new_page()
    for i in range(4):
        try:
            pg.goto("http://127.0.0.1:3000/pages/student/student.html", wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(1500)
    print("has NGISAuth:", pg.evaluate("!!window.NGISAuth"))
    print("set:", pg.evaluate("() => { try { const u = NGISAuth.setDemoUser('student'); return JSON.stringify(u); } catch(e){ return 'ERR '+e.message } }"))
    print("ls:", pg.evaluate("localStorage.getItem('ngis_token')"))
    print("cookies:", ctx.cookies())
    r = pg.request.get("http://127.0.0.1:3000/api/auth/me")
    print("me status:", r.status, r.text()[:200])
    pg.reload(wait_until="domcontentloaded"); pg.wait_for_timeout(2000)
    print("topbar:", pg.evaluate("document.querySelector('.ngis-navbar, header')?.innerText?.slice(0,120)"))
    b.close()
