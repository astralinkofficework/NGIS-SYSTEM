import re
ROOT = r"C:/Users/oudom/OneDrive/Desktop/NGIS-SYSTEM"

def extract_div(html, div_id):
    idx = html.find('id="%s"' % div_id)
    start = html.rfind('<div', 0, idx)
    tok = re.compile(r'<div\b|</div>')
    depth = 0
    for m in tok.finditer(html, start):
        if m.group(0) == '</div>':
            depth -= 1
            if depth == 0:
                return html[start:m.end()]
        else:
            depth += 1
    raise RuntimeError('unbalanced')

d_html = open(ROOT + r'\pages\principal\principal-departments.html', encoding='utf-8').read()
modal = extract_div(d_html, 'editDeptModal')

head = '''<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<meta name="theme-color" content="#FFFFFF">
<meta name="apple-mobile-web-app-title" content="NGIS">
<title>NGIS — Department Detail | Principal</title>
<link rel="stylesheet" href="../../assets/css/app.css">
<link rel="stylesheet" href="../../assets/css/hero.css">
<link rel="stylesheet" href="../../assets/css/interactions.css">
<link rel="stylesheet" href="../../assets/css/design-system.css">
<link rel="stylesheet" href="../../assets/css/ui-states.css">
<link rel="stylesheet" href="../../assets/css/action-icons.css?v=1.13.2">
<link rel="stylesheet" href="../../assets/css/ui-cleanup.css">
<link rel="stylesheet" href="../../assets/css/principal-exec.css?v=1.3">
<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
<script>try{localStorage.setItem('ngis-theme','light');document.documentElement.setAttribute('data-theme','light');}catch(e){}</script>
<script src="../../assets/js/auth.js"></script>
<script src="../../assets/js/protect.js"></script>
<script src="_auth-bootstrap.js"></script>
<script src="../../assets/js/action-icons.js?v=1.13.2" defer></script>
</head>
'''

