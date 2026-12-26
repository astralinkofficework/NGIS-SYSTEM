
window.PAGE = { role: "principal", active: "departments" };
window.HERO_CONFIG = {
  title: "Academic Departments",
  subtitle: "Manage academic departments, teacher assignments, and course curriculum.",
  role: "principal",
  showHeroBody: false,
  isDashboard: false,
  breadcrumb: [
    { label: "Dashboard", href: "principal.html" },
    { label: "Departments", href: "#", current: true }
  ]
};

let allDepartments = [];
let filteredList = [];
let viewMode = 'table';
let currentPage = 1;
const PAGE_SIZE = 8;

const sampleDepartments = [
  { id: "dept-mat", name: "Mathematics Department", code: "MATH", head: "Dr. Sarah Jenkins", room: "Room 301, Admin Bldg A", teachersCount: 26, studentsCount: 890, syllabusCompliance: 100, subjects: ["Advanced Math", "Calculus I", "Algebra II", "Statistics"], status: "active", email: "math.dept@ngis.edu.kh" },
  { id: "dept-sci", name: "Science Department", code: "SCI", head: "Dr. Pov Sophea", room: "Science Wing Lab 2", teachersCount: 24, studentsCount: 780, syllabusCompliance: 98, subjects: ["Physics & Lab", "Chemistry", "AP Biology", "Environmental Science"], status: "active", email: "science.dept@ngis.edu.kh" },
  { id: "dept-eng", name: "English Department", code: "ENG", head: "Ms. Rin Lina", room: "Building B, Suite 204", teachersCount: 28, studentsCount: 840, syllabusCompliance: 100, subjects: ["English Literature", "Academic Writing", "World Literature", "ESL Bridge"], status: "active", email: "english.dept@ngis.edu.kh" },
  { id: "dept-khm", name: "Khmer Studies Department", code: "KHM", head: "Mr. Chhem Sokha", room: "Main Hall, East Wing", teachersCount: 32, studentsCount: 920, syllabusCompliance: 100, subjects: ["Khmer Literature", "Cambodian History & Civics", "Khmer Composition", "National Ethics"], status: "active", email: "khmer.dept@ngis.edu.kh" },
  { id: "dept-chn", name: "Chinese Language Department", code: "CHN", head: "Ms. Li Wei", room: "Language Lab 105", teachersCount: 18, studentsCount: 610, syllabusCompliance: 96, subjects: ["Mandarin Chinese I-IV", "HSK 4-6 Preparation", "Business Chinese", "Chinese Culture"], status: "active", email: "chinese.dept@ngis.edu.kh" },
  { id: "dept-hum", name: "Humanities & Social Sciences", code: "HUM", head: "Mr. John Vance", room: "Building A, Room 412", teachersCount: 16, studentsCount: 540, syllabusCompliance: 97, subjects: ["Global Perspectives", "World History", "Economics & Business", "Human Geography"], status: "active", email: "humanities.dept@ngis.edu.kh" },
  { id: "dept-art", name: "Arts & Physical Education", code: "ART", head: "Coach Samreth Bora", room: "Campus Gymnasium Complex", teachersCount: 14, studentsCount: 900, syllabusCompliance: 100, subjects: ["Visual Arts & Design", "Music & Performance", "Physical Education", "Athletics & Swimming"], status: "active", email: "pe.arts.dept@ngis.edu.kh" }
];

async function loadDepartments() {
  try {
    const res = await fetch('/api/departments');
    if (res.ok) {
      const json = await res.json();
      allDepartments = (json && json.data && json.data.length) ? json.data : [...sampleDepartments];
    } else {
      allDepartments = [...sampleDepartments];
    }
  } catch(e) {
    allDepartments = [...sampleDepartments];
  }
  currentPage = 1;
  filterDepartments();
  updateKpis();
}

