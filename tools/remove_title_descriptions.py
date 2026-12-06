"""One source migration over structurally reviewed page title descriptions.

Run the inventory first; this checks source slices before removing anything.
Preserves dates, real academic context, record references, articles, lessons,
form content, errors and redirects. Shared dynamic builders are maintained in JS.
"""
import json,re
from collections import defaultdict
from pathlib import Path
from audit_page_headers import ROOT,scan,decision

def main():
 files=sorted([*ROOT.glob('*.html'),*(ROOT/'pages').rglob('*.html')]);changes=defaultdict(list);kept=[]
 for path in files:
  for row in scan(path):
   row['decision']=decision(row)
   if row['decision'] in ('remove_description','trim_to_year_context'):changes[path].append(row)
   else:kept.append(row)
 applied=[]
 for path,rows in changes.items():
  source=path.read_text(encoding='utf-8-sig')
  for row in sorted(rows,key=lambda r:r['start'],reverse=True):
   assert source[row['start']:row['end']]==row['markup'],row['file']
   replacement=''
   if row['decision']=='trim_to_year_context':
    year=re.match(r'Academic Year\s+\d{4}\s*[-\u2013\u2014]\s*\d{4}',row['text'],re.I).group(0).strip()
    # Keep only the year, preserving the existing context element's attributes.
    opening=row['markup'][:row['markup'].index('>')+1]
    replacement=opening+year+row['markup'][row['markup'].rfind('</'):]
   source=source[:row['start']]+replacement+source[row['end']:]
   applied.append(row)
  # Remove whitespace-only lines left by the removed element, not content gaps.
  source=re.sub(r'(?m)^[ \t]+$', '', source)
  path.write_text(source,encoding='utf-8')
 report={'pages_scanned':len(files),'files_modified':len(changes),'changes':applied,'preserved':kept}
 target=ROOT/'docs/audit/title-description-removal.json';target.parent.mkdir(parents=True,exist_ok=True)
 target.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
 print(json.dumps({k:v for k,v in report.items() if k not in ('changes','preserved')}))
if __name__=='__main__':main()
