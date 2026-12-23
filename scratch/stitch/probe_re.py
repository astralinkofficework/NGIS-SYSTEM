from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch()
    for f in ["teacher-reports.html","teacher-exams.html"]:
        pg=b.new_page(viewport={"width":1432,"height":900})
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(900)
        print("====",f)
        print(pg.evaluate("""() => [...document.querySelectorAll('select,.ngis-dd-trigger,input[type="search"],input[type="text"]')].filter(e=>e.getClientRects().length).slice(0,10).map(e=>{const s=getComputedStyle(e);return {cls:e.className.slice(0,60),parent:e.parentElement.className.slice(0,40),bg:s.backgroundColor,border:s.border,r:s.borderRadius,h:s.height}})"""))
        pg.close()
    b.close()
