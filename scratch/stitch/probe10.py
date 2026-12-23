from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => ['ngis-sc-grade','ngis-sc-dept','ngis-other-classes'].map(c=>{const e=document.querySelector('.'+c);const s=getComputedStyle(e);return {cls:c,display:s.display,flex:s.flex,width:s.width,whiteSpace:s.whiteSpace,after:getComputedStyle(e,'::after').content};})"""))
    b.close()
