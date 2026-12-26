import sys, asyncio
from playwright.async_api import async_playwright

SLUGS = sys.argv[1:] or ['principal-profile.html']
VIEWPORTS = [('desktop',1440,900),('mobile',390,844),('tablet',768,1024),('small',320,720)]

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for slug in SLUGS:
            for name,w,h in VIEWPORTS:
                ctx = await b.new_context(viewport={'width':w,'height':h}, device_scale_factor=1)
                await ctx.add_init_script("""
                  try{
                    localStorage.setItem('ngis_token','mock-jwt-token-principal');
                    localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));
                  }catch(e){}
                """)
                pg = await ctx.new_page()
                errs=[]
                pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto(f'http://127.0.0.1:3000/pages/principal/{slug}', wait_until='networkidle', timeout=45000)
                await pg.wait_for_timeout(1400)
                await pg.screenshot(path=f'scratch/principal-z4/vp-{slug.replace(".html","")}-{name}.png')
                ov = await pg.evaluate('()=>({sw:document.documentElement.scrollWidth, iw:window.innerWidth})')
                print(slug,name,ov,'errs',errs)
                await ctx.close()
        await b.close()

asyncio.run(main())
