from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.goto(BASE+"/pages/teacher/teacher.html", wait_until="networkidle")
    pg.wait_for_timeout(900)
    print("url",pg.url)
    print("header classes", pg.eval_on_selector_all("header","els=>els.map(e=>e.className)"))
    print("search inputs", pg.eval_on_selector_all("input[type=search]","els=>els.map(e=>e.className)"))
    print("kbd", pg.eval_on_selector_all("kbd","els=>els.map(e=>e.className)"))
    for s in [".htb-search-wrap",".htb-search-kbd",".htb-ctrl-btn",".htb-profile-chip"]:
        el=pg.query_selector(s)
        if el:
            print(s, el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius,color:c.color}}"))
    b.close()
