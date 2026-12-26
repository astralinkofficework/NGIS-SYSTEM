import time, json, sys
from playwright.sync_api import sync_playwright
STUDENT = {"id": "STU-2024-089", "firstName": "Nrinphouneta", "lastName": "Hok", "role": "student",
           "portal": "student", "email": "student@ngis.edu.kh", "title": "Student · Grade 11-A", "avatar": ""}
INIT = """try{localStorage.setItem('ngis_token','mock-jwt-token-student');localStorage.setItem('ngis_user',%s);localStorage.setItem('ngis_active_portal','student');document.cookie='ngis_actor=student@ngis.edu.kh; path=/; max-age=604800; SameSite=Lax';}catch(e){}""" % json.dumps(json.dumps(STUDENT))
PAGES = ["pages/student/student.html","pages/student/student-notebook.html","pages/student/student-grades.html",
         "pages/student/student-profile.html","pages/student/student-lost-found.html","pages/student/student-assignments.html",
         "pages/student/student-exams.html","pages/student/student-calendar.html"]
WIDTHS = [320, 768, 1024, 1440]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-proxy-server"])
    for rel in PAGES:
        for w in WIDTHS:
            c = b.new_context(viewport={"width":w,"height":900}, is_mobile=(w<=430), has_touch=(w<=430))
            c.add_init_script(INIT)
            pg = c.new_page()
            for i in range(4):
                try:
                    r = pg.goto("http://127.0.0.1:3000/"+rel, wait_until="domcontentloaded", timeout=20000)
                    if r and r.status==429: pg.wait_for_timeout(4000); continue
                    break
                except Exception: time.sleep(1.5)
            pg.wait_for_timeout(1800)
            d = pg.evaluate("""() => {
              const de=document.documentElement;
              const over=[...document.querySelectorAll('.main *')].filter(e=>{const r=e.getBoundingClientRect(); return r.width>0 && r.right > innerWidth+2 && getComputedStyle(e).position!=='fixed';}).slice(0,3).map(e=>(e.className||'').toString().slice(0,40)+'@'+Math.round(e.getBoundingClientRect().right));
              return {sw:de.scrollWidth, bw:document.body.scrollWidth, vw:innerWidth, over};
            }""")
            flag = "OK " if d["sw"]<=d["vw"]+1 else "OVF"
            print(flag, rel.split('/')[-1], w, d["sw"], d["vw"], d["over"])
            c.close()
    b.close()
