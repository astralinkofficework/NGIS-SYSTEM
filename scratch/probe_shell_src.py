from playwright.sync_api import sync_playwright
BASE="http://127.0.0.1:3000"
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-proxy-server"])
    pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(BASE+"/pages/teacher/teacher-submissions.html", wait_until="domcontentloaded")
    pg.wait_for_timeout(800)
    print(pg.evaluate("""(()=>{
      const out={};
      // sidebar collapse button / K
      const k=document.querySelector('.sidebar-collapse-btn, #sidebarCollapse, [data-action*=collapse]');
      out.collapseBtn=k?{cls:k.className,html:k.outerHTML.slice(0,300)}:null;
      // sidebar brand
      const sb=document.querySelector('.side-brand-info');
      out.sideBrand=sb?{parent:sb.parentElement.className,html:sb.parentElement.outerHTML.slice(0,500)}:null;
      // navbar brand
      const nb=document.querySelector('.ngis-nav-brand-wrap');
      out.navBrand=nb?{parent:nb.parentElement.className,html:nb.parentElement.outerHTML.slice(0,500)}:null;
      // find a page
      const fp=document.querySelector('.sb-search-input');
      out.findPage=fp?{parent:fp.parentElement.className,html:fp.parentElement.outerHTML.slice(0,300)}:null;
      // hamburger
      const h=document.querySelector('#htbHamburger, .htb-hamburger, .hamburger-btn');
      out.hamburger=h?{cls:h.className,parent:h.parentElement.className}:null;
      return out;
    })()"""))
    b.close()
