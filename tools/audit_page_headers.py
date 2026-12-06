"""Structural inventory of title descriptions; does not alter source files."""
import argparse,json,re
from html.parser import HTMLParser
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
TITLE_CLASSES={'page-title','hero-title','tp-page-title','exw-page-title','ngis-compact-header-title','smx-page-title','nrg-page-title'}
DESCRIPTION_CLASSES={'page-description','page-subtitle','page-sub','hero-description','hero-greeting','hero-subtitle','tp-page-subtitle','exw-page-subtitle','exw-page-sub','ngis-compact-header-subtitle','smx-page-subtitle','smx-sub','pv-hero-greeting'}
class Node:
 def __init__(self,tag='',attrs=None,parent=None,start=0):
  self.tag=tag;self.attrs=dict(attrs or []);self.parent=parent;self.start=start;self.end=start;self.children=[];self.data=''
 def classes(self):return set(self.attrs.get('class','').split())
 def ancestors(self):
  node=self.parent
  while node:yield node;node=node.parent
 def walk(self):
  yield self
  for child in self.children:yield from child.walk()
 def text(self):return ' '.join((self.data+' '+' '.join(c.text() for c in self.children)).split())
class Tree(HTMLParser):
 def __init__(self,source):
  super().__init__(convert_charrefs=True);self.source=source;self.offsets=[0];self.root=Node();self.stack=[self.root]
  for line in source.splitlines(keepends=True):self.offsets.append(self.offsets[-1]+len(line))
  self.feed(source)
 def position(self):
  line,column=self.getpos();return self.offsets[line-1]+column
 def handle_starttag(self,tag,attrs):
  node=Node(tag,attrs,self.stack[-1],self.position());node.end=node.start+len(self.get_starttag_text());self.stack[-1].children.append(node)
  if tag not in VOID:self.stack.append(node)
 def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs);self.handle_endtag(tag)
 def handle_endtag(self,tag):
  for index in range(len(self.stack)-1,0,-1):
   if self.stack[index].tag==tag:
    self.stack[index].end=self.source.find('>',self.position())+1;self.stack=self.stack[:index];break
 def handle_data(self,text):
  if self.stack[-1].tag not in ('script','style'):self.stack[-1].data+=text

def title(node):return node.tag=='h1' or bool(node.classes() & TITLE_CLASSES)
def scan(path):
 source=path.read_text(encoding='utf-8-sig');tree=Tree(source);result=[]
 for node in tree.root.walk():
  if node.tag not in ('p','div','span') or node.end<=node.start:continue
  ancestors=list(node.ancestors())
  if any(a.tag in ('article','form','dialog') or a.attrs.get('role')=='dialog' or a.attrs.get('id') in ('artReader','ldContent','ldError') for a in ancestors):continue
  if node.tag!='p' and not node.classes() & DESCRIPTION_CLASSES:continue
  # A subtitle class is evidence only when it belongs to a real title group.
  owner=None
  for ancestor in ancestors[:3]:
   if any(title(n) for n in ancestor.walk()):owner=ancestor;break
  if not owner:continue
  siblings=node.parent.children
  previous=siblings[siblings.index(node)-1] if siblings.index(node)>0 else None
  structural=previous and any(title(n) for n in previous.walk())
  if not node.classes() & DESCRIPTION_CLASSES and not structural:continue
  if any(n.tag in ('a','button','input','select','textarea','time') for n in node.walk()):continue
  essential='data-ngis-header-context' in node.attrs or bool(node.classes() & {'hero-date','hero-meta','page-date','tw-hero-date'})
  text=node.text()
  if re.search(r'^(Academic [Yy]ear|Semester|Term|Class:|Main Class:|Campus:|Department:)\b',text):essential=True
  if title(node) or any(title(n) for n in node.walk()):continue
  result.append({'file':str(path.relative_to(ROOT)).replace('\\','/'),'line':source.count('\n',0,node.start)+1,
   'id':node.attrs.get('id',''),'classes':sorted(node.classes()),'text':text,'essential':essential,
   'start':node.start,'end':node.end,'markup':source[node.start:node.end],
   'owners':[{'tag':a.tag,'id':a.attrs.get('id',''),'classes':sorted(a.classes()),'role':a.attrs.get('role','')} for a in ancestors[:5]]})
 return result

def decision(row):
 file=row['file'];identity=row['id'];owners=row.get('owners',[])
 if not file.startswith('pages/') and file!='PAGE_TEMPLATE.html':return 'keep_non_portal_document'
 if identity=='errorDesc' or any(any(c.startswith(('ngis-err-','ngis-state-')) for c in o['classes']) for o in owners):return 'keep_error_guidance'
 if identity=='artSubtitle' or any('art-header' in o['classes'] or 'ld-header' in o['classes'] for o in owners):return 'keep_article_or_lesson_content'
 if identity=='revIntakeRef':return 'keep_record_reference'
 if re.search(r'redirect|opening announcements|has moved',row['text'],re.I):return 'keep_navigation_status'
 if row['essential']:
  if re.match(r'Academic Year\s+\d',row['text'],re.I) and not identity and not re.fullmatch(r'Academic Year\s+\d{4}\s*[-\u2013\u2014]\s*\d{4}',row['text'],re.I):return 'trim_to_year_context'
  return 'keep_academic_context'
 return 'remove_description'

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'scratch/page-header-inventory-before.json');args=parser.parse_args()
 files=sorted([*ROOT.glob('*.html'),*(ROOT/'pages').rglob('*.html')]);items=[row for path in files for row in scan(path)]
 for row in items:row['decision']=decision(row)
 args.output.write_text(json.dumps({'pages_scanned':len(files),'candidates':items},indent=2,ensure_ascii=False),encoding='utf-8')
 print(json.dumps({'pages_scanned':len(files),'candidates':len(items),'files_with_candidates':len({r['file'] for r in items})}))
 for row in items:print(f"{row['file']}:{row['line']} {row['decision']} {row['id']} {row['text'][:170]}")
if __name__=='__main__':main()
