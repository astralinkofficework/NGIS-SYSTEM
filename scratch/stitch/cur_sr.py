from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1432,"height":900})
    for f,out in [("teacher-submissions.html","cur_sub_full.png"),("teacher-reports.html","cur_rep_full.png")]:
        pg.goto("http://127.0.0.1:3000/pages/teacher/"+f,wait_until="networkidle"); pg.wait_for_timeout(1000)
        pg.screenshot(path="scratch/stitch/"+out,clip={"x":240,"y":200,"width":1160,"height":420})
    b.close()
