from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import pandas as pd,numpy as np,re,subprocess,hashlib,json
def document(path):
 with ZipFile(path) as z:
  assert z.testzip() is None
  for x in z.namelist():
   if x.endswith('.xml'): E.fromstring(z.read(x))
  return E.fromstring(z.read('word/document.xml'))
a=document('original/thesis_v3.docx');b=document('Revised_Master_Thesis.docx')
def count(e,n):return len(e.findall('.//{*}'+n))
for tag in ['footnoteReference','oMath','blip','instrText','sectPr']:
 print(tag,count(a,tag),count(b,tag));assert count(b,tag)==count(a,tag)>0
assert count(a,'tbl')+3==count(b,'tbl')
txt=lambda e:''.join(t.text or '' for t in e.findall('.//{*}t'))
text=[txt(e) for e in b[0]]
refs=[int(m[1]) for x in text if (m:=re.match(r'^\[(\d+)\]',x))]
assert refs==list(range(1,52)),refs
cit={int(n) for x in text[text.index('فصل اول: کلیات تحقیق'):text.index('منابع')] for c in re.findall(r'\[([۰-۹]+(?:، [۰-۹]+)*)\]',x) for n in c.split('، ')}
assert cit==set(refs)
print('51 numbered entries matched to citations')
for j in range(3):
 lines=Path('work/toc'+str(j)+'.txt').read_text().splitlines()
 assert all(x.replace('\t','') in text for x in lines)
 print('Index',j,len(lines))
pages=subprocess.check_output(['pdftotext','-layout','Revised_Master_Thesis.pdf','-']).decode().split('\f')[:-1]
assert all(x.strip() for x in pages)
print('PDF pages',len(pages))
for i in range(1,68):
 assert re.sub('[\u202a-\u202e ]','',pages[i+16].strip().splitlines()[0])==str(i),i
print('printed pagination 1–67')
for n in ('main','time'):
 ps=pd.read_csv('results/'+n+'_policies.csv',index_col=0)
 cs=pd.read_csv('results/'+n+'_contrasts.csv')
 for row in cs.itertuples():
  assert abs(ps.simulated[row.a]-ps.simulated[row.b]-row.diff)<.001
 assert (ps.observed.iloc[:3]==ps.simulated.iloc[:3]).all()
 assert ps.n.S5==ps.n['matched0.03'] and ps.funded.S5==ps.funded['matched0.03']
 for g in ['grade','year']:
  d=pd.read_csv('results/'+n+'_'+g+'.csv')
  assert abs(d.actual.sum()-ps.observed.S1)<.01 and abs(d.pred.sum()-ps.expected.S1)<.01
 print(n,'accounting and contrast checks OK')
for f in ['frozen','net_grid']:
 g=pd.read_csv('results/'+f+'.csv');assert len(g)==12 and (g.delta>0).sum()==5
assert len(pd.read_csv('results/stability.csv'))==9
assert len(pd.read_csv('results/short.csv'))==9
assert len(re.findall('^results/.*: OK$',Path('work/replay.log').read_text(),flags=re.M))==24
ids=lambda f:set(re.findall(r'^\| ([A-Z]\d+[ab]?) \|',Path(f).read_text(),flags=re.M))
assert ids('00_Implementation_Plan.md')==ids('02_Review_Response_Matrix.md')
assert len(ids('00_Implementation_Plan.md'))==65
print('Scenario and matrix checks OK')
