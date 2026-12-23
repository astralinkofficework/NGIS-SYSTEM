from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000/"
import sys
SEL = set(sys.argv[1:])
PAGES_ALL = [
 ("pages/teacher/teacher.html","dashboard"),
 ("pages/teacher/teacher-roster.html","roster"),
 ("pages/teacher/teacher-submissions.html","submissions"),
 ("pages/teacher/teacher-lessons.html","lessons"),
 ("pages/teacher/teacher-reports.html","reports"),
 ("pages/teacher/teacher-notifications.html","notifications"),
 ("pages/teacher/teacher-profile.html","profile"),
 ("pages/teacher/teacher-exams.html","exams"),
 ("pages/teacher/teacher-incident-reports.html","incident"),
 ("pages/shared/announcements.html?portal=teacher","announcements"),
 ("pages/teacher/teacher-calendar.html","calendar"),
 ("pages/teacher/teacher-timetable.html","timetable"),
 ("pages/teacher/teacher-departments.html","departments"),
 ("pages/teacher/teacher-documents.html","documents"),
 ("pages/teacher/teacher-gradebook.html","gradebook"),
]
PAGES = [x for x in PAGES_ALL if not SEL or x[1] in SEL]
WIDTHS=[390,768,1024,1280,1440,1920]
fails=[]
with sync_playwright() as p:
    b=p.chromium.launch()
    for url,name in PAGES:
        for w in WIDTHS:
            pg=b.new_page(viewport={"width":w,"height":900})
            errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            try:
                pg.goto(BASE+url,wait_until="domcontentloaded",timeout=30000)
                pg.wait_for_timeout(450)
                ov=pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
                bg=pg.evaluate("getComputedStyle(document.body).backgroundColor")
                h1=pg.evaluate("document.querySelectorAll('h1').length")
                if ov or errs or bg!="rgb(247, 250, 244)":
                    fails.append((name,w,ov,errs[:1],bg,h1))
            except Exception as e:
                fails.append((name,w,"EXC",str(e)[:80],"",""))
            pg.close()
    b.close()
print("TOTAL CHECKS:",len(PAGES)*len(WIDTHS))
print("FAILS:",len(fails))
for f in fails: print(" ",f)
