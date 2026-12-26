
let allClasses = [];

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

function getTeacherInitials(teacherName) {
  if (!teacherName) return 'TE';
  const clean = teacherName.replace(/^(Dr\.|Mr\.|Ms\.|Mrs\.)\s*/i, '').trim();
  const parts = clean.split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }
  return clean.slice(0, 2).toUpperCase();
}

function getAvatarColorClass(initials) {
  const colors = [
    'bg-emerald-100 text-[#176B45]',
    'bg-blue-100 text-blue-900',
    'bg-purple-100 text-purple-900',
    'bg-amber-100 text-amber-900',
    'bg-teal-100 text-teal-900'
  ];
  let hash = 0;
  for (let i = 0; i < initials.length; i++) {
    hash = initials.charCodeAt(i) + ((hash << 5) - hash);
  }
  return colors[Math.abs(hash) % colors.length];
}

async function loadClasses() {
  const tbody = document.getElementById("classesTableBody");
  const syncIcon = document.getElementById("syncIcon");
  const syncLabel = document.getElementById("syncLabel");

  if (syncIcon) syncIcon.classList.add("animate-spin");
  if (syncLabel) syncLabel.textContent = "Syncing...";

  tbody.innerHTML = `
    <tr>
      <td colspan="9" class="p-6 text-center">
        <ngis-skeleton type="table" rows="5"></ngis-skeleton>
      </td>
    </tr>
  `;

  try {
    const res = await fetch("/api/classes");
    const json = await res.json();
    allClasses = json.data || [];
    renderClasses(allClasses);
    updateKpis();
  } catch (err) {
    tbody.innerHTML = `
      <tr>
        <td colspan="9" class="p-6 text-center text-rose-600 text-xs font-medium">
          Unable to retrieve class records. Please check connection.
        </td>
      </tr>
    `;
  } finally {
    if (syncIcon) syncIcon.classList.remove("animate-spin");
    if (syncLabel) syncLabel.textContent = "Sync Registry";
  }
}

function updateKpis() {
  const totalClasses = allClasses.length;
  if (document.getElementById("kpiTotalClasses")) document.getElementById("kpiTotalClasses").textContent = totalClasses;
  if (document.getElementById("metricActiveCohortsSub")) document.getElementById("metricActiveCohortsSub").textContent = `Assigned across ${totalClasses} classes`;
  if (document.getElementById("filterStatusCount")) document.getElementById("filterStatusCount").textContent = `${totalClasses} active classes`;
  if (document.getElementById("mobileActiveBadge")) document.getElementById("mobileActiveBadge").textContent = `${totalClasses} Active Classes`;

  const totalStudents = allClasses.reduce((sum, c) => sum + (c.studentCount || 0), 0);
  const targetSeats = totalClasses * 30; // 150
  const rate = targetSeats > 0 ? ((totalStudents / targetSeats) * 100).toFixed(1) : "100";
  if (document.getElementById("kpiClearanceRate")) document.getElementById("kpiClearanceRate").textContent = `${rate}%`;
  if (document.getElementById("kpiClearedCount")) document.getElementById("kpiClearedCount").textContent = `${totalStudents} enrolled`;
  const openSeats = Math.max(0, targetSeats - totalStudents);
  if (document.getElementById("kpiPendingCount")) document.getElementById("kpiPendingCount").textContent = `${openSeats} open seat${openSeats === 1 ? '' : 's'}`;
  if (document.getElementById("clearanceProgressBar")) document.getElementById("clearanceProgressBar").style.width = `${rate}%`;
  if (document.getElementById("pendingProgressBar")) document.getElementById("pendingProgressBar").style.width = `${(100 - parseFloat(rate)).toFixed(1)}%`;

  if (document.getElementById("kpiPendingFaculty")) document.getElementById("kpiPendingFaculty").textContent = "2";
}

