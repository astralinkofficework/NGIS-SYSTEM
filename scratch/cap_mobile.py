from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":390,"height":844})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1200)
    pg.screenshot(path="scratch/space_mobile_before.png", full_page=False)
    b.close()
