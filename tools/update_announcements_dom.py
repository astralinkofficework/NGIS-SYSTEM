import re

with open('pages/shared/announcements.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update <head> to add Merriweather and navbar.css?v=2.0
if 'family=Merriweather' not in content:
    content = content.replace(
        '<link rel="stylesheet" href="../../assets/css/announcements.css">',
        '<link rel="stylesheet" href="../../assets/css/navbar.css?v=2.0">\n<link rel="stylesheet" href="../../assets/css/announcements.css">\n<link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,300;0,400;0,700;1,300&display=swap" rel="stylesheet">'
    )

# 2. Update #annPortal markup
portal_old_match = re.search(r'(<!-- ════════════ PORTAL ════════════ -->\s*<div id="annPortal">)(.*?)(</div><!-- /#annPortal -->)', content, re.DOTALL)
if portal_old_match:
    new_portal_inner = """
      <!-- Editorial Breaking / Latest Ticker Bar -->
      <div class="ann-ticker-bar bg-emerald-950 text-white border-t border-b border-emerald-900/60 text-xs py-2 px-4 sm:px-6 mb-6 rounded-xl flex items-center shadow-xs">
        <div class="flex items-center space-x-2 mr-4 shrink-0">
          <span class="flex h-2 w-2 relative">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span class="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <span class="text-[11px] font-medium uppercase tracking-wider text-emerald-400 bg-emerald-900/80 px-2 py-0.5 rounded border border-emerald-700/50">LATEST</span>
        </div>
        <div class="overflow-hidden whitespace-nowrap relative flex-1" id="annTickerTrackWrap">
          <div class="inline-block ann-ticker-track" id="annTickerTrack">
            <span class="ann-ticker-item">Loading latest campus dispatches...</span>
          </div>
        </div>
      </div>

      <!-- Category Navigation Rail -->
      <nav class="ann-cat-rail flex items-center space-x-2 overflow-x-auto no-scrollbar pb-3 mb-6 border-b border-slate-200" id="annCatNav" aria-label="News categories">
        <button class="ann-cat-pill active" data-action="filter-cat" data-cat="all">All Dispatches</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="school-news">School News</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="academic">Academics</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="events">Events</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="sports">Sports</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="achievements">Honors &amp; Awards</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="clubs">Clubs</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="holidays">Holidays</button>
        <button class="ann-cat-pill" data-action="filter-cat" data-cat="exams">Exams</button>
      </nav>

      <!-- Editorial Controls Bar (Search, Summary, Sort, Manage) -->
      <div class="ann-controls-bar flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-4 rounded-xl border border-slate-200 shadow-xs mb-8">
        <div class="relative flex-1 max-w-lg">
          <span class="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
            <span data-ngis-icon="search"></span>
          </span>
          <input type="text" id="annSearch" class="w-full pl-10 pr-12 py-2 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-emerald-700 focus:bg-white transition-all font-normal" placeholder="Search dispatches, circulars, or keywords..." autocomplete="off" aria-label="Search">
          <span class="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none text-[11px] font-medium text-slate-400">⌘K</span>
        </div>
        <div class="flex items-center gap-3 self-end md:self-auto shrink-0">
          <div class="hidden sm:flex items-center text-xs text-slate-500 font-normal px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg" id="annFilterSummary">
            <span>All Campuses</span>
            <span class="mx-2 text-slate-300">•</span>
            <span>Term 2 · 2026</span>
            <span class="mx-2 text-slate-300">•</span>
            <span id="annDispatchCount" class="text-emerald-800 font-medium">Active Newsroom</span>
          </div>
          <select id="annSort" class="text-xs text-slate-700 bg-white border border-slate-200 rounded-lg px-3 py-2 font-normal focus:outline-none focus:ring-2 focus:ring-emerald-700 cursor-pointer" aria-label="Sort order">
            <option value="latest">Latest Dispatches</option>
            <option value="oldest">Oldest Dispatches</option>
            <option value="popular">Most Read</option>
            <option value="pinned">Pinned First</option>
          </select>
          <button class="ann-filter-toggle-btn text-xs text-slate-700 bg-white border border-slate-200 rounded-lg px-3 py-2 hover:bg-slate-50 transition-colors flex items-center gap-1.5 font-normal" id="annFilterToggle" aria-expanded="false">
            <span data-ngis-icon="filter"></span>Filters
          </button>
          <a class="text-xs text-white bg-[#176B45] hover:bg-[#0F5132] px-3.5 py-2 rounded-lg transition-colors flex items-center gap-1.5 font-normal shadow-xs" id="annManageBtn" href="../admin/admin-news.html" hidden>
            <span data-ngis-icon="edit"></span>Manage
          </a>
        </div>
      </div>

      <!-- Filter drawer -->
      <div class="ann-filter-drawer bg-white border border-slate-200 rounded-xl p-4 mb-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 shadow-xs" id="annFilterDrawer" style="display:none">
        <select id="fCat" class="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg p-2.5 font-normal"><option value="">All Categories</option><option value="school-news">School News</option><option value="academic">Academic</option><option value="events">Events</option><option value="sports">Sports</option><option value="achievements">Achievements</option><option value="clubs">Clubs</option><option value="holidays">Holidays</option><option value="exams">Exams</option></select>
        <select id="fDept" class="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg p-2.5 font-normal"><option value="">All Departments</option><option>Administration</option><option>English</option><option>Mathematics</option><option>Science</option><option>Khmer</option><option>Chinese</option><option>Physical Education</option></select>
        <select id="fGrade" class="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg p-2.5 font-normal"><option value="">All Grades</option><option>Grade 10</option><option>Grade 11</option><option>Grade 12</option></select>
        <select id="fImp" class="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg p-2.5 font-normal"><option value="">All Importance</option><option value="urgent">Urgent</option><option value="important">Important</option><option value="info">Info</option></select>
      </div>

      <!-- Front Page Lead Grid (7 Cols Feature + 5 Cols Secondary Stack) -->
      <section class="mb-12" id="annHeroWrap" data-purpose="front-page-lead"></section>

      <!-- Two-column news architecture: Dispatch Newsfeed (8 Cols) vs. Right Intelligence Rail (4 Cols) -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 ann-content-grid">
        <!-- Primary Story Feed (8 Cols) -->
        <div class="lg:col-span-8 space-y-6">
          <div class="flex items-center justify-between border-b-2 border-emerald-900 pb-3">
            <div class="flex items-center space-x-2">
              <span class="w-3 h-3 bg-emerald-900 rounded-xs"></span>
              <h2 class="text-sm font-medium text-slate-900 uppercase tracking-wide">Campus Dispatch &amp; Articles</h2>
            </div>
            <span class="text-xs font-normal text-slate-500" id="annCount">Chronological Stream</span>
          </div>

          <div id="annMagGrid"></div>

          <div class="pt-4 text-center">
            <button id="annLoadMore" class="inline-flex items-center gap-2 px-6 py-2.5 bg-white border border-slate-200 hover:border-slate-300 text-slate-700 rounded-lg text-xs font-medium shadow-xs hover:bg-slate-50 transition-colors">
              <span data-ngis-icon="chevronDown"></span>Load More Dispatches
            </button>
          </div>
        </div>

        <!-- Right Intelligence Rail (4 Cols) -->
        <aside class="lg:col-span-4 space-y-8" aria-label="Intelligence Rail">
          <!-- Widget 1: Critical Directives & Notices -->
          <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
            <div class="flex items-center justify-between pb-4 mb-4 border-b border-slate-100">
              <div class="flex items-center space-x-2">
                <span class="w-2.5 h-2.5 bg-red-600 rounded-full animate-pulse"></span>
                <h3 class="text-xs font-medium text-slate-900 uppercase tracking-wider">Critical Directives</h3>
              </div>
              <span class="text-[10px] font-medium text-red-600 bg-red-50 border border-red-200 px-2 py-0.5 rounded">Action Required</span>
            </div>
            <div class="space-y-4" id="annNoticesBd">
              <div class="text-xs text-slate-400 py-2">Loading notices...</div>
            </div>
          </div>

          <!-- Widget 2: Most Read Across Campus -->
          <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
            <div class="flex items-center justify-between pb-4 mb-4 border-b border-slate-100">
              <h3 class="text-xs font-medium text-slate-900 uppercase tracking-wider">Most Read Across Campus</h3>
              <span class="text-[10px] text-slate-400">Past 7 Days</span>
            </div>
            <div class="space-y-4" id="annMostReadBd">
              <div class="text-xs text-slate-400 py-2">Loading popular dispatches...</div>
            </div>
          </div>

          <!-- Widget 3: Upcoming Agenda & Dates -->
          <div class="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
            <div class="flex items-center justify-between pb-4 mb-4 border-b border-slate-100">
              <h3 class="text-xs font-medium text-slate-900 uppercase tracking-wider">Upcoming Agenda &amp; Dates</h3>
              <a href="../student/student-calendar.html" class="text-[11px] text-emerald-800 hover:underline">Full Calendar →</a>
            </div>
            <div class="space-y-4" id="annEventsBd">
              <div class="text-xs text-slate-400 py-2">Loading agenda...</div>
            </div>
          </div>
        </aside>
      </div>
"""
    content = content[:portal_old_match.start(2)] + new_portal_inner + content[portal_old_match.end(2):]

with open('pages/shared/announcements.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated announcements.html DOM markup successfully!")
