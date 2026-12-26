import json, os
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3000"
USER = {"id":"PRN-2024-001","firstName":"Dr. Ly","lastName":"Bunheng","email":"principal@ngis.edu.kh","role":"principal","portal":"principal","title":"Campus Principal"}
OUT = "scratch/principal-z4"
PAGES = ["principal","principal-student-profiles","principal-teacher-profiles","principal-classes","principal-departments","principal-teacher-class-assignment","principal-timetable-builder","principal-exams","principal-incident-reports","principal-services","principal-profile","principal-calendar","principal-reports"]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    ctx = b.new_context(viewport={"width":1440,"height":1000})
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    pg.on("console", lambda m: errs.append(m.text[:160]) if m.type=="error" else None)
    pg.add_init_script("localStorage.setItem('ngis_token','mock-jwt-token-principal'); localStorage.setItem('ngis_user', %s);" % json.dumps(json.dumps(USER)))
    for name in PAGES:
        errs.clear()
        try:
            pg.goto(f"{BASE}/pages/principal/{name}.html", wait_until="domcontentloaded")
            pg.wait_for_timeout(1800)
            pg.screenshot(path=f"{OUT}/before-{name}-1440.png", full_page=False)
            h1 = pg.evaluate("() => { const h = document.querySelector('main h1, h1'); return h ? h.innerText.trim().slice(0,60) : null; }")
            title = pg.title()
            print(f"{name}: h1={h1!r} title={title!r} errs={errs[:2]}")
        except Exception as e:
            print(f"{name}: EXC {str(e)[:120]}")
    ctx.close(); b.close()
