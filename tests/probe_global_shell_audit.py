#!/usr/bin/env python3
"""
Global shell runtime audit (all portals, every page).

Measures, at runtime (not by reading HTML):
  scroll   - mouse-wheel actually moves the page when content is taller than the viewport;
             no residual lock (body position:fixed / overflow hidden / lock classes)
  overlay  - no invisible fixed element covering the viewport centre and eating clicks
  topbar   - mobile topbar is opaque white with no backdrop-filter / filter blur
  dock     - bottom navigation never overlaps a visible fixed/sticky actionable element
             (FAB, toolbar) and floating actions keep a >=16px gap above it
  search   - search inputs: icon never overlaps text area, 44px height, 8px radius,
             16px font on mobile, single icon
  overflow - no page-level horizontal scroll

Usage: py -3.14 tests/probe_global_shell_audit.py [--pages glob] [--json out.json]
Server must run on http://127.0.0.1:8933.
"""
import json
import sys
import glob
import os
import urllib.request
from playwright.sync_api import sync_playwright
from browser_support import launch_browser

BASE = "http://127.0.0.1:8933"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SKIP = {"admin.html.bak", "PAGE_TEMPLATE.html"}
STANDALONE = {"404.html", "error.html", "access-denied.html", "onboarding.html", "index.html",
              "design-system-preview.html", "empty-states-demo.html", "ux-demo.html",
              "admin-dashboard-content.html", "admin-modal-add-subject.html"}

