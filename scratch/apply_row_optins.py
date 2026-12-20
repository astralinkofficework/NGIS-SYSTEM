"""Opt pages into the shared NGIS_ROWS row-limit/pagination standard."""
from pathlib import Path

CFG = [
  # (path, exact table tag, attributes)
  ('pages/admin/admin-campus.html',
   '<table class="w-full text-left text-xs border-collapse">',
   'data-ngis-row-limit="10" data-ngis-row-pager="[data-purpose=\'table-pagination-footer\']" '
   'data-ngis-row-search="#campusSearchInput" '
   'data-ngis-row-filters="#filterDeptSelect,#filterGradeClassSelect,#filterStatusSelect" '
   'data-ngis-row-filter-mode="text" data-ngis-row-label="students"'),
  ('pages/principal/principal-services.html',
   '<table class="w-full text-left border-collapse min-w-[1020px] text-xs" id="requestsTable">',
   'data-ngis-row-limit="10" data-ngis-row-pager="#paginationNav" '
   'data-ngis-row-search="#searchInput" data-ngis-row-label="requests"'),
  ('pages/student/student-assignments.html',
   '<table class="sa-table" id="saAllTable">',
   'data-ngis-row-limit="10" data-ngis-row-search="#saSearchInput" data-ngis-row-label="assignments"'),
  ('pages/admin/admin-subjects.html',
   '<table class="w-full text-left font-body-md text-body-md min-w-[760px]">',
   'data-ngis-row-limit="10" data-ngis-row-label="subjects"'),
  ('pages/principal/principal-activity.html',
   '<table class="mgr-table">',
   'data-ngis-row-limit="10" data-ngis-row-search="#searchInput" '
   'data-ngis-row-filters="#roleFilter,#limitFilter" data-ngis-row-label="events"'),
]
for path, tag, attrs in CFG:
    p=Path(path); t=p.read_text(encoding='utf-8')
    if 'data-ngis-row-limit' in t and tag in t and attrs[:24] in t:
        print('already',path); continue
    if tag not in t:
        print('MISSING TAG',path,tag); continue
    # only first occurrence; attributes inserted before the closing '>'
    newtag = tag[:-1].rstrip() + '\n               ' + attrs + '>'
    t=t.replace(tag,newtag,1)
    p.write_text(t,encoding='utf-8')
    print('opted in',path)
