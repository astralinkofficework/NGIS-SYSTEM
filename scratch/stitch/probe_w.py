from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => [...document.querySelectorAll('.roster-filter-bar .ngis-dd-trigger')].map(e=>{const s=getComputedStyle(e);return {text:e.textContent.trim().slice(0,40),w:e.getBoundingClientRect().width,pad:s.padding,minW:s.minWidth,gap:s.gap}});"""))
    print(pg.evaluate("""() => {const e=document.querySelector('.roster-filter-bar .ngis-dd-value'); const s=getComputedStyle(e); return {font:s.fontFamily,size:s.fontSize,pad:s.padding};}"""))
    b.close()
