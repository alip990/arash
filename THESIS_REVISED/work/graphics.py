import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import prep_lc as p, stage2_lc as v, numpy as np,pandas as pd,xgboost as xgb
from fa_utils import fa,plt
df=p.sample(p.load_processed(),400000)
s=p.splits(df)
m,_=v.build_winner(s)
X=s['X_te'][:2000]
sh=m.get_booster().predict(xgb.DMatrix(X),pred_contribs=True)[:,:-1]
names=np.array(s['feature_names'])
j=np.argsort(np.mean(abs(sh),axis=0))[-10:]
fig,(a,b)=plt.subplots(1,2,figsize=(8,4.6))
a.barh(names[j],np.mean(abs(sh),axis=0)[j],color='#42556b')
a.set_xlabel(fa('میانگین قدر مطلق سهم'))
for n,k in enumerate(j):
 u=X[:,k]
 b.scatter(sh[:,k],n+np.random.default_rng(42).normal(0,.08,len(X)),s=2,alpha=.4,c=np.where(u>np.median(u),'#af4829','#275c91'))
b.set_yticks(range(10),labels=['']*10)
b.set_ylim(a.get_ylim());b.axvline(0,color='black',lw=.8)
b.set_xlabel(fa('سهم در امتیاز خام'))
for ax in [a,b]:ax.spines[['right','top']].set_visible(False)
fig.tight_layout()
fig.savefig('results/6.png',dpi=215)
pd.DataFrame({'feature':names[j],'abs':abs(sh[:,j]).mean(0),'corr':[np.corrcoef(X[:,k],sh[:,k])[0,1] for k in j]}).to_csv('results/signed.csv',index=False)
t=df.iloc[s['idx_te']]
fit=df.iloc[s['idx_tr']]
P=np.load('work/oldpd.npy')
V=.7*v.pctl_map(fit.loan_amnt)(t.loan_amnt)+.3*v.pctl_map(fit.annual_inc)(t.annual_inc)
r=t.int_rate.values/100
g=t.grade.map(fit.groupby('grade').int_rate.median()).values/100
z=v.dyn_rate(P,V,g,r)
fig,(a,b)=plt.subplots(1,2,figsize=(8,4))
i=np.random.default_rng(42).choice(len(t),4000,replace=False)
sc=a.scatter(P[i],100*z[i],c=V[i],s=5,alpha=.75,cmap='viridis')
a.set(xlabel='PD',ylabel=fa('نرخ پیشنهادی (درصد)'))
fig.colorbar(sc,ax=a,label=fa('شاخص ارزش'))
b.scatter(V[i],(z[i]-r[i])*100,s=4,color='#355269',alpha=.38)
b.set(xlabel=fa('شاخص ارزش'),ylabel=fa('تغییر نرخ (واحد درصد)'))
fig.tight_layout();fig.savefig('results/7.png',dpi=215)
t=pd.read_csv('bnpl_thesis_code/results/v2/strategy_table.csv')
fig,axes=plt.subplots(1,2,figsize=(8,4))
for ax,y,w,label,label2,title in [(axes[0],t.expected_profit/1e6,t.counterfactual_realized_profit/1e6,'انتظاری','نقدی یا شبیه‌سازی','میلیون دلار'),(axes[1],t.approval_rate*100,t.book_default_rate*100,'پذیرش','نکول','درصد')]:
 ax.bar(np.arange(5)-.2,y,.4,color='#344759',label=fa(label));ax.bar(np.arange(5)+.2,w,.4,color='#afb9bd',label=fa(label2))
 ax.set_xticks(range(5),t.strategy);ax.set_ylabel(fa(title));ax.set_ylim(0,max(y)*1.3);ax.legend(loc='upper center',ncol=2,frameon=False,fontsize=10)
 ax.spines[['right','top']].set_visible(False)
fig.tight_layout();fig.savefig('results/9.png',dpi=215)
