import asyncio, json
from playwright.async_api import async_playwright
BASE='http://127.0.0.1:3000'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        ctx=await b.new_context(viewport={'width':1440,'height':900})
        await ctx.add_init_script("""
          try{localStorage.setItem('ngis_token','mock-jwt-token-principal');
          localStorage.setItem('ngis_user', JSON.stringify({name:'Dr. Ly Bunheng',role:'principal',email:'principal@ngis.edu.kh'}));}catch(e){}
        """)
        pg=await ctx.new_page()
        await pg.goto(f'{BASE}/pages/principal/principal-incident-reports.html', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(2500)
        info=await pg.evaluate("""()=>{
          const st = window.PEZip.state;
          const out = {state:{}, inc:[]};
          out.state = {incTab:st.incTab, incCat:st.incCat, incPri:st.incPri, incCam:st.incCam, incQ:st.incQ, incPage:st.incPage, incPageSize:st.incPageSize};
          out.inc = (st.incidents||[]).map(r=>({id:r.id,status:r.status,cat:r.category_label,pri:r.priority_label,cam:r.campus}));
          return out;
        }""")
        print(json.dumps(info, indent=1))
        await b.close()
asyncio.run(main())
