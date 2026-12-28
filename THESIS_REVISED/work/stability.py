"""Fixed outer test. Vary development allocation or search only, retaining the chosen family."""
from models import d,transform,machines,metrics,train_test_split,IsotonicRegression
import stage2_lc as v
import numpy as np,pandas as pd
def load(s):return np.load('work/main'+s+'.npy')
fit,cal,val,test=map(load,['fit','cal','val','test'])
dev=np.r_[fit,cal,val]
def h(r):return 3*r/(-np.expm1(-36*np.log1p(r/12)))-1
out=[]
for seed in range(2026,2031):
 if seed==2026:
  pv,pt=load('chosenval'),load('chosentest')
 else:
  fit,o=train_test_split(dev,train_size=240000,stratify=d.default.iloc[dev],random_state=seed)
  cal,val=train_test_split(o,train_size=.5,stratify=d.default.iloc[o],random_state=seed)
  X,C,V,T=transform(fit,[cal,val,test])
  y=d.default.iloc[fit].values
  model=machines(y)['Cat'].fit(X,y)
  predict=lambda x:model.predict_proba(x)[:,1]
  iso=IsotonicRegression(out_of_bounds='clip',y_min=.0001,y_max=.9999).fit(predict(C),d.default.iloc[cal])
  pv,pt=iso.predict(predict(V)),iso.predict(predict(T))
 assert not np.intersect1d(np.r_[fit,cal,val],test).size
 tr=d.iloc[fit].copy()
 tr['net']=tr.total_pymnt-tr.funded_amnt
 tr['scheduled']=tr.funded_amnt*h(tr.int_rate/100)
 good=tr[tr.default==0].groupby('grade')
 bad=tr[tr.default==1].groupby('grade')
 def book(idx,P):
  u=d.iloc[idx]
  a=u.funded_amnt.values
  c=u.int_rate.values/100
  g=u.grade
  med=g.map(tr.groupby('grade').int_rate.median()).values/100
  paid=(1-P)*g.map(good.net.sum()/good.scheduled.sum()).values*a
  loss=P*g.map(-bad.net.sum()/bad.funded_amnt.sum()).values*a
  qa=v.pctl_map(tr.loan_amnt)(u.loan_amnt)
  qi=v.pctl_map(tr.annual_inc)(u.annual_inc)
  net=u.total_pymnt.values-a
  ci=np.where(u.default,u.total_rec_int.fillna(0).clip(lower=0),net.clip(0))
  def evaluate(theta,score=False):
   if theta is None:r=c;tau=1
   else:
    k,cap,disc,w,tau=theta
    r=v.dyn_rate(P,w*qa+(1-w)*qi,med,c,.03,k,cap,disc)
   ep=paid*h(r)-loss
   act=(ep>0)&(P<=tau)
   if score:return ep[act].sum()-.03*a.sum()*max(0,.05-act.mean())
   return (act*(net+ci*(h(r)/h(c)-1))).sum()/1e6
  return evaluate,net[g.isin(list('ABC'))].sum()/1e6
 f,_=book(val,pv)
 evaluate,S2=book(test,pt)
 S3=evaluate(None)
 S4=evaluate((.15,.10,.035,.7,1))
 for gs in range(42,47 if seed==2026 else 43):
  theta,curve=v.run_ga(lambda x:f(x,True),seed=gs)
  S5=evaluate(theta)
  out.append([seed,gs,*metrics(d.default.iloc[test],pt),S3-S2,S4-S3,S5-S4,*theta])
  print(out[-1],flush=True)
pd.DataFrame(out,columns='split ga auc ap brier H1 H2 H3 risk cap discount weight tau'.split()).to_csv('results/stability.csv',index=False)
