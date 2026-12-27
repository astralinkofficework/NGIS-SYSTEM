"""Departments ZIP probe — verifies pages/shared/departments.html against the
princple.zip "Lumina Academy — Academic Departments" design at
1440/1024/768/390/320: single h1, ZIP header (date + 32px title + refresh),
white search card, 3/1 column grid, card anatomy, search behaviour, empty
state, role links, no overflow, no page errors."""
import os
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SHOTS = os.path.join(ROOT, "scratch", "depts-zip")
URL = BASE + "/pages/shared/departments.html?portal=student"

fails, checks = [], []


def check(name, ok, detail=""):
    checks.append((name, bool(ok)))
    if not ok:
        fails.append((name, detail))
    print(("PASS  " if ok else "FAIL  ") + name + ((" :: " + str(detail)) if (detail and not ok) else ""))


PROBE = r"""() => {
  const cs = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; };
  const r = s => { const e = document.querySelector(s); return e ? e.getBoundingClientRect() : null; };
  const h1 = document.querySelector('h1');
  const grid = document.querySelector('.dp-grid');
  const cards = [...document.querySelectorAll('.dp-card')].filter(e => e.offsetParent !== null);
  const gc = grid ? getComputedStyle(grid) : null;
  const xs = cards.map(c => Math.round(c.getBoundingClientRect().left));
  return {
    h1Count: document.querySelectorAll('h1').length,
    h1Text: h1 ? h1.textContent.trim() : '',
    h1Font: h1 ? getComputedStyle(h1).fontFamily.split(',')[0].replace(/"/g, '') : '',
    h1Size: h1 ? getComputedStyle(h1).fontSize : '',
    h1Weight: h1 ? getComputedStyle(h1).fontWeight : '',
    date: (document.getElementById('dpDate') || {}).textContent || '',
    refresh: !!document.getElementById('dpRefreshBtn'),
    searchCard: cs('.dp-search-card') ? { bg: cs('.dp-search-card').backgroundColor, r: cs('.dp-search-card').borderRadius, mb: cs('.dp-search-card').marginBottom } : null,
    searchField: cs('.dp-search') ? { bg: cs('.dp-search').backgroundColor, r: cs('.dp-search').borderRadius } : null,
    gridCols: gc ? gc.gridTemplateColumns.split(' ').length : 0,
    cards: cards.length,
    cardXs: [...new Set(xs)],
    card: cards[0] ? {
      bg: getComputedStyle(cards[0]).backgroundColor,
      radius: getComputedStyle(cards[0]).borderRadius,
      pad: getComputedStyle(cards[0]).padding,
      display: getComputedStyle(cards[0]).display,
      shadow: getComputedStyle(cards[0]).boxShadow.slice(0, 60)
    } : null,
    ico: cs('.dp-card-ico') ? { w: Math.round(r('.dp-card-ico').width), r: cs('.dp-card-ico').borderRadius } : null,
    label: cs('.dp-card-label') ? { s: cs('.dp-card-label').fontSize, w: cs('.dp-card-label').fontWeight, tt: cs('.dp-card-label').textTransform, ls: cs('.dp-card-label').letterSpacing } : null,
    title: cs('.dp-card-title') ? { s: cs('.dp-card-title').fontSize, w: cs('.dp-card-title').fontWeight } : null,
    foot: cs('.dp-card-foot') ? { bg: cs('.dp-card-foot').backgroundColor, r: cs('.dp-card-foot').borderRadius } : null,
    footLabelColor: cs('.dp-foot-label') ? cs('.dp-foot-label').color : '',
    docW: document.documentElement.scrollWidth,
    winW: window.innerWidth,
    wrapW: r('.dp-wrap') ? Math.round(r('.dp-wrap').width) : 0,
    wrapX: r('.dp-wrap') ? Math.round(r('.dp-wrap').left) : 0,
    emptyHidden: (document.getElementById('dept-search-empty') || {}).hidden
  };
}"""