AUDIT_JS = r"""
async (mobile) => {
  const out = {};
  const vw = innerWidth, vh = innerHeight;
  const b = document.body, h = document.documentElement;
  const cs = getComputedStyle(b), hs = getComputedStyle(h);
  // ── residual scroll lock
  out.lock = {
    bodyPos: cs.position, bodyOv: cs.overflowY, htmlOv: hs.overflowY,
    classes: [...b.classList, ...h.classList].filter(c => /modal-open|viewport-lock|sidebar-open|overflow-hidden|no-scroll|scroll-lock|tp-panel-open/.test(c)),
  };
  out.scrollable = Math.max(h.scrollHeight, b.scrollHeight) > vh + 40;
  // ── horizontal overflow
  out.hOverflow = Math.max(h.scrollWidth, b.scrollWidth) - vw;
  // ── invisible blocking overlay at a few points
  const pts = [[vw/2, vh/2], [vw/2, vh*0.3], [vw*0.25, vh*0.6]];
  out.blockers = [];
  for (const [x, y] of pts) {
    let el = document.elementFromPoint(x, y);
    while (el && el !== b && el !== h) {
      const s = getComputedStyle(el);
      if (s.position === 'fixed') {
        const r = el.getBoundingClientRect();
        const big = r.width >= vw * 0.9 && r.height >= vh * 0.5;
        const invisible = parseFloat(s.opacity) < 0.05 || s.visibility === 'hidden' ||
                         (s.backgroundColor === 'rgba(0, 0, 0, 0)' && !el.children.length);
        if (big && invisible && s.pointerEvents !== 'none')
          out.blockers.push((el.id ? '#' + el.id : '') + '.' + [...el.classList].slice(0, 3).join('.'));
        break;
      }
      el = el.parentElement;
    }
  }
  out.blockers = [...new Set(out.blockers)];
  // ── topbar
  const topCands = [...document.querySelectorAll('header, .topbar, #topbar, .ngis-navbar, .ngis-mobile-header, nav.navbar, [data-ngis-topbar]')]
    .filter(e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
                   return r.top <= 2 && r.height > 30 && r.width > vw * 0.8 && s.display !== 'none' && s.visibility !== 'hidden'
                          && (s.position === 'fixed' || s.position === 'sticky'); });
  out.topbar = topCands.slice(0, 2).map(e => {
    const s = getComputedStyle(e);
    const pb = getComputedStyle(e, '::before'), pa = getComputedStyle(e, '::after');
    return { sel: e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + '.' + [...e.classList].slice(0, 2).join('.'),
             bg: s.backgroundColor, bf: s.backdropFilter || s.webkitBackdropFilter, filter: s.filter, opacity: s.opacity,
             bgImg: s.backgroundImage,
             pseudoBf: [pb.backdropFilter, pa.backdropFilter].filter(v => v && v !== 'none') };
  });
  // ── dock
  const dock = document.querySelector('#ngisChipDock, .ngis-chip-dock');
  let dr = null;
  if (dock) { const s = getComputedStyle(dock); const r = dock.getBoundingClientRect();
              if (s.display !== 'none' && s.visibility !== 'hidden' && parseFloat(s.opacity) > 0.1 && r.height > 0) dr = r; }
  out.dock = dr ? { top: Math.round(dr.top), h: Math.round(dr.height) } : null;
  out.dockCovers = [];
  if (dr) {
    const all = document.querySelectorAll('body *');
    for (const el of all) {
      if (dock.contains(el)) continue;
      const s = getComputedStyle(el);
      if (s.position !== 'fixed' && s.position !== 'sticky') continue;
      if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) < 0.1) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 20 || r.height < 20 || r.width > vw * 0.95 && r.height > vh * 0.8) continue;
      if (r.bottom <= 0 || r.top >= vh) continue;
      const actionable = el.matches('button, a, [role=button]') || el.querySelector('button, a[href], [role=button]');
      if (!actionable) continue;
      if (el.closest('[aria-hidden=true], .hidden, [hidden]')) continue;
      const gap = dr.top - r.bottom;
      const overlapX = r.left < dr.right && r.right > dr.left;
      if (overlapX && gap < 16 && r.top < dr.bottom)
        out.dockCovers.push({ sel: el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + '.' + [...el.classList].slice(0, 3).join('.'),
                              gap: Math.round(gap), z: s.zIndex });
    }
    // last content row must clear the dock when scrolled to the end
    scrollTo(0, 1e7); await new Promise(r => setTimeout(r, 120));
    const main = document.querySelector('main, .main, #main, .tp-workspace, .page, #app') || b;
    /* Only page-flow content counts: anything inside an internal scroll
       container (table wrappers, kanban columns, drawers) is not page content
       and must not be measured here. */
    const inScroller = el => {
      for (let p = el.parentElement; p && p !== b; p = p.parentElement) {
        const ps = getComputedStyle(p);
        if ((ps.overflowY === 'auto' || ps.overflowY === 'scroll' || ps.overflowY === 'hidden') &&
            p.scrollHeight > p.clientHeight + 4) return true;
      }
      return false;
    };
    let last = null; const walker = main.querySelectorAll('button, a[href], input, select, textarea, tr, .card, li');
    for (const el of walker) { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      if (r.height && s.visibility !== 'hidden' && s.position !== 'fixed' && !dock.contains(el) && !el.closest('#sidebar, .sidebar, [role=dialog]') && !inScroller(el)) if (!last || r.bottom > last.bottom) last = r; }
    out.lastContentGap = last ? Math.round(dr.top - last.bottom) : null;
    scrollTo(0, 0);
  }
  // ── search inputs
  out.search = [];
  const inputs = [...document.querySelectorAll('input[type=search], input[placeholder*="earch" i]')]
    .filter(i => { const r = i.getBoundingClientRect(); const s = getComputedStyle(i); return r.width > 60 && r.height > 10 && s.visibility !== 'hidden' && !i.closest('[role=dialog], .hidden, [hidden], #sidebar, .sidebar, .ngis-modal-backdrop-root'); });
  for (const i of inputs.slice(0, 4)) {
    const s = getComputedStyle(i); const r = i.getBoundingClientRect();
    /* The visible control is usually a WRAPPER (border + height + radius live
       there, the input is a transparent inner field). Measure the wrapper so
       the audit reports what the user actually sees. */
    let box = i.closest('.ngis-search') || i;
    for (let el = i.parentElement; box === i && el && el !== document.body; el = el.parentElement) {
      const bs = getComputedStyle(el);
      if (parseFloat(bs.borderTopLeftRadius) > 0 && parseFloat(bs.height) >= 30) { box = el; break; }
    }
    const bcs = getComputedStyle(box);
    const br = box.getBoundingClientRect();
    const icons = [...box.querySelectorAll('svg, i, .material-symbols-outlined, [data-ngis-icon], img')]
      .filter(ic => ic !== i && !ic.closest('button') && !ic.parentElement.closest('svg'))
      .map(ic => ic.closest('[data-ngis-icon]') || ic)
      .filter((v, k, a) => a.indexOf(v) === k)
      .filter(ic => { const q = ic.getBoundingClientRect(); const qs = getComputedStyle(ic); return q.width > 4 && qs.display !== 'none' && qs.visibility !== 'hidden' && parseFloat(qs.opacity) > 0.1; });
    const leftIcons = icons.filter(ic => ic.getBoundingClientRect().left < r.left + r.width / 2);
    const textStart = r.left + parseFloat(s.paddingLeft) + parseFloat(s.borderLeftWidth);
    const overlap = leftIcons.some(ic => ic.getBoundingClientRect().right > textStart - 2);
    out.search.push({ ph: (i.placeholder || '').slice(0, 30), h: Math.round(br.height), rad: bcs.borderTopLeftRadius,
                      fs: s.fontSize, leftIcons: leftIcons.length, overlap,
                      iconSize: leftIcons[0] ? Math.round(leftIcons[0].getBoundingClientRect().width) : null });
  }
  return out;
}
"""

