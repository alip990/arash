import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import prep_lc as p, stage2_lc as v
import numpy as np,pandas as pd
from sklearn.isotonic import IsotonicRegression
from v2_profit import interest_pv
df=p.sample(p.load_processed(),400000)
s=p.splits(df)
m,_=v.build_winner(s)
a,b=p.train_test_split(s['idx_val'],test_size=.5,stratify=s['y'][s['idx_val']],random_state=42)
pred=lambda i:m.predict_proba(s['X'].iloc[i].to_numpy())[:,1]
te=s['idx_te']
pd_=IsotonicRegression(out_of_bounds='clip',y_min=1e-4,y_max=1-1e-4).fit(pred(a),s['y'][a]).predict(pred(te))
t=df.iloc[te]
A=t.loan_amnt.to_numpy()
r=t.int_rate.to_numpy()/100
n=t.term_m.to_numpy(float)
y=t.default.to_numpy()
cash=(t.total_pymnt-t.funded_amnt).to_numpy()
L=p.empirical_lgd(df,s['idx_tr'])
L2=p.empirical_lgd(df,s['idx_fit'])
paid=interest_pv(A,r,n,n)
early=interest_pv(A,r,n,14)
f=(1-pd_)*A*r-pd_*A*L
g=(1-pd_)*paid+pd_*(early-A*L2)
S2=t.grade.isin(list('ABC')).to_numpy()
print('LGD',L,L2)
for k,z in dict(all=y>=0,grades=S2,old=f>0,new=g>0,net=(1-pd_)*paid>pd_*A*L2).items():
 print(k,z.sum(),*[round(x[z].sum(),2) for x in [cash,f,np.where(y,-A*L,A*r),g,np.where(y,early-A*L2,paid),g-pd_*early]])
delta=cash*((f>0).astype(float)-S2)
rng=np.random.RandomState(7)
print('Legacy H1',delta.sum(),np.percentile([rng.choice(delta,len(y)).sum() for _ in range(1000)],[2.5,97.5]))
print('Brier',np.mean((y-pd_)**2))
np.save('work/oldpd.npy',pd_)
