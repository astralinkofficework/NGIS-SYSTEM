import json,re,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files=[*ROOT.glob('*.py'),*ROOT.glob('*.html')]
for folder in ('pages','assets/js','assets/css'):
 files += [p for p in (ROOT/folder).rglob('*') if p.suffix in ('.html','.js','.css')]
patterns={
 'services':r'teacher-services|service-requests|serviceRequests|Services Hub|services_hub',
 'main_class':r'mainClass|main_class|main_class_id|additionalClasses|additional_classes|enrollments\s*\[\s*0|placements\s*\[\s*0',
 'descriptions':r'hero-(?:description|greeting|subtitle)|page-(?:description|subtitle)|HERO_CONFIG|greeting\s*:|subtitle\s*:'
}
report={}
for key,pattern in patterns.items():
 rx=re.compile(pattern,re.I)
 report[key]=[{'file':str(p.relative_to(ROOT)).replace('\\','/'),'matches':[{'line':i,'text':line.strip()[:340]} for i,line in enumerate(p.read_text(encoding='utf-8-sig',errors='replace').splitlines(),1) if rx.search(line)]} for p in files if rx.search(p.read_text(encoding='utf-8-sig',errors='replace'))]
report['inventory']=[str(p.relative_to(ROOT)).replace('\\','/') for p in files]
report['protected_hashes']={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'data').glob('*.json')}
out=ROOT/'scratch/mvp-scope-before.json';out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:{'files':len(v),'matches':sum(len(x['matches']) for x in v)} for k,v in report.items() if k in patterns},indent=2))
