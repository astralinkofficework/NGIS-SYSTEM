from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":900})
    for url in ["pages/student/student.html","pages/admin/admin.html","pages/principal/principal.html","pages/teacher/teacher.html"]:
        pg.goto("http://127.0.0.1:3000/"+url,wait_until="domcontentloaded"); pg.wait_for_timeout(400)
        print(url, pg.evaluate("getComputedStyle(document.body).backgroundColor"), pg.evaluate("getComputedStyle(document.body).fontFamily"))
    b.close()
