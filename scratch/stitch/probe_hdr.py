from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const h=document.getElementById('submissionTabs').parentElement; const r=h.children[1]; return {hdrCls:h.className,hdrW:h.getBoundingClientRect().width,tabsW:document.getElementById('submissionTabs').getBoundingClientRect().width,rightCls:r.className,rightW:r.getBoundingClientRect().width,rightTop:r.getBoundingClientRect().top,hdrTop:h.getBoundingClientRect().top,searchW:document.getElementById('searchStudent').getBoundingClientRect().width};}"""))
    b.close()
