from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html",wait_until="networkidle"); pg.wait_for_timeout(900)
    print(pg.evaluate("""() => {const inp=document.getElementById('searchStudent'); const ico=inp.parentElement.querySelector('.ngis-search-icon'); const s=getComputedStyle(ico); return {position:s.position,left:s.left,right:s.right,top:s.top,transform:s.transform,parentPos:getComputedStyle(inp.parentElement).position,parentW:inp.parentElement.getBoundingClientRect().width};}"""))
    b.close()
