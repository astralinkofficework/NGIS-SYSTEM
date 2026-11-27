# NGIS System — Frontend Architecture & Developer Guide

> **Core Architectural Philosophy**: *"Implement once, inherit everywhere."*  
> The Student Portal serves as the master UI/UX standard for the entire NGIS-SYSTEM. Every portal (**Student**, **Teacher**, **Principal**, **Admin**, **Super Admin**) inherits this shared design language, responsive layout, motion engine, and navigation architecture.

---

## 1. Directory Structure & Key Centralized Files

All UI components and styles are centralized in the `assets/` directory:

| Path | Purpose |
| :--- | :--- |
| `assets/css/design-system.css` | Master design tokens, color variables, typography, and button hierarchy. |
| `assets/css/app.css` | Application shell layout, sidebar transitions, topbar, and mobile responsive docks. |
| `assets/css/hero.css` | Brand forest green hero banner, ambient decorative artwork, and header typography. |
| `assets/css/interactions.css` | Micro-interaction kinematics, hover lifts, tactile press scales, and transitions. |
| `assets/js/layout.js` | Central layout engine: builds the sidebar, topbar, mobile drawer, and modal containers. |
| `assets/js/ngis-router.js` | Centralized seamless SPA router and `#ngisProgress` top loading bar. |
| `assets/js/hero.js` | Shared hero banner and top navigation injector. |
| `assets/js/action-icons.js` | Official Bootstrap Icons (v1.13.2) SVG hydration engine. |
| `PAGE_TEMPLATE.html` | Master template for creating all new portal pages. |

---

## 2. Creating a New Page

To create a new page, copy `PAGE_TEMPLATE.html` and configure the body attributes and hero config:

```html
<!-- Set role, portal, and page identifier -->
<body data-role="student" data-portal="student" data-page="my-feature" class="student-dashboard">

  <div class="shell" id="appShell">
    <aside class="sidebar" id="sidebar"></aside>
    <div class="scrim" id="scrim"></div>
    <main class="main" id="mainContent">
      <header id="heroBanner" role="banner"></header>
      
      <!-- Your Page Content Here -->
      <div class="workspace-container max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <!-- Components, Cards, Tables, etc. -->
      </div>
    </main>
    <nav class="mob-bottomnav" id="mobBottomNav"></nav>
  </div>

  <script>
    window.HERO_CONFIG = {
      role: 'student',
      title: 'My Feature',
      greeting: 'Manage your academic activities',
      showHeroBody: true,
      breadcrumbs: [
        { label: 'Home', href: 'pages/student/student.html' },
        { label: 'My Feature' }
      ]
    };
  </script>

  <script src="../../assets/js/action-icons.js?v=1.13.2"></script>
  <script src="../../assets/js/hero.js"></script>
  <script src="../../assets/js/layout.js"></script>
</body>
```

---

## 3. Application Shell & Navigation

### Desktop Sidebar Collapse
- **Full Collapse**: When collapsed on desktop, `.sidebar.collapsed` disappears completely (`width: 0 !important; transform: translateX(-100%) !important; opacity: 0; pointer-events: none;`).
- **No Icon Rail**: No 68px rail is left behind.
- **Full Workspace Expansion**: `.main.sidebar-collapsed` expands to 100% width (`margin-left: 0 !important; width: 100% !important;`).
- **Toggle Control**: Reopening or collapsing is controlled via the persistent hamburger button in the topbar (`#menuBtn` / `#htbHamburger` / `[data-action="toggle-sidebar"]`).

### Mobile Navigation Drawer
- On viewports <= 1024px, the sidebar transforms into an off-canvas slide-in drawer.
- Dismissal is handled by tapping the backdrop scrim or clicking the close button.

### Mobile Bottom Floating Dock
- Positioned horizontally at the bottom center of the viewport (`calc(env(safe-area-inset-bottom) + 12px)`).
- Pill-shaped capsule with subtle elevation shadow.
- 5 primary items per role.
- Active item expands smoothly into a rounded Forest Green pill.
- Hidden on desktop (`min-width: 1025px`).
- Page content has clearance padding (`padding-bottom: max(108px, calc(92px + env(safe-area-inset-bottom))) !important;`).

