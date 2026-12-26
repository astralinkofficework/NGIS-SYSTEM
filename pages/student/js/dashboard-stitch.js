/* Student Dashboard — Stitch exact template presentation pass.
   Reads the live data already rendered by workspace.js (no new fetches,
   no permission or business-logic changes) and renders the reference
   mobile "Now / Due Soon / Announcements" layout + desktop icon/row polish. */
(function () {
  'use strict';

  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function icon(name, size) {
    if (window.NGIS && typeof window.NGIS.icon === 'function') return window.NGIS.icon(name, size || 18);
    return '<span data-ngis-icon="' + esc(name) + '" data-icon-size="' + (size || 18) + '"></span>';
  }
  function hydrate(root) {
    if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') window.NGIS.hydrateIcons(root || document);
  }

  /* ── Desktop: swap decorative 3D PNGs for reference green outlined icons ── */
  function polishDesktop() {
    var navIcons = ['timetable', 'notebook', 'documents', 'book', 'grades'];
    document.querySelectorAll('.workspace-quick-nav .workspace-nav-card').forEach(function (card, i) {
      var slot = card.querySelector('.workspace-nav-card-icon, .workspace-nav-icon, [class*="nav-icon"]');
      if (slot && !slot.querySelector('[data-ngis-icon]')) {
        slot.innerHTML = icon(navIcons[i] || 'book', 20);
        slot.classList.add('st-nav-icon');
        hydrate(slot);
      }
      var img = card.querySelector('img.ngis-3d-icon');
      if (img) {
        var span = document.createElement('span');
        span.className = 'st-nav-icon';
        span.setAttribute('data-ngis-icon', navIcons[i] || 'book');
        span.setAttribute('data-icon-size', '20');
        span.setAttribute('aria-hidden', 'true');
        img.replaceWith(span);
        hydrate(span);
      }
    });

    /* Announcements: reference uses a small green category icon, no photo */
    document.querySelectorAll('#announcementsList .workspace-news-row').forEach(function (row) {
      var thumb = row.querySelector('.workspace-news-thumb-wrap');
      if (thumb) thumb.hidden = true;
      if (!row.querySelector('.st-ann-icon')) {
        var ico = document.createElement('span');
        ico.className = 'st-ann-icon';
        ico.setAttribute('aria-hidden', 'true');
        ico.innerHTML = icon('megaphone', 18);
        row.insertBefore(ico, row.firstChild);
        hydrate(ico);
      }
    });

    /* My Classes: green outlined subject icons */
    document.querySelectorAll('#myClassesList .workspace-class-icon, #myClassesList [class*="class-icon"]').forEach(function (slot) {
      if (slot.querySelector('[data-ngis-icon]')) return;
      slot.innerHTML = icon('book', 20);
      hydrate(slot);
    });
  }

  /* ── Mobile: exact reference "Now card + 3 links + Due Soon + Announcements" ── */
  function collectTasks() {
    var out = [];
    var Store = window.NGIS_STUDENT_ASSIGNMENTS;
    if (Store && typeof Store.getAll === 'function' && typeof Store.resolveStatus === 'function') {
      Store.getAll().forEach(function (it) {
        var st = Store.resolveStatus(it);
        out.push({ item: it, status: st.key || 'todo', label: st.label || 'To Do' });
      });
    }
    if (!out.length) {
      document.querySelectorAll('#upcomingAssignmentsList .workspace-task-card-row').forEach(function (row) {
        var title = row.querySelector('.workspace-task-title-text');
        var meta = row.querySelector('.workspace-task-time');
        out.push({
          item: { id: row.getAttribute('data-task-id'), title: title ? title.textContent.trim() : 'Assignment', dueText: meta ? meta.textContent.trim() : '' },
          status: 'todo', label: 'To Do'
        });
      });
    }
    return out;
  }

  function collectAnnouncements() {
    var out = [];
    document.querySelectorAll('#announcementsList .workspace-news-row').forEach(function (row) {
      var title = row.querySelector('.workspace-news-title');
      var cat = row.querySelector('.workspace-news-cat');
      var date = row.querySelector('.workspace-news-date');
      var snip = row.querySelector('.workspace-news-snippet');
      out.push({
        id: row.getAttribute('data-ann-id') || '',
        title: title ? title.textContent.trim() : '',
        category: cat ? cat.textContent.trim() : 'Event',
        date: date ? date.textContent.trim() : '',
        summary: snip ? snip.textContent.trim() : '',
        body: snip ? snip.textContent.trim() : ''
      });
    });
    return out;
  }

  function renderMobile() {
    var main = document.querySelector('main.main, main');
    if (!main || document.getElementById('stDashMobile')) return;
    var classes = window.TODAY_CLASSES || [];
    var tasks = collectTasks();
    var anns = collectAnnouncements();
    var overdue = tasks.filter(function (t) { return t.status === 'overdue'; });
    var upcoming = tasks.filter(function (t) { return t.status === 'todo'; });
    var dueSoon = overdue.concat(upcoming).slice(0, 4);
    var allDue = overdue.length + upcoming.length;

    var nowIdx = -1;
    classes.forEach(function (c, i) { if (nowIdx === -1 && c.active) nowIdx = i; });
    if (nowIdx === -1 && classes.length) nowIdx = 0;
    var now = nowIdx >= 0 ? classes[nowIdx] : null;
    var next = nowIdx >= 0 ? classes[nowIdx + 1] : null;
    var nowHtml = '';
    if (now) {
      var room = now.gradeRoom || now.room || '';
      var teacher = now.teacher || '';
      var nextTime = next ? String(next.time || '').split('–')[0].trim() : '';
      nowHtml =
        '<section class="st-dash-now" aria-label="Current class">' +
          '<div class="st-dash-now-top">' +
            '<span class="st-dash-now-pill">Now</span>' +
            '<span class="st-dash-now-time">' + esc(now.time || '') + '</span>' +
          '</div>' +
          '<div class="st-dash-now-subject">' + esc(now.subject || '') + '</div>' +
          '<div class="st-dash-now-meta">' + esc(room + (teacher ? ' · ' + teacher : '')) + '</div>' +
          '<div class="st-dash-now-foot">' +
            '<div class="st-dash-now-next">' +
              '<span class="st-dash-now-next-label">' + (next ? 'Next at ' + esc(nextTime) : 'No more classes today') + '</span>' +
              (next ? '<span class="st-dash-now-next-sub">' + esc(next.subject || '') + (next.gradeRoom ? ' · ' + esc(next.gradeRoom) : '') + '</span>' : '') +
            '</div>' +
            '<a class="st-dash-fullday" href="student-timetable.html">Full Day</a>' +
          '</div>' +
        '</section>';
    }

    var quickHtml =
      '<nav class="st-dash-quick" aria-label="Quick links">' +
        '<a href="student-timetable.html">' + icon('timetable', 18) + '<span>Timetable</span></a>' +
        '<a href="student-notebook.html">' + icon('notebook', 18) + '<span>Notebook</span></a>' +
        '<a href="student-assignments.html">' + icon('documents', 18) + '<span>Assignments</span></a>' +
      '</nav>';

    var dueRowsHtml = '';
    if (dueSoon.length) {
      dueRowsHtml = dueSoon.map(function (t) {
        var isOver = t.status === 'overdue';
        var item = t.item || {};
        var due = item.dueLabel || item.dueShort || item.dueText || item.due || item.dueDate || '';
        var wStr = String(item.weight != null ? item.weight : (item.weightPercent != null ? item.weightPercent : '')).replace(/%+$/, '');
        var pct = wStr ? ' · ' + wStr + '%' : '';
        var sub = isOver ? ('Overdue · ' + (due || 'Nov 18')) : ((due ? 'Due ' + due : 'Due soon') + pct);
        return '<div class="st-dash-due-row' + (isOver ? ' is-overdue' : '') + '">' +
          '<div class="st-dash-due-icon">' + icon(isOver ? 'warning' : 'documents', 18) + '</div>' +
          '<div class="st-dash-due-text">' +
            '<span class="st-dash-due-title">' + esc(item.title || 'Assignment') + '</span>' +
            '<span class="st-dash-due-sub">' + esc(sub) + '</span>' +
          '</div>' +
          '<button type="button" class="st-dash-due-btn' + (isOver ? ' is-overdue' : '') + '" data-ngis-label-keep="true" data-task-id="' + esc(item.id || '') + '">Submit</button>' +
        '</div>';
      }).join('');
    } else {
      dueRowsHtml = '<div class="st-dash-empty">No pending tasks right now.</div>';
    }

    var annRowsHtml = anns.slice(0, 4).map(function (a) {
      return '<button type="button" class="st-dash-ann-row" data-ann-id="' + esc(a.id) + '">' +
        '<span class="st-dash-ann-icon" aria-hidden="true">' + icon('megaphone', 18) + '</span>' +
        '<span class="st-dash-ann-text">' +
          '<span class="st-dash-ann-title">' + esc(a.title) + '</span>' +
          '<span class="st-dash-ann-meta">' + esc(a.category + ' · ' + a.date) + '</span>' +
        '</span>' +
        '<span class="st-dash-ann-chev" aria-hidden="true">' + icon('chevronRight', 16) + '</span>' +
      '</button>';
    }).join('') || '<div class="st-dash-empty">No announcements at this time.</div>';

    var wrap = document.createElement('section');
    wrap.id = 'stDashMobile';
    wrap.className = 'st-dash-mobile';
    wrap.setAttribute('aria-label', 'Student dashboard');
    wrap.innerHTML =
      nowHtml + quickHtml +
      '<section class="st-dash-card">' +
        '<div class="st-dash-card-head"><h2>Due Soon</h2><a href="student-assignments.html">See all (' + allDue + ')</a></div>' +
        '<div class="st-dash-due-list">' + dueRowsHtml + '</div>' +
      '</section>' +
      '<section class="st-dash-card">' +
        '<div class="st-dash-card-head"><h2>Announcements</h2><a href="student-announcements.html">View All</a></div>' +
        '<div class="st-dash-ann-list">' + annRowsHtml + '</div>' +
      '</section>';

    var shell = document.querySelector('.workspace-shell');
    if (shell && shell.parentElement) shell.parentElement.insertBefore(wrap, shell);
    else main.insertBefore(wrap, main.firstChild);
    hydrate(wrap);

    wrap.querySelectorAll('.st-dash-due-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var id = btn.getAttribute('data-task-id');
        if (window.NGISWorkspace && typeof window.NGISWorkspace.openTaskSubmit === 'function' && id) {
          window.NGISWorkspace.openTaskSubmit(id);
        }
      });
    });
    wrap.querySelectorAll('.st-dash-ann-row').forEach(function (row) {
      row.addEventListener('click', function () {
        var id = row.getAttribute('data-ann-id');
        var found = anns.find(function (a) { return a.id === id; });
        if (found && window.NGISWorkspace && typeof window.NGISWorkspace.openAnnouncementModal === 'function') {
          window.NGISWorkspace.openAnnouncementModal(found);
        }
      });
    });
  }

  function run() {
    polishDesktop();
    renderMobile();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run);
  else run();
  window.setTimeout(run, 700);
  window.setTimeout(run, 1600);
  window.addEventListener('ngis:student-assignments-changed', function () { window.setTimeout(run, 120); });
})();