function renderClasses(list) {
  const tbody = document.getElementById("classesTableBody");
  const paginationInfo = document.getElementById("tablePaginationInfo");

  if (!list.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="9" class="p-8 text-center text-slate-400 text-xs">
          No classes match your current search or filter criteria.
        </td>
      </tr>
    `;
    if (paginationInfo) paginationInfo.innerHTML = `Showing <span class="font-medium text-slate-800">0</span> active classes`;
    return;
  }

  if (paginationInfo) {
    paginationInfo.innerHTML = `Showing <span class="font-medium text-slate-800">1</span> to <span class="font-medium text-slate-800">${list.length}</span> of <span class="font-medium text-slate-800">${allClasses.length}</span> active classes`;
  }

  tbody.innerHTML = list.map(c => {
    const sectionCode = `G${c.grade || '10'}-Sec${c.section || 'A'}`;
    const initials = getTeacherInitials(c.homeroomTeacher);
    const avatarColor = getAvatarColorClass(initials);
    const capacity = 35;
    const enrolled = c.studentCount || 30;
    const percent = Math.min(100, Math.round((enrolled / capacity) * 100));
    const teacherEmail = c.homeroomTeacher ? (c.homeroomTeacher.toLowerCase().replace(/^(dr\.|mr\.|ms\.|mrs\.)\s*/, '').replace(/\s+/g, '.') + '@ngis.edu.kh') : 'unassigned@ngis.edu.kh';
    const buildingInfo = c.room && c.room.includes('2') ? 'Building B · Fl 2' : (c.room && c.room.includes('4') ? 'Building A · Fl 4' : 'Building A · Fl 3');
    const campusName = c.campus ? (c.campus.toLowerCase() === 'tk' ? 'TK Campus' : 'Sensok Campus') : 'Sensok Campus';

    const isActive = (c.status || 'active').toLowerCase() === 'active';
    const statusPill = window.NGIS_STATUS
      ? window.NGIS_STATUS.render(isActive ? 'Active' : 'Inactive')
      : `<span class="status-badge ${isActive ? 'status-success' : 'status-neutral'}">${isActive ? 'Active' : 'Inactive'}</span>`;

    return `
      <tr class="transition-colors group" data-id="${c.id}">
        <td class="ngis-col-check" data-mobile-role="check" data-label="Select">
          <input class="row-checkbox rounded border-slate-300 text-[#176B45] focus:ring-[#176B45]/20 focus:ring-offset-0 cursor-pointer accent-[#176B45]" type="checkbox" data-id="${c.id}" aria-label="Select ${c.name}">
        </td>
        <td data-mobile-role="primary" data-label="Class">
          <div class="ngis-id-meta">
            <span class="ngis-id-name">${c.name}</span>
            <span class="ngis-id-sub">${sectionCode} · Morning</span>
          </div>
        </td>
        <td data-label="Homeroom Teacher">
          <div class="ngis-id-cell">
            <div class="ngis-id-avatar" style="width:32px;height:32px;font-size:12px;">${initials}</div>
            <div class="ngis-id-meta">
              <span class="ngis-id-name">${c.homeroomTeacher || 'Unassigned'}</span>
              <span class="ngis-id-sub">${teacherEmail}</span>
            </div>
          </div>
        </td>
        <td data-label="Location">
          <div class="ngis-id-meta">
            <span class="ngis-id-name">${c.room || 'TBD'}</span>
            <span class="ngis-id-sub">${campusName} · ${buildingInfo}</span>
          </div>
        </td>
        <td class="ngis-col-num" data-label="Enrollment">
          <div class="ngis-num-inline">
            <span class="font-medium text-slate-900">${enrolled}<span class="text-slate-400 font-normal">/${capacity}</span></span>
            <div class="w-14 h-1.5 bg-slate-100 rounded-full overflow-hidden">
              <div class="h-full bg-[#176B45] rounded-full" style="width: ${percent}%"></div>
            </div>
          </div>
        </td>
        <td class="ngis-col-status" data-label="Status">
          ${statusPill}
        </td>
        <td class="ngis-col-actions table-actions" data-mobile-role="actions" data-label="Actions">
          <div class="action-group" style="justify-content:flex-end;">
            <button onclick="viewClassStudents('${c.id}', '${c.name.replace(/'/g, "\\'")}')" class="action-icon-btn" aria-label="View Class Students" title="View Students" type="button">
              <span data-ngis-icon="view"></span>
            </button>
            <button onclick="event.stopPropagation(); openClassRowMenu('${c.id}', this)" class="ngis-row-more-btn" type="button" aria-label="More options for ${c.name}" title="More actions">
              <span data-ngis-icon="more"></span>
            </button>
          </div>
        </td>
      </tr>
    `;
  }).join("");

  if (window.NGIS && typeof window.NGIS.hydrate === 'function') window.NGIS.hydrate(tbody);
  bindSelectAll();
}

function openClassRowMenu(classId, triggerBtn) {
  const c = allClasses.find(x => String(x.id) === String(classId));
  if (!c || !window.NGIS_MENU) return;
  const isActive = (c.status || 'active').toLowerCase() === 'active';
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

function bindSelectAll() {
  const selectAll = document.getElementById("selectAllCheckbox");
  const checkboxes = document.querySelectorAll(".row-checkbox");
  if (!selectAll) return;

  selectAll.checked = false;
  selectAll.onchange = () => {
    checkboxes.forEach(cb => { cb.checked = selectAll.checked; });
  };
}

function filterList() {
  const q = document.getElementById("classSearchInput").value.toLowerCase().trim();
  const grade = document.getElementById("gradeFilter").value;
  const campus = document.getElementById("campusFilter").value;

  const filtered = allClasses.filter(c => {
    const text = `${c.name} ${c.homeroomTeacher || ''} ${c.room || ''} ${c.campus || ''}`.toLowerCase();
    const matchQ = !q || text.includes(q);
    const matchGrade = grade === "all" || String(c.grade) === grade;
    const matchCampus = campus === "all" || (c.campus || '').toLowerCase() === campus.toLowerCase();
    return matchQ && matchGrade && matchCampus;
  });

  renderClasses(filtered);
}

document.getElementById("classSearchInput").addEventListener("input", filterList);
document.getElementById("gradeFilter").addEventListener("change", filterList);
document.getElementById("campusFilter").addEventListener("change", filterList);
document.getElementById("statusFilter").addEventListener("change", filterList);

function openEditModal(classId) {
  const c = allClasses.find(item => item.id === classId);
  if (!c) return;
  document.getElementById("editClassModalTitle").textContent = "Edit Class Information";
  document.getElementById("editClassId").value = c.id;
  document.getElementById("editClassName").value = c.name;
  document.getElementById("editClassGrade").value = c.grade || "";
  document.getElementById("editClassSection").value = c.section || "";
  document.getElementById("editClassTeacher").value = c.homeroomTeacher || "";
  document.getElementById("editClassRoom").value = c.room || "";
  document.getElementById("editClassCount").value = c.studentCount || 30;
  document.getElementById("editClassModal").classList.remove("hidden");
}

function closeEditModal() {
  document.getElementById("editClassModal").classList.add("hidden");
}

async function saveClassChanges(e) {
  e.preventDefault();
  const id = document.getElementById("editClassId").value;
  const payload = {
    name: document.getElementById("editClassName").value.trim(),
    grade: document.getElementById("editClassGrade").value.trim(),
    section: document.getElementById("editClassSection").value.trim(),
    homeroomTeacher: document.getElementById("editClassTeacher").value,
    room: document.getElementById("editClassRoom").value.trim(),
    studentCount: parseInt(document.getElementById("editClassCount").value, 10)
  };

  const btn = document.getElementById("saveClassBtn");
  if (window.NGISButton) {
    await window.NGISButton.execute(btn, async () => {
      const res = await fetch(`/api/classes/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      if (!res.ok) throw new Error("Could not update class");
      closeEditModal();
      toast("Class information updated");
      loadClasses();
    }, { loadingText: "Saving..." });
  } else {
    try {
      await fetch(`/api/classes/${id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      closeEditModal();
      toast("Class information updated");
      loadClasses();
    } catch (err) {
      alert("Could not update class");
    }
  }
}

async function viewClassStudents(classId, className) {
  document.getElementById("classStudentsTitle").textContent = `${className} — Enrolled Students`;
  document.getElementById("classStudentsModal").classList.remove("hidden");
  const listEl = document.getElementById("classStudentsList");
  listEl.innerHTML = window.NGIS_SKELETON
    ? window.NGIS_SKELETON.table({ rows: 4 })
    : '<div class="space-y-3 p-4"></div>';

  try {
    const res = await fetch(`/api/classes/${classId}`);
    const json = await res.json();
    const c = json.data || {};
    const students = json.students || [];

    document.getElementById("infoClassName").textContent = c.name || className;
    document.getElementById("infoTeacher").textContent = c.homeroomTeacher || '—';
    document.getElementById("infoRoom").textContent = c.room || '—';
    document.getElementById("infoCampus").textContent = c.campus || '—';
    document.getElementById("infoGradeSection").textContent = (c.grade ? 'Grade ' + c.grade : '—') + ' · ' + (c.section || '—');
    document.getElementById("infoEnrollment").textContent = (c.studentCount || students.length) + ' students';

    if (!students.length) {
      listEl.innerHTML = '<div class="text-xs text-slate-500 py-6 text-center">No students currently enrolled in this section.</div>';
      return;
    }

    listEl.innerHTML = students.map((s) => `
      <div class="flex items-center justify-between p-3 rounded-xl border border-[#E1E9E3] bg-white transition-colors">
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-full bg-[#F7F9F7] text-[#29352E] flex items-center justify-center text-xs font-medium border border-[#E1E9E3]">
            ${s.name.split(" ").map(p => p[0]).slice(0, 2).join("")}
          </div>
          <div>
            <div class="text-xs font-medium text-[#000000]">${s.name}</div>
            <div class="text-[11px] text-[#64746A]">ID: ${s.id} · Gender: ${s.gender || 'N/A'}</div>
          </div>
        </div>
        <div class="text-right">
          <div class="text-xs font-medium text-[#29352E]">GPA: ${s.gpa || '3.75'}</div>
          <div class="text-[11px] text-[#64746A]">${s.status ? s.status : 'Enrolled'}</div>
        </div>
      </div>
    `).join("");
  } catch (err) {
    listEl.innerHTML = '<div class="text-xs text-rose-600 py-4 text-center">Unable to load students for this class.</div>';
  }
}

function closeStudentsModal() {
  document.getElementById("classStudentsModal").classList.add("hidden");
}

function toggleMoreOptions(classId, btn) {
  const dropdown = document.getElementById("more-options-" + classId);
  const isOpen = !dropdown.classList.contains("hidden");
  document.querySelectorAll('[id^="more-options-"]').forEach(d => d.classList.add("hidden"));
  if (!isOpen) dropdown.classList.remove("hidden");
}

function toggleClassStatus(classId) {
  const c = allClasses.find(item => item.id === classId);
  if (!c) return;
  const next = (c.status || 'active') === 'active' ? 'inactive' : 'active';
  const btn = document.querySelector('button[onclick*="toggleClassStatus(\'' + classId + '\'")]');
  const origText = btn ? btn.textContent : '';
  if (btn) {
    btn.textContent = 'Saving...';
    btn.disabled = true;
  }
  fetch(`/api/classes/${classId}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status: next })
  })
    .then(async res => {
      if (!res.ok) throw new Error('Could not update class status');
      const json = await res.json();
      c.status = json.data && json.data.status ? json.data.status : next;
      loadClasses();
      toast('Class ' + c.name + ' ' + (c.status === 'active' ? 'activated' : 'deactivated') + '.');
    })
    .catch(err => {
      toast('Failed to update class status.', true);
      if (btn) { btn.textContent = origText; btn.disabled = false; }
    })
    .finally(() => {
      document.querySelectorAll('[id^="more-options-"]').forEach(d => d.classList.add("hidden"));
    });
}

document.addEventListener('click', function (e) {
  if (!e.target.closest('[id^="more-options-"]') && !e.target.closest('[aria-label="More options"]')) {
    document.querySelectorAll('[id^="more-options-"]').forEach(d => d.classList.add("hidden"));
  }
});

function openAddClassModal() {
  document.getElementById("editClassModalTitle").textContent = "+ Add Class Section";
  document.getElementById("editClassId").value = "cls-10a";
  document.getElementById("editClassName").value = "Grade 12A";
  document.getElementById("editClassGrade").value = "12";
  document.getElementById("editClassSection").value = "A";
  document.getElementById("editClassTeacher").value = "Dr. Alan Vance";
  document.getElementById("editClassRoom").value = "Room 301";
  document.getElementById("editClassCount").value = "30";
  document.getElementById("editClassModal").classList.remove("hidden");
}

document.addEventListener("DOMContentLoaded", loadClasses);
