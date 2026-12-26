import re

ROOT = r"C:\Users\oudom\OneDrive\Desktop\NGIS-SYSTEM"

def extract_div(html, div_id):
    idx = html.find('id="%s"' % div_id)
    if idx == -1:
        raise RuntimeError('div not found: ' + div_id)
    start = html.rfind('<div', 0, idx)
    # find all div open/close tokens from start
    tok = re.compile(r'<div\b|</div>')
    depth = 0
    for m in tok.finditer(html, start):
        if m.group(0) == '</div>':
            depth -= 1
            if depth == 0:
                return html[start:m.end()]
        else:
            depth += 1
    raise RuntimeError('unbalanced div for ' + div_id)

def head(title):
    return f'''<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"/>
<meta name="theme-color" content="#FFFFFF">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="NGIS">
<title>NGIS — {title} | Principal</title>
<link rel="stylesheet" href="../../assets/css/app.css">
<link rel="stylesheet" href="../../assets/css/hero.css">
<link rel="stylesheet" href="../../assets/css/interactions.css">
<link rel="stylesheet" href="../../assets/css/design-system.css">
<link rel="stylesheet" href="../../assets/css/ui-states.css">
<link rel="stylesheet" href="../../assets/css/action-icons.css?v=1.13.2">
<link rel="stylesheet" href="../../assets/css/ui-cleanup.css">
<link rel="stylesheet" href="../../assets/css/principal-exec.css?v=1.3">
<!-- Tailwind runtime retained for the page's existing modal markup (page layout uses principal-exec.css). -->
<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
<script>try{{localStorage.setItem('ngis-theme','light');document.documentElement.setAttribute('data-theme','light');}}catch(e){{}}</script>
<script src="../../assets/js/auth.js"></script>
<script src="../../assets/js/protect.js"></script>
<script src="_auth-bootstrap.js"></script>
<script src="../../assets/js/action-icons.js?v=1.13.2" defer></script>
</head>'''

FOOT = '''<script src="../../assets/components/skeleton.js"></script>
<script src="../../assets/components/error-state.js"></script>
<script src="../../assets/components/empty-state.js"></script>
<script src="../../assets/components/primary-button.js"></script>
<script src="../../assets/js/hero.js"></script>
<script src="../../assets/js/layout.js"></script>'''

# =========================================================================
# CLASSES & COHORTS
# =========================================================================
c_body_old = open(ROOT + r'\scratch\principal-z4\principal-classes.html.body.html', encoding='utf-8').read()
c_modals = extract_div(c_body_old, 'editClassModal') + '\n' + extract_div(c_body_old, 'classStudentsModal')

