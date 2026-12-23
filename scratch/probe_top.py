from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch()
    pg=b.new_page(viewport={"width":1280,"height":800})
    pg.goto(BASE+"/pages/teacher/teacher.html", wait_until="networkidle")
    pg.wait_for_timeout(500)
    for s in [".htb-search-wrap",".htb-search-kbd",".htb-ctrl-btn",".htb-hamburger",".htb-profile-chip",".hero-topbar"]:
        el=pg.query_selector(s)
        print("teacher.html",s, "FOUND" if el else "MISSING")
        if el:
            st=el.evaluate("e=>{const c=getComputedStyle(e);return {bg:c.backgroundColor,bd:c.border,r:c.borderRadius,color:c.color}}")
            print("   ",st)
    b.close()
