import sys,json
sys.path.insert(0,'bnpl_thesis_code/code')
import numpy as np,pandas as pd,prep_lc as p, stage2_lc as v
from v2_profit import interest_pv
from run_v2 import policy,Scenario,cohorts,counterfactual
d=pd.read_parquet('work/cache.parquet')
df=p.sample(d,400000)
s=p.splits(df)
b,t,L,m=cohorts(df,s,s['idx_val'],np.ones(60000)*.2,np.load('work/oldpd.npy'),'random','term')
theta=list(json.load(open('bnpl_thesis_code/results/v2/ga_best.json'))['theta'].values())
ap,r,*_=policy(t,Scenario(L,'term'),'S5',theta)
print('S5',ap.sum(),counterfactual(t,r,ap).sum())
assert abs(counterfactual(t,r,ap).sum()-99376868.86)<5
g=pd.read_csv('bnpl_thesis_code/results/v2/behavior_gain.csv')
g['frozen']=[policy(t,Scenario(L,'term',beta=x.beta,gamma=x.gamma),'S5',theta)[2].sum() for x in g.itertuples()]
g['delta']=g.frozen-g.S3
g['regret']=g.S5-g.frozen
print(g[['beta','gamma','delta','regret']])
g.to_csv('results/frozen.csv',index=False)
u=t.subset(t.amount<=5000)
A=u.amount
th=pd.read_csv('bnpl_thesis_code/results/v2/bnpl_like_ga.csv').iloc[1,2:7].values.astype(float)
ap,rr,ee,*_=policy(u,Scenario(L,'term',merchant_fee=.04),'S5',th)
interest=interest_pv(A,rr,6,6)
out=[]
for pct in [1,.5,.25]:
 for fract in [1,.5,0]:
  pd_=u.pd*pct
  exp=A*(.04-L*pd_)+interest*(1-pd_*(1-fract))
  if pct==fract==1:np.testing.assert_allclose(ee,exp*ap,atol=1e-5)
  out.append([pct,fract,(A*(.04-L*pd_)).sum(),(exp*ap).sum(),(exp*(exp>0)).sum(),(exp>0).mean(),(A*L*pd_).sum()/A.sum()])
pd.DataFrame(out,columns='pdFactor collected S1 fixedS5 rescreen approval breakeven'.split()).to_csv('results/short.csv',index=False)
