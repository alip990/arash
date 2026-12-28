from models import *
from sklearn.neural_network import MLPClassifier
rows=[]
for label in ['main','time']:
 fit=np.load('work/'+label+'fit.npy')
 if label=='main':fit=split(fit,100000)[0]
 bt,bv=split(fit,.8)
 X,V=transform(bt,[bv])
 m=make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(32,16),early_stopping=True,max_iter=100,random_state=42))
 m.fit(X,d.default.iloc[bt])
 scores=metrics(d.default.iloc[bv],m.predict_proba(V)[:,1])
 benchmark=pd.read_csv('results/'+label+'_benchmark.csv')
 best=benchmark.query('model!="Voting"').ap.max()
 rows.append([label,len(bt),len(bv),*scores,best,m[-1].n_iter_])
 print(rows[-1],flush=True)
pd.DataFrame(rows,columns='run nfit nval auc ap brier winner_ap epochs'.split()).to_csv('results/mlp.csv',index=False)
