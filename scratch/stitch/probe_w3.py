from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const e=document.querySelector('.roster-filter-bar .roster-select-wrap'); const s=getComputedStyle(e); return {pad:s.padding, border:s.border, boxSizing:s.boxSizing, html:e.outerHTML.slice(0,200)};}"""))
    b.close()
