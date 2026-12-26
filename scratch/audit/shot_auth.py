import sys, time, json
from playwright.sync_api import sync_playwright

rel = sys.argv[1]
out = sys.argv[2]
w = int(sys.argv[3]); h = int(sys.argv[4])

STUDENT = {
    "id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok",
    "role": "student", "portal": "student", "email": "student@ngis.edu.kh",
    "title": "Student \u00b7 Grade 11-A",
}

INIT = """
try {
  localStorage.setItem('ngis_token', 'mock-jwt-token-student');
  localStorage.setItem('ngis_user', %s);
  localStorage.setItem('ngis_active_portal', 'student');
  document.cookie = 'ngis_actor=student@ngis.edu.kh; path=/; max-age=604800; SameSite=Lax';
} catch (e) {}
""" % json.dumps(json.dumps(STUDENT))

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width": w, "height": h}, is_mobile=(w <= 430), has_touch=(w <= 430))
    ctx.add_init_script(INIT)
    pg = ctx.new_page()
    for i in range(5):
        try:
            pg.goto("http://127.0.0.1:3000/" + rel, wait_until="domcontentloaded", timeout=25000)
            break
        except Exception:
            time.sleep(2)
    pg.wait_for_timeout(3500)
    pg.screenshot(path=out, full_page=False)
    info = pg.evaluate("""() => {
      const el = document.querySelector('.wktt-body, #wkttBody');
      return {
        title: document.title,
        bodyText: el ? el.innerText.slice(0, 400) : null,
        entries: document.querySelectorAll('.wktt-row, .wktt-lesson, .wktt-slot').length,
        docW: document.documentElement.scrollWidth,
        winW: window.innerWidth,
      };
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1))
    print("saved", out)
    b.close()
