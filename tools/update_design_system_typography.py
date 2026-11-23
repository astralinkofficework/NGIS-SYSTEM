import re

def update_typography():
    with open('assets/css/design-system.css', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Update lines 164-313 block
    old_block_start = "body {\n  background-color: var(--ngis-canvas) !important;\n  color: var(--ngis-text-primary) !important;\n  font-family: var(--font-body, 'Inter', sans-serif) !important;"
    old_block_end = 'input:not([type="checkbox"]):not([type="radio"]):not([type="hidden"]),\nselect,\ntextarea {\n  font-family: var(--font-body, \'Inter\', sans-serif) !important;\n  font-size: 14px !important;\n  font-weight: 400;\n}'

    assert old_block_start in content, "old_block_start not found"
    assert old_block_end in content, "old_block_end not found"

    new_block = """body {
  background-color: var(--ngis-canvas) !important;
  color: var(--ngis-text-primary) !important;
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: var(--font-size-body, 14px);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  overflow-x: hidden !important;
  max-width: 100vw;
}

/* Base text elements default to Plus Jakarta Sans */
body, button, input, select, textarea, p, span, div, label, a, table, tr, td, th {
  font-family: var(--font-body, var(--font-primary));
}

/* Icons preserve their icon font family */
.material-symbols-outlined,
.material-icons,
[class*="ph-"],
.ph,
.ph-bold,
.ph-fill {
  font-family: 'Material Symbols Outlined', 'Phosphor', sans-serif !important;
}

/* Typography Weight Rules */
*, b, strong, th, td, button, span, div, input, select, textarea, p, label, a {
  font-weight: 400;
}

/* Medium weight (500) for interactive controls, badges, table headers, labels */
.font-medium, .stat-val, .badge, th, .btn, .nav-link, .nav-group-label,
[class*="font-medium"] {
  font-weight: 500;
}

/* Main page headings: Plus Jakarta Sans, 600 weight per specification */
h1,
.page-title,
.dash-hero-title,
[data-purpose="page-title"],
.masthead-title,
.portal-title {
  font-family: var(--font-heading, var(--font-primary)) !important;
  font-weight: 600 !important;
  font-size: var(--font-size-h1, 28px) !important;
  line-height: 1.25 !important;
  letter-spacing: -0.02em;
  color: var(--color-text, #29352E) !important;
}

/* H2 Section Headings: Plus Jakarta Sans, 22px, weight 500–600 */
h2,
.section-title,
[data-purpose="section-title"],
.dash-card-title,
.module-title {
  font-family: var(--font-heading, var(--font-primary)) !important;
  font-weight: 500 !important;
  font-size: var(--font-size-h2, 22px) !important;
  line-height: 1.30 !important;
  color: var(--color-text, #29352E) !important;
}

/* H3 Subsection Headings: Plus Jakarta Sans, 18px, weight 500 */
h3,
.subsection-title,
.modal-title,
.dialog-title {
  font-family: var(--font-heading, var(--font-primary)) !important;
  font-weight: 500 !important;
  font-size: var(--font-size-h3, 18px) !important;
  line-height: 1.35 !important;
  color: var(--color-text, #29352E) !important;
}

/* H4 Small Headings: Plus Jakarta Sans, 16px, weight 500 */
h4,
.card-title,
.subcard-title {
  font-family: var(--font-heading, var(--font-primary)) !important;
  font-weight: 500 !important;
  font-size: var(--font-size-h4, 16px) !important;
  line-height: 1.40 !important;
  color: var(--color-text, #29352E) !important;
}

/* Body & Paragraphs: Plus Jakarta Sans, 14px, weight 400 */
p,
.body-text {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: var(--font-size-body, 14px) !important;
  font-weight: 400;
  line-height: 1.50;
}

/* Supporting Text: Plus Jakarta Sans, 13px, weight 400 */
.supporting-text,
.meta-text,
.sub-info,
.stat-sub,
.desc,
.description,
.breadcrumb-item,
.caption {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: var(--font-size-small, 13px) !important;
  font-weight: 400;
}

/* Small Labels & Badges: Plus Jakarta Sans, 12px, weight 500 */
label,
.label,
.badge,
.pill,
.tag,
.stat-lbl,
.small-label,
.meta-lbl {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: var(--font-size-label, 12px) !important;
  font-weight: 500;
}

/* Buttons: Plus Jakarta Sans, 14px, weight 500 */
button,
.btn,
.button,
input[type="button"],
input[type="submit"] {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 14px !important;
  font-weight: 500 !important;
}

/* Input Fields: Plus Jakarta Sans, 14px, weight 400 */
input:not([type="checkbox"]):not([type="radio"]):not([type="hidden"]),
select,
textarea {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 14px !important;
  font-weight: 400;
}

/* Typography Utility Classes */
.font-primary { font-family: var(--font-primary) !important; }
.font-data    { font-family: var(--font-data) !important; }
.font-khmer   { font-family: var(--font-khmer) !important; }
.font-institutional { font-family: var(--font-institutional) !important; }

/* Dense data interfaces and numerical information: Inter */
.font-data, .stat-val, .kpi-value, .stat-number, .metric-value, .tabular-nums,
.table-dense, .tbl-data, .tbl td.num, .grade-val, .gpa-val, [data-font="data"],
td.num, .num-cell, .stat-digit {
  font-family: var(--font-data) !important;
  font-feature-settings: "tnum" 1, "cv05" 1;
}

/* Formal institutional branding: Cinzel */
.font-institutional, .brand-formal, .diploma-title, .school-motto, .formal-heading {
  font-family: var(--font-institutional) !important;
  letter-spacing: 0.03em;
}

/* Khmer language compatibility: Kantumruy Pro */
:lang(km), [lang="km"], [data-lang="km"], .font-khmer, .khmer-text {
  font-family: var(--font-khmer) !important;
  line-height: 1.65 !important;
}"""

    start_idx = content.find(old_block_start)
    end_idx = content.find(old_block_end) + len(old_block_end)
    content = content[:start_idx] + new_block + content[end_idx:]

    # 2. Update Table & Sidebar typography
    old_table_block = """/* Table Content: Inter, 13–14px */
table, .tbl, .classes-table, .sk-table {
  font-family: var(--font-body, 'Inter', sans-serif) !important;
  font-size: 13px !important;
}
th {
  font-family: var(--font-body, 'Inter', sans-serif) !important;
  font-size: 12px !important;
  font-weight: 500 !important;
}
td {
  font-family: var(--font-body, 'Inter', sans-serif) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
}

/* Sidebar Navigation: Inter, 14px */
.sidebar, .nav-link, .nav-item, .side-brand, .sidebar nav {
  font-family: var(--font-body, 'Inter', sans-serif) !important;
  font-size: 14px !important;
}
.sidebar .nav-link {
  font-weight: 400;
}
.sidebar .nav-link.active {
  font-weight: 500 !important;
}"""

    new_table_block = """/* Table Content: Plus Jakarta Sans (General) / Inter (Numbers) */
table, .tbl, .classes-table, .sk-table {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 13px !important;
}
th {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 12px !important;
  font-weight: 500 !important;
}
td {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 13px !important;
  font-weight: 400 !important;
}

/* Sidebar Navigation: Plus Jakarta Sans, 14px */
.sidebar, .nav-link, .nav-item, .side-brand, .sidebar nav {
  font-family: var(--font-body, var(--font-primary)) !important;
  font-size: 14px !important;
}
.sidebar .nav-link {
  font-weight: 400;
}
.sidebar .nav-link.active {
  font-weight: 500 !important;
}"""

    assert old_table_block in content, "old_table_block not found"
    content = content.replace(old_table_block, new_table_block)

    # 3. Replace residual occurrences of 'Inter' in font-family in design-system.css
    content = content.replace("font-family: var(--font-body, 'Inter'), sans-serif;", "font-family: var(--font-body, var(--font-primary));")
    content = content.replace("font-family: var(--font-heading, 'Inter'), sans-serif !important;", "font-family: var(--font-heading, var(--font-primary)) !important;")
    content = content.replace("font-family: var(--font-body, 'Inter'), sans-serif !important;", "font-family: var(--font-body, var(--font-primary)) !important;")
    content = content.replace("font-family: var(--font-heading, 'Inter'), sans-serif; font-size: 28px;", "font-family: var(--font-data); font-size: 28px;")
    content = content.replace("font-family: var(--font-heading, 'Inter'), sans-serif;", "font-family: var(--font-data);")
    content = content.replace("font-family: var(--font-primary, Inter, sans-serif) !important;", "font-family: var(--font-primary) !important;")
    content = content.replace("Primary Font for Headings: Inter", "Primary Font for Headings: Plus Jakarta Sans")
    content = content.replace("General Interface Font: Inter", "General Interface Font: Plus Jakarta Sans")

    with open('assets/css/design-system.css', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully updated assets/css/design-system.css!")

if __name__ == '__main__':
    update_typography()
