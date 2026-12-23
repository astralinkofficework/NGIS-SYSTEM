from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const w=document.getElementById('searchStudent').parentElement; const s=getComputedStyle(w); return {cls:w.className,bg:s.backgroundColor,border:s.border,r:s.borderRadius,pad:s.padding,h:s.height};}"""))
    b.close()
