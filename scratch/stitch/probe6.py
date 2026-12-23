from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print("=== CLASS LABEL ===")
    print(pg.evaluate("""() => { const e=document.querySelector('.ngis-student-classes'); const d=e.querySelector('.ngis-sc-dept'); const o=e.querySelector('.ngis-other-classes'); return {main:getComputedStyle(e).display, dept:getComputedStyle(d).display, other:getComputedStyle(o).display, html:e.outerHTML.slice(0,420)}; }"""))
    print("=== EYE BTN STYLE ===")
    print(pg.evaluate("""() => { const e=document.querySelector('#rosterTableBody .action-icon-btn'); const s=getComputedStyle(e); return {bg:s.backgroundColor,border:s.border,cls:e.className,w:s.width,h:s.height}; }"""))
    b.close()
