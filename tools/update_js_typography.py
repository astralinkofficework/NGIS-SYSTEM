import os

def update_js():
    font_loader_code = """  /* ── Master Universal Typography Loader (idempotent) ──────────
     Injects the official Google Fonts configuration if not already present:
     - Plus Jakarta Sans (Primary application font)
     - Cinzel (Formal institutional branding)
     - Inter (Dense data interfaces & numerical information)
     - Kantumruy Pro (Khmer text & multilingual support)
     - Material Symbols Outlined (Icon font only)
  ────────────────────────────────────────────────────────────── */
  try {
    if (!window.__NGIS_MASTER_TYPOGRAPHY_LOADED__) {
      window.__NGIS_MASTER_TYPOGRAPHY_LOADED__ = true;
      if (!document.querySelector('link[rel="preconnect"][href*="fonts.googleapis.com"]')) {
        const _p1 = document.createElement("link");
        _p1.rel = "preconnect";
        _p1.href = "https://fonts.googleapis.com";
        document.head.appendChild(_p1);
      }
      if (!document.querySelector('link[rel="preconnect"][href*="fonts.gstatic.com"]')) {
        const _p2 = document.createElement("link");
        _p2.rel = "preconnect";
        _p2.href = "https://fonts.gstatic.com";
        _p2.crossOrigin = "anonymous";
        document.head.appendChild(_p2);
      }
      if (!document.querySelector('link[href*="family=Plus+Jakarta+Sans"]')) {
        const _fLink = document.createElement("link");
        _fLink.rel = "stylesheet";
        _fLink.href = "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Cinzel:wght@600;700;800&family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap";
        document.head.appendChild(_fLink);
      }
      if (!document.querySelector('link[href*="family=Material+Symbols+Outlined"]')) {
        const _mLink = document.createElement("link");
        _mLink.rel = "stylesheet";
        _mLink.href = "https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0";
        document.head.appendChild(_mLink);
      }
    }
  } catch (e) { /* fonts fall back gracefully */ }

"""

    # 1. assets/js/layout.js
    with open('assets/js/layout.js', 'r', encoding='utf-8') as f:
        layout_js = f.read()
    if '__NGIS_MASTER_TYPOGRAPHY_LOADED__' not in layout_js:
        target = '  /* ── Shared Bootstrap-icon engine loader (idempotent) ──────────'
        layout_js = layout_js.replace(target, font_loader_code + target)
        with open('assets/js/layout.js', 'w', encoding='utf-8') as f:
            f.write(layout_js)
        print("Updated assets/js/layout.js")

    # 2. layout.js at root
    if os.path.exists('layout.js'):
        with open('layout.js', 'r', encoding='utf-8') as f:
            root_layout = f.read()
        if '__NGIS_MASTER_TYPOGRAPHY_LOADED__' not in root_layout:
            target = '  /* ── Shared Bootstrap-icon engine loader (idempotent) ──────────'
            if target in root_layout:
                root_layout = root_layout.replace(target, font_loader_code + target)
            else:
                target2 = '(function () {\n\n  "use strict";\n'
                root_layout = root_layout.replace(target2, target2 + "\n" + font_loader_code)
            with open('layout.js', 'w', encoding='utf-8') as f:
                f.write(root_layout)
            print("Updated layout.js at root")

    # 3. assets/js/hero.js
    with open('assets/js/hero.js', 'r', encoding='utf-8') as f:
        hero_js = f.read()
    old_hero_font = """  /* Ensure Inter is loaded */
  if (!document.querySelector('link[href*="family=Inter"]')) {
    var fLink = document.createElement("link");
    fLink.rel = "stylesheet";
    fLink.href = "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap";
    document.head.appendChild(fLink);
  }"""
    new_hero_font = """  /* Ensure Master Google Fonts are loaded */
  if (!document.querySelector('link[href*="family=Plus+Jakarta+Sans"]')) {
    var fLink = document.createElement("link");
    fLink.rel = "stylesheet";
    fLink.href = "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Cinzel:wght@600;700;800&family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap";
    document.head.appendChild(fLink);
  }"""
    if old_hero_font in hero_js:
        hero_js = hero_js.replace(old_hero_font, new_hero_font)
        with open('assets/js/hero.js', 'w', encoding='utf-8') as f:
            f.write(hero_js)
        print("Updated assets/js/hero.js")

    # 4. assets/js/app.js
    with open('assets/js/app.js', 'r', encoding='utf-8') as f:
        app_js = f.read()
    old_app_font = """    if (!document.querySelector('link[href*="family=Inter"]')) {
      const fLink = document.createElement("link");
      fLink.rel = "stylesheet";
      fLink.href = "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap";
      document.head.appendChild(fLink);
    }"""
    new_app_font = """    if (!document.querySelector('link[href*="family=Plus+Jakarta+Sans"]')) {
      const fLink = document.createElement("link");
      fLink.rel = "stylesheet";
      fLink.href = "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Cinzel:wght@600;700;800&family=Inter:wght@300;400;500;600;700;800&family=Kantumruy+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap";
      document.head.appendChild(fLink);
    }"""
    if old_app_font in app_js:
        app_js = app_js.replace(old_app_font, new_app_font)
        with open('assets/js/app.js', 'w', encoding='utf-8') as f:
            f.write(app_js)
        print("Updated assets/js/app.js")

if __name__ == '__main__':
    update_js()