js = r'''
let allDepts = [];
let dept = null;
let deptTeachers = [];
let deptClasses = [];
let deptStudents = [];
let activeTab = 'overview';

function escH(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function ico(n) { return '<span class="pe-ico" data-ngis-icon="' + n + '" aria-hidden="true"></span>'; }
function hyd(el) { if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el || document); }
function normDept(s) { return String(s || '').toLowerCase().replace(/\s+department$/, '').trim(); }
function deptKeywords(d) {
  const map = { MATH: ['math'], SCI: ['science'], ENG: ['english'], KHM: ['khmer'], CHN: ['chinese'], HUM: ['humanit', 'social'], ART: ['art', 'physical'], ICT: ['ict', 'computer'] };
  return map[String(d.code || '').toUpperCase()] || [normDept(d.name)];
}
function matchesDeptText(d, text) {
  const t = String(text || '').toLowerCase();
  if (!t) return false;
  return deptKeywords(d).some(k => t.includes(k));
}
function toast(msg, kind) {
  if (window.NGISUI && window.NGISUI.toast) window.NGISUI.toast.show(kind === 'error' ? 'error' : 'success', String(msg));
}
function shortDeptLabel(d) {
  const map = { MATH: 'Math', SCI: 'Science', ENG: 'English', KHM: 'Khmer', CHN: 'Chinese', HUM: 'Humanities', ART: 'Arts' };
  return map[String(d.code || '').toUpperCase()] || String(d.name || '').replace(' Department', '').slice(0, 12);
}
function statusPill(st) {
  const a = String(st || 'active').toLowerCase() === 'active';
  return a ? '<span class="pe-status pe-status--success">Active</span>' : '<span class="pe-status pe-status--warning">' + escH(st || 'Review') + '</span>';
}

async function boot() {
  try {
    const [dRes, tRes, cRes, sRes] = await Promise.all([
      fetch('/api/departments').then(r => r.json()),
      fetch('/api/principal/roster/teachers').then(r => r.json()).catch(() => ({ data: [] })),
      fetch('/api/classes').then(r => r.json()),
      fetch('/api/principal/roster/students').then(r => r.json()).catch(() => ({ data: [] }))
    ]);
    allDepts = dRes.data || [];
    window.__teachersAll = tRes.data || (tRes.data && tRes.data.items) || [];
    if (window.__teachersAll && !Array.isArray(window.__teachersAll) && window.__teachersAll.teachers) window.__teachersAll = window.__teachersAll.teachers;
    window.__classesAll = cRes.data || [];
    window.__studentsAll = sRes.data || [];
    if (!Array.isArray(window.__studentsAll) && window.__studentsAll.students) window.__studentsAll = window.__studentsAll.students;
    const params = new URLSearchParams(location.search);
    const qid = params.get('id') || params.get('code') || 'dept-mat';
    dept = allDepts.find(x => x.id === qid || String(x.code).toLowerCase() === qid.toLowerCase()) || allDepts[0];
    if (dept) renderDetail();
  } catch (e) {
    document.getElementById('detailRoot').innerHTML = '<div class="pe-panel pe-panel--pad">Unable to load department details. <a class="pe-link-arrow" href="principal-departments.html">Back to Departments</a></div>';
  }
}

async function refreshDeptData() {
  deptClasses = (window.__classesAll || []).filter(c => c.department_id === dept.id || matchesDeptText(dept, c.department) || matchesDeptText(dept, c.department_id));
  deptTeachers = (window.__teachersAll || []).filter(t => matchesDeptText(dept, t.department));
  if (!deptTeachers.length) {
    // Also include head of department if present in roster by name
    deptTeachers = (window.__teachersAll || []).filter(t => t.name && dept.head && t.name === dept.head);
  }
  const codes = new Set(deptClasses.map(c => String(c.section || '').toUpperCase()).concat(deptClasses.map(c => (c.name || '').replace('Grade ', '').trim().toUpperCase())));
  deptStudents = (window.__studentsAll || []).filter(s => {
    if (s.mainClass && s.mainClass.department && matchesDeptText(dept, s.mainClass.department)) return true;
    return codes.has(String(s.class || '').toUpperCase()) && (s.mainClass && s.mainClass.department ? matchesDeptText(dept, s.mainClass.department) : true);
  });
}

function renderSwitcher() {
  const el = document.getElementById('mobDeptChips');
  if (!el) return;
  el.innerHTML = allDepts.map(d => '<button type="button" class="pe-pill-btn' + (d.id === dept.id ? ' is-active' : '') + '" onclick="switchDept(\'' + escH(d.id) + '\')">' + escH(shortDeptLabel(d)) + '</button>').join('');
}
function switchDept(id) {
  const found = allDepts.find(d => d.id === id);
  if (!found) return;
  dept = found;
  activeTab = 'overview';
  history.replaceState(null, '', 'principal-department-detail.html?id=' + encodeURIComponent(id));
  renderDetail();
}

function renderDetail() {
  if (!dept) return;
  document.title = 'NGIS — ' + dept.name + ' | Principal';
  document.getElementById('peDetailH1').textContent = dept.name;
  refreshDeptData();
  renderSwitcher();
  const subjects = dept.subjects || [];
  const campuses = Array.from(new Set(deptClasses.map(c => c.campus).filter(Boolean)));
  const avgClass = deptClasses.length ? Math.round(deptClasses.reduce((s, c) => s + Number(c.studentCount || 0), 0) / deptClasses.length) : 0;
  const compliance = Number(dept.syllabusCompliance || 0);
  const avgPeriods = deptClasses.length * 6; // not used for fake weekly periods; omitted
  const locText = (dept.room || 'Admin Bldg') + (campuses.length ? ' · ' + campuses.join(' / ') + ' Campus' : ' · Main Campus');

  const root = document.getElementById('detailRoot');
  root.innerHTML =
    '<section class="pe-detail-hero">' +
      '<div style="min-width:0;"><h2 class="pe-detail-title">' + escH(dept.name) + '</h2>' +
        '<div class="pe-detail-meta"><span>' + ico('user') + escH(dept.head || 'Assigned Lead') + (dept.email ? ' (' + escH(dept.email) + ')' : '') + '</span><span>' + ico('mapPin') + escH(locText) + '</span></div></div>' +
      '<div class="pe-stat-boxes">' +
        '<div class="pe-stat-box"><b>' + Number(dept.teachersCount || deptTeachers.length || 0) + '</b><span>Teachers</span></div>' +
        '<div class="pe-stat-box"><b>' + Number(dept.studentsCount || 0).toLocaleString() + '</b><span>Students</span></div>' +
        '<div class="pe-stat-box"><b>' + subjects.length + '</b><span>Subjects</span></div>' +
      '</div>' +
    '</section>' +
    '<section class="pe-panel">' +
      '<div class="pe-tabs" role="tablist" aria-label="Department sections">' +
        ['overview', 'teachers', 'students', 'subjects', 'classes'].map(k => '<button type="button" role="tab" class="pe-tab' + (activeTab === k ? ' is-active' : '') + '" aria-selected="' + (activeTab === k) + '" onclick="setDetailTab(\'' + k + '\')">' + (k[0].toUpperCase() + k.slice(1)) + '</button>').join('') +
      '</div>' +
      '<div id="detailTabBody"></div>' +
    '</section>';
  hyd(root);
  renderTabBody();
}

function setDetailTab(k) { activeTab = k; renderDetail(); }

function renderTabBody() {
  const body = document.getElementById('detailTabBody');
  const subjects = dept.subjects || [];
  const compliance = Number(dept.syllabusCompliance || 0);
  if (activeTab === 'overview') {
    body.innerHTML =
      '<div class="pe-split-body">' +
        '<div>' +
          '<h3 class="pe-sec-h">About This Department</h3>' +
          '<p class="pe-body-txt">' + escH(dept.curriculum || 'NGIS Standard Curriculum Framework') + '. Covers ' + subjects.length + ' core subject areas with ' + Number(dept.teachersCount || deptTeachers.length) + ' faculty members and ' + Number(dept.studentsCount || 0).toLocaleString() + ' enrolled students.</p>' +
          '<h3 class="pe-sec-h">Core Subjects</h3>' +
          '<div class="pe-chips">' + subjects.map(s => '<span class="pe-chip">' + escH(s) + '</span>').join('') + '</div>' +
          '<h3 class="pe-sec-h">Curriculum &amp; Compliance</h3>' +
          '<div class="pe-note-row">' + escH('Curriculum completion across active courses') + '<b style="font-variant-numeric:tabular-nums;">' + compliance + '%</b></div>' +
          '<div class="pe-note-row">' + escH('Academic status') + '<span>' + (String(dept.status || 'active') === 'active' ? 'Active' : escH(dept.status)) + '</span></div>' +
        '</div>' +
        '<aside class="pe-side-box">' +
          '<h3 class="pe-sec-h">Quick Summary</h3>' +
          '<div class="pe-kv"><span>Target Status</span><span class="pe-status ' + (compliance >= 95 ? 'pe-status--success' : 'pe-status--warning') + '">' + (compliance >= 95 ? 'Target Met' : 'Review') + '</span></div>' +
          '<div class="pe-kv"><span>Curriculum Progress</span><b style="font-family:var(--pe-mono);">' + compliance + '%</b></div>' +
          '<div class="pe-kv"><span>Avg Class Size</span><b>' + avgClassSafe() + ' students</b></div>' +
          '<div class="pe-kv"><span>Classes</span><b>' + deptClasses.length + '</b></div>' +
        '</aside>' +
      '</div>';
  } else if (activeTab === 'teachers') {
    const rows = deptTeachers.slice(0, 40);
    body.innerHTML = rows.length
      ? '<div class="pe-tbl-wrap"><table class="pe-table"><thead><tr><th>Teacher</th><th>Subject</th><th>Assigned Classes</th><th>Status</th></tr></thead><tbody>' +
        rows.map(t => '<tr><td><span style="font-weight:600;">' + escH(t.name) + '</span><span class="pe-cell-sub">' + escH(t.email || '') + '</span></td><td>' + escH(t.subject || '—') + '</td><td>' + escH((t.classes || []).join(', ') || '—') + '</td><td>' + statusPill(t.status) + '</td></tr>').join('') +
        '</tbody></table></div><div class="pe-rec-list" style="padding:12px;">' + rows.map(t => '<div class="pe-rec"><div class="pe-rec-top"><div class="pe-rec-copy"><span style="font-weight:600;font-size:14px;">' + escH(t.name) + '</span><div class="pe-cell-sub">' + escH(t.subject || '—') + '</div></div>' + statusPill(t.status) + '</div></div>').join('') + '</div>'
      : '<div style="padding:28px;text-align:center;color:var(--pe-ink-variant);font-size:13px;">No faculty roster records matched for this department yet.</div>';
  } else if (activeTab === 'students') {
    const rows = deptStudents.slice(0, 50);
    body.innerHTML = rows.length
      ? '<div class="pe-tbl-wrap"><table class="pe-table"><thead><tr><th>Student</th><th>Class</th><th>Advisor</th><th>Status</th></tr></thead><tbody>' +
        rows.map(s => '<tr><td><span style="font-weight:600;">' + escH(s.name) + '</span></td><td>' + escH(s.mainClass && s.mainClass.className ? s.mainClass.className : (s.class ? 'Grade ' + s.class : '—')) + '</td><td>' + escH(s.advisor || '—') + '</td><td>' + statusPill(s.status) + '</td></tr>').join('') +
        '</tbody></table></div><div class="pe-rec-list" style="padding:12px;">' + rows.map(s => '<div class="pe-rec"><div class="pe-rec-top"><div class="pe-rec-copy"><span style="font-weight:600;font-size:14px;">' + escH(s.name) + '</span><div class="pe-cell-sub">' + escH(s.class ? 'Grade ' + s.class : '') + ' · Advisor: ' + escH(s.advisor || '—') + '</div></div>' + statusPill(s.status) + '</div></div>').join('') + '</div>'
      : '<div style="padding:28px;text-align:center;color:var(--pe-ink-variant);font-size:13px;">No student enrollment records matched for this department yet.</div>';
  } else if (activeTab === 'subjects') {
    body.innerHTML = '<div style="padding:22px 24px;"><div class="pe-chips">' + subjects.map(s => '<span class="pe-chip" style="font-size:13px;padding:7px 14px;">' + escH(s) + '</span>').join('') + '</div>' +
      '<div class="pe-note-row">Curriculum completion<div class="pe-bar" style="max-width:180px;"><div class="pe-bar-fill" style="width:' + compliance + '%"></div></div></div></div>';
  } else if (activeTab === 'classes') {
    body.innerHTML = deptClasses.length
      ? '<div class="pe-tbl-wrap"><table class="pe-table"><thead><tr><th>Class</th><th>Homeroom Teacher</th><th>Room</th><th>Enrollment</th></tr></thead><tbody>' +
        deptClasses.map(c => { const en = Number(c.studentCount || 0), cap = c.capacity || 35, pct = Math.min(100, Math.round(en / cap * 100)); return '<tr><td><span style="font-weight:600;">' + escH(c.name) + '</span></td><td>' + escH(c.homeroomTeacher || 'Unassigned') + '</td><td>' + escH(c.room || 'TBD') + '</td><td><div class="pe-enr"><span>' + en + '/' + cap + '</span><div class="pe-bar"><div class="pe-bar-fill" style="width:' + pct + '%"></div></div></div></td></tr>'; }).join('') +
        '</tbody></table></div><div class="pe-rec-list" style="padding:12px;">' + deptClasses.map(c => '<div class="pe-rec"><div class="pe-rec-top"><div class="pe-rec-copy"><span style="font-weight:600;font-size:14px;">' + escH(c.name) + '</span><div class="pe-cell-sub">Homeroom: ' + escH(c.homeroomTeacher || 'Unassigned') + '</div></div></div><div class="pe-rec-foot"><span class="pe-rec-meta pe-rec-meta--plain">' + Number(c.studentCount || 0) + ' students</span></div></div>').join('') + '</div>'
      : '<div style="padding:28px;text-align:center;color:var(--pe-ink-variant);font-size:13px;">No classes assigned to this department.</div>';
  }
  hyd(body);
}
function avgClassSafe() {
  return deptClasses.length ? Math.round(deptClasses.reduce((s, c) => s + Number(c.studentCount || 0), 0) / deptClasses.length) : 0;
}

function openDeptEditFromDetail() {
  if (!dept) return;
  document.getElementById('editDeptModalTitle').textContent = 'Edit ' + dept.name;
  document.getElementById('editDeptId').value = dept.id;
  document.getElementById('editDeptName').value = dept.name || '';
  document.getElementById('editDeptCode').value = dept.code || '';
  document.getElementById('editDeptStatus').value = dept.status || 'active';
  document.getElementById('editDeptHead').value = dept.head || '';
  document.getElementById('editDeptRoom').value = dept.room || '';
  document.getElementById('editDeptCompliance').value = dept.syllabusCompliance != null ? dept.syllabusCompliance : 95;
  document.getElementById('editDeptEmail').value = dept.email || '';
  document.getElementById('editDeptSubjects').value = (dept.subjects || []).join(', ');
  document.getElementById('editDeptModal').classList.remove('hidden');
}
function closeEditModal() { document.getElementById('editDeptModal').classList.add('hidden'); }

async function saveDepartmentChanges() {
  const id = document.getElementById('editDeptId').value;
  const subjects = document.getElementById('editDeptSubjects').value.split(',').map(s => s.trim()).filter(Boolean);
  const payload = {
    name: document.getElementById('editDeptName').value.trim(),
    code: document.getElementById('editDeptCode').value.trim().toUpperCase(),
    status: document.getElementById('editDeptStatus').value,
    head: document.getElementById('editDeptHead').value.trim(),
    room: document.getElementById('editDeptRoom').value.trim(),
    syllabusCompliance: parseInt(document.getElementById('editDeptCompliance').value, 10) || 0,
    email: document.getElementById('editDeptEmail').value.trim(),
    subjects: subjects
  };
  const res = await fetch('/api/departments/' + encodeURIComponent(id), { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  if (res.ok) {
    closeEditModal();
    toast('Department updated');
    const j = await res.json();
    dept = j.data || Object.assign({}, dept, payload);
    const idx = allDepts.findIndex(d => d.id === id);
    if (idx >= 0) allDepts[idx] = dept;
    renderDetail();
  } else { toast('Could not save department', 'error'); }
}

document.addEventListener('keydown', e => { if (e.key === 'Escape') closeEditModal(); });
document.addEventListener('DOMContentLoaded', boot);
'''