function updateKpis() {
  const total = allDepartments.length;
  document.getElementById("kpiTotalDepts").textContent = total;
  const faculty = allDepartments.reduce((acc, d) => acc + (d.teachersCount || 0), 0);
  document.getElementById("kpiTotalFaculty").textContent = faculty;
  const avgCompliance = total ? (allDepartments.reduce((acc, d) => acc + (d.syllabusCompliance || 0), 0) / total).toFixed(1) : "98.7";
  document.getElementById("kpiCompliance").textContent = `${avgCompliance}%`;
  const compBar = document.getElementById("complianceBar");
  if (compBar) compBar.style.width = `${avgCompliance}%`;
  const subjectsCount = allDepartments.reduce((acc, d) => acc + (d.subjects ? d.subjects.length : 0), 0);
  document.getElementById("kpiTotalSubjects").innerHTML = `${subjectsCount}<span class="text-lg font-normal text-slate-400"> courses</span>`;
  const mb = document.getElementById("mobileDeptBadge");
  if (mb) mb.textContent = total + " Departments";
}

function renderDepartments(list) {
  filteredList = list;
  const wrap = document.getElementById("departmentsTableWrap");
  const grid = document.getElementById("departmentsGrid");
  const badgeText = document.getElementById("deptFilterCount");
  if (badgeText) badgeText.textContent = `${list.length} departments`;

  if (viewMode === "table") {
    wrap.classList.remove("hidden");
    grid.classList.add("hidden");
    renderTable(list);
  } else {
    wrap.classList.add("hidden");
    grid.classList.remove("hidden");
    renderGrid(list);
  }
}

function renderGrid(list) {
  const container = document.getElementById("departmentsGrid");
  if (!list.length) {
    container.innerHTML = `<div class="col-span-full"><div class="p-12 text-center text-slate-500 font-medium">No departments match your current search or filter criteria.</div></div>`;
    return;
  }
  container.innerHTML = list.map(d => {
    const compliance = d.syllabusCompliance || 95;
    const subjects = d.subjects || [];
    const met = compliance >= 95;
    return `
      <div class="bg-white border border-[#E1E9E3] rounded-xl p-5 shadow-xs flex flex-col justify-between h-full">
        <div>
          <div class="flex items-start justify-between gap-3 mb-3">
            <div class="flex items-center gap-2">
              <span class="text-xs font-medium text-slate-500 tracking-wide">${d.code || 'DEPT'}</span>
              <span class="text-xs px-2.5 py-0.5 rounded-full font-medium ${d.status === 'active' ? 'bg-[#E8F3ED] text-[#204F3A] border border-[#c4dece]' : 'bg-rose-50 text-rose-700 border border-rose-200'}">${d.status === 'active' ? 'Active' : 'Under Review'}</span>
            </div>
            <div class="text-right">
              <span class="text-[10px] text-slate-400 uppercase font-medium block">Room</span>
              <span class="text-xs font-medium text-slate-800">${d.room || 'Admin Bldg'}</span>
            </div>
          </div>
          <h2 class="text-base font-medium text-slate-900 mb-1" style="font-family: 'Manrope', sans-serif;">${d.name}</h2>
          <div class="text-xs text-slate-500 mb-4">Head: <span class="text-slate-800 font-medium">${d.head || 'Assigned Lead'}</span></div>
          
          <div class="grid grid-cols-3 gap-2 p-3 rounded-xl bg-slate-50 border border-slate-100 mb-4 text-center">
            <div><div class="text-[10px] text-slate-400 uppercase font-medium">Teachers</div><div class="text-sm font-medium text-slate-900 mt-0.5">${d.teachersCount || 0}</div></div>
            <div><div class="text-[10px] text-slate-400 uppercase font-medium">Students</div><div class="text-sm font-medium text-slate-900 mt-0.5">${d.studentsCount || 0}</div></div>
            <div><div class="text-[10px] text-slate-400 uppercase font-medium">Progress</div><div class="text-sm font-medium ${met ? 'text-emerald-700' : 'text-rose-700'} mt-0.5">${compliance}%</div></div>
          </div>

          <div class="mb-4">
            <div class="flex justify-between text-xs text-slate-500 mb-1.5">
              <span class="font-normal">Curriculum Completed</span>
              <span class="font-medium text-slate-800">${compliance}%</span>
            </div>
            <div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">
              <div class="h-full ${met ? 'bg-[#176B45]' : 'bg-rose-500'} rounded-full transition-all duration-500" style="width: ${compliance}%"></div>
            </div>
          </div>

          <div class="mb-4">
            <div class="text-[11px] uppercase tracking-wider text-slate-400 font-medium mb-1.5">Core Courses</div>
            <div class="flex flex-wrap gap-1.5">
              ${subjects.slice(0, 3).map(s => `<span class="text-[11px] px-2 py-0.5 bg-slate-50 border border-slate-200/80 rounded text-slate-700">${s}</span>`).join("")}
              ${subjects.length > 3 ? `<span class="text-[11px] px-2 py-0.5 bg-slate-100 rounded text-slate-500">+${subjects.length - 3} more</span>` : ''}
            </div>
          </div>
        </div>

        <div class="flex items-center gap-2 pt-4 border-t border-slate-100 mt-2">
          <button type="button" class="flex-1 px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 border border-slate-200/70 rounded-lg transition-colors cursor-pointer min-h-[32px] flex items-center justify-center gap-1.5" onclick="viewDepartmentFaculty('${d.id}')">
            <span data-ngis-icon="book" class="text-[16px]"></span><span>View Courses</span>
          </button>
          <button type="button" class="px-3 py-1.5 text-xs font-medium text-slate-700 bg-slate-100 border border-slate-200/70 rounded-lg transition-colors cursor-pointer min-h-[32px] flex items-center justify-center gap-1.5" onclick="openEditDepartmentModal('${d.id}')">
            <span data-ngis-icon="edit" class="text-[16px]"></span><span>Edit Department</span>
          </button>
        </div>
      </div>
    `;
  }).join("");
}

