import sys, time
from playwright.sync_api import sync_playwright
rel, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width":w,"height":h}, is_mobile=(w<=430), has_touch=(w<=430))
    pg = ctx.new_page()
    for i in range(4):
        try:
            pg.goto("http://127.0.0.1:3000/"+rel, wait_until="domcontentloaded", timeout=20000); break
        except Exception: time.sleep(2)
    pg.wait_for_timeout(2000)
    pg.screenshot(path=out)
    print("saved", out)
    b.close()
