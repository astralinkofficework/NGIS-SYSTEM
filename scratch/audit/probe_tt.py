import time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    pg = b.new_context(viewport={"width":1440,"height":900}).new_page()
    reqs=[]
    pg.on("response", lambda r: reqs.append((r.status, r.url)) if '/api/' in r.url else None)
    for i in range(4):
        try:
            pg.goto("http://127.0.0.1:3000/pages/student/student-timetable.html", wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(3000)
    for s,u in reqs: print(s,u)
    print("---"); print(pg.evaluate("document.querySelector('.wktt-empty, .empty-state, [class*=empty]')?.innerText?.slice(0,200)"))
    b.close()
