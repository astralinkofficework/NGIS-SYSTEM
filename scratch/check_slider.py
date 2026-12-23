from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.route("**/*", lambda r: r.abort() if "fonts.google" in r.request.url else r.continue_())
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(600)
    print(pg.evaluate("""(()=>{const c=document.querySelector('#submissionTabs');return {
      html:c.outerHTML.slice(0,900),
      sliderParent:document.querySelector('.ngis-seg-slider')?.parentElement?.id
    };})()"""))
    b.close()