CLASSES_JS = r'''
let allClasses = [];
let clsFiltered = [];
let clsPage = 1;
let clsPerPage = 5;

function toast(msg, kind) {
  if (!(window.NGISUI && window.NGISUI.toast)) { if (window.console) console.warn('toast:', msg); return null; }
  var t = 'success';
  if (kind === true || kind === 'error' || kind === 'danger' || kind === 'bad' || kind === 'fail') t = 'error';
  else if (kind === 'warning' || kind === 'warn') t = 'warning';
  else if (kind === 'info') t = 'info';
  else if (kind === 'loading') t = 'loading';
  return window.NGISUI.toast.show(t, String(msg));
}
function escHtml(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
function clsIco(n) { return '<span class="pe-ico" data-ngis-icon="' + n + '" aria-hidden="true"></span>'; }
function hydrateCls(el) { if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el || document); }

function getTeacherInitials(teacherName) {
  if (!teacherName) return 'TE';
  const clean = teacherName.replace(/^(Dr\.|Mr\.|Ms\.|Mrs\.)\s*/i, '').trim();
  const parts = clean.split(/\s+/);
  return parts.length >= 2 ? (parts[0][0] + parts[parts.length - 1][0]).toUpperCase() : clean.slice(0, 2).toUpperCase();
}
function isClsActive(c) { return String(c.status || 'active').toLowerCase() === 'active'; }
function clsCampusLabel(c) { const v = (c.campus || 'Sensok'); return v.toLowerCase() === 'tk' ? 'TK Campus' : v + (v.toLowerCase().includes('campus') ? '' : ' Campus'); }

async function loadClasses() {
  const syncBtn = document.getElementById('btnSyncClasses');
  if (syncBtn) syncBtn.classList.add('is-loading');
  try {
    const res = await fetch('/api/classes');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const json = await res.json();
    allClasses = json.data || [];
    populateClassFilters();
    updateKpis();
    filterList();
  } catch (err) {
    const tbody = document.getElementById('classesTableBody');
    if (tbody) tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:#DC2626;">Unable to load classes. <button type="button" class="pe-link-arrow" onclick="loadClasses()">Retry</button></td></tr>';
    toast('Unable to load class registry', 'error');
  } finally {
    if (syncBtn) syncBtn.classList.remove('is-loading');
  }
}

function populateClassFilters() {
  const gSel = document.getElementById('gradeFilter');
  const cSel = document.getElementById('campusFilter');
  if (gSel) {
    const cur = gSel.value || 'all';
    const grades = Array.from(new Set(allClasses.map(c => String(c.grade || '').replace(/\D/g, '')).filter(Boolean))).sort((a, b) => Number(a) - Number(b));
    gSel.innerHTML = '<option value="all">All Grades</option>' + grades.map(g => '<option value="' + escHtml(g) + '">Grade ' + escHtml(g) + '</option>').join('');
    if (grades.includes(cur)) gSel.value = cur;
  }
  if (cSel) {
    const cur = cSel.value || 'all';
    const camps = Array.from(new Set(allClasses.map(c => c.campus).filter(Boolean)));
    cSel.innerHTML = '<option value="all">All Campuses</option>' + camps.map(v => '<option value="' + escHtml(v) + '">' + escHtml(clsCampusLabel({ campus: v })) + '</option>').join('');
    if (camps.includes(cur)) cSel.value = cur;
  }
}

function updateKpis() {
  const zone = document.getElementById('kpiGrid');
  if (!zone) return;
  const activeList = allClasses.filter(isClsActive);
  const activeN = activeList.length;
  const enrolled = allClasses.reduce((s, c) => s + Number(c.studentCount || 0), 0);
  const cap = allClasses.reduce((s, c) => s + Number(c.capacity || 35), 0) || 1;
  const seatPct = Math.min(100, Math.round((enrolled / cap) * 100));
  const pendingN = allClasses.filter(c => !isClsActive(c)).length;
  zone.innerHTML =
    '<div class="pe-bento pe-bento--2">' +
      '<article class="pe-bento-req pe-bento-req--green">' +
        '<div class="pe-bento-top"><span class="pe-tag-ok"><span class="pe-tag-dot"></span>Active Cohorts</span><span class="pe-bento-ic pe-bento-ic--green">' + clsIco('classes') + '</span></div>' +
        '<p class="pe-bento-sub">Confirmed homerooms across Sensok &amp; TK campuses</p>' +
        '<div class="pe-bento-foot"><div class="pe-bento-val"><span class="pe-bento-num pe-bento-num--green">' + activeN + '</span><span class="pe-bento-note">' + seatPct + '% seat capacity</span></div><button type="button" class="pe-link-arrow" onclick="setClsStatus(\'active\')">Filter active ' + clsIco('arrowRight') + '</button></div>' +
        '<div class="pe-bar"><span style="width:' + seatPct + '%"></span></div>' +
      '</article>' +
      '<article class="pe-bento-req">' +
        '<div class="pe-bento-top"><span class="pe-tag-warn"><span class="pe-tag-dot"></span>Pending Updates</span><span class="pe-bento-ic">' + clsIco('warning') + '</span></div>' +
        '<p class="pe-bento-sub">Awaiting homeroom or room confirmation</p>' +
        '<div class="pe-bento-foot"><div class="pe-bento-val"><span class="pe-bento-num pe-bento-num--warn">' + pendingN + '</span><span class="pe-bento-note">need review</span></div><button type="button" class="pe-link-arrow" onclick="setClsStatus(\'pending\')">Review pending ' + clsIco('arrowRight') + '</button></div>' +
      '</article>' +
    '</div>' +
    '<div class="pe-mob-summary">' +
      '<div class="pe-mob-enroll">' +
        '<div class="pe-mob-enroll-top"><div><span class="pe-mob-eyebrow">ACTIVE COHORTS</span><div class="pe-mob-num-row"><strong class="pe-mob-num">' + activeN + '</strong><span class="pe-mob-num-note">' + seatPct + '% seat capacity</span></div></div><span class="pe-bento-ic pe-bento-ic--green">' + clsIco('classes') + '</span></div>' +
        '<div class="pe-bar"><span style="width:' + seatPct + '%"></span></div>' +
      '</div>' +
      '<button type="button" class="pe-mob-req" onclick="setClsStatus(\'pending\')"><span class="pe-bento-ic">' + clsIco('warning') + '</span><span class="pe-mob-req-copy"><strong>Pending Updates</strong><small>Awaiting confirmation</small></span><span class="pe-mob-req-n">' + pendingN + '</span></button>' +
    '</div>';
  hydrateCls(zone);
}

function renderStatusPills() {
  const st = document.getElementById('statusFilter').value;
  const defs = [['all', 'All'], ['active', 'Active'], ['pending', 'Pending']];
  ['statusPillsDesktop', 'statusPillsMobile'].forEach(id => {
    const box = document.getElementById(id);
    if (!box) return;
    box.innerHTML = defs.map(d => '<button type="button" class="pe-pill-btn' + (st === d[0] ? ' is-active' : '') + '" data-st="' + d[0] + '" aria-pressed="' + (st === d[0]) + '" onclick="setClsStatus(\'' + d[0] + '\')">' + d[1] + '</button>').join('');
  });
}

function setClsStatus(st) {
  const sel = document.getElementById('statusFilter');
  sel.value = (st === 'all') ? 'all' : (st === 'active' ? 'active' : 'inactive');
  clsPage = 1;
  filterList();
}

function filterList() {
  const q = (document.getElementById('classSearchInput').value || '').toLowerCase().trim();
  const grade = document.getElementById('gradeFilter').value;
  const campus = document.getElementById('campusFilter').value;
  const st = document.getElementById('statusFilter').value;
  clsFiltered = allClasses.filter(c => {
    const text = `${c.name || ''} ${c.homeroomTeacher || ''} ${c.room || ''} ${c.campus || ''} ${c.department || ''}`.toLowerCase();
    const matchQ = !q || text.includes(q);
    const matchGrade = grade === 'all' || String(c.grade) === grade;
    const matchCampus = campus === 'all' || (c.campus || '').toLowerCase() === campus.toLowerCase();
    const active = isClsActive(c);
    const matchSt = st === 'all' || (st === 'active' && active) || (st !== 'all' && st !== 'active' && !active);
    return matchQ && matchGrade && matchCampus && matchSt;
  });
  renderStatusPills();
  renderClasses(clsFiltered);
}

function clsStatusPill(c) {
  return isClsActive(c)
    ? '<span class="pe-status pe-status--success">Active</span>'
    : '<span class="pe-status pe-status--warning">Pending</span>';
}
function clsActions(c) {
  return '<div class="pe-actions">' +
    '<button type="button" class="pe-act-btn" onclick="viewClassStudents(\'' + escHtml(c.id) + '\', \'' + escHtml(c.name).replace(/'/g, "\\'") + '\')" aria-label="View students in ' + escHtml(c.name) + '" title="View Students">' + clsIco('view') + '</button>' +
    '<button type="button" class="pe-act-btn" onclick="event.stopPropagation(); openClassRowMenu(\'' + escHtml(c.id) + '\', this)" aria-label="More options for ' + escHtml(c.name) + '" title="More actions">' + clsIco('more') + '</button>' +
  '</div>';
}

function renderClasses(list) {
  const tbody = document.getElementById('classesTableBody');
  const cards = document.getElementById('clsCards');
  if (!list) list = clsFiltered;
  const pages = Math.max(1, Math.ceil(list.length / clsPerPage));
  if (clsPage > pages) clsPage = pages;
  const start = (clsPage - 1) * clsPerPage;
  const slice = list.slice(start, start + clsPerPage);

  if (!slice.length) {
    tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--pe-variant);">No classes match your current filter.</td></tr>';
    cards.innerHTML = '<div class="pe-rec" style="text-align:center;color:var(--pe-variant);">No classes match your current filter.</div>';
  } else {
    tbody.innerHTML = slice.map(c => {
      const initials = getTeacherInitials(c.homeroomTeacher);
      const cap = c.capacity || 35;
      const enrolled = Number(c.studentCount != null ? c.studentCount : 30);
      const pct = Math.min(100, Math.round((enrolled / cap) * 100));
      const teacherEmail = c.homeroomTeacher ? (c.homeroomTeacher.toLowerCase().replace(/^(dr\.|mr\.|ms\.|mrs\.)\s*/, '').replace(/\s+/g, '.') + '@ngis.edu.kh') : 'unassigned@ngis.edu.kh';
      const codeSub = `G${c.grade || ''}-Sec${c.section || ''} · ${c.campus || 'Sensok'}`;
      return '<tr data-id="' + escHtml(c.id) + '">' +
        '<td><button type="button" class="pe-name-btn" onclick="viewClassStudents(\'' + escHtml(c.id) + '\', \'' + escHtml(c.name).replace(/'/g, "\\'") + '\')">' + escHtml(c.name) + '</button><span class="pe-cell-sub">' + escHtml(codeSub) + '</span></td>' +
        '<td><div class="pe-id-cell"><span class="pe-av">' + escHtml(initials) + '</span><div><span style="display:block;font-weight:500;">' + escHtml(c.homeroomTeacher || 'Unassigned') + '</span><span class="pe-cell-sub" style="display:block;margin-top:1px;">' + escHtml(teacherEmail) + '</span></div></div></td>' +
        '<td><span style="display:block;font-weight:500;">' + escHtml(c.room || 'TBD') + '</span><span class="pe-cell-sub" style="display:block;margin-top:2px;">' + escHtml(clsCampusLabel(c)) + '</span></td>' +
        '<td><div class="pe-enr"><span>' + enrolled + '/' + cap + '</span><div class="pe-bar"><span style="width:' + pct + '%"></span></div></div></td>' +
        '<td>' + clsStatusPill(c) + '</td>' +
        '<td class="pe-td-actions">' + clsActions(c) + '</td></tr>';
    }).join('');
    cards.innerHTML = slice.map(c => {
      const cap = c.capacity || 35;
      const enrolled = Number(c.studentCount != null ? c.studentCount : 30);
      return '<div class="pe-rec" data-id="' + escHtml(c.id) + '">' +
        '<div class="pe-rec-top"><div class="pe-rec-copy"><button type="button" class="pe-name-btn" onclick="viewClassStudents(\'' + escHtml(c.id) + '\', \'' + escHtml(c.name).replace(/'/g, "\\'") + '\')">' + escHtml(c.name + (c.room ? ' · ' + c.room : '')) + '</button><div class="pe-cell-sub">Homeroom: ' + escHtml(c.homeroomTeacher || 'Unassigned') + '</div></div>' + clsStatusPill(c) + '</div>' +
        '<div class="pe-rec-foot"><span class="pe-rec-meta pe-rec-meta--plain">' + enrolled + ' / ' + cap + ' students</span>' + clsActions(c) + '</div></div>';
    }).join('');
  }
  hydrateCls(tbody); hydrateCls(cards);

  const info = document.getElementById('pagerInfo');
  const sTxt = list.length ? (start + 1) : 0;
  const eTxt = list.length ? (start + slice.length) : 0;
  info.innerHTML = '<span class="pe-info-long">Showing ' + sTxt + '–' + eTxt + ' of ' + list.length + '</span><span class="pe-info-short">' + sTxt + '–' + eTxt + ' of ' + list.length + '</span>';
  let nums = '';
  for (let p = 1; p <= pages; p++) {
    if (pages > 7 && p > 2 && p < pages - 1 && Math.abs(p - clsPage) > 1) {
      if (!nums.endsWith('…</span>')) nums += '<span class="pe-pg-ell">…</span>';
      continue;
    }
    nums += '<button type="button" class="pe-pg-btn' + (p === clsPage ? ' is-active' : '') + '" data-ngis-label-keep ' + (p === clsPage ? 'aria-current="page"' : 'onclick="clsGoPage(' + p + ')"') + '>' + p + '</button>';
  }
  document.getElementById('clsPagerControls').innerHTML =
    '<button type="button" class="pe-pg-btn" data-ngis-label-keep ' + (clsPage <= 1 ? 'disabled' : 'onclick="clsGoPage(' + (clsPage - 1) + ')"') + '>Prev</button>' + nums +
    '<button type="button" class="pe-pg-btn" data-ngis-label-keep ' + (clsPage >= pages ? 'disabled' : 'onclick="clsGoPage(' + (clsPage + 1) + ')"') + '>Next</button>';
}
function clsGoPage(p) { clsPage = p; renderClasses(clsFiltered); }
function bindSelectAll() {}

function openClassRowMenu(classId, triggerBtn) {
  const c = allClasses.find(x => String(x.id) === String(classId));
  if (!c || !window.NGIS_MENU) return;
  const isActive = isClsActive(c);
  window.NGIS_MENU.open({
    trigger: triggerBtn,
    title: c.name + ' Actions',
    items: [
      { value: 'students', label: 'View Students', icon: 'users', onClick: () => viewClassStudents(c.id, c.name) },
      { value: 'edit', label: 'Edit Class', icon: 'edit', onClick: () => openEditModal(c.id) },
      { divider: true },
      { value: 'toggle', label: isActive ? 'Deactivate Class' : 'Activate Class', icon: 'power', danger: isActive, onClick: () => toggleClassStatus(c.id) }
    ]
  });
}

function openEditModal(classId) {
  const c = allClasses.find(item => String(item.id) === String(classId));
  if (!c) return;
  document.getElementById('editClassModalTitle').textContent = 'Edit Class Information';
  document.getElementById('editClassId').value = c.id;
  document.getElementById('editClassModal').setAttribute('data-mode', 'edit');
  document.getElementById('editClassName').value = c.name || '';
  document.getElementById('editClassGrade').value = c.grade || '';
  document.getElementById('editClassSection').value = c.section || '';
  document.getElementById('editClassTeacher').value = c.homeroomTeacher || '';
  document.getElementById('editClassRoom').value = c.room || '';
  document.getElementById('editClassCount').value = c.studentCount != null ? c.studentCount : 30;
  document.getElementById('editClassModal').classList.remove('hidden');
}
function closeEditModal() { document.getElementById('editClassModal').classList.add('hidden'); }

async function saveClassChanges(e) {
  if (e) e.preventDefault();
  const mode = document.getElementById('editClassModal').getAttribute('data-mode') || 'edit';
  const id = document.getElementById('editClassId').value;
  const nameVal = document.getElementById('editClassName').value.trim();
  if (!nameVal) { toast('Class name is required', 'warning'); return; }
  const payload = {
    name: nameVal,
    grade: document.getElementById('editClassGrade').value.trim(),
    section: document.getElementById('editClassSection').value.trim(),
    homeroomTeacher: document.getElementById('editClassTeacher').value,
    room: document.getElementById('editClassRoom').value.trim(),
    studentCount: parseInt(document.getElementById('editClassCount').value, 10) || 0
  };
  const url = mode === 'create' ? '/api/classes' : ('/api/classes/' + encodeURIComponent(id));
  const method = mode === 'create' ? 'POST' : 'PUT';
  const btn = document.getElementById('saveClassBtn');
  const doFetch = async () => {
    const res = await fetch(url, { method: method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    if (!res.ok) { const j = await res.json().catch(() => ({})); throw new Error((j.error && j.error.message) || 'Could not save class'); }
    closeEditModal();
    toast(mode === 'create' ? 'Class created' : 'Class information updated');
    await loadClasses();
  };
  if (window.NGISButton && btn) {
    try { await window.NGISButton.execute(btn, doFetch, { loadingText: 'Saving...' }); } catch (err) { toast(err.message || 'Could not save class', 'error'); }
  } else {
    try { await doFetch(); } catch (err) { toast(err.message || 'Could not save class', 'error'); }
  }
}

async function viewClassStudents(classId, className) {
  document.getElementById('classStudentsTitle').textContent = `${className} — Enrolled Students`;
  document.getElementById('classStudentsModal').classList.remove('hidden');
  const listEl = document.getElementById('classStudentsList');
  listEl.innerHTML = window.NGIS_SKELETON ? window.NGIS_SKELETON.table({ rows: 4 }) : '<div class="space-y-3 p-4"></div>';
  try {
    const res = await fetch(`/api/classes/${encodeURIComponent(classId)}`);
    const json = await res.json();
    const c = json.data || {};
    const students = json.students || [];
    document.getElementById('infoClassName').textContent = c.name || className;
    document.getElementById('infoTeacher').textContent = c.homeroomTeacher || '—';
    document.getElementById('infoRoom').textContent = c.room || '—';
    document.getElementById('infoCampus').textContent = c.campus || '—';
    document.getElementById('infoGradeSection').textContent = (c.grade ? 'Grade ' + c.grade : '—') + ' · ' + (c.section || '—');
    document.getElementById('infoEnrollment').textContent = (c.studentCount != null ? c.studentCount : students.length) + ' students';
    if (!students.length) { listEl.innerHTML = '<div class="text-xs text-slate-500 py-6 text-center">No students currently enrolled in this section.</div>'; return; }
    listEl.innerHTML = students.map((s) => `
      <div class="flex items-center justify-between p-3 rounded-xl border border-[#E1E9E3] bg-white transition-colors">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-full bg-[#F7F9F7] text-[#29352E] flex items-center justify-center text-xs font-medium border border-[#E1E9E3]">${escHtml(s.name.split(' ').map(p => p[0]).slice(0, 2).join(''))}</div>
          <div><div class="text-xs font-medium text-[#000000]">${escHtml(s.name)}</div><div class="text-[11px] text-[#64746A]">Gender: ${escHtml(s.gender || 'N/A')}</div></div>
        </div>
        <div class="text-right"><div class="text-xs font-medium text-[#29352E]">GPA: ${escHtml(s.gpa || '—')}</div><div class="text-[11px] text-[#64746A]">${escHtml(s.status || 'Enrolled')}</div></div>
      </div>`).join('');
  } catch (err) {
    listEl.innerHTML = '<div class="text-xs text-rose-600 py-4 text-center">Unable to load students for this class.</div>';
  }
}
function closeStudentsModal() { document.getElementById('classStudentsModal').classList.add('hidden'); }

function toggleClassStatus(classId) {
  const c = allClasses.find(item => String(item.id) === String(classId));
  if (!c) return;
  const next = isClsActive(c) ? 'inactive' : 'active';
  fetch(`/api/classes/${encodeURIComponent(classId)}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: next }) })
    .then(async res => {
      if (!res.ok) throw new Error('Could not update class status');
      const json = await res.json();
      c.status = json.data && json.data.status ? json.data.status : next;
      await loadClasses();
      toast('Class ' + c.name + ' ' + (isClsActive(c) ? 'activated' : 'deactivated') + '.');
    })
    .catch(() => toast('Failed to update class status.', 'error'));
}

function openAddClassModal() {
  document.getElementById('editClassModalTitle').textContent = 'Add Class Section';
  document.getElementById('editClassModal').setAttribute('data-mode', 'create');
  document.getElementById('editClassId').value = '';
  document.getElementById('editClassName').value = '';
  document.getElementById('editClassGrade').value = '';
  document.getElementById('editClassSection').value = '';
  document.getElementById('editClassTeacher').value = '';
  document.getElementById('editClassRoom').value = '';
  document.getElementById('editClassCount').value = '30';
  document.getElementById('editClassModal').classList.remove('hidden');
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') { closeEditModal(); closeStudentsModal(); }
});

document.addEventListener('DOMContentLoaded', function () {
  document.getElementById('classSearchInput').addEventListener('input', () => { clsPage = 1; filterList(); });
  document.getElementById('gradeFilter').addEventListener('change', () => { clsPage = 1; filterList(); });
  document.getElementById('campusFilter').addEventListener('change', () => { clsPage = 1; filterList(); });
  document.getElementById('statusFilter').addEventListener('change', () => { clsPage = 1; filterList(); });
  document.getElementById('rowsPerPage').addEventListener('change', e => { clsPerPage = parseInt(e.target.value, 10) || 5; clsPage = 1; renderClasses(clsFiltered); });
  loadClasses();
});
'''

