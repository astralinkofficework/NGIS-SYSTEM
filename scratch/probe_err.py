from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    print("url:",pg.url)
    print("title:",pg.title())
    print("err header text:",pg.eval_on_selector(".ngis-err-header","e=>e.innerText") if pg.query_selector(".ngis-err-header") else "none")
    b.close()
