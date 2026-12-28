"""Re-estimation of conditional cash and matched price tests."""
import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import numpy as np,pandas as pd,prep_lc as p, stage2_lc as v
from v2_profit import interest_pv
d=pd.read_parquet('work/cache.parquet')
base=(.15,.10,.035,.7,1.)
def sched(r):return 3*r/(-np.expm1(-36*np.log1p(r/12)))-1
np.testing.assert_allclose(sched(np.array([.06,.2])),interest_pv(np.ones(2),np.array([.06,.2]),36,36))
def boot(x):
 rng=np.random.RandomState(7)
 return np.percentile([rng.choice(x,len(x)).sum() for i in range(1000)],[2.5,97.5])
for run in ['main','time']:
 def load(k):return np.load('work/'+run+k+'.npy')
 train=d.iloc[load('fit')].copy()
 train['cash']=train.total_pymnt-train.funded_amnt
 train['sched']=train.funded_amnt*sched(train.int_rate/100)
 good=train[train.default==0].groupby('grade')
 bad=train[train.default==1].groupby('grade')
 factor=good.cash.sum()/good.sched.sum()
 loss=-bad.cash.sum()/bad.funded_amnt.sum()
 print(run,factor,loss)
 def calc(part):
  t=d.iloc[load(part)].copy()
  P=load('chosen'+part)
  A=t.funded_amnt.values
  y=t.default.values
  r=t.int_rate.values/100
  g=t.grade
  alpha=g.map(factor).values
  L=g.map(loss).values
  assert np.isfinite(alpha+L).all()
  anchor=g.map(train.groupby('grade').int_rate.median()).values/100
  def band(x):return np.digitize(x,[680,720,760])
  fico=pd.Series(band(t.fico)).map(train.groupby(band(train.fico)).int_rate.median()).values/100
  qa=v.pctl_map(train.loan_amnt)(t.loan_amnt)
  qi=v.pctl_map(train.annual_inc)(t.annual_inc)
  cash=t.total_pymnt.values-A
  ci=np.where(y,t.total_rec_int.fillna(0).clip(lower=0),cash.clip(0))
  def E(rate,pr=P):return A*((1-pr)*alpha*sched(rate)-pr*L)
  def price(theta,pr=P,ref=anchor,mode='value'):
   k,c,h,w,tau=theta
   value=w*qa+(1-w)*qi
   if mode=='shuffle':value=np.random.default_rng(42).permutation(value)
   if mode=='constant':value=value.mean()
   return v.dyn_rate(pr,value,ref,r,.03,k,c,h)
  def mask(e,tau=1,pr=P):return (e>0)&(pr<=tau)
  def objective(theta):
   e=E(price(theta))
   a=mask(e,theta[-1])
   return e[a].sum()-.03*A.sum()*max(0,.05-a.mean())
  if part=='val':
   diag=pd.DataFrame(dict(grade=g,actual=cash,pred=E(r),fund=A,year=t.issue_year))
   for by in ['year','grade']:diag.groupby(by)[['actual','pred','fund']].sum().to_csv('results/'+run+'_valid_'+by+'.csv')
   print('Validation total',cash.sum(),E(r).sum())
   theta,curve=v.run_ga(objective)
   random,score=v.run_random_search(objective,budget=2500)
   print('theta',theta,'GA',curve[-1],'random',random,score)
   return theta,random
  return evaluate(t,P,r,A,y,ci,cash,qa,qi,anchor,fico,E,price,mask)
 def evaluate(t,P,r,A,y,ci,cash,qa,qi,anchor,fico,E,price,mask):
  rows=[]; vectors={}; approvals={}; rates={}
  def record(name,z,sel=None,tau=1,pr=P):
   e=E(z,pr)
   if sel is None:sel=mask(e,tau,pr)
   cf=cash+ci*(sched(z)/sched(r)-1)
   if np.array_equal(z,r):np.testing.assert_allclose(cf,cash,rtol=0,atol=.000001)
   vectors[name]=cf*sel
   approvals[name]=sel
   rates[name]=z
   rows.append([name,sel.sum(),A[sel].sum(),y[sel].mean(),z[sel].mean(),e[sel].sum(),cash[sel].sum(),cf[sel].sum(),cf[sel].sum()/A[sel].sum()])
  all_=np.ones(len(t),bool)
  record('S1',r,all_)
  record('S2',r,t.grade.isin(list('ABC')).values)
  record('S3',r)
  record('S4',price(base))
  record('S5',price(theta),tau=theta[-1])
  record('random',price(random),tau=random[-1])
  record('noDiscount',price([.15,.1,0,.7,1]))
  for m in ['constant','shuffle']:record(m,price(base,mode=m))
  for k in [.01,.03]:
   z=np.clip(r+k,.06,.30)
   record('plus'+str(k),z)
   record('matched'+str(k),z,approvals['S5'])
   record('all'+str(k),z,all_)
  record('baseMatched',price(base),approvals['S5'])
  for tag in pd.read_csv('results/'+run+'_models.csv').tag.unique():
   pp=load(tag+'test')
   record(tag+'Contract',r,pr=pp)
   for label,ref in [('F',fico),('G',anchor)]:record(tag+label,price(base,pp,ref),pr=pp)
  pd.DataFrame(rows,columns='strategy n funded default rate expected observed simulated ratio'.split()).to_csv('results/'+run+'_policies.csv',index=False)
  print(run,rows[:5])
  book=pd.DataFrame(dict(year=t.issue_year,grade=t.grade,actual=cash,pred=E(r),fund=A))
  for by in ['year','grade']:
   book.groupby(by)[['actual','pred','fund']].sum().to_csv('results/'+run+'_'+by+'.csv')
  tests=[]
  for a,b in [('S3','S2'),('S4','S3'),('S5','S4'),('S5','matched0.03')]:
   diff=vectors[a]-vectors[b]
   mon=pd.Series(diff).groupby(t.issue_month.values).sum().to_numpy()
   tests.append([a,b,diff.sum(),*boot(diff),*boot(mon)])
  pd.DataFrame(tests,columns='a b diff lo hi monthLo monthHi'.split()).to_csv('results/'+run+'_contrasts.csv',index=False)
  # Difference in offered rates at similar scores, amounts and grades.
  group=pd.DataFrame(dict(P=pd.qcut(P,10,duplicates='drop'),G=t.grade.values,A=pd.qcut(A,5,duplicates='drop'),Q=pd.qcut(t.annual_inc.values,5,labels=False,duplicates='drop')))
  gaps=[]
  for name in ['S4','S5']:
   group['rate']=rates[name]*1e4
   for cols in [['P'],['P','G','A']]:
    data=group[group.Q.isin([0,4])].groupby(cols+['Q'],observed=True).rate.agg(['mean','count','var']).unstack().dropna()
    w=data['count'].sum(axis=1);w=w/w.sum()
    gap=(w*(data['mean'][4]-data['mean'][0])).sum()
    se=np.sqrt(((w**2)*(data['var']/data['count']).sum(axis=1)).sum())
    gaps.append([name,len(cols),len(data),data['count'].sum().sum(),gap,se])
  pd.DataFrame(gaps,columns='rule controls cells n gap_bp se_bp'.split()).to_csv('results/'+run+'_fair.csv',index=False)
  # As-of-discount sensitivity for scheduled interest is separate from cost of funding.
  return
 theta,random=calc('val')
 calc('test')