WHEEL_JS = "() => window.scrollY"


def discover():
    pages = []
    for p in sorted(glob.glob(os.path.join(ROOT, "pages", "*", "*.html"))):
        name = os.path.basename(p)
        if name in SKIP or name in STANDALONE or name.endswith(".bak"):
            continue
        pages.append(os.path.relpath(p, ROOT).replace("\\", "/"))
    return pages


def audit_page(ctx, rel, mobile, screenshot_dir=None):
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
    rec = {"page": rel, "mobile": mobile}
    try:
        pg.goto(f"{BASE}/{rel}", wait_until="domcontentloaded", timeout=25000)
        try:
            pg.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        pg.wait_for_timeout(900)
        rec.update(pg.evaluate(AUDIT_JS, mobile))
        # real wheel test — a page only fails if it does not move at all, or
        # stops well short of its real maximum scroll range.
        if rec.get("scrollable"):
            pg.evaluate("scrollTo(0,0)")
            pg.mouse.move(pg.viewport_size["width"] / 2, pg.viewport_size["height"] / 2)
            pg.mouse.wheel(0, 600)
            pg.wait_for_timeout(350)
            y = pg.evaluate("Math.max(window.scrollY, document.scrollingElement.scrollTop)")
            # also detect inner main scroller (nested scroll design) movement
            inner = pg.evaluate("""() => { let m = 0; for (const el of document.querySelectorAll('main, .main, .shell, #app, .content, .tp-workspace')) m = Math.max(m, el.scrollTop); return m; }""")
            maxY = pg.evaluate("Math.max(0, document.documentElement.scrollHeight - innerHeight)")
            rec["wheelY"] = y
            rec["wheelInner"] = inner
            rec["wheelMax"] = maxY
        rec["errors"] = errs[:3]
        if screenshot_dir and problems(rec):
            name = rel.replace('/', '__') + f"-{pg.viewport_size['width']}x{pg.viewport_size['height']}.png"
            try:
                target = screenshot_dir / name
                pg.screenshot(path=str(target), timeout=5000)
                rec['screenshot'] = str(target)
            except Exception as error:
                rec['screenshot_error'] = str(error)[:200]
    except Exception as e:
        rec["fatal"] = str(e)[:200]
    finally:
        pg.close()
    return rec


