from front import *
def repeat(seed):
 return search(seed,False)
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(2,maxtasksperchild=1) as pool:
  df=pd.DataFrame(pool.map(repeat,range(2026,2036),chunksize=1))
 df.to_csv('results/front_stability.csv',index=False)
