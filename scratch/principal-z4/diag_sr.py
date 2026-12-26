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
        await pg.goto(f'{BASE}/pages/principal/principal-services.html', wait_until='networkidle', timeout=45000)
        await pg.wait_for_timeout(2000)
        info=await pg.evaluate("""()=>{
          const st=window.PEZip.state;
          const first=(st.srRequests||[])[0]||{};
          const cells=Array.from(document.querySelectorAll('.pe-op-table tbody tr:first-child td')).map(td=>td.textContent.trim());
          return {stateKeys:Object.keys(st), firstRecord:first, firstRowCells:cells, n:(st.srRequests||[]).length};
        }""")
        print(json.dumps(info, indent=1)[:2500])
        await b.close()
asyncio.run(main())