def run(widths, br):
    for w in widths:
        ctx = br.new_context(viewport={"width": w, "height": 900})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.add_init_script(
            "try{localStorage.setItem('ngis_token','mock-jwt-token-student');"
            "localStorage.setItem('ngis_user',JSON.stringify({id:'SID-probe',full_name:'Probe Student',role:'student',name:'Probe Student'}));}catch(e){}"
        )
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(1800)
        tag = f"@{w}"
        d = pg.evaluate(PROBE)

        check(f"{tag}: single h1", d["h1Count"] == 1, d["h1Count"])
        check(f"{tag}: h1 text", d["h1Text"] == "Academic Departments", d["h1Text"])
        check(f"{tag}: h1 Plus Jakarta Sans", "Plus Jakarta Sans" in d["h1Font"], d["h1Font"])
        if w >= 768:
            check(f"{tag}: h1 32px/700", d["h1Size"] == "32px" and d["h1Weight"] == "700", f'{d["h1Size"]}/{d["h1Weight"]}')
        check(f"{tag}: date populated", len(d["date"]) > 10 and "2026" in d["date"], d["date"])
        check(f"{tag}: refresh button present", d["refresh"])
        check(f"{tag}: search card white 16px", d["searchCard"] and d["searchCard"]["bg"] == "rgb(255, 255, 255)"
              and d["searchCard"]["r"] == "16px", d["searchCard"])
        check(f"{tag}: search field low bg 12px", d["searchField"] and d["searchField"]["bg"] == "rgb(240, 244, 246)"
              and d["searchField"]["r"] == "12px", d["searchField"])
        inp_fs = pg.evaluate("()=>getComputedStyle(document.querySelector('.dp-search-input')).fontSize")
        check(f"{tag}: search input 16px (ZIP body-md)", inp_fs == "16px", inp_fs)
        check(f"{tag}: card white 16px shadow", d["card"] and d["card"]["bg"] == "rgb(255, 255, 255)"
              and d["card"]["radius"] == "16px" and "rgba(23, 107, 69" in d["card"]["shadow"], d["card"])
        check(f"{tag}: card flex column", d["card"] and d["card"]["display"] == "flex", d["card"] and d["card"]["display"])
        check(f"{tag}: icon tile 44px/12px", d["ico"] and d["ico"]["w"] == 44 and d["ico"]["r"] == "12px", d["ico"])
        check(f"{tag}: card label 12px/600 uppercase", d["label"] and d["label"]["s"] == "12px"
              and d["label"]["w"] == "600" and d["label"]["tt"] == "uppercase", d["label"])
        check(f"{tag}: card title 20px/600", d["title"] and d["title"]["s"] == "20px" and d["title"]["w"] == "600", d["title"])
        check(f"{tag}: foot low bg 12px", d["foot"] and d["foot"]["bg"] == "rgb(240, 244, 246)"
              and d["foot"]["r"] == "12px", d["foot"])
        check(f"{tag}: foot label NGIS green", "23, 107, 69" in d["footLabelColor"], d["footLabelColor"])

        expect_cols = 3 if w >= 768 else 1
        check(f"{tag}: grid {expect_cols} col(s)", d["gridCols"] == expect_cols, d["gridCols"])
        check(f"{tag}: 3 cards render", d["cards"] == 3, d["cards"])
        check(f"{tag}: no overflow", d["docW"] <= w + 1, f'{d["docW"]}/{w}')
        if w >= 1024:
            main = pg.evaluate("()=>{const m=document.querySelector('main.main');const r=m.getBoundingClientRect();return {x:r.left,w:r.width};}")
            inset_l = d["wrapX"] - main["x"]
            inset_r = main["x"] + main["w"] - (d["wrapX"] + d["wrapW"])
            check(f"{tag}: centered container <=1280", d["wrapW"] <= 1280 and abs(inset_l - inset_r) <= 24,
                  f'wrap={d["wrapX"]}..{d["wrapX"] + d["wrapW"]} main={main["x"]}..{main["x"] + main["w"]}')

        # interactions
        pg.fill("#dept-search", "khmer")
        pg.wait_for_timeout(400)
        vis = pg.evaluate("()=>[...document.querySelectorAll('.dp-card')].filter(e=>e.style.display!=='none'&&e.offsetParent!==null).length")
        check(f"{tag}: search filters to 1", vis == 1, vis)
        clear_hidden = pg.evaluate("()=>document.getElementById('dept-search-clear').hidden")
        check(f"{tag}: clear button appears", clear_hidden is False, clear_hidden)
        pg.fill("#dept-search", "zzzz-none")
        pg.wait_for_timeout(400)
        empty_hidden = pg.evaluate("()=>document.getElementById('dept-search-empty').hidden")
        check(f"{tag}: empty state shows", empty_hidden is False, empty_hidden)
        pg.click("#dept-reset-btn")
        pg.wait_for_timeout(400)
        reset_ok = pg.evaluate("()=>document.getElementById('dept-search-empty').hidden && document.getElementById('dept-search').value===''")
        check(f"{tag}: reset restores", reset_ok is True, reset_ok)
        pg.fill("#dept-search", "english")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        esc_ok = pg.evaluate("()=>document.getElementById('dept-search').value===''")
        check(f"{tag}: Escape clears", esc_ok is True, esc_ok)
        pg.click("#dpRefreshBtn")
        spinning = pg.evaluate("()=>document.getElementById('dpRefreshBtn').classList.contains('is-spin')")
        check(f"{tag}: refresh spin toggles", spinning is True, spinning)

        # card navigation (student role)
        pg.evaluate("()=>{document.querySelector('.dp-card[data-dept=\"khmer\"]').click();}")
        pg.wait_for_timeout(700)
        nav = pg.url
        check(f"{tag}: card navigates to hub", "department.html?id=khmer" in nav and "portal=student" in nav, nav)

        check(f"{tag}: no page errors", not errs, errs[:2])

        if w in (1440, 1024, 768, 390, 320):
            pg.goto(URL, wait_until="load")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=os.path.join(SHOTS, f"depts_{w}.png"), full_page=(w == 390))
        ctx.close()


def main():
    with sync_playwright() as p:
        br = p.chromium.launch()
        run([1440, 1024, 768, 390, 320], br)
        br.close()
    total = len(checks)
    passed = total - len(fails)
    print(f"\nDEPARTMENTS ZIP PROBE: {passed}/{total} PASS")
    if fails:
        print("FAILURES:")
        for n, d in fails:
            print(" -", n, "::", d)
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
