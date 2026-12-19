import asyncio
from playwright.async_api import async_playwright
B="http://127.0.0.1:3000/pages/teacher/"

async def main():
    async with async_playwright() as p:
        br=await p.chromium.launch()
        ctx=await br.new_context(viewport={"width":1440,"height":900})
        await ctx.add_init_script("try{localStorage.setItem('ngis_token','mock-jwt-token-teacher');localStorage.setItem('ngis_session_mode','explicit')}catch(e){}")
        pg=await ctx.new_page()
        await pg.goto(B+"teacher-reports.html",wait_until="networkidle")
        await pg.wait_for_timeout(1000)
        print("=== REPORTS popup states ===")
        rows=await pg.evaluate("""() => [...document.querySelectorAll('#reportsTableBody tr[data-student-id]')].slice(0,6).map(r=>({id:r.dataset.studentId,name:r.innerText.split('\\n')[0],status:r.innerText.match(/Pending|Published|Draft|Revision|Rejected/)?.[0]}))""")
        print("rows:",rows)
        for r in rows[:3]:
            await pg.evaluate("(id)=>window.selectReportStudent?window.selectReportStudent(id):document.querySelector(`[data-student-id='${id}']`)?.click()", r["id"])
            await pg.wait_for_timeout(500)
            st=await pg.evaluate("""() => ({open:document.getElementById('transcriptPanel').classList.contains('panel-open'),
               existing:!document.getElementById('panelExistingDoc').classList.contains('hidden'),
               dz:!document.getElementById('panelDropzone').classList.contains('hidden'),
               staged:!document.getElementById('panelStagedFile').classList.contains('hidden'),
               replace:document.body.innerText.includes('Replace File'),
               name:document.getElementById('panelStudentName').textContent})""")
            print(r["id"],st)
            await pg.evaluate("window.closeTranscriptPanel&&window.closeTranscriptPanel()")
            await pg.wait_for_timeout(300)
        await pg.close()

        pg=await ctx.new_page()
        await pg.goto(B+"teacher-submissions.html",wait_until="networkidle")
        await pg.wait_for_timeout(800)
        print("=== SUBMISSIONS tabs ===")
        print(await pg.evaluate("""() => [...document.querySelectorAll('[role=tab]')].map(t=>({id:t.id,active:t.classList.contains('active'),sel:t.getAttribute('aria-selected'),color:getComputedStyle(t).color,bg:getComputedStyle(t).backgroundColor}))"""))
        await pg.close()

        pg=await ctx.new_page()
        await pg.goto(B+"teacher-profile.html",wait_until="networkidle")
        await pg.wait_for_timeout(800)
        print("=== PROFILE inputs/buttons ===")
        print(await pg.evaluate("""() => ({inputs:[...document.querySelectorAll('input')].map(i=>({id:i.id,disabled:i.disabled,value:i.value})).slice(0,12),
            buttons:[...document.querySelectorAll('button')].map(b=>b.textContent.trim()).filter(Boolean).slice(0,20)})"""))
        await pg.close()
        await br.close()
asyncio.run(main())