function renderTable(list) {
  const tbody = document.getElementById("departmentsTableBody");
  const pages = Math.max(1, Math.ceil(list.length / PAGE_SIZE));
  if (currentPage > pages) currentPage = pages;
  const start = (currentPage - 1) * PAGE_SIZE;
  const pageRows = list.slice(start, start + PAGE_SIZE);

  if (!pageRows.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="p-8 text-center text-slate-400 text-xs">No departments match your current search or filter criteria.<button type="button" onclick="resetFilters()" class="text-[#176B45] cursor-pointer ml-2 font-medium">Reset Filters</button></td></tr>`;
  } else {
    tbody.innerHTML = pageRows.map(d => {
      const compliance = d.syllabusCompliance || 95;
      const subjects = d.subjects || [];
      const met = compliance >= 95;
      return `
      <tr class="transition-colors group" id="dept-row-${d.id}">
        <td class="py-3.5 px-4 align-middle">
          <div class="flex items-center gap-2.5">
            <div class="ngis-icon-slot w-8 h-8 flex items-center justify-center shrink-0">
              <span class="material-symbols-outlined text-[18px]">account_balance</span>
            </div>
            <div>
              <div class="font-medium text-sm text-slate-900 leading-tight">${d.name}</div>
              <div class="text-[11px] text-slate-400 mt-0.5">${d.code || 'DEPT'} · ${d.status === 'active' ? 'Active' : 'Under Review'}</div>
            </div>
          </div>
        </td>
        <td class="py-3.5 px-4 align-middle">
          <div class="font-medium text-slate-900 leading-tight">${d.head || 'Assigned Lead'}</div>
          <div class="text-[11px] text-slate-400">${d.email || 'lead@ngis.edu.kh'}</div>
        </td>
        <td class="py-3.5 px-4 align-middle">
          <span class="font-medium text-slate-800">${d.room || 'Admin Bldg'}</span>
          <span class="text-slate-400 text-[11px] block">Main Campus</span>
        </td>
        <td class="py-3.5 px-4 text-center align-middle">
          <span class="font-medium text-slate-900">${d.teachersCount || 0}</span>
          <span class="text-[11px] text-slate-400 block">teachers</span>
        </td>
        <td class="py-3.5 px-4 text-center align-middle">
          <span class="font-medium text-slate-900">${(d.studentsCount || 0).toLocaleString()}</span>
          <span class="text-[11px] text-slate-400 block">enrolled</span>
        </td>
        <td class="py-3.5 px-4 align-middle">
          <div class="flex items-center justify-between text-xs mb-1">
            <span class="font-medium ${met ? 'text-emerald-700' : 'text-rose-700'}">${compliance}%</span>
            <span class="text-[11px] text-slate-400">${met ? 'Target Met' : 'Below 95%'}</span>
          </div>
          <div class="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden">
            <div class="h-full ${met ? 'bg-[#176B45]' : 'bg-rose-500'} rounded-full transition-all duration-500" style="width: ${compliance}%"></div>
          </div>
        </td>
        <td class="py-3.5 px-4 max-w-[200px] text-slate-600 text-xs align-middle truncate">
          <span>${subjects.slice(0, 3).join(', ')}${subjects.length > 3 ? ' +' + (subjects.length - 3) + ' more' : ''}</span>
        </td>
        <td class="py-3.5 pr-4 pl-4 text-right align-middle table-actions">
          <div class="action-group">
            <button type="button" onclick="viewDepartmentFaculty('${d.id}')" class="action-icon-btn" aria-label="View Courses &amp; Teachers">
              <span data-ngis-icon="book"></span>
            </button>
            <button type="button" onclick="openEditDepartmentModal('${d.id}')" class="action-icon-btn primary" aria-label="Edit Department">
              <span data-ngis-icon="edit"></span>
            </button>
          </div>
        </td>
      </tr>
    `;
    }).join("");
  }
  if (window.NGIS && window.NGIS.hydrate) window.NGIS.hydrate(tbody);
  renderPager(list.length, pages, start, pageRows.length);
}

function renderPager(total, pages, start, shown) {
  const info = document.getElementById("deptPagerInfo");
  info.innerHTML = total
    ? `Showing <span class="font-medium text-slate-800">${start + 1}</span> to <span class="font-medium text-slate-800">${start + shown}</span> of <span class="font-medium text-slate-800">${total}</span> active departments`
    : "No departments to display";
  const ctrl = document.getElementById("deptPagerControls");
  const prevDis = currentPage <= 1;
  const nextDis = currentPage >= pages;
  const navCls = (dis) => dis
    ? "px-3 py-1.5 rounded-lg border border-slate-200 text-slate-400 text-xs font-medium cursor-not-allowed disabled:opacity-40"
    : "px-3 py-1.5 rounded-lg border border-slate-200 bg-white text-slate-700 text-xs font-medium   transition-all cursor-pointer";
  
  let nums = "";
  for (let p = 1; p <= pages; p++) {
    nums += p === currentPage
      ? `<button type="button" aria-current="page" class="w-8 h-8 rounded-lg font-medium text-sm flex items-center justify-center transition-all cursor-pointer bg-[#176B45] text-white">${p}</button>`
      : `<button type="button" onclick="gotoPage(${p})" class="w-8 h-8 rounded-lg font-medium text-sm flex items-center justify-center transition-all cursor-pointer bg-white border border-[#E1E9E3] text-slate-700">${p}</button>`;
  }
  ctrl.innerHTML = `<button type="button" class="${navCls(prevDis)}" ${prevDis ? 'disabled' : `onclick="gotoPage(${currentPage - 1})"`}><span data-ngis-icon="chevronLeft" class="text-[16px] text-slate-400"></span><span class="hidden sm:inline">Previous</span></button>${nums}<button type="button" class="${navCls(nextDis)}" ${nextDis ? 'disabled' : `onclick="gotoPage(${currentPage + 1})"`}><span class="hidden sm:inline">Next Page</span><span data-ngis-icon="chevronRight" class="text-[16px] text-slate-400"></span></button>`;
}

function gotoPage(p) { currentPage = p; renderDepartments(filteredList); }

function setViewMode(mode) {
  viewMode = mode;
  currentPage = 1;
  const bg = document.getElementById("btnViewGrid");
  const bt = document.getElementById("btnViewTable");
  const base = "px-2.5 py-1.5 text-xs font-medium rounded-md flex items-center gap-1 transition-all cursor-pointer min-h-[34px] ";
  const active = "text-[#176B45] bg-white shadow-2xs";
  const idle = "text-slate-600 ";
  if (bg && bt) {
    bg.className = base + (mode === "grid" ? active : idle);
    bt.className = base + (mode === "table" ? active : idle);
    bg.setAttribute("aria-pressed", String(mode === "grid"));
    bt.setAttribute("aria-pressed", String(mode === "table"));
  }
  renderDepartments(filteredList);
}

function exportDepartmentsCSV() {
  const headers = ["Department", "Code", "Head of Department", "Location", "Teachers", "Students", "Syllabus Compliance %", "Status", "Subjects"];
  const esc = (v) => '"' + String(v == null ? "" : v).replace(/"/g, '""') + '"';
  const rows = filteredList.map(d => [d.name, d.code, d.head, d.room, d.teachersCount, d.studentsCount, d.syllabusCompliance, d.status, (d.subjects || []).join("; ")].map(esc).join(","));
  const csv = [headers.map(esc).join(","), ...rows].join("\r\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "ngis-academic-departments.csv";
  document.body.appendChild(a); a.click(); a.remove();
  toast("Department list exported to CSV");
}

function toast(msg, kind) {
  /* Shared NGIS operation-feedback engine (ui-states.js) — no page-local
     toast UI; this delegate keeps the page's toast(msg, kind) calls. */
  if (!(window.NGISUI && window.NGISUI.toast)) {
    if (window.console) console.warn('toast unavailable:', msg);
    return null;
  }
  var t;
  if (kind === true || kind === 'error' || kind === 'danger' || kind === 'bad' || kind === 'fail') t = 'error';
  else if (kind === 'warning' || kind === 'warn') t = 'warning';
  else if (kind === 'info') t = 'info';
  else if (kind === 'loading') t = 'loading';
  else t = 'success';
  return window.NGISUI.toast.show(t, String(msg));
}

document.getElementById("deptSearchInput").addEventListener("input", filterDepartments);
document.getElementById("statusFilter").addEventListener("change", filterDepartments);
document.getElementById("complianceFilter").addEventListener("change", filterDepartments);
document.getElementById("clearDeptSearch").addEventListener("click", function () {
  document.getElementById("deptSearchInput").value = "";
  document.getElementById("clearDeptSearch").classList.add("hidden");
  filterDepartments();
});

function filterDepartments() {
  const query = document.getElementById("deptSearchInput").value.trim().toLowerCase();
  const status = document.getElementById("statusFilter").value;
  const complianceMin = document.getElementById("complianceFilter").value;
  document.getElementById("clearDeptSearch").classList.toggle("hidden", !query);
  const filtered = allDepartments.filter(d => {
    const matchesQuery = !query ||
      (d.name && d.name.toLowerCase().includes(query)) ||
      (d.head && d.head.toLowerCase().includes(query)) ||
      (d.code && d.code.toLowerCase().includes(query)) ||
      (d.subjects && d.subjects.some(s => s.toLowerCase().includes(query)));
    const matchesStatus = status === 'all' || d.status === status;
    let matchesCompliance = true;
    if (complianceMin === '100') matchesCompliance = (d.syllabusCompliance || 0) >= 100;
    else if (complianceMin === '95') matchesCompliance = (d.syllabusCompliance || 0) >= 95;
    else if (complianceMin === '90') matchesCompliance = (d.syllabusCompliance || 0) < 95;
    return matchesQuery && matchesStatus && matchesCompliance;
  });
  currentPage = 1;
  renderDepartments(filtered);
}

function resetFilters() {
  document.getElementById("deptSearchInput").value = "";
  document.getElementById("statusFilter").value = "all";
  document.getElementById("complianceFilter").value = "all";
  document.getElementById("clearDeptSearch").classList.add("hidden");
  currentPage = 1;
  renderDepartments(allDepartments);
}

function viewDepartmentFaculty(id) {
  const dept = allDepartments.find(d => d.id === id);
  if (!dept) return;
  document.getElementById("facultyModalTitle").textContent = dept.name;
  document.getElementById("fmDeptCode").textContent = dept.code || "DEPT";
  document.getElementById("fmDeptHead").textContent = dept.head || "Assigned Lead";
  document.getElementById("fmDeptRoom").textContent = dept.room || "Admin Bldg";
  document.getElementById("fmDeptCompliance").textContent = `${dept.syllabusCompliance || 95}% Verified`;
  
  const subjectsList = document.getElementById("fmSubjectsList");
  const subjects = dept.subjects || [];
  subjectsList.innerHTML = subjects.map(s => `
    <span class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-50 text-[#176B45] border border-emerald-200/80 text-xs font-medium">
      <span class="material-symbols-outlined text-[14px]">menu_book</span>
      <span>${s}</span>
    </span>
  `).join("");

  document.getElementById("fmCurriculumText").textContent = dept.curriculum || "Standardized under Cambridge Assessment International Education and Cambodia MoEYS frameworks.";
  document.getElementById("fmStatsSummary").textContent = `${dept.teachersCount || 0} Teachers · ${(dept.studentsCount || 0).toLocaleString()} Enrolled Students`;
  document.getElementById("facultyModal").classList.remove("hidden");
}

function closeFacultyModal() {
  document.getElementById("facultyModal").classList.add("hidden");
}

function openEditDepartmentModal(id) {
  const dept = allDepartments.find(d => d.id === id);
  if (!dept) return;
  document.getElementById("editDeptModalTitle").textContent = `Edit ${dept.name}`;
  document.getElementById("editDeptId").value = dept.id;
  document.getElementById("editDeptName").value = dept.name;
  document.getElementById("editDeptCode").value = dept.code || "";
  document.getElementById("editDeptStatus").value = dept.status || "active";
  document.getElementById("editDeptHead").value = dept.head || "";
  document.getElementById("editDeptRoom").value = dept.room || "";
  document.getElementById("editDeptCompliance").value = dept.syllabusCompliance || 95;
  document.getElementById("editDeptEmail").value = dept.email || "dept@ngis.edu.kh";
  document.getElementById("editDeptSubjects").value = (dept.subjects || []).join(", ");
  document.getElementById("editDeptModal").classList.remove("hidden");
}

function openAddDepartmentModal() {
  document.getElementById("editDeptModalTitle").textContent = "Add New Department";
  document.getElementById("editDeptId").value = `dept-new-${Date.now()}`;
  document.getElementById("editDeptName").value = "";
  document.getElementById("editDeptCode").value = "";
  document.getElementById("editDeptStatus").value = "active";
  document.getElementById("editDeptHead").value = "";
  document.getElementById("editDeptRoom").value = "Admin Bldg";
  document.getElementById("editDeptCompliance").value = 100;
  document.getElementById("editDeptEmail").value = "dept@ngis.edu.kh";
  document.getElementById("editDeptSubjects").value = "";
  document.getElementById("editDeptModal").classList.remove("hidden");
}

function closeEditModal() { document.getElementById("editDeptModal").classList.add("hidden"); }

async function saveDepartmentChanges() {
  const id = document.getElementById("editDeptId").value;
  const subjectsRaw = document.getElementById("editDeptSubjects").value;
  const subjects = subjectsRaw.split(",").map(s => s.trim()).filter(Boolean);
  const payload = {
    name: document.getElementById("editDeptName").value.trim(),
    code: document.getElementById("editDeptCode").value.trim().toUpperCase(),
    status: document.getElementById("editDeptStatus").value,
    head: document.getElementById("editDeptHead").value.trim(),
    room: document.getElementById("editDeptRoom").value.trim(),
    syllabusCompliance: parseInt(document.getElementById("editDeptCompliance").value) || 0,
    email: document.getElementById("editDeptEmail").value.trim(),
    subjects: subjects
  };
  try {
    const isNew = id.startsWith("dept-new-");
    const res = await fetch(`/api/departments${isNew ? '' : '/' + id}`, {
      method: isNew ? 'POST' : 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    if (!res.ok) throw new Error("Could not save department");
    closeEditModal();
    toast(isNew ? 'Department created' : 'Department details updated');
    loadDepartments();
  } catch (err) {
    alert("Could not save department");
  }
}

// Escape key to close modals
document.addEventListener("keydown", function(e) {
  if (e.key === "Escape") {
    closeEditModal();
    closeFacultyModal();
  }
});

document.addEventListener("DOMContentLoaded", loadDepartments);
