from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    for w in (1280,1440):
        pg=b.new_page(viewport={"width":w,"height":900})
        pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
        pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
        pg.wait_for_timeout(1400)
        pg.screenshot(path=f"scratch/space_before_{w}.png", full_page=False)
        pg.close()
    b.close()
print("done")
