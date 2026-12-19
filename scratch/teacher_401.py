import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={"width":1440,"height":900})
        await ctx.add_init_script("try{localStorage.setItem('ngis_token','mock-jwt-token-teacher')}catch(e){}")
        for name in ["teacher-notifications.html","teacher-profile.html"]:
            pg=await ctx.new_page()
            bad=[]
            pg.on("response", lambda r: bad.append((r.status,r.url)) if r.status>=400 else None)
            await pg.goto("http://127.0.0.1:3000/pages/teacher/"+name,wait_until="networkidle")
            await pg.wait_for_timeout(600)
            print(name, bad)
            await pg.close()
        await b.close()
asyncio.run(main())
