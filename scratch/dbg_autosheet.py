"""Diagnose why the auto-sheet CSS does not reshape a tagged dialog."""
import json
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
PAGE = "pages/admin/admin-classes.html"
MID = "modalAddClass"

OPEN = """
() => {
  const el = document.getElementById('%s');
  if (!el) return 'missing';
  el.classList.remove('hidden'); el.removeAttribute('hidden'); el.removeAttribute('aria-hidden');
  el.style.removeProperty('display');
  ['opacity-0','pointer-events-none','translate-y-3','scale-95','invisible'].forEach(c=>el.classList.remove(c));
  ['is-open','is-visible','ngis-modal-active','open','show','active'].forEach(c=>el.classList.add(c));
  el.style.opacity='1'; el.style.pointerEvents='auto';
  if (window.NGIS_BOTTOM_SHEET && window.NGIS_BOTTOM_SHEET.scan) window.NGIS_BOTTOM_SHEET.scan();
  return 'ok';
}
""" % MID

REPORT = """
() => {
  const o = document.getElementById('%s');
  if (!o) return {missing:true};
  const card = o.querySelector('.ngis-auto-sheet-card');
  const csO = getComputedStyle(o);
  const out = {
    bodyClass: document.body.className,
    linkNative: [...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')).filter(h=>h&&h.includes('native-ui')),
    linkBottomSheet: [...document.querySelectorAll('link[rel=stylesheet]')].map(l=>l.getAttribute('href')).filter(h=>h&&h.includes('bottom-sheet-adapter')),
    overlay: {
      cls: o.className,
      display: csO.display, position: csO.position,
      alignItems: csO.alignItems, justifyContent: csO.justifyContent,
      flexDirection: csO.flexDirection, height: csO.height,
      rect: (r=>({w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top),bottom:Math.round(r.bottom)}))(o.getBoundingClientRect())
    }
  };
  if (card) {
    const cs = getComputedStyle(card);
    out.card = {
      cls: card.className,
      display: cs.display, width: cs.width, maxWidth: cs.maxWidth, height: cs.height,
      maxHeight: cs.maxHeight, borderRadius: cs.borderTopLeftRadius, alignSelf: cs.alignSelf,
      rect: (r=>({w:Math.round(r.width),h:Math.round(r.height),top:Math.round(r.top),bottom:Math.round(r.bottom)}))(card.getBoundingClientRect())
    };
    // is the card a direct child?
    out.cardIsDirectChild = (card.parentElement === o);
    // does any rule mention the auto-sheet classes?
    let hits = 0, sample = [];
    try {
      for (const ss of document.styleSheets) {
        let rules; try { rules = ss.cssRules; } catch(e){ continue; }
        if (!rules) continue;
        const walk = (rs)=>{ for (const r of rs){ if (r.cssRules) walk(r.cssRules); else if (r.selectorText && r.selectorText.includes('ngis-auto-sheet')) { hits++; if (sample.length<6) sample.push(r.selectorText); } } };
        walk(rules);
      }
    } catch(e){}
    out.autoSheetRuleHits = hits; out.ruleSample = sample;
  }
  return out;
}
""" % MID


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.goto(BASE + "/" + PAGE, wait_until="networkidle", timeout=25000)
        pg.wait_for_timeout(600)
        print("OPEN:", pg.evaluate(OPEN))
        pg.wait_for_timeout(400)
        pg.evaluate("()=>{ if(window.NGIS_BOTTOM_SHEET) window.NGIS_BOTTOM_SHEET.scan(); }")
        pg.wait_for_timeout(300)
        print(json.dumps(pg.evaluate(REPORT), indent=1))
        print("ERRORS:", errs[:3])
        b.close()

main()