classes_html = head('Classes & Cohorts') + '''
<body data-role="principal" data-portal="principal" data-page="classes">
<main class="main pe-main">
  <header id="heroBanner" role="banner"></header>
  <div class="pe-canvas">
    <section class="pe-page-head" aria-labelledby="peClassesTitle">
      <div class="pe-page-title"><h1 class="pe-h1" id="peClassesTitle">Classes &amp; Cohorts</h1></div>
      <div class="pe-page-actions">
        <button type="button" class="pe-btn pe-btn--secondary pe-btn--icon" id="btnSyncClasses" onclick="loadClasses()" title="Sync Registry" aria-label="Sync Registry"><span data-ngis-icon="refresh" aria-hidden="true"></span></button>
        <button type="button" class="pe-btn" onclick="openAddClassModal()"><span data-ngis-icon="add" aria-hidden="true"></span><span class="pe-lbl-long">Add Class</span><span class="pe-lbl-short">Add</span></button>
      </div>
    </section>

    <div class="pe-stack">
      <section class="pe-kpi-zone" aria-label="Cohort summary"><div id="kpiGrid"></div></section>
      <section class="pe-panel pe-dir-panel" aria-label="Classes directory">
        <div class="pe-toolbar pe-toolbar--split">
          <div class="pe-search">
            <span class="pe-search-ico" aria-hidden="true" data-ngis-icon="search"></span>
            <input id="classSearchInput" type="search" autocomplete="off" placeholder="Search class, teacher, or room..." aria-label="Search class, teacher, or room">
          </div>
          <div class="pe-toolbar-right">
            <span class="pe-sel-wrap"><select id="gradeFilter" class="pe-select pe-sel" aria-label="Filter by grade"><option value="all">All Grades</option></select><span data-ngis-icon="chevronDown"></span></span>
            <span class="pe-sel-wrap"><select id="campusFilter" class="pe-select pe-sel" aria-label="Filter by campus"><option value="all">All Campuses</option></select><span data-ngis-icon="chevronDown"></span></span>
            <div class="pe-pills pe-pills--chips" id="statusPillsDesktop" role="group" aria-label="Filter by status"></div>
            <select id="statusFilter" class="hidden" aria-hidden="true" tabindex="-1"><option value="all" selected>All</option><option value="active">Active</option><option value="inactive">Pending</option></select>
          </div>
        </div>
        <div class="pe-mob-only" style="margin-top:10px;">
          <div class="pe-pills" id="statusPillsMobile" role="group" aria-label="Filter classes by status" style="flex-wrap:nowrap;"></div>
        </div>
        <div class="pe-tbl-wrap">
          <table class="pe-table">
            <thead><tr><th scope="col">Class</th><th scope="col">Homeroom Teacher</th><th scope="col">Location</th><th scope="col">Enrollment</th><th scope="col">Status</th><th scope="col" class="pe-th-right">Actions</th></tr></thead>
            <tbody id="classesTableBody"></tbody>
          </table>
        </div>
        <div class="pe-rec-list" id="clsCards"></div>
        <div class="pe-pager-bar" data-ngis-pag-skip>
          <div class="pe-pager-left">
            <label class="pe-pager-ctl" for="rowsPerPage"><span class="pe-lbl-long">Rows per page:</span><span class="pe-lbl-short">Rows:</span>
              <select id="rowsPerPage" class="pe-select"><option value="5" selected>5</option><option value="10">10</option><option value="25">25</option></select></label>
            <span id="pagerInfo" class="pe-pager-info"></span>
          </div>
          <div class="pe-pager-ctrls" id="clsPagerControls"></div>
        </div>
      </section>
    </div>
  </div>
''' + c_modals + '''
</main>
<script>
window.PAGE = { role: 'principal', active: 'classes' };
window.HERO_CONFIG = { role: 'principal', active: 'classes', showHeroBody: false, isDashboard: false, title: 'Classes & Cohorts', homeLink: 'principal.html', profileLink: 'principal-profile.html' };
</script>
''' + FOOT + '\n<script>' + CLASSES_JS + '\n</script>\n</body>\n</html>\n'

