from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => { const e=document.querySelector('.ngis-student-classes'); const s=getComputedStyle(e); const r=x=>{const b=x.getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.width),Math.round(b.height)]};
      return {wrap:s.flexWrap,dir:s.flexDirection,disp:s.display,parentR:r(e),parentCS:getComputedStyle(e.parentElement).display,grade:r(e.querySelector('.ngis-sc-grade')),dept:r(e.querySelector('.ngis-sc-dept')),other:r(e.querySelector('.ngis-other-classes')),cssText:e.getAttribute('style')}; }"""))
    b.close()
