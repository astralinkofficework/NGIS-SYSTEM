import time
from playwright.sync_api import sync_playwright
URL="http://127.0.0.1:3000/pages/student/student-lost-found.html"
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    pg = b.new_context(viewport={"width":1440,"height":900}).new_page()
    bad=[]
    pg.on("response", lambda r: bad.append((r.status, r.url)) if r.status>=400 else None)
    pg.on("pageerror", lambda e: bad.append(("pageerror", str(e))))
    for i in range(4):
        try:
            pg.goto(URL, wait_until="domcontentloaded", timeout=20000); break
        except Exception as e:
            time.sleep(2)
    pg.wait_for_timeout(2500)
    for x in bad: print(x)
    pg.screenshot(path="scratch/audit/audit/desktop-lost-found.png", full_page=True)
    b.close()
