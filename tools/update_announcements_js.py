import re

with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Replacement functions block
new_js = """/* ── Hero render (7 cols Lead Feature + 5 cols Stacked Secondary) ── */
function renderHero(feat, sec1, sec2) {
  var wrap = document.getElementById('annHeroWrap');
  if (!wrap) return;
  if (!feat) { wrap.innerHTML = ''; return; }
  var cfg = CATS[feat.category] || {};
  var bm = S.bm[feat.id] ? 'bm-on text-emerald-700' : 'text-slate-400 hover:text-emerald-700';

  var leadHtml =
    '<div class="grid grid-cols-1 lg:grid-cols-12 gap-8">' +
      '<!-- Big Lead Headline Feature (7 Cols) -->' +
      '<article class="lg:col-span-7 bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-xs hover:shadow-md transition-shadow group flex flex-col justify-between cursor-pointer" onclick="openArticle('+feat.id+')">' +
        '<!-- Featured Image Container with Badge Overlay -->' +
        '<div class="relative w-full aspect-[16/9] overflow-hidden bg-slate-950">' +
          '<img alt="'+esc(feat.title)+'" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out" src="'+feat.img+'" loading="eager">' +
          '<div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/20 to-transparent"></div>' +
          '<div class="absolute top-4 left-4 flex space-x-2">' +
            '<span class="bg-emerald-900/90 text-white text-xs font-medium uppercase tracking-wider px-3 py-1 rounded-full border border-emerald-700/50 backdrop-blur-xs">' +
              esc(cfg.label || feat.category) +
            '</span>' +
          '</div>' +
          '<!-- Overlaid Read Counter -->' +
          '<div class="absolute bottom-4 left-4 right-4 text-white flex items-center justify-between text-xs font-normal text-slate-200">' +
            '<div class="flex items-center space-x-3">' +
              '<span class="flex items-center">' +
                '<span class="mr-1.5 text-emerald-400" data-ngis-icon="time"></span>' +
                esc(feat.date) + ' · ' + esc(feat.readTime) +
              '</span>' +
              '<span>•</span>' +
              '<span>' + fmtV(feat.views) + ' Campus Views</span>' +
            '</div>' +
          '</div>' +
        '</div>' +
        '<!-- Lead Editorial Text Body -->' +
        '<div class="p-6 md:p-8 flex-1 flex flex-col justify-between">' +
          '<div>' +
            '<div class="flex items-center space-x-2 text-xs font-medium text-emerald-800 uppercase tracking-wider mb-2">' +
              '<span>' + esc(feat.authorRole || 'Campus Operations') + '</span>' +
              '<span>•</span>' +
              '<span>' + esc(cfg.label || 'All Departments') + '</span>' +
            '</div>' +
            '<h1 class="headline-serif text-2xl md:text-3xl font-medium text-slate-900 group-hover:text-emerald-900 transition-colors leading-tight mb-3">' +
              esc(feat.title) +
            '</h1>' +
            '<p class="text-slate-600 text-sm md:text-base leading-relaxed mb-6 font-normal">' +
              esc(feat.desc) +
            '</p>' +
          '</div>' +
          '<!-- Editorial Signature -->' +
          '<div class="pt-6 border-t border-slate-100 flex items-center justify-between">' +
            '<div class="flex items-center space-x-3">' +
              '<div class="w-10 h-10 rounded-full bg-emerald-100 text-emerald-900 flex items-center justify-center font-medium text-xs border border-emerald-200 shrink-0">' +
                esc(feat.authorInit) +
              '</div>' +
              '<div>' +
                '<p class="text-xs font-medium text-slate-900">' + esc(feat.author) + '</p>' +
                '<p class="text-[11px] text-slate-500 font-normal">Official Notice Dispatch</p>' +
              '</div>' +
            '</div>' +
            '<div class="flex items-center space-x-2">' +
              '<button type="button" class="p-2 ' + bm + ' transition-colors" onclick="event.stopPropagation();toggleBmHero(this,'+feat.id+')" aria-label="Bookmark dispatch">' +
                '<span data-ngis-icon="bookmark"></span>' +
              '</button>' +
              '<button type="button" class="p-2 text-slate-400 hover:text-emerald-700 transition-colors" onclick="event.stopPropagation();shareArt('+feat.id+')" aria-label="Share dispatch">' +
                '<span data-ngis-icon="share"></span>' +
              '</button>' +
            '</div>' +
          '</div>' +
        '</div>' +
      '</article>' +

      '<!-- Stacked Top Secondary News (5 Cols) -->' +
      '<div class="lg:col-span-5 flex flex-col justify-between space-y-6 lg:space-y-0">' +
        (sec1 ? renderHeroSec(sec1) : '') +
        (sec2 ? renderHeroSec(sec2) : '') +
      '</div>' +
    '</div>';

  wrap.innerHTML = leadHtml;
  if (window.NGIS && typeof NGIS.initIcons === 'function') NGIS.initIcons(wrap);
}

function renderHeroSec(a) {
  if (!a) return '';
  var cfg = CATS[a.category] || {};
  return '<article class="bg-white rounded-2xl border border-slate-200 overflow-hidden shadow-xs hover:shadow-md transition-shadow group cursor-pointer flex flex-col sm:flex-row h-[calc(50%-12px)]" onclick="openArticle('+a.id+')">' +
    '<div class="w-full sm:w-48 aspect-video sm:aspect-square overflow-hidden bg-slate-900 shrink-0 relative">' +
      '<img alt="'+esc(a.title)+'" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" src="'+a.img+'" loading="eager">' +
      '<div class="absolute top-3 left-3">' +
        '<span class="bg-slate-900/80 text-white text-[10px] font-medium uppercase tracking-wider px-2 py-0.5 rounded backdrop-blur-xs">' +
          esc(cfg.label || a.category) +
        '</span>' +
      '</div>' +
    '</div>' +
    '<div class="p-5 flex-1 flex flex-col justify-between">' +
      '<div>' +
        '<span class="text-[11px] text-slate-400 font-normal">' + esc(a.date) + ' · ' + esc(a.readTime) + '</span>' +
        '<h3 class="headline-serif text-base md:text-lg font-medium text-slate-900 group-hover:text-emerald-900 transition-colors leading-snug line-clamp-2 mt-1 mb-2">' +
          esc(a.title) +
        '</h3>' +
        '<p class="text-xs text-slate-600 line-clamp-2 leading-relaxed mb-3 font-normal">' +
          esc(a.desc) +
        '</p>' +
      '</div>' +
      '<div class="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">' +
        '<span class="text-slate-500 font-normal">' + esc(a.authorRole || 'NGIS Campus') + '</span>' +
        '<span class="text-emerald-800 font-medium group-hover:underline">Read Circular →</span>' +
      '</div>' +
    '</div>' +
  '</article>';
}

/* ── Card grid (2-column layout in Primary Story Feed) ──────── */
function renderMagazine(list) {
  var grid = document.getElementById('annMagGrid');
  var count = document.getElementById('annCount');
  var loadBtn = document.getElementById('annLoadMore');

  if (!list || !list.length) {
    if (grid) grid.innerHTML = '<div class="col-span-2 p-12 text-center bg-white rounded-xl border border-slate-200"><span class="text-slate-400 text-3xl mb-2" data-ngis-icon="search"></span><h3 class="text-base font-medium text-slate-800 mt-2">No matching dispatches</h3><p class="text-xs text-slate-500 mt-1">Try selecting a different category or clearing search terms.</p></div>';
    if (loadBtn) loadBtn.style.display = 'none';
    if (count) count.textContent = '0 dispatches';
    return;
  }

  if (count) count.textContent = list.length + ' dispatch' + (list.length !== 1 ? 'es' : '');
  var vis = list.slice(0, S.perPage);
  var html = '<div class="grid grid-cols-1 md:grid-cols-2 gap-6">';
  for (var i = 0; i < vis.length; i++) {
    html += renderCard(vis[i], i);
  }
  html += '</div>';
  if (grid) {
    grid.innerHTML = html;
    if (window.NGIS && typeof NGIS.initIcons === 'function') NGIS.initIcons(grid);
  }
  if (loadBtn) loadBtn.style.display = list.length > S.perPage ? 'inline-flex' : 'none';
}

function renderCard(a, idx) {
  if (!a) return '';
  var cfg = CATS[a.category] || {};
  return '<article class="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs hover:shadow-md transition-shadow group flex flex-col justify-between cursor-pointer" onclick="openArticle('+a.id+')">' +
    '<div class="relative h-44 bg-slate-900 overflow-hidden">' +
      '<img alt="'+esc(a.title)+'" class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" src="'+a.thumb+'" loading="lazy">' +
      '<div class="absolute top-3 left-3">' +
        '<span class="bg-slate-900/90 text-white text-[10px] font-medium uppercase tracking-wider px-2 py-0.5 rounded border border-slate-700/50">' +
          esc(cfg.label || a.category) +
        '</span>' +
      '</div>' +
    '</div>' +
    '<div class="p-5 flex-1 flex flex-col justify-between">' +
      '<div>' +
        '<span class="text-[11px] text-slate-400 font-normal">' + esc(a.date) + ' · ' + esc(a.readTime) + '</span>' +
        '<h3 class="headline-serif text-base font-medium text-slate-900 group-hover:text-emerald-900 transition-colors mt-1 mb-2 leading-snug line-clamp-2">' +
          esc(a.title) +
        '</h3>' +
        '<p class="text-xs text-slate-600 line-clamp-3 leading-relaxed mb-4 font-normal">' +
          esc(a.desc) +
        '</p>' +
      '</div>' +
      '<div class="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">' +
        '<span class="text-slate-500 font-normal">' + esc(a.authorRole || 'Department') + '</span>' +
        '<span class="text-emerald-800 font-medium group-hover:underline">Read Circular →</span>' +
      '</div>' +
    '</div>' +
  '</article>';
}

/* ── Ticker (latest / pinned marquee headlines) ────────────── */
function renderTicker() {
  var track = document.getElementById('annTickerTrack');
  if (!track) return;
  var picks = ARTICLES.slice().sort(function(a,b){
    return (b.isPinned?1:0)-(a.isPinned?1:0) || (b.importance==='urgent'?1:0)-(a.importance==='urgent'?1:0) || b.dateTs-a.dateTs;
  }).slice(0, 6);
  if (!picks.length) {
    track.innerHTML = '<span class="ann-ticker-item">No dispatches published yet.</span>';
    return;
  }
  var html = picks.map(function(a){
    return '<span class="ann-ticker-item" onclick="openArticle('+a.id+')"><span class="text-emerald-400 mr-2">•</span>' + esc(a.title) + '</span>';
  }).join('');
  track.innerHTML = html + html;
}

/* ── Sidebar widgets ───────────────────────────────────────── */
function renderWidgets() {
  /* 1. Critical Notices / Directives */
  var notices = ARTICLES.filter(function(a){
    return a.isPinned || a.importance === 'urgent' || a.importance === 'important';
  }).sort(function(a,b){ return (b.isPinned?1:0)-(a.isPinned?1:0) || b.dateTs-a.dateTs; }).slice(0, 3);

  var nEl = document.getElementById('annNoticesBd');
  if (nEl) {
    if (notices.length) {
      nEl.innerHTML = notices.map(function(a, idx){
        var isUrgent = a.importance === 'urgent';
        var bdr = isUrgent ? 'border-l-4 border-red-600 bg-red-50/30' : 'border-l-4 border-amber-600 bg-amber-50/30';
        var tag = isUrgent ? '<span class="text-[9px] font-medium text-red-700 bg-red-100 px-1.5 py-0.5 rounded">URGENT</span>' : '<span class="text-[9px] font-medium text-amber-700 bg-amber-100 px-1.5 py-0.5 rounded">ADVISORY</span>';
        return '<div class="p-3.5 rounded-r-xl border border-slate-100 shadow-2xs ' + bdr + ' cursor-pointer hover:bg-slate-50 transition-colors" onclick="openArticle('+a.id+')">' +
          '<div class="flex items-center justify-between mb-1">' +
            tag +
            '<span class="text-[10px] text-slate-400 font-normal">' + esc(a.date) + '</span>' +
          '</div>' +
          '<h4 class="text-xs font-medium text-slate-900 hover:text-emerald-900 transition-colors line-clamp-2 leading-snug mb-1">' +
            esc(a.title) +
          '</h4>' +
          '<p class="text-[11px] text-slate-500 line-clamp-1 font-normal">' + esc(a.desc) + '</p>' +
        '</div>';
      }).join('');
    } else {
      nEl.innerHTML = '<div class="text-xs text-slate-400 py-3 text-center font-normal">No active critical directives.</div>';
    }
  }

  /* 2. Most Read Ranked 1–5 */
  var mostRead = ARTICLES.slice().sort(function(a,b){ return b.views - a.views; }).slice(0, 5);
  var mEl = document.getElementById('annMostReadBd');
  if (mEl) {
    if (mostRead.length) {
      mEl.innerHTML = mostRead.map(function(a, idx){
        var rank = String(idx + 1).padStart(2, '0');
        return '<div class="flex items-start space-x-3 pb-3 border-b border-slate-100 last:border-0 last:pb-0 cursor-pointer group" onclick="openArticle('+a.id+')">' +
          '<span class="font-serif text-2xl font-medium text-emerald-900/35 shrink-0 leading-none group-hover:text-emerald-800 transition-colors">' +
            rank +
          '</span>' +
          '<div class="flex-1">' +
            '<h4 class="text-xs font-medium text-slate-900 group-hover:text-emerald-900 transition-colors line-clamp-2 leading-snug mb-1">' +
              esc(a.title) +
            '</h4>' +
            '<div class="flex items-center space-x-2 text-[10px] text-slate-400 font-normal">' +
              '<span>' + fmtV(a.views) + ' reads</span>' +
              '<span>•</span>' +
              '<span>' + esc(a.date) + '</span>' +
            '</div>' +
          '</div>' +
        '</div>';
      }).join('');
    } else {
      mEl.innerHTML = '<div class="text-xs text-slate-400 py-3 text-center font-normal">No reading statistics yet.</div>';
    }
  }

  /* 3. Upcoming Agenda & Dates */
  var agenda = [
    { date: 'JUL 25', title: 'National Holiday — All Campuses Closed', loc: 'Sen Sok & Tuol Kork', time: 'All Day' },
    { date: 'AUG 01', title: 'Mid-Term Examinations Begin', loc: 'Secondary Exam Hall', time: '08:00 AM' },
    { date: 'AUG 15', title: 'STEM & Robotics Exhibition', loc: 'Innovation Wing', time: '09:30 AM' }
  ];
  var eEl = document.getElementById('annEventsBd');
  if (eEl) {
    eEl.innerHTML = agenda.map(function(ev){
      return '<div class="flex items-center space-x-3 pb-3 border-b border-slate-100 last:border-0 last:pb-0">' +
        '<div class="w-12 h-12 rounded-xl bg-slate-100 text-slate-800 flex flex-col items-center justify-center font-medium border border-slate-200 shrink-0 text-center leading-tight">' +
          '<span class="text-[9px] uppercase tracking-wider text-emerald-800 font-medium">' + ev.date.split(' ')[0] + '</span>' +
          '<span class="text-sm font-medium text-slate-900">' + ev.date.split(' ')[1] + '</span>' +
        '</div>' +
        '<div class="flex-1">' +
          '<h4 class="text-xs font-medium text-slate-900 leading-snug mb-0.5">' + esc(ev.title) + '</h4>' +
          '<div class="flex items-center space-x-2 text-[10px] text-slate-400 font-normal">' +
            '<span>' + esc(ev.loc) + '</span>' +
            '<span>•</span>' +
            '<span>' + esc(ev.time) + '</span>' +
          '</div>' +
        '</div>' +
      '</div>';
    }).join('');
  }
}
"""

start_marker = "/* ── Hero render ───────────────────────────────────────────── */"
end_marker = "/* ── Portal render ─────────────────────────────────────────── */"

start_idx = content.find(start_marker)
end_idx = content.find(end_marker)

if start_idx != -1 and end_idx != -1:
    content = content[:start_idx] + new_js + "\n" + content[end_idx:]
    with open('pages/shared/announcements.html', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully replaced render functions in announcements.html!")
else:
    print("Markers not found! start_idx:", start_idx, "end_idx:", end_idx)
