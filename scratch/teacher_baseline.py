import asyncio
from playwright.async_api import async_playwright
B="http://127.0.0.1:3000/pages/teacher/"
PAGES=["teacher.html","teacher-exams.html","teacher-reports.html","teacher-calendar.html","teacher-submissions.html","teacher-roster.html","teacher-student-profile.html","teacher-notifications.html","teacher-profile.html","teacher-lessons.html","teacher-lost-found.html","teacher-announcements.html","teacher-incident-reports.html"]

async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch()
        ctx=await br.new_context(viewport={"width":1440,"height":900})
        await ctx.add_init_script("try{localStorage.setItem('ngis_token','mock-jwt-token-teacher')}catch(e){}")
        for name in PAGES:
            pg=await ctx.new_page()
            errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
            pg.on("console", lambda m: errs.append(m.text[:100]) if m.type=="error" else None)
            try:
                await pg.goto(B+name,wait_until="domcontentloaded",timeout=20000)
                await pg.wait_for_timeout(1200)
                info=await pg.evaluate("""() => ({
                  title: document.title,
                  h1: (document.querySelector('h1')||{}).textContent?.trim().slice(0,60),
                  scrollY: Math.round(window.scrollY),
                  overflow: document.documentElement.scrollWidth-document.documentElement.clientWidth,
                  facultyModal: !!document.getElementById('idModal'),
                  notifDesc: document.body.innerText.includes('Student coursework submissions, administrative notices, and department communications'),
                  activeTab: (document.querySelector('[role=tab].active')||{}).id || (document.querySelector('[role=tab][aria-selected=true]')||{}).id,
                  nowLine: !!document.querySelector('.now-indicator,.current-time-line,[data-now-indicator]'),
                  bodyText: document.body.innerText.slice(0,80).replace(/\\s+/g,' ')
                })""")
                print(f"{name:32} scroll={info['scrollY']:4} ovf={info['overflow']:3} tab={str(info['activeTab']):14} faculty={int(info['facultyModal'])} notifDesc={int(info['notifDesc'])} nowLine={int(info['nowLine'])} errs={len(errs)}")
                if errs: print("   ",errs[:2])
            except Exception as e:
                print(f"{name:32} ERROR {str(e)[:80]}")
            await pg.close()
        await br.close()
asyncio.run(main())
