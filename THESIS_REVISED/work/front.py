"""Validation-only S6 search. See 07 for decisions fixed before running."""
import ast,sys,json,random
from pathlib import Path
import numpy as np,pandas as pd
sys.path.insert(0,'bnpl_thesis_code/code')
import stage2_lc as v
from deap import base,creator,tools,algorithms

def h(r):return 3*r/(-np.expm1(-36*np.log1p(r/12)))-1
def get_theta(run):
 return ast.literal_eval([s for s in Path('work/policy.log').read_text().splitlines() if s.startswith('theta ')][int(run=='time')].split(' GA ')[0][6:])
def get(run,part):
 load=lambda k:np.load('work/'+run+k+'.npy')
 d=pd.read_parquet('work/cache.parquet')
 f=d.iloc[load('fit')].copy()
 f['cash']=f.total_pymnt-f.funded_amnt
 f['scheduled']=f.funded_amnt*h(f.int_rate/100)
 good=f[f.default==0].groupby('grade')
 bad=f[f.default==1].groupby('grade')
 t=d.iloc[load(part)]
 assert not np.intersect1d(t.index,f.index).size
 A=t.funded_amnt.to_numpy(float)
 g=t.grade
 return dict(p=load('chosen'+part),a=A,r=t.int_rate.values/100,g=g.isin(list('ABC')).values,
  alpha=g.map(good.cash.sum()/good.scheduled.sum()).values,L=-g.map(bad.cash.sum()/bad.funded_amnt.sum()).values,
  anchor=g.map(f.groupby('grade').int_rate.median()).values/100,
  qa=v.pctl_map(f.loan_amnt)(t.loan_amnt),qi=v.pctl_map(f.annual_inc)(t.annual_inc),
  inc=t.annual_inc.values,month=np.unique(t.issue_month,return_inverse=True)[1],requested=t.loan_amnt.values,
  **(dict(y=t.default.values,cash=t.total_pymnt.values-A,interest=t.total_rec_int.fillna(0).clip(lower=0).values) if part=='test' else {}))
def decision(b,policy,theta=None,behavior=None,mask=None):
 p,a,r=b['p'],b['a'],b['r']
 z=r; tau=1.
 if theta is not None:
  k,c,disc,w,tau=theta
  if policy=='ceiling':z=np.clip(r+.03,.06,.30)
  elif policy!='threshold':
   z=v.dyn_rate(p,w*b['qa']+(1-w)*b['qi'],b['anchor'],r,.03,k,c,disc)
 u=1.
 if behavior is not None:
  beta,gamma=behavior
  u=1/(1+np.exp(beta*(z-r)))
  p=np.minimum(.99,p*np.exp(gamma*(z-r)))
 e=a*((1-p)*b['alpha']*h(z)-p*b['L'])
 keep=(p<=tau)&(e>0)
 if policy=='S1':keep=np.ones(len(a),bool)
 if policy=='S2':keep=b['g']
 if mask is not None:keep=mask
 return keep,z,e,p,u
def gap(b,z,k):
 lo=k&(b['inc']<=b['cuts'][0]);hi=k&(b['inc']>=b['cuts'][1])
 if min(lo.sum(),hi.sum())<30:return 1e5
 return (z[hi].mean()-z[lo].mean())*1e4
def stats(b,policy,theta=None,behavior=None,mask=None):
 k,z,e,p,u=decision(b,policy,theta,behavior,mask)
 a=b['a'];amount=a*k*u
 total=amount.sum()
 if not total:raise ValueError(policy)
 pred=(e*k*u).sum()
 nominal='cash' in b and behavior is None
 if nominal:
  c=b['cash'];intr=np.where(b['y'],b['interest'],c.clip(0))
  vec=k*(c+intr*(h(z)/h(b['r'])-1))
  dr=b['y'][k].mean()
 else:vec=e*k*u;dr=(p*k*u).sum()/(k*u).sum()
 den=np.bincount(b['month'],amount)
 month=np.bincount(b['month'],vec)[den>0]/den[den>0]
 std=month.std(ddof=1)
 ret=vec.sum()/total
 return dict(rule=policy,n=int(k.sum()),approval=k.mean(),takeup=(k*u).mean(),principal=(k*a).sum(),funded_share=(k*a).sum()/b['requested'].sum(),expected=pred,weighted_pd=(p*amount).sum()/total,default=dr,rate=z[k].mean(),gap_bp=gap(b,z,k),surplus=vec.sum(),roi=ret,months=len(month),mean_ret=month.mean(),sd=std,sharpe=month.mean()/std,sharpe3=(month.mean()-.03)/std,index=ret/dr)