open(ROOT + r'\pages\principal\principal-classes.html', 'w', encoding='utf-8').write(classes_html)
print('classes written', len(classes_html))

# =========================================================================
# ACADEMIC DEPARTMENTS
# =========================================================================
d_body_old = open(ROOT + r'\scratch\principal-z4\principal-departments.html.body.html', encoding='utf-8').read()
d_modals = extract_div(d_body_old, 'facultyModal') + '\n' + extract_div(d_body_old, 'editDeptModal')

DEPTS_JS = r'''
window.PAGE = { role: 'principal', active: 'departments' };
window.HERO_CONFIG = { title: 'Academic Departments', role: 'principal', active: 'departments', showHeroBody: false, isDashboard: false, homeLink: 'principal.html', profileLink: 'principal-profile.html' };

let allDepartments = [];
let filteredList = [];
let viewMode = 'table';
let currentPage = 1;
let PAGE_SIZE = 5;
let deptGroup = 'all';

const sampleDepartments = [
  { id: "dept-mat", name: "Mathematics Department", code: "MATH", head: "Dr. Sarah Jenkins", room: "Room 301, Admin Bldg A", teachersCount: 26, studentsCount: 890, syllabusCompliance: 100, subjects: ["Advanced Math", "Calculus I", "Algebra II", "Statistics"], status: "active", email: "math.dept@ngis.edu.kh" },
  { id: "dept-sci", name: "Science Department", code: "SCI", head: "Dr. Pov Sophea", room: "Science Wing Lab 2", teachersCount: 24, studentsCount: 780, syllabusCompliance: 98, subjects: ["Physics & Lab", "Chemistry", "AP Biology", "Environmental Science"], status: "active", email: "science.dept@ngis.edu.kh" },
  { id: "dept-eng", name: "English Department", code: "ENG", head: "Ms. Rin Lina", room: "Building B, Suite 204", teachersCount: 28, studentsCount: 840, syllabusCompliance: 100, subjects: ["English Literature", "Academic Writing", "World Literature", "ESL Bridge"], status: "active", email: "english.dept@ngis.edu.kh" },
  { id: "dept-khm", name: "Khmer Studies Department", code: "KHM", head: "Mr. Chhem Sokha", room: "Main Hall, East Wing", teachersCount: 32, studentsCount: 920, syllabusCompliance: 100, subjects: ["Khmer Literature", "Cambodian History & Civics", "Khmer Composition", "National Ethics"], status: "active", email: "khmer.dept@ngis.edu.kh" },
  { id: "dept-chn", name: "Chinese Language Department", code: "CHN", head: "Ms. Li Wei", room: "Language Lab 105", teachersCount: 18, studentsCount: 610, syllabusCompliance: 96, subjects: ["Mandarin Chinese I-IV", "HSK 4-6 Preparation", "Business Chinese", "Chinese Culture"], status: "active", email: "chinese.dept@ngis.edu.kh" },
  { id: "dept-hum", name: "Humanities & Social Sciences", code: "HUM", head: "Mr. John Vance", room: "Building A, Room 412", teachersCount: 16, studentsCount: 540, syllabusCompliance: 97, subjects: ["Global Perspectives", "World History", "Economics & Business", "Human Geography"], status: "active", email: "humanities.dept@ngis.edu.kh" },
  { id: "dept-art", name: "Arts & Physical Education", code: "ART", head: "Coach Samreth Bora", room: "Campus Gymnasium Complex", teachersCount: 14, studentsCount: 900, syllabusCompliance: 100, subjects: ["Visual Arts & Design", "Music & Performance", "Physical Education", "Athletics & Swimming"], status: "active", email: "pe.arts.dept@ngis.edu.kh" }
];

function escD(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function deptIco(n) { return '<span class="pe-ico" data-ngis-icon="' + n + '" aria-hidden="true"></span>'; }
function hydrateD(el) { if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(el || document); }

function deptCategory(d) {
  const code = String(d.code || '').toUpperCase();
  if (['MATH', 'SCI'].includes(code)) return 'stem';
  if (['ENG', 'CHN'].includes(code)) return 'languages';
  return 'humanities';
}
function deptDetailUrl(d) { return 'principal-department-detail.html?id=' + encodeURIComponent(d.id); }

async function loadDepartments() {
  try {
    const res = await fetch('/api/departments');
    if (res.ok) { const json = await res.json(); allDepartments = (json && json.data && json.data.length) ? json.data : [...sampleDepartments]; }
    else allDepartments = [...sampleDepartments];
  } catch (e) { allDepartments = [...sampleDepartments]; }
  currentPage = 1;
  updateKpis();
  filterDepartments();
}

function updateKpis() {
  const zone = document.getElementById('kpiGrid');
  if (!zone) return;
  const total = allDepartments.length;
  const faculty = allDepartments.reduce((acc, d) => acc + Number(d.teachersCount || 0), 0);
  const students = allDepartments.reduce((acc, d) => acc + Number(d.studentsCount || 0), 0);
  const avgCompliance = total ? Math.round(allDepartments.reduce((acc, d) => acc + Number(d.syllabusCompliance || 0), 0) / total) : 100;
  const featured = allDepartments[0];
  const featuredHref = featured ? deptDetailUrl(featured) : 'principal-departments.html';
  zone.innerHTML =
    '<div class="pe-bento" style="grid-template-columns:repeat(12,minmax(0,1fr));">' +
      '<article class="pe-bento-req pe-bento-req--green" style="grid-column:span 4 / span 4;">' +
        '<div class="pe-bento-top"><span class="pe-tag-ok"><span class="pe-tag-dot"></span>Academic Units</span><span class="pe-bento-ic pe-bento-ic--green">' + deptIco('departments') + '</span></div>' +
        '<p class="pe-bento-sub">Active subject departments across both campuses</p>' +
        '<div class="pe-bento-foot"><div class="pe-bento-val"><span class="pe-bento-num pe-bento-num--green">' + total + '</span><span class="pe-bento-note">departments</span></div><a class="pe-link-arrow" href="' + escD(featuredHref) + '">Featured detail ' + deptIco('arrowRight') + '</a></div>' +
      '</article>' +
      '<article class="pe-bento-stat" style="grid-column:span 4 / span 4; display:flex; flex-direction:column; justify-content:space-between;">' +
        '<div class="pe-bento-top"><span class="pe-bento-label">Teachers</span><span class="pe-bento-ic pe-bento-ic--green pe-bento-ic--sm">' + deptIco('users') + '</span></div>' +
        '<div class="pe-bento-val" style="margin-top:12px;"><span class="pe-bento-num">' + faculty.toLocaleString() + '</span><span class="pe-bento-note">Faculty assigned</span></div>' +
        '<div class="pe-bar" style="margin-top:10px;"><span style="width:' + avgCompliance + '%"></span></div>' +
      '</article>' +
      '<article class="pe-bento-stat" style="grid-column:span 4 / span 4; display:flex; flex-direction:column; justify-content:space-between;">' +
        '<div class="pe-bento-top"><span class="pe-bento-label">Students</span><span class="pe-bento-ic pe-bento-ic--green pe-bento-ic--sm">' + deptIco('teachers') + '</span></div>' +
        '<div class="pe-bento-val" style="margin-top:12px;"><span class="pe-bento-num">' + students.toLocaleString() + '</span><span class="pe-bento-note">Course enrollments</span></div>' +
        '<div class="pe-bar" style="margin-top:10px;"><span style="width:' + avgCompliance + '%"></span></div>' +
      '</article>' +
    '</div>' +
    '<div class="pe-mob-summary">' +
      '<div class="pe-mob-enroll">' +
        '<div class="pe-mob-enroll-top"><div><span class="pe-mob-eyebrow">ACADEMIC UNITS</span><div class="pe-mob-num-row"><strong class="pe-mob-num">' + total + '</strong><span class="pe-mob-num-note">active departments</span></div></div><span class="pe-bento-ic pe-bento-ic--green">' + deptIco('departments') + '</span></div>' +
        '<div style="display:flex;justify-content:space-between;gap:12px;padding-top:10px;margin-top:12px;border-top:1px solid var(--pe-border-soft);font-size:13px;color:var(--pe-variant);"><span><b style="color:var(--pe-ink);font-variant-numeric:tabular-nums;">' + faculty.toLocaleString() + '</b> teachers</span><span><b style="color:var(--pe-ink);font-variant-numeric:tabular-nums;">' + students.toLocaleString() + '</b> enrollments</span></div>' +
      '</div>' +
    '</div>';
  // override span-4 rules under 1024 via inline media safety in CSS below
  hydrateD(zone);
}

const DEPT_GROUPS = [['all', 'All'], ['stem', 'STEM'], ['languages', 'Languages'], ['humanities', 'Humanities & Arts']];
function renderDeptGroupPills() {
  const box = document.getElementById('deptGroupPills');
  if (!box) return;
  box.innerHTML = DEPT_GROUPS.map(g => '<button type="button" class="pe-pill-btn' + (deptGroup === g[0] ? ' is-active' : '') + '" data-g="' + g[0] + '" aria-pressed="' + (deptGroup === g[0]) + '">' + g[1] + '</button>').join('');
}

function filterDepartments() {
  const query = (document.getElementById('deptSearchInput').value || '').trim().toLowerCase();
  const status = document.getElementById('statusFilter').value;
  const complianceMin = document.getElementById('complianceFilter').value;
  document.getElementById('clearDeptSearch').classList.toggle('hidden', !query);
  filteredList = allDepartments.filter(d => {
    const matchesQuery = !query || (d.name && d.name.toLowerCase().includes(query)) || (d.head && d.head.toLowerCase().includes(query)) || (d.code && d.code.toLowerCase().includes(query)) || (d.room && d.room.toLowerCase().includes(query)) || (d.subjects && d.subjects.some(s => s.toLowerCase().includes(query)));
    const matchesStatus = status === 'all' || d.status === status;
    let matchesCompliance = true;
    if (complianceMin === '100') matchesCompliance = (d.syllabusCompliance || 0) >= 100;
    else if (complianceMin === '95') matchesCompliance = (d.syllabusCompliance || 0) >= 95;
    else if (complianceMin === '90') matchesCompliance = (d.syllabusCompliance || 0) < 95;
    const matchesGroup = deptGroup === 'all' || deptCategory(d) === deptGroup;
    return matchesQuery && matchesStatus && matchesCompliance && matchesGroup;
  });
  currentPage = 1;
  renderDepartments(filteredList);
}

function resetFilters() {
  document.getElementById('deptSearchInput').value = '';
  document.getElementById('statusFilter').value = 'all';
  document.getElementById('complianceFilter').value = 'all';
  deptGroup = 'all';
  document.getElementById('clearDeptSearch').classList.add('hidden');
  filterDepartments();
}

function renderDepartments(list) {
  filteredList = list || [];
  const badgeText = document.getElementById('deptFilterCount');
  if (badgeText) badgeText.textContent = filteredList.length + ' departments';
  renderDeptGroupPills();
  renderTable(filteredList);
}
function renderGrid(list) { renderTable(list); }
function setViewMode() { viewMode = 'table'; renderDepartments(filteredList); }
function gotoPage(p) { currentPage = p; renderTable(filteredList); }

function deptActions(d) {
  return '<div class="pe-actions">' +
    '<a class="pe-act-btn" href="' + escD(deptDetailUrl(d)) + '" aria-label="View ' + escD(d.name) + ' workspace" title="Open Department">' + deptIco('view') + '</a>' +
    '<button type="button" class="pe-act-btn" onclick="event.stopPropagation(); openDeptRowMenu(\'' + escD(d.id) + '\', this)" aria-label="More options for ' + escD(d.name) + '" title="More actions">' + deptIco('more') + '</button>' +
  '</div>';
}

function openDeptRowMenu(id, triggerBtn) {
  const d = allDepartments.find(x => String(x.id) === String(id));
  if (!d || !window.NGIS_MENU) { if (d) openEditDepartmentModal(id); return; }
  window.NGIS_MENU.open({
    trigger: triggerBtn,
    title: d.name + ' Actions',
    items: [
      { value: 'workspace', label: 'Open Department Workspace', icon: 'view', onClick: () => { window.location.href = deptDetailUrl(d); } },
      { value: 'courses', label: 'Courses & Faculty', icon: 'book', onClick: () => viewDepartmentFaculty(d.id) },
      { value: 'edit', label: 'Edit Department', icon: 'edit', onClick: () => openEditDepartmentModal(d.id) }
    ]
  });
}

function renderTable(list) {
  const tbody = document.getElementById('departmentsTableBody');
  const cards = document.getElementById('deptCards');
  const pages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
  if (currentPage > pages) currentPage = pages;
  const start = (currentPage - 1) * PAGE_SIZE;
  const pageRows = list.slice(start, start + PAGE_SIZE);

  if (!pageRows.length) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:var(--pe-variant);">No departments match your current search or filter. <button type="button" class="pe-link-arrow" onclick="resetFilters()">Reset filters</button></td></tr>';
    cards.innerHTML = '<div class="pe-rec" style="text-align:center;color:var(--pe-variant);">No departments match your current search or filter.</div>';
  } else {
    tbody.innerHTML = pageRows.map(d => {
      const isAct = String(d.status || 'active').toLowerCase() === 'active';
      return '<tr id="dept-row-' + escD(d.id) + '">' +
        '<td><a class="pe-name-btn" style="text-decoration:none;" href="' + escD(deptDetailUrl(d)) + '">' + escD(d.name) + '</a><span class="pe-cell-sub">' + escD(d.code || 'DEPT') + ' · ' + (isAct ? 'Active' : 'Under Review') + '</span></td>' +
        '<td><span style="display:block;">' + escD(d.head || 'Assigned Lead') + '</span><span class="pe-cell-sub" style="display:block;margin-top:2px;">' + escD(d.email || '') + '</span></td>' +
        '<td><span style="font-weight:400;">' + escD(d.room || 'Admin Bldg') + '</span></td>' +
        '<td><span style="font-variant-numeric:tabular-nums;font-size:13.5px;">' + Number(d.teachersCount || 0) + ' teachers · ' + Number(d.studentsCount || 0).toLocaleString() + ' students</span></td>' +
        '<td class="pe-td-actions">' + deptActions(d) + '</td></tr>';
    }).join('');
    cards.innerHTML = pageRows.map(d => {
      return '<div class="pe-rec" data-id="' + escD(d.id) + '">' +
        '<div class="pe-rec-top"><div class="pe-rec-copy"><a class="pe-name-btn" style="text-decoration:none;" href="' + escD(deptDetailUrl(d)) + '">' + escD(d.name + (d.code ? ' (' + d.code + ')' : '')) + '</a><div class="pe-cell-sub">Head: ' + escD(d.head || 'Assigned Lead') + ' · ' + escD(d.room || '') + '</div></div></div>' +
        '<div class="pe-rec-foot"><span class="pe-rec-meta pe-rec-meta--plain">' + Number(d.teachersCount || 0) + ' teachers · ' + Number(d.studentsCount || 0).toLocaleString() + ' students</span>' + deptActions(d) + '</div></div>';
    }).join('');
  }
  hydrateD(tbody); hydrateD(cards);
  renderPager(list.length, pages, start, pageRows.length);
}

function renderPager(total, pages, start, shown) {
  const info = document.getElementById('pagerInfo');
  const sTxt = total ? start + 1 : 0, eTxt = total ? start + shown : 0;
  info.innerHTML = '<span class="pe-info-long">Showing ' + sTxt + '–' + eTxt + ' of ' + total + '</span><span class="pe-info-short">' + sTxt + '–' + eTxt + ' of ' + total + '</span>';
  let nums = '';
  for (let p = 1; p <= pages; p++) {
    nums += '<button type="button" class="pe-pg-btn' + (p === currentPage ? ' is-active' : '') + '" data-ngis-label-keep ' + (p === currentPage ? 'aria-current="page"' : 'onclick="gotoPage(' + p + ')"') + '>' + p + '</button>';
  }
  document.getElementById('deptPagerControls').innerHTML =
    '<button type="button" class="pe-pg-btn" data-ngis-label-keep ' + (currentPage <= 1 ? 'disabled' : 'onclick="gotoPage(' + (currentPage - 1) + ')"') + '>Prev</button>' + nums +
    '<button type="button" class="pe-pg-btn" data-ngis-label-keep ' + (currentPage >= pages ? 'disabled' : 'onclick="gotoPage(' + (currentPage + 1) + ')"') + '>Next</button>';
}

function exportDepartmentsCSV() {
  const headers = ['Department', 'Code', 'Head of Department', 'Location', 'Teachers', 'Students', 'Syllabus Compliance %', 'Status', 'Subjects'];
  const esc = (v) => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
  const rows = filteredList.map(d => [d.name, d.code, d.head, d.room, d.teachersCount, d.studentsCount, d.syllabusCompliance, d.status, (d.subjects || []).join('; ')].map(esc).join(','));
  const csv = [headers.map(esc).join(','), ...rows].join('\r\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'ngis-academic-departments.csv';
  document.body.appendChild(a); a.click(); a.remove();
  toast('Department list exported to CSV');
}

function toast(msg, kind) {
  if (!(window.NGISUI && window.NGISUI.toast)) { if (window.console) console.warn('toast:', msg); return null; }
  let t = 'success';
  if (kind === true || kind === 'error' || kind === 'danger') t = 'error';
  else if (kind === 'warning' || kind === 'warn') t = 'warning';
  return window.NGISUI.toast.show(t, String(msg));
}

function viewDepartmentFaculty(id) {
  const dept = allDepartments.find(d => d.id === id);
  if (!dept) return;
  document.getElementById('facultyModalTitle').textContent = dept.name;
  document.getElementById('fmDeptCode').textContent = dept.code || 'DEPT';
  document.getElementById('fmDeptHead').textContent = dept.head || 'Assigned Lead';
  document.getElementById('fmDeptRoom').textContent = dept.room || 'Admin Bldg';
  document.getElementById('fmDeptCompliance').textContent = `${dept.syllabusCompliance || 95}% Verified`;
  const subjectsList = document.getElementById('fmSubjectsList');
  subjectsList.innerHTML = (dept.subjects || []).map(s => `<span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-50 text-[#176B45] border border-emerald-200/80 text-xs font-medium">${escD(s)}</span>`).join('');
  document.getElementById('fmCurriculumText').textContent = dept.curriculum || 'Standardized under Cambridge Assessment International Education and Cambodia MoEYS frameworks.';
  document.getElementById('fmStatsSummary').textContent = `${dept.teachersCount || 0} Teachers · ${Number(dept.studentsCount || 0).toLocaleString()} Enrolled Students`;
  document.getElementById('facultyModal').classList.remove('hidden');
}
function closeFacultyModal() { document.getElementById('facultyModal').classList.add('hidden'); }

function openEditDepartmentModal(id) {
  const dept = allDepartments.find(d => d.id === id);
  if (!dept) return;
  document.getElementById('editDeptModalTitle').textContent = `Edit ${dept.name}`;
  document.getElementById('editDeptId').value = dept.id;
  document.getElementById('editDeptName').value = dept.name || '';
  document.getElementById('editDeptCode').value = dept.code || '';
  document.getElementById('editDeptStatus').value = dept.status || 'active';
  document.getElementById('editDeptHead').value = dept.head || '';
  document.getElementById('editDeptRoom').value = dept.room || '';
  document.getElementById('editDeptCompliance').value = dept.syllabusCompliance != null ? dept.syllabusCompliance : 95;
  document.getElementById('editDeptEmail').value = dept.email || 'dept@ngis.edu.kh';
  document.getElementById('editDeptSubjects').value = (dept.subjects || []).join(', ');
  document.getElementById('editDeptModal').classList.remove('hidden');
}
function openAddDepartmentModal() {
  document.getElementById('editDeptModalTitle').textContent = 'Add New Department';
  document.getElementById('editDeptId').value = `dept-new-${Date.now()}`;
  document.getElementById('editDeptName').value = '';
  document.getElementById('editDeptCode').value = '';
  document.getElementById('editDeptStatus').value = 'active';
  document.getElementById('editDeptHead').value = '';
  document.getElementById('editDeptRoom').value = '';
  document.getElementById('editDeptCompliance').value = 100;
  document.getElementById('editDeptEmail').value = '';
  document.getElementById('editDeptSubjects').value = '';
  document.getElementById('editDeptModal').classList.remove('hidden');
}
function closeEditModal() { document.getElementById('editDeptModal').classList.add('hidden'); }

async function saveDepartmentChanges() {
  const id = document.getElementById('editDeptId').value;
  const name = document.getElementById('editDeptName').value.trim();
  if (!name) { toast('Department name is required', 'warning'); return; }
  const subjects = document.getElementById('editDeptSubjects').value.split(',').map(s => s.trim()).filter(Boolean);
  const payload = {
    name: name,
    code: document.getElementById('editDeptCode').value.trim().toUpperCase(),
    status: document.getElementById('editDeptStatus').value,
    head: document.getElementById('editDeptHead').value.trim(),
    room: document.getElementById('editDeptRoom').value.trim(),
    syllabusCompliance: parseInt(document.getElementById('editDeptCompliance').value, 10) || 0,
    email: document.getElementById('editDeptEmail').value.trim(),
    subjects: subjects
  };
  try {
    const isNew = id.startsWith('dept-new-');
    const res = await fetch(`/api/departments${isNew ? '' : '/' + encodeURIComponent(id)}`, {
      method: isNew ? 'POST' : 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error('Could not save department');
    closeEditModal();
    toast(isNew ? 'Department created' : 'Department details updated');
    loadDepartments();
  } catch (err) { toast('Could not save department', 'error'); }
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') { closeEditModal(); closeFacultyModal(); }
});

document.addEventListener('DOMContentLoaded', function () {
  document.getElementById('deptSearchInput').addEventListener('input', filterDepartments);
  document.getElementById('statusFilter').addEventListener('change', filterDepartments);
  document.getElementById('complianceFilter').addEventListener('change', filterDepartments);
  document.getElementById('clearDeptSearch').addEventListener('click', function () {
    document.getElementById('deptSearchInput').value = '';
    document.getElementById('clearDeptSearch').classList.add('hidden');
    filterDepartments();
  });
  document.getElementById('deptGroupPills').addEventListener('click', function (e) {
    const b = e.target.closest('[data-g]');
    if (!b) return;
    deptGroup = b.getAttribute('data-g');
    filterDepartments();
  });
  document.getElementById('rowsPerPage').addEventListener('change', e => { PAGE_SIZE = parseInt(e.target.value, 10) || 5; currentPage = 1; renderDepartments(filteredList); });
  document.getElementById('btnRefresh').addEventListener('click', loadDepartments);
  document.getElementById('btnExport').addEventListener('click', exportDepartmentsCSV);
  loadDepartments();
});
'''

