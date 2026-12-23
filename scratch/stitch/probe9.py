from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":1024})
    pg.goto("http://127.0.0.1:3000/pages/teacher/teacher-roster.html",wait_until="networkidle")
    pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => {
      const e=document.querySelector('.ngis-other-classes');
      return {inline:e.getAttribute('style'), disp:getComputedStyle(e).display, main:getComputedStyle(document.querySelector('.ngis-student-classes')).display, label:getComputedStyle(document.querySelector('.ngis-main-class-label')).display, bg:getComputedStyle(document.querySelector('.status-badge')).backgroundColor, col:getComputedStyle(document.querySelector('.status-badge')).color};
    }"""))
    b.close()