def problems(rec):
    out = []
    if rec.get("fatal"):
        return ["fatal: " + rec["fatal"]]
    lk = rec.get("lock", {})
    if lk.get("bodyPos") == "fixed" or lk.get("classes"):
        out.append(f"residual-lock {lk}")
    if rec.get("scrollable"):
        max_y = rec.get("wheelMax") or 0
        need = min(50, max(5, max_y - 2))
        if rec.get("wheelY", 1) < need and rec.get("wheelInner", 0) < need:
            out.append(f"wheel-blocked y={rec.get('wheelY')}/{max_y} inner={rec.get('wheelInner')} ov={lk.get('bodyOv')}/{lk.get('htmlOv')}")
    if rec.get("blockers"):
        out.append(f"invisible-overlay {rec['blockers']}")
    if rec.get("hOverflow", 0) > 1:
        out.append(f"h-overflow {rec['hOverflow']}px")
    if rec["mobile"]:
        for t in rec.get("topbar", []):
            bad = (t["bf"] and t["bf"] != "none") or (t["filter"] and t["filter"] != "none") or t["opacity"] != "1" \
                  or t["pseudoBf"] or (t["bg"] not in ("rgb(255, 255, 255)",)) or (t["bgImg"] and t["bgImg"] != "none")
            if bad:
                out.append(f"topbar {t}")
        for c in rec.get("dockCovers", []):
            out.append(f"dock-covers {c}")
        g = rec.get("lastContentGap")
        if g is not None and g < 0:
            out.append(f"last-content-under-dock gap={g}")
    for s in rec.get("search", []):
        bad = []
        if s["overlap"]: bad.append("icon-overlaps-text")
        if s["leftIcons"] > 1: bad.append(f"{s['leftIcons']}-icons")
        if abs(s["h"] - 44) > 1: bad.append(f"h={s['h']}")
        if s["rad"] != "8px": bad.append(f"r={s['rad']}")
        want = "16px" if rec["mobile"] else "14px"
        if s["fs"] != want: bad.append(f"fs={s['fs']}")
        if s["iconSize"] and abs(s["iconSize"] - 18) > 1: bad.append(f"icon={s['iconSize']}")
        if bad:
            out.append(f"search '{s['ph']}' " + ",".join(bad))
    if rec.get("errors"):
        out.append(f"js-errors {rec['errors'][:1]}")
    return out


def main():
    args = sys.argv[1:]
    pattern = None
    out_json = None
    if "--pages" in args:
        pattern = args[args.index("--pages") + 1]
    if "--json" in args:
        out_json = args[args.index("--json") + 1]
    pages = discover()
    if pattern:
        pages = [p for p in pages if glob.fnmatch.fnmatch(p, pattern)]
    widths = [390, 1440]
    heights = None
    if '--widths' in args:
        widths = [int(value) for value in args[args.index('--widths') + 1].split(',')]
    if '--heights' in args:
        heights = [int(value) for value in args[args.index('--heights') + 1].split(',')]
    screenshot_dir = None
    if '--screenshots' in args:
        from pathlib import Path
        screenshot_dir = Path(args[args.index('--screenshots') + 1])
        screenshot_dir.mkdir(parents=True, exist_ok=True)
    # Fail before starting a browser if the sandbox/server prevents connections.
    # A blocked run is not a successful responsive audit.
    try:
        with urllib.request.urlopen(BASE + '/api/health', timeout=5) as response:
            if response.status != 200:
                raise RuntimeError('Health endpoint did not return 200')
    except Exception as error:
        blocked = {'status': 'blocked', 'pages_discovered': len(pages), 'pages_tested': 0,
                   'widths': widths, 'heights': heights or [844, 900], 'reason': str(error)}
        if out_json:
            with open(out_json, 'w', encoding='utf-8') as handle:
                json.dump(blocked, handle, indent=2)
        print('BLOCKED: no browser checks ran: ' + str(error))
        sys.exit(2)
    report = []
    with sync_playwright() as p:
        browser = launch_browser(p)
        for width in widths:
            for height in (heights or [844 if width <= 1024 else 900]):
                mobile = width <= 1024
                vp = {"width": width, "height": height}
                ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
                for rel in pages:
                    rec = audit_page(ctx, rel, mobile, screenshot_dir)
                    rec['width'] = width
                    rec['height'] = height
                    rec["problems"] = problems(rec)
                    report.append(rec)
                    tag = "M" if mobile else "D"
                    if rec["problems"]:
                        print(f"[{tag}] {rel}")
                        for pr in rec["problems"]:
                            print("      - " + pr)
                    if screenshot_dir and rec.get('screenshot_error'):
                        print('      - screenshot unavailable: ' + rec['screenshot_error'])
                ctx.close()
        browser.close()
    bad = [r for r in report if r["problems"]]
    print(f"\n{len(pages)} pages x {len(widths) * len(heights or [0])} viewports; {len(bad)} page-viewports with problems")
    if out_json:
        with open(out_json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