# departments bento span-4 responsive handling
DEPT_RESP_CSS = '''<style>
@media (max-width: 1023px) and (min-width: 768px) {
  body[data-role="principal"] #kpiGrid .pe-bento > article { grid-column: span 6 / span 6 !important; }
  body[data-role="principal"] #kpiGrid .pe-bento > article:first-child { grid-column: span 12 / span 12 !important; }
}
@media (max-width: 767px) {
  body[data-role="principal"] #kpiGrid .pe-bento > article { grid-column: auto !important; }
  body[data-role="principal"] .pe-toolbar > .pe-search { flex: 0 0 auto !important; }
}
</style>'''

departments_html = head('Academic Departments').replace('</head>', DEPT_RESP_CSS + '\n</head>') + '''
<body data-role="principal" data-portal="principal" data-page="departments">
<main class="main pe-main">
  <header id="heroBanner" role="banner"></header>
  <div class="pe-canvas">
    <section class="pe-page-head" aria-labelledby="peDeptsTitle">
      <div class="pe-page-title"><h1 class="pe-h1" id="peDeptsTitle">Departments</h1></div>
      <div class="pe-page-actions">
        <button type="button" class="pe-btn pe-btn--secondary pe-btn--icon" id="btnRefresh" title="Refresh departments" aria-label="Refresh departments"><span data-ngis-icon="refresh" aria-hidden="true"></span></button>
        <button type="button" class="pe-btn pe-btn--secondary pe-btn--icon" id="btnExport" title="Export CSV" aria-label="Export departments as CSV"><span data-ngis-icon="download" aria-hidden="true"></span></button>
        <button type="button" class="pe-btn" onclick="openAddDepartmentModal()"><span data-ngis-icon="add" aria-hidden="true"></span><span class="pe-lbl-long">Add Department</span><span class="pe-lbl-short">Add</span></button>
      </div>
    </section>

    <div class="pe-stack">
      <section class="pe-kpi-zone" aria-label="Department summary"><div id="kpiGrid"></div></section>
      <section class="pe-panel pe-dir-panel" aria-label="Departments directory">
        <div class="pe-toolbar">
          <div class="pe-pills" id="deptGroupPills" role="group" aria-label="Filter by division"></div>
          <div class="pe-search">
            <span class="pe-search-ico" aria-hidden="true" data-ngis-icon="search"></span>
            <input id="deptSearchInput" type="search" autocomplete="off" placeholder="Search department, code, head, or location..." aria-label="Search department, code, head, or location">
            <button type="button" class="pe-search-clear hidden" id="clearDeptSearch" aria-label="Clear search"><span data-ngis-icon="close" aria-hidden="true"></span></button>
          </div>
          <div class="pe-toolbar-right"><span class="pe-toolbar-count" id="deptFilterCount">7 departments</span></div>
        </div>
        <div class="pe-tbl-wrap">
          <table class="pe-table">
            <thead><tr><th scope="col">Department</th><th scope="col">Head of Department</th><th scope="col">Location</th><th scope="col">Teachers &amp; Students</th><th scope="col" class="pe-th-right">Actions</th></tr></thead>
            <tbody id="departmentsTableBody"></tbody>
          </table>
        </div>
        <div class="pe-rec-list" id="deptCards"></div>
        <div id="departmentsTableWrap" class="hidden" aria-hidden="true"></div>
        <div id="departmentsGrid" class="hidden" aria-hidden="true"></div>
        <select id="statusFilter" class="hidden" aria-hidden="true" tabindex="-1"><option value="all" selected>All Statuses</option><option value="active">Active</option><option value="review">Under Review</option></select>
        <div class="pe-pager-bar" data-ngis-pag-skip>
          <div class="pe-pager-left">
            <label class="pe-pager-ctl" for="rowsPerPage"><span class="pe-lbl-long">Rows per page:</span><span class="pe-lbl-short">Rows:</span>
              <select id="rowsPerPage" class="pe-select"><option value="5" selected>5</option><option value="10">10</option><option value="25">25</option></select></label>
            <label class="pe-pager-ctl" for="complianceFilter" style="display:none;"><select id="complianceFilter" class="pe-select" aria-label="Filter by curriculum completion"><option value="all">Completion: All</option><option value="100">100%</option><option value="95">≥95%</option><option value="90">&lt;95%</option></select></label>
            <span id="pagerInfo" class="pe-pager-info"></span>
          </div>
          <div class="pe-pager-ctrls" id="deptPagerControls"></div>
        </div>
      </section>
    </div>
  </div>
''' + d_modals + '''
</main>
<script src="../../assets/js/hero.js"></script>
<script src="../../assets/js/layout.js"></script>
<script>''' + DEPTS_JS + '''</script>
</body>
</html>
'''

open(ROOT + r'\pages\principal\principal-departments.html', 'w', encoding='utf-8').write(departments_html)
print('departments written', len(departments_html))
