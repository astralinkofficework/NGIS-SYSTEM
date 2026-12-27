/* Student Portal — Stitch exact template DOM refinements (presentation only).
   Scoped strictly to body[data-role="student"] on student-accessed shared pages.
   Replaces decorative 3D PNGs with thin outlined NGIS green icons and adds the
   reference Refresh control; never alters data, handlers or permissions. */
(function () {
  'use strict';

  var ICON_MAP = {
    'classroom.png': 'book',
    'open-book.png': 'book',
    'training.png': 'grid',
    'megaphone.png': 'megaphone',
    'trophy.png': 'grades',
    'notepad.png': 'documents',
    'graduation-cap.png': 'exams',
    'timetable.png': 'timetable'
  };

  function apply() {
    var b = document.body;
    if (!b || b.getAttribute('data-role') !== 'student') return;

    document.querySelectorAll('[data-st-date]').forEach(function (el) {
      if (el.textContent.trim()) return;
      el.textContent = new Date().toLocaleDateString('en-US', {
        weekday: 'long', month: 'long', day: 'numeric', year: 'numeric'
      });
    });

    var hubTitle = document.getElementById('stHubTitle');
    if (hubTitle && window.HERO_CONFIG && window.HERO_CONFIG.title) {
      hubTitle.textContent = window.HERO_CONFIG.title;
    }

    var subjIcon = document.getElementById('curSubjIcon');
    if (subjIcon && !subjIcon.querySelector('svg')) {
      subjIcon.className = '';
      subjIcon.style.color = '#176B45';
      subjIcon.innerHTML = '<span data-ngis-icon="book" data-icon-size="18"></span>';
      if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
        window.NGIS.hydrateIcons(subjIcon);
      }
    }

    var imgs = document.querySelectorAll('.dept-card .ngis-3d-icon, .hub-card .ngis-3d-icon');
    imgs.forEach(function (img) {
      var src = String(img.getAttribute('src') || '');
      var key = src.split('/').pop();
      var icon = ICON_MAP[key] || 'book';
      var slot = img.parentElement;
      if (!slot || slot.querySelector('[data-ngis-icon]')) return;
      var span = document.createElement('span');
      span.setAttribute('data-ngis-icon', icon);
      span.setAttribute('data-icon-size', '22');
      span.setAttribute('aria-hidden', 'true');
      img.replaceWith(span);
      if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
        window.NGIS.hydrateIcons(slot);
      }
    });

    /* Reference: explicit green-outlined icon at left, arrow at right of each
       department card's top row. */
    document.querySelectorAll('.dept-card .w-8.h-8').forEach(function (row) {
      if (!row.querySelector('.st-dept-arrow')) {
        var arrow = document.createElement('span');
        arrow.className = 'st-dept-arrow';
        arrow.setAttribute('data-ngis-icon', 'arrowForward');
        arrow.setAttribute('aria-hidden', 'true');
        row.appendChild(arrow);
        if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
          window.NGIS.hydrateIcons(row);
        }
      }
    });

    /* Reference: "Refresh" secondary button beside the Academic Departments title */
    if (document.getElementById('departments-grid') && !document.getElementById('stDeptRefreshBtn')) {
      var head = document.querySelector('h1');
      if (head && head.parentElement) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.id = 'stDeptRefreshBtn';
        btn.className = 'st-btn-secondary st-dept-refresh-btn';
        btn.innerHTML = '<span data-ngis-icon="refresh" data-icon-size="16"></span><span>Refresh</span>';
        btn.addEventListener('click', function () { window.location.reload(); });
        var row = head.parentElement;
        if (row.parentElement) {
          row.parentElement.appendChild(btn);
          if (window.NGIS && typeof window.NGIS.hydrateIcons === 'function') {
            window.NGIS.hydrateIcons(btn);
          }
        }
      }
    }

    /* Reference: department hub eyebrow "Departments / English Language · Grade 10A"
       replaces the date line on the hub screen. */
    if (document.getElementById('hubCardsGrid')) {
      var h1 = document.querySelector('h1');
      if (h1 && h1.parentElement) {
        var names = {
          english: 'English Language',
          khmer: 'Khmer Studies',
          chinese: 'Chinese Language',
          science: 'Science & STEM',
          math: 'Mathematics',
          social: 'Social Studies & Humanities'
        };
        var id = new URLSearchParams(window.location.search).get('id') || 'english';
        var eyebrow = document.getElementById('stHubEyebrow');
        if (!eyebrow) {
          eyebrow = document.createElement('div');
          eyebrow.id = 'stHubEyebrow';
          eyebrow.className = 'st-hub-eyebrow';
          h1.parentElement.insertBefore(eyebrow, h1);
        }
        eyebrow.textContent = 'Departments / ' + (names[id] || (h1.textContent || 'Department').replace(/\s*Hub\s*$/i, '')) + ' · Grade 10A';
        var dateEl = document.querySelector('.st-dept-head [data-st-date]');
        if (dateEl) dateEl.hidden = true;
      }
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply);
  else apply();
  window.setTimeout(apply, 300);
  window.setTimeout(apply, 900);
  document.addEventListener('ngis:page-ready', apply);
})();
