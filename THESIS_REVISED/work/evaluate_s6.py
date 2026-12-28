from front import *
opt=json.loads(Path('results/selected.json').read_text())
t=opt['theta']
out=[];grid=[]
for run in ['main','time']:
 b=get(run,'test');b['cuts']=opt['cuts']
 old=pd.read_csv('results/'+run+'_policies.csv').set_index('strategy')
 for rule,theta in [('S1',None),('S2',None),('S3',None),('S4',(.15,.10,.035,.7,1)),('S5',get_theta(run)),('S6',t),('threshold',t),('ceiling',t)]:
  row=stats(b,rule,theta)
  if rule in old.index:
   for c,d in [('n','n'),('surplus','simulated'),('expected','expected'),('roi','ratio')]:
    np.testing.assert_allclose(row[c],old.loc[rule,d],rtol=1e-7,err_msg=rule+c)
  out.append(dict(run=run,**row))
  if rule in ['threshold','ceiling']:
   row=stats(b,rule,theta,mask=decision(b,'S6',t)[0]);row['rule']=rule+'_matched'
   out.append(dict(run=run,**row))
  if rule in ['S3','S5','S6','threshold','ceiling']:
   for beta in [0,10,25,50]:
    for gamma in [0,5,10]:
     grid.append(dict(run=run,beta=beta,gamma=gamma,**stats(b,rule,theta,behavior=(beta,gamma))))
pd.DataFrame(out).to_csv('results/s6_test.csv',index=False)
pd.DataFrame(grid).to_csv('results/s6_grid.csv',index=False)
