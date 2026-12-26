from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*fonts.googleapis.com**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(1400)
    # Render the exact skeleton markup that the router uses for a table destination
    pg.evaluate("""()=>{
      const m=window.NGIS_SKELETON.table({});
      const main=document.querySelector('.main');
      main.innerHTML='<div id="ngisRouteSkeleton" data-skeleton-type="table" style="width:100%;box-sizing:border-box;padding:var(--page-py,24px) var(--page-px,28px);">'+m+'</div>';
    }""")
    pg.wait_for_timeout(200)
    pg.screenshot(path="scratch/skeleton_table.png", full_page=False)
    b.close()