html = head + '''
<body data-role="principal" data-portal="principal" data-page="departments">
<main class="main pe-main">
  <header id="heroBanner" role="banner"></header>
  <div class="pe-canvas">
    <div class="pe-back-line">
      <a href="principal-departments.html" class="pe-back-link" data-ngis-back-contextual><span data-ngis-icon="back" aria-hidden="true" style="width:16px;height:16px;display:inline-flex;"></span><span class="pe-dsk-only" style="display:inline;">Back to Departments</span><span class="pe-mob-only" style="display:none;">Departments</span></a>
      <button type="button" class="pe-btn" onclick="openDeptEditFromDetail()"><span data-ngis-icon="edit" aria-hidden="true"></span><span class="pe-lbl-long">Edit Department</span><span class="pe-lbl-short">Edit</span></button>
    </div>
    <h1 class="pe-h1" id="peDetailH1" style="margin:0;">Department Detail</h1>
    <div class="pe-mob-dept-chips" id="mobDeptChips"></div>
    <div class="pe-stack" id="detailRoot"></div>
  </div>
''' + modal + '''
</main>
<script>
window.PAGE = { role: 'principal', active: 'departments' };
window.HERO_CONFIG = { role: 'principal', active: 'departments', showHeroBody: false, isDashboard: false, title: 'Department Detail', homeLink: 'principal.html', profileLink: 'principal-profile.html' };
</script>
<script src="../../assets/js/hero.js"></script>
<script src="../../assets/js/layout.js"></script>
<script>''' + js + '''</script>
</body>
</html>
'''
open(ROOT + r'\pages\principal\principal-department-detail.html', 'w', encoding='utf-8').write(html)
print('dept detail written', len(html))
