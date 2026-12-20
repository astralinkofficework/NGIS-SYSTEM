import json, os, re
from pathlib import Path
ROOT = Path('.')
pages = sorted(ROOT.glob('pages/**/*.html'))
PATTERNS = {
 'html_table': r'<table\b',
 'tp_table': r'class="[^"]*\btp-table\b',
 'compact_table': r'class="[^"]*\b(?:compact-table|ngis-table|data-table)\b',
 'pag_component': r'NGIS_PAGINATION|ngis-pagination-wrapper|data-ngis-pagination',
 'pag_markup': r'class="[^"]*(?:pagination|pager|ngis-pag-|page-btn|page-size)[^"]*"',
 'page_size': r'pageSize|page_size|perPage|per_page|page-size|Page size|Rows per page|Show \d+',
 'search': r'data-ngis-search|type="search"|placeholder="Search|aria-label="Search|searchInput|search-input',
 'filters': r'filterSelect|filter-select|data-filter|class="[^"]*filter[^"]*"',
 'sort': r'sortBy|sort-by|sortKey|sort_key|data-sort',
 'skeleton': r'ngis-sk-|skeleton|sk-shimmer',
 'empty_state': r'data-empty-state|ngis-empty|empty-state|No .* found',
 'title_icon': r'(page-icon|title-icon|header-icon|page-title-icon|banner-icon|head-icon|hero-title-icon|title-ico)',
 'pag_js': r'\b(create|init)\s*\(|\.slice\s*\(|\.limit\b',
}
out=[]
for p in pages:
    t=p.read_text(encoding='utf-8',errors='replace')
    scripts=re.findall(r'<script[^>]+src="([^"]+)"',t)
    js=''
    for s in scripts:
        q=(p.parent / s.split('?')[0]).resolve()
        if q.exists() and q.suffix=='.js':
            js+=q.read_text(encoding='utf-8',errors='replace')
    marker={k:len(re.findall(v,t,re.I)) for k,v in PATTERNS.items() if k!='pag_js'}
    marker['pag_js']=len(re.findall(PATTERNS['pag_js'],js))
    marker['js_slice']=len(re.findall(r'\.slice\s*\(',js))
    marker['js_pag_create']=len(re.findall(r'NGIS_PAGINATION\.create|NGIS_PAGINATION\.init',js))
    marker['h1']=len(re.findall(r'<h1\b',t,re.I))
    marker['hero_config']=bool(re.search(r'HERO_CONFIG',t))
    out.append({'page':str(p).replace('\\','/'),'portal':p.parent.name,**marker,
                'scripts':[s.split('?')[0] for s in scripts if s.endswith('.js')]})
Path('scratch/inventory_tables.json').write_text(json.dumps(out,indent=1),encoding='utf-8')
# summary
for k in ['html_table','tp_table','compact_table','pag_component','pag_markup','page_size','search','filters','sort','skeleton','empty_state','title_icon','js_pag_create']:
    print(f'{k:18s} pages={sum(1 for r in out if r[k]>0):3d}  occurrences={sum(r[k] for r in out)}')
print('total pages',len(out))
