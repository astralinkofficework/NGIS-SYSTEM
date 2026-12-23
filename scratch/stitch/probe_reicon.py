from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-reports.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const e=document.querySelector('#reportsTableCard .relative.flex-1'); return [...e.children].map(c=>({tag:c.tagName,cls:c.className,left:c.getBoundingClientRect().left-e.getBoundingClientRect().left,disp:getComputedStyle(c).display}));}"""))
    b.close()
