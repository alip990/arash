# Historical 65-item draft only. Keep the reviewed master files intact.
from pathlib import Path
import re,csv
src=Path('original') if Path('original').exists() else Path('../thesis-final-textes')
lines=(src/'EXAMINER-REPORT-v3.md').read_text().splitlines()
rows=[]
def entry(id,comment,loc,level,action):
 rows.append([id,comment.replace('|','/'),loc,level,action.replace('|','/')])
for i,(l,a) in enumerate(zip(['3.3, 4.13','3.8, 4.13','3.8, 4.9','4.8, 4.13','3.2, 5.5','4.12–13','4.12–13','3.7, 4.12–13','4.10, 4.13','3.10, 4.13'],[
'Reserve outer test and assert IDs disjoint. Fit preprocessing within development.',
'Estimate net default cash once. Validate realized and expected outcomes separately.',
'Label observed and simulated outcomes. Remove unproved bound and state identification limits.',
'Compare ceiling, fixed uplift, discount controls, matched books and equal-budget random search.',
'Restrict target to terminal originations and evaluate mature loans separately.',
'Use a second fixed-term cohort with a maturity gap. Disclose late reporting.',
'Vary horizon risk and interest collection in six-payment scenario.',
'Relabel proxy, test shuffling and conditional group differences.',
'Freeze a rule over response assumptions and compare to scenario tuning.',
'Define directional tests, primary outcome, conditional intervals and vintage sensitivity.']),1):
 x=next(x for x in lines if x.startswith(f'{i}. **'))
 entry('C'+str(i),x.split('**')[1],l,'Critical' if i<=4 else 'Major',a)
for i,(l,a) in enumerate(zip(['1, abstracts','2','3','4','5'],[
'Align the title, population, compound question, H1–H3, product and application limits.',
'Compare mechanisms and nearest studies, integrate Stein, qualify novelty and rewards evidence.',
'Specify payoffs, approval, data lineage, limits, and ethics.',
'Separate runs, empirical comparisons, risk, search and pricing. Add volumes and fixed-book results.',
'Answer each question with qualifications, remove unsupported operations and model claims.']),1):
 chunk='\n'.join(lines).split('### Chapter '+str(i))[1].split('### Chapter')[0].split('## C.')[0]
 for j,x in enumerate([x for x in chunk.splitlines() if x.startswith(('**Major','**Minor'))]):
  entry('B'+str(i)+'ab'[j],x.split('**')[-1].strip(),l,'Major' if not j else 'Moderate',a)
k=0
for x in '\n'.join(lines).split('### Specific corrections')[1].split('## E.')[0].splitlines():
 if x.startswith('| ') and not x.startswith('| Location'):
  k+=1
  _,where,what,_=x.split('|')
  entry('D'+str(k),what.strip(),where.strip(),'Minor' if k in (2,14,15) else 'Moderate','Check and correct '+where.strip()+' against text, outputs or primary source.')
for x in lines:
 if re.match(r'^\d+\. [^*]',x):entry('E'+x.split('.')[0],x.split('. ',1)[1],'Defense crosswalk','Moderate','Provide an evidence-based defense note with the revised analysis.')
 if re.match(r'^\| [1-6] ·',x):
  _,n,c,a,_=x.split('|')
  entry('G'+n[1],c.strip(),'All chapters','Major',a.strip())
for n,(c,l,a) in enumerate([
('Rebuild outer holdout and disclose exploration','3, 4','Separate original and corrective analyses.'),
('Contrast forecasts and outcomes on common books','3, 4','Calculate missing forecast, net loss and early S3 contrast.'),
('Scope, fixed response and repricing attribution','Abstracts, 4–5','Show contractual bridge and test frozen policy.'),
('Horizon and timing assumptions','4.12–13','Test sensitivity and describe observation windows.'),
('Forms, proposal, dates, rendering and packages','Front, Appendix A','Flag unverifiable details. Record run environment and inspect PDF.'),
('Preserve v3 structure, footnotes, equations, typography and numbering','Whole thesis','Edit existing XML and validate structure and navigation.'),
('Review highlighted fields and secondary dataset','Appendix, 4.12','Document unverified fields and dataset limitations.'),
('Improve interval layout, figure legends, Persian/English register and terminology','Throughout','Check final rendering and distinguish approval, take-up and cash.'),
('Document question-to-result alignment and preserve critical negative evidence','1, 4, 5','Cross-check questions, methods, results and conclusions.')],1):
 entry(('V' if n<6 else 'N')+str(n),c,l,'Major' if n<=4 else 'Minor',a)
if __name__=='__main__':
 with open('work/initial_plan.tmp','w') as f:
  print("""# Implementation plan | v3
Sources are EXAMINER-REPORT-v3 (B–G), REVIEW-v3 (V) and 05_v3_notes (N). No THESIS_REVIEW folder or six numbered files were supplied. Locations refer initially to the original chapters. Preserve the Word source and historical estimates. Keep the corrective work distinguishable.

## Analysis specification before new evaluations
Primary corrective contrast H1, nominal total receipts less funded principal under S3 minus S2. H2 and H3 are exploratory fixed-behavior simulations using the original interest scaling. Positive support requires a lower 95% limit above zero. Restrict the supplemental evaluation to 36-month terminal originations with time to mature. Reserve the assessment set first, select models using development data only, separate calibration and tuning, estimate net charged-off receipts once, and compare the five rules with simple alternatives. Include a temporally separated 2015 test. Prior exploration of this database prevents calling it an untouched external sample. Preserve all original experiments.

| ID | Review comment | Chapter/Section | Severity | Required correction | Implementation status |
|---|---|---|---|---|---|""",file=f)
  for row in sorted(rows,key=lambda x:['Critical','Major','Moderate','Minor'].index(x[3])): print('| '+' | '.join(row+['Planned'])+' |',file=f)
 print(len(rows))
