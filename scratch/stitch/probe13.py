from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => { const e=[...document.querySelectorAll('*')].find(x=>x.textContent.trim()==='Not refreshed yet'&&x.children.length===0); return e?{html:e.parentElement.outerHTML.slice(0,300),disp:getComputedStyle(e.parentElement).display}:'none'; }"""))
    b.close()
