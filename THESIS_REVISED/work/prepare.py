import sys
sys.path.insert(0,'bnpl_thesis_code/code')
import prep_lc as p, numpy as np,pandas as pd
from v2_loan_history import enrich
d=enrich(p.RAW,p.load_processed())
d['row']=np.arange(len(d))
d.to_parquet('work/cache.parquet')
print(d[d.term_m=='36'].groupby('issue_year').size())
