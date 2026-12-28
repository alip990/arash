"""Supplemental splits and calibration. Run from THESIS_REVISED."""
import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import prep_lc as p, numpy as np,pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier
from catboost import CatBoostClassifier
d=pd.read_parquet('work/cache.parquet')
assert np.array_equal(d.index,d.row)
old=np.union1d(p.sample(d,400000).row,p.sample(d,100000).row)
eligible=d[(d.term_m=='36') & (d.issue_year<=2015)]
assert (eligible.issue_month+36<=eligible.data_cutoff_month).all()
def split(i,n):
 return train_test_split(i,train_size=n,stratify=d.default.iloc[i],random_state=2026)
def transform(fit,others,nograde=False):
 num=[x for x in p.NUM_COLS if x!='issue_year']
 cat=[x for x in p.CAT_COLS if x!='term_m' and not(nograde and x=='grade')]
 one=OneHotEncoder(handle_unknown='ignore',sparse_output=False).fit(d.iloc[fit][cat])
 med=d.iloc[fit][num].median()
 return [np.c_[d.iloc[i][num].fillna(med).values,one.transform(d.iloc[i][cat])] for i in [fit]+others]
for col in ('emp_years','revol_util','open_acc','cred_hist_years'):
 d.loc[d['missing_'+col],col]=np.nan
def machines(y):
 w=(y==0).sum()/y.sum()
 return dict(LR=make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',max_iter=1000)),
 Tree=DecisionTreeClassifier(max_depth=6,min_samples_leaf=40,random_state=42,class_weight='balanced'),
 KNN=make_pipeline(StandardScaler(),KNeighborsClassifier(n_neighbors=51,algorithm='brute',n_jobs=2)),
 RF=RandomForestClassifier(n_estimators=150,max_depth=10,min_samples_leaf=4,random_state=42,n_jobs=4,class_weight='balanced'),
 XGB=XGBClassifier(random_state=42,n_jobs=4,n_estimators=350,learning_rate=.05,max_depth=4,subsample=.9,colsample_bytree=.9,base_score=.5,scale_pos_weight=w),
 Cat=CatBoostClassifier(iterations=350,depth=5,learning_rate=.05,random_seed=42,thread_count=4,verbose=False,allow_writing_files=False,scale_pos_weight=w))
def metrics(y,x):return [roc_auc_score(y,x),average_precision_score(y,x),brier_score_loss(y,x)]
def run(label,fit,cal,val,test):
 print(label,[len(i) for i in (fit,cal,val,test)])
 assert sum(map(len,[fit,cal,val,test]))==len(np.unique(np.r_[fit,cal,val,test]))
 if label=='main': assert not np.intersect1d(old,np.r_[fit,cal,val,test]).size
 for part,ids in zip(('fit','cal','val','test'),(fit,cal,val,test)):
  print(part,len(ids),d.issue_year.iloc[ids].min(),d.issue_year.iloc[ids].max())
  np.save('work/'+label+part+'.npy',ids)
 if label=='main':
  bench,_=split(fit,100000)
 else:bench=fit
 bt,bv=split(bench,.8)
 assert not np.intersect1d(bench,test).size
 X,V=transform(bt,[bv])
 Y=d.default.iloc[bt].values
 B=d.default.iloc[bv].values
 scores={}
 for name,est in machines(Y).items():
  scores[name]=est.fit(X,Y).predict_proba(V)[:,1]
 order=sorted(scores,key=lambda k:average_precision_score(B,scores[k]),reverse=True)
 winner=order[0]
 scores['Voting']=np.mean([scores[k] for k in order[:3]],axis=0)
 print(winner,order)
 pd.DataFrame([[k,*metrics(B,z)] for k,z in scores.items()],columns=['model','auc','ap','brier']).to_csv('results/'+label+'_benchmark.csv',index=False)
 rows=[]
 for group in [False,True]:
  X,C,V,T=transform(fit,[cal,val,test],group)
  y=d.default.iloc[fit].values
  for k in ([winner] if group else list(dict.fromkeys([winner,'XGB','Cat','LR']))):
   est=machines(y)[k].fit(X,y)
   iso=IsotonicRegression(out_of_bounds='clip',y_min=.0001,y_max=.9999).fit(est.predict_proba(C)[:,1],d.default.iloc[cal])
   tag='nograde' if group else ('chosen' if k==winner else k)
   for part,H,ids in [('val',V,val),('test',T,test)]:
    raw=est.predict_proba(H)[:,1]
    prob=iso.predict(raw)
    np.save('work/'+label+tag+part+'.npy',prob)
    rows.append([k,tag,part,*metrics(d.default.iloc[ids],raw),*metrics(d.default.iloc[ids],prob)])
 pd.DataFrame(rows,columns='model tag split rawauc rawap rawbrier auc ap brier'.split()).to_csv('results/'+label+'_models.csv',index=False)
 print(rows[:2])
if __name__=="__main__":
 pool=eligible.index[~eligible.row.isin(old)].to_numpy()
 print('pool',len(pool))
 test,dev=split(pool,100000)
 development,_=split(dev,300000)
 fit,other=split(development,240000)
 cal,val=split(other,.5)
 run('main',fit,cal,val,test)
 year=eligible.issue_year
 cal,val=split(year.index[year==2011].to_numpy(),.5)
 run('time',year.index[year<=2010].to_numpy(),cal,val,year.index[year==2015].to_numpy())
