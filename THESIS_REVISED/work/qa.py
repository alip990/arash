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
 print(tag,count(a,tag),count(b,tag));assert count(b,tag)==count(a,tag)+(tag=='blip')>0
assert count(a,'tbl')+7==count(b,'tbl')
txt=lambda e:''.join(t.text or '' for t in e.findall('.//{*}t'))
text=[txt(e) for e in b[0]]
refs=[int(m[1]) for x in text if (m:=re.match(r'^\[(\d+)\]',x))]
assert refs==list(range(1,58)),refs
cit={int(n) for x in text[text.index('فصل اول: کلیات تحقیق'):text.index('منابع')] for c in re.findall(r'\[([۰-۹]+(?:، [۰-۹]+)*)\]',x) for n in c.split('، ')}
assert cit==set(refs)
print('57 numbered entries matched to citations')
for j in range(3):
 lines=Path('work/toc'+str(j)+'.txt').read_text().splitlines()
 assert all(x.replace('\t','') in text for x in lines)
 print('Index',j,len(lines))
pages=subprocess.check_output(['pdftotext','-layout','Revised_Master_Thesis.pdf','-']).decode().split('\f')[:-1]
assert all(x.strip() for x in pages)
print('PDF pages',len(pages))
numbers=[re.sub('[\u202a-\u202e ]','',p.strip().splitlines()[0]) for p in pages]
first=numbers.index('1')
last=next(k for k in range(first,len(numbers)) if not numbers[k].isdigit())
assert numbers[first:last]==list(map(str,range(1,last-first+1)))
print("Body starts on PDF page",first+1,"through printed page",last-first)
assert last-first>=79
fa='بهینه سازی سبد اعتباری و نرخ سود در مدل BNPL با استفاده از الگوریتم یادگیری ماشین'
en='Optimization of Credit Portfolio and Interest Rate in the BNPL Model Using Machine Learning Algorithms'
assert txt(b).count(fa)==5 and txt(b).count(en)==2
assert 'مدیریت فناوری اطلاعات' not in txt(b)
assert txt(b).count('دکتر محمدهادی زاهدی')>=2
with ZipFile('Revised_Master_Thesis.docx') as z:
 assert E.fromstring(z.read('docProps/core.xml')).find('{*}title').text==fa
 rels={x.get('Id'):x.get('Target') for x in E.fromstring(z.read('word/_rels/document.xml.rels'))}
 for blip in b.findall('.//{*}blip'):
  target=rels[blip.get('{'+b.nsmap['r']+'}embed')]
  assert 'word/'+target in z.namelist()
 assert z.read('word/media/front.png')==Path('results/pareto_new.png').read_bytes()
for m in re.findall(r'^> ([۱۲۳]\..+؟)',Path('06_Proposal_Alignment_Guideline.md').read_text(),re.M):
 assert m in text,m
assert len([x for x in text if x.startswith(('۱. ','۲. ','۳. ')) and x.endswith('؟')])==3
print("Titles, questions, figure relationships OK")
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
assert len(ids('00_Implementation_Plan.md'))==95
print('Scenario and matrix checks OK')
def statuses(name):
 rows=[x.split('|') for x in Path(name).read_text().splitlines() if re.match(r'^\| [A-Z]\d+[ab]? \|',x)]
 assert len(rows)==len(set(x[1] for x in rows))==95
 return {x[1].strip():x[-2].strip() for x in rows}
assert statuses('00_Implementation_Plan.md')==statuses('02_Review_Response_Matrix.md')
assert {k for k in statuses('00_Implementation_Plan.md') if k.startswith('P')}=={'P'+str(i) for i in range(1,31)}
assert len(pd.read_csv('results/front.csv'))==32
s=pd.read_csv('results/front_stability.csv')
assert len(s)==10 and np.isclose(s.iloc[0].expected,34291062.59,atol=.01,rtol=0)
assert np.allclose(s.ceiling_pd,s.weighted_pd) and (s.ceiling_gap.abs()<=100).all() and (s.ceiling_expected>s.expected).all()
assert len(np.intersect1d(np.load('work/mainval.npy'),np.load('work/timetest.npy')))==13775
assert len(json.loads(Path('results/latency.json').read_text())['tests_passed'])==27
assert (pd.read_csv('results/mlp.csv').ap<pd.read_csv('results/mlp.csv').winner_ap).all()
assert fa in txt(document('Progress_Report_Update.docx'))
print('95 matched statuses, S6 stability, temporal overlap, MLP, prototype and addendum OK')
