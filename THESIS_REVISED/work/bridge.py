"""Decompose S4 relative to S3 on original loan rows, in the supplementary random cohort."""
import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import pandas as pd,numpy as np,stage2_lc as v
d=pd.read_parquet('work/cache.parquet')
load=lambda name:np.load('work/main'+name+'.npy')
tr=d.iloc[load('fit')].copy()
t=d.iloc[load('test')].copy()
pr=load('chosentest')
def h(r):return 3*r/(-np.expm1(-36*np.log1p(r/12)))-1
tr['cash']=tr.total_pymnt-tr.funded_amnt
tr['interest']=h(tr.int_rate/100)*tr.funded_amnt
g=tr[tr.default==0].groupby('grade')
b=tr[tr.default==1].groupby('grade')
alpha=t.grade.map(g.cash.sum()/g.interest.sum()).values
loss=-t.grade.map(b.cash.sum()/b.funded_amnt.sum()).values
r=t.int_rate.to_numpy()/100
score=.7*v.pctl_map(tr.loan_amnt)(t.loan_amnt)+.3*v.pctl_map(tr.annual_inc)(t.annual_inc)
z=v.dyn_rate(pr,score,t.grade.map(tr.groupby('grade').int_rate.median()).values/100,r)
a=t.funded_amnt.to_numpy()
def approved(rate):return (1-pr)*alpha*h(rate)>pr*loss
c=(t.total_pymnt-t.funded_amnt).values
adj=(h(z)/h(r)-1)*np.where(t.default,t.total_rec_int.fillna(0).clip(lower=0),c.clip(0))
i,j=approved(r),approved(z)
assert j.sum()==99608 and i.sum()==99186
data=pd.DataFrame(dict(rate=r,new=z,principal=a,approval=j,delta=adj,base=c,up=z>r))
data[j].groupby('up').agg({'rate':'size','delta':'sum','principal':['mean','sum']}).to_csv('results/bridge.csv')
print('fixed rate selection',c[j].sum()-c[i].sum(),'price contribution',adj[j].sum(),'principal weighted change bp',np.average((z-r)[j],weights=a[j])*1e4)
print('S4 cf',(c+adj)[j].sum())
assert abs((c+adj)[j].sum()-102088477.92880568)<.01
print('unweighted bp',np.mean((z-r)[j])*1e4)
print('common rejected',(~i&~j).sum(),'newly accepted',(~i&j).sum(),'newly declined',(i&~j).sum())
from scipy.special import expit
from pathlib import Path
import ast
theta=ast.literal_eval(next(x for x in Path('work/policy.log').read_text().splitlines() if x.startswith('theta ')).split(' GA ')[0][6:])
k,cap,discount,w,tau=theta
price=v.dyn_rate(pr,w*v.pctl_map(tr.loan_amnt)(t.loan_amnt)+(1-w)*v.pctl_map(tr.annual_inc)(t.annual_inc),t.grade.map(tr.groupby('grade').int_rate.median()).values/100,r,.03,k,cap,discount)
def expected(rate,beta,gamma,cut):
 pp=np.minimum(.99,pr*np.exp(gamma*(rate-r)))
 ep=a*((1-pp)*alpha*h(rate)-pp*loss)
 return (expit(-beta*(rate-r))*ep*(ep>0)*(pp<=cut)).sum()
out=[]
for beta in [0,10,25,50]:
 for gamma in [0,5,10]:
  out.append([beta,gamma,expected(r,beta,gamma,1),expected(z,beta,gamma,1),expected(price,beta,gamma,tau),expected(np.clip(r+.03,.06,.30),beta,gamma,1)])
grid=pd.DataFrame(out,columns='beta gamma S3 S4 S5 ceiling'.split())
grid['delta']=grid.S5-grid.S3
grid.to_csv('results/net_grid.csv',index=False)
print(grid.round(0))