def search(seed=2026, write=True):
 b=get('main','val')
 b['cuts']=np.quantile(b['inc'],[.2,.8]).tolist()
 target=stats(b,'S2')['weighted_pd']
 random.seed(seed)
 creator.create('ReturnRisk',base.Fitness,weights=(1.,-1.))
 creator.create('Rates',list,fitness=creator.ReturnRisk)
 tool=base.Toolbox()
 low,high=map(list,zip(*v.BOUNDS))
 tool.register('individual',lambda:creator.Rates([random.uniform(x,y) for x,y in v.BOUNDS]))
 tool.register('population',tools.initRepeat,list,tool.individual)
 store={}
 def score(x):
  if tuple(x) in store:return store[tuple(x)]
  k,z,e,p,u=decision(b,'S6',x)
  diff=abs(gap(b,z,k))
  viol=max(0,.2-k.mean())+max(0,diff/100-1)
  if viol:return -1e9*(1+viol),1+viol
  w=b['a']*k
  val=e[k].sum(),(p*w).sum()/w.sum()
  store[tuple(x)]=val
  return val
 tool.register('evaluate',score)
 tool.register('mate',tools.cxSimulatedBinaryBounded,eta=15,low=low,up=high)
 tool.register('mutate',tools.mutPolynomialBounded,eta=12,low=low,up=high,indpb=.4)
 tool.register('select',tools.selNSGA2)
 pop=tool.population(n=100)
 algorithms.eaMuPlusLambda(pop,tool,mu=100,lambda_=100,cxpb=.7,mutpb=.3,ngen=60,verbose=False)
 # Exact non-dominated subset over every feasible candidate, collapsing identical objectives.
 best=-np.inf; pts=[]
 for x,(profit,risk) in sorted(store.items(),key=lambda kv:(kv[1][1],-kv[1][0])):
  if profit<=best:continue
  best=profit
  pts.append({**stats(b,'S6',x),**dict(zip(['k','cap','disc','w','tau'],x))})
 front=pd.DataFrame(pts)
 assert len(front)>=5 and front.gap_bp.abs().max()<=100 and front.approval.min()>=.2
 chosen=front[front.weighted_pd<=target].sort_values(['expected','weighted_pd'],ascending=[False,True]).iloc[0]
 theta=[float(chosen[c]) for c in ('k','cap','disc','w','tau')]
 front['selected']=front.index==chosen.name
 if not write:
  ctl=stats(b,'ceiling',theta)
  return dict(seed=seed,points=len(front),limit=target,ceiling_expected=ctl['expected'],ceiling_gap=ctl['gap_bp'],ceiling_pd=ctl['weighted_pd'],**chosen.to_dict())
 front.to_csv('results/front.csv',index=False)
 opts=dict(theta=theta,selected=int(chosen.name),cuts=b['cuts'],s2_limit=target,feasible_distinct=len(store),seed=seed)
 Path('results/selected.json').write_text(json.dumps(opts,indent=2))
 print(opts,len(pts))
 print(front.iloc[[0,len(front)//2,chosen.name,-1]].to_string())
 if not Path('results/selected.json').exists():raise RuntimeError
 from fa_utils import fa,plt
 fig,ax=plt.subplots(figsize=(7,4.2))
 ax.plot(front.weighted_pd*100,front.expected/1e6,'o-',markersize=3,color='#266178')
 ax.axvline(100*target,color='#555555',ls='--',label='S2')
 ax.scatter(chosen.weighted_pd*100,chosen.expected/1e6,marker='*',s=170,c='#c5521b',label='S6',zorder=4)
 ax.set_xlabel(fa('احتمال نکول موزون به مبلغ (درصد)'));ax.set_ylabel(fa('مازاد انتظاری (میلیون دلار)'))
 ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig('results/pareto_new.png',dpi=215)
if __name__=='__main__':search()
