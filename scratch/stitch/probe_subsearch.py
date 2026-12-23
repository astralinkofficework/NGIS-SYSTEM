from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const e=document.getElementById('searchStudent'); const p=e.parentElement; const s=getComputedStyle(e); return {parentCls:p.className, inputBg:s.backgroundColor, inputBorder:s.border, inputPad:s.padding, icon:[...p.children].map(c=>({cls:c.className,left:c.getBoundingClientRect().left-p.getBoundingClientRect().left,disp:getComputedStyle(c).display}))};}"""))
    print("Selected chip:", pg.evaluate("""() => {const e=document.getElementById('selectedStudentPill'); return e?e.parentElement.outerHTML.slice(0,300):'none';}"""))
    b.close()