---

## 4. Design System & Tokens

### Palette
| Token | Value | Semantic Use |
| :--- | :--- | :--- |
| Primary Accent | `#176B45` | Primary buttons, active nav, brand accents |
| Primary Dark | `#0F5132` | Primary hover / press states |
| Soft Neutral Fill | `#F0F4F1` | Secondary buttons, subtle pills, chips |
| Surface White | `#FFFFFF` | Cards, elevated panels, modal dialogs |
| Canvas Background | `#F7F9F7` | Body workspace canvas |
| Text Primary | `#29352E` | Headings, labels, primary body text |
| Text Secondary | `#64746A` | Subtitles, meta captions, timestamps |
| Border Default | `#E1E9E3` | Dividers, card borders, table borders |
| Danger Accent | `#DC2626` | Destructive actions, error badges |

### Strict Typography Rule
> **CRITICAL**: **NO BOLD FONTS**. Avoid heavy weights across all pages.
- Headings, labels, badges, and numbers use `font-medium` (`font-weight: 500`) or `font-normal` (`font-weight: 400`).
- Never use `font-bold`, `font-extrabold`, `font-black`, `font-weight: 700`, or `font-weight: 800`.

---

## 5. Global Button Design System

Action buttons use permanent solid filled backgrounds:

```html
<!-- Primary Action: Brand Forest Green (#176B45) -->
<button type="button" class="btn btn-primary">
  <span data-ngis-icon="add"></span>
  <span>Submit</span>
</button>

<!-- Secondary Action: Soft Neutral (#F0F4F1) with AAA text contrast -->
<button type="button" class="btn btn-secondary">
  <span data-ngis-icon="filter"></span>
  <span>Filter</span>
</button>

<!-- Destructive Action: Semantic Red (#DC2626) -->
<button type="button" class="btn btn-danger">
  <span data-ngis-icon="delete"></span>
  <span>Delete</span>
</button>

<!-- Disabled Action: Muted solid background -->
<button type="button" class="btn btn-primary" disabled>
  <span>Disabled Action</span>
</button>
```

---

## 6. Micro-Interactions & Motion

All interactive cards, buttons, and rows inherit standard kinematics from `assets/css/interactions.css`:
- **Hover Lift**: `-1.5px` translateY with `scale(1.01)` over `175ms cubic-bezier(0.16, 1, 0.3, 1)`.
- **Active Press**: `scale(0.98)` over `100ms ease-out`.
- **Return**: Smooth transition over `220ms ease`.
- **No Decorative Overlays**: No colored glow borders or rainbow gradients on standard cards.

---

## 7. Seamless SPA Navigation (`ngis-router.js`)

Navigation between pages does not require full browser refreshes:
- The topbar, sidebar, and mobile dock remain persistently mounted.
- Only `#mainContent` is swapped.
- The browser URL, title, and active navigation indicators are updated dynamically.
- The `#ngisProgress` top loading bar automatically animates across the top of the viewport during navigation.
- To navigate programmatically in JavaScript:
  ```javascript
  window.NGISNav.navigate('pages/student/student-grades.html');
  ```
- Script tags within the new page's container are automatically re-executed, and cleanup hooks (`window.addEventListener('ngis:pageunload', ...)`) are invoked before swapping.

---

## 8. Automated Testing & Verification

Run the automated test suite before committing changes:
```powershell
python scratch/verify_master_synchronization.py
```
This suite verifies:
1. Multi-viewport responsive rendering (320px, 375px, 768px, 1024px, 1440px) with zero horizontal overflow.
2. Full desktop sidebar collapse and 100% workspace expansion.
3. Topbar consistency, branding, and search controls.
4. Mobile bottom floating dock mounting and clearance padding.
5. Solid filled button hierarchy across all portals.
6. Seamless SPA navigation and top progress bar.
