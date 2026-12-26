from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for w,name in [(1280,"final_1280"),(768,"final_768"),(390,"final_390")]:
        pg=b.new_page(viewport={"width":w,"height":900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1300)
        pg.screenshot(path=f"scratch/{name}.png", full_page=False)
        pg.close()
    b.close()
