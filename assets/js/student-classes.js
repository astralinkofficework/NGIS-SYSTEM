/* General student identity only. Academic pages retain their enrollment context. */
(function (w, d) {
  'use strict';
  if (w.NGISStudentClasses) return;
  var missing = 'Main class not assigned', busy = false, scheduled = false, summaries = new Map();
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]; }); }
  function headers() {
    var token = w.NGISAuth && w.NGISAuth.getToken ? w.NGISAuth.getToken() : w.localStorage.getItem('ngis_token');
    return {Authorization: 'Bearer ' + (token || ''), 'Content-Type': 'application/json'};
  }
  function label(student) {
    var current = student && summaries.get(String(student.id || student.person_id));
    if (current && (!student.mainClassAcademicYearId || current.mainClassAcademicYearId === student.mainClassAcademicYearId && Number(current.mainClassVersion) >= Number(student.mainClassVersion || 0))) return current.mainClassLabel || missing;
    return student && student.mainClassLabel || missing;
  }
  function contextLabel(student, classId) {
    var found = (student.classAssignments || []).filter(function (a) { return a.classId === classId; });
    return found.length === 1 ? found[0].label : 'Class enrollment unavailable';
  }
  function content(student, editable) {
    var mainLabel = label(student);
    var out = '<span class="ngis-main-class-label">' + (mainLabel === missing ? esc(missing) : 'Main Class: ' + esc(mainLabel)) + '</span>';
    var others = student.additionalClasses || [];
    if (others.length) out += '<details class="ngis-other-classes"><summary>Other Classes (' + others.length + ')</summary><ul>' + others.map(function (a) { return '<li>' + esc(a.label) + '</li>'; }).join('') + '</ul></details>';
    if (editable && student.canChangeMainClass) {
      out += '<details class="ngis-main-class-editor"><summary>Change Main Class</summary><form>' +
        '<p>All fields are required unless marked optional.</p>' +
        (!(student.classAssignments || []).length ? '<p>No active class enrollments for the current academic year. Add an enrollment before assigning a Main Class.</p>' : '') +
        '<label>Main Class<select name="classId"><option value="">Main class not assigned</option>' +
        (student.classAssignments || []).map(function (a) { return '<option value="' + esc(a.classId) + '"' + (student.mainClass && student.mainClass.classId === a.classId ? ' selected' : '') + '>' + esc(a.label) + '</option>'; }).join('') +
        '</select></label><label>Change reason<textarea name="reason" required maxlength="1000"></textarea></label>' +
        '<p role="status" aria-live="polite"></p><button type="submit" class="btn-primary">Save Main Class</button></form></details>';
    }
    return out;
  }
  function html(student, editable) {
    return '<div class="ngis-student-classes" data-ngis-student-classes="' + esc(student.id || student.person_id || '') + '" data-main-version="' + esc(student.mainClassVersion || 0) + '" data-main-year="' + esc(student.mainClassAcademicYearId || '') + '"' + (editable ? ' data-main-edit' : '') + '>' + content(student, editable) + '</div>';
  }
  function apply(node, student) {
    if (node._mainClass && node._mainClass.mainClassAcademicYearId === student.mainClassAcademicYearId && Number(node._mainClass.mainClassVersion) > Number(student.mainClassVersion)) return;
    // A background refresh never destroys entered changes or open disclosure state.
    if (node.querySelector('.ngis-main-class-editor[open]') || node.contains(d.activeElement)) return;
    var other = node.querySelector('.ngis-other-classes'), expanded = other && other.open;
    var next = node.hasAttribute('data-main-compact') ? esc(label(student)) : content(student, node.hasAttribute('data-main-edit'));
    if (node.innerHTML !== next) {
      node.innerHTML = next;
      if (expanded && node.querySelector('.ngis-other-classes')) node.querySelector('.ngis-other-classes').open = true;
    }
    node._mainClass = student;
    node.dataset.studentKey = student.studentKey || node.dataset.ngisStudentClasses;
  }
  async function refresh() {
    if (busy || d.hidden) return;
    var nodes = Array.from(d.querySelectorAll('[data-ngis-student-classes]'));
    var ids = Array.from(new Set(nodes.map(function (n) { return n.dataset.ngisStudentClasses; }).filter(Boolean)));
    if (!ids.length) return;
    busy = true;
    try {
      for (var start = 0; start < ids.length; start += 100) {
        var response = await w.fetch('/api/student-classes?ids=' + encodeURIComponent(ids.slice(start, start + 100).join(',')), {headers: headers(), cache: 'no-store'});
        if (!response.ok) {
          if (response.status === 401 || response.status === 403) {
            summaries.clear();
            nodes.forEach(function (node) { delete node._mainClass; node.textContent = 'Class information unavailable. Sign in again.'; });
          }
          throw new Error('Class information unavailable. Sign in again or retry.');
        }
        var data = (await response.json()).data || {};
        Object.keys(data).forEach(function (key) {
          var id = String(data[key].studentKey || key), prior = summaries.get(id);
          if (!prior || prior.mainClassAcademicYearId !== data[key].mainClassAcademicYearId || Number(data[key].mainClassVersion) >= Number(prior.mainClassVersion)) summaries.set(id, data[key]);
        });
        nodes.forEach(function (node) {
          var value = data[node.dataset.ngisStudentClasses];
          if (value) apply(node, value);
          else if (ids.slice(start, start + 100).includes(node.dataset.ngisStudentClasses)) {
            summaries.delete(String(node.dataset.studentKey || node.dataset.ngisStudentClasses));
            delete node._mainClass;
            node.textContent = 'Class information unavailable';
          }
        });
      }
    } catch (err) {
      nodes.forEach(function (node) { if (!node._mainClass) node.textContent = err.message; });
    } finally { busy = false; }
  }
  function schedule() {
    if (scheduled) return;
    scheduled = true;
    w.setTimeout(function () { scheduled = false; refresh(); }, 60);
  }
  d.addEventListener('submit', async function (event) {
    var form = event.target.closest('.ngis-main-class-editor form');
    if (!form) return;
    event.preventDefault();
    var node = form.closest('[data-ngis-student-classes]'), current = node._mainClass;
    if (!current && node.dataset.mainYear) current = {mainClassVersion: Number(node.dataset.mainVersion), mainClassAcademicYearId: node.dataset.mainYear};
    if (!current || form.dataset.saving) return;
    var status = form.querySelector('[role="status"]'), button = form.querySelector('button');
    form.dataset.saving = 'true'; button.disabled = true; form.setAttribute('aria-busy', 'true');
    try {
      var studentKey = node.dataset.studentKey || node.dataset.ngisStudentClasses;
      var response = await w.fetch('/api/students/' + encodeURIComponent(studentKey) + '/main-class', {
        method: 'PUT', headers: headers(), body: JSON.stringify({classId: form.elements.classId.value || null,
          reason: form.elements.reason.value, version: current.mainClassVersion, academicYearId: current.mainClassAcademicYearId})
      });
      var result = await response.json();
      if (!response.ok) throw new Error(result.error && result.error.message || 'Main Class could not be saved. Retry the change.');
      summaries.set(String(studentKey), result.data);
      node.querySelector('details.ngis-main-class-editor').open = false;
      button.blur();
      apply(node, Object.assign(result.data, {studentKey: studentKey}));
      w.dispatchEvent(new CustomEvent('ngis:main-class-changed'));
      try { w.localStorage.setItem('ngis_main_class_updated', String(Date.now())); } catch (_) {}
      if (w.toast) w.toast('Main Class saved', 'success');
    } catch (err) { status.textContent = err.message; }
    finally { delete form.dataset.saving; button.disabled = false; form.removeAttribute('aria-busy'); }
  });
  w.NGISStudentClasses = {label: label, contextLabel: contextLabel, html: html, refresh: schedule, escape: esc};
  w.addEventListener('focus', schedule);
  w.addEventListener('ngis:main-class-changed', schedule);
  w.addEventListener('storage', function (e) { if (e.key === 'ngis_main_class_updated') schedule(); });
  d.addEventListener('visibilitychange', schedule);
  function boot() {
    var css = d.createElement('link'); css.rel = 'stylesheet';
    css.href = new URL('../css/student-classes.css', d.currentScript && d.currentScript.src || new URL('/assets/js/student-classes.js', w.location.href)).href;
    if (!d.querySelector('link[href*="student-classes.css"]')) d.head.appendChild(css);
    new MutationObserver(function (items) {
      if (items.some(function (m) { return Array.from(m.addedNodes).some(function (n) { return n.nodeType === 1 && (n.matches('[data-ngis-student-classes]') || n.querySelector('[data-ngis-student-classes]')); }); })) schedule();
    }).observe(d.body, {childList: true, subtree: true});
    schedule();
    w.setInterval(schedule, 15000);
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', boot); else boot();
})(window, document);
