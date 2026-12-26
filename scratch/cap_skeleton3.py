from playwright.sync_api import sync_playwright
import threading
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    blocked=threading.Event()
    def hold(route):
        blocked.wait(timeout=10)
        route.continue_()
    pg.route("**/teacher-roster.html", hold)
    pg.evaluate("()=>{const a=[...document.querySelectorAll('#sidebar a[href]')].find(e=>e.getAttribute('href').includes('teacher-roster.html')); a.click();}")
    pg.wait_for_timeout(200)
    print("SKELETON:", pg.evaluate("(()=>{const s=document.getElementById('ngisRouteSkeleton');return s?{type:s.dataset.skeletonType,h:s.getBoundingClientRect().height}:null;})()"))
    pg.screenshot(path="scratch/skeleton_table.png", full_page=False)
    blocked.set()
    b.close()
