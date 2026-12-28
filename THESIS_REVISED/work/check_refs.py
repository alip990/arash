import concurrent.futures,requests,json
def fetch(doi):
 url='https://api.crossref.org/works/'+doi
 try:
  r=requests.get(url,timeout=22)
  if r.status_code!=200:return doi,r.status_code
  x=r.json()['message']
  return doi,{k:x.get(k) for k in ('title','volume','page','issue','published','ISBN','publisher')}|{'names':[i.get('family') for i in x.get('author',[])]}
 except Exception:return doi,'unavailable'
if __name__=="__main__":
 import time
 d={}
 for doi in "10.1016/j.ejor.2015.05.030 10.1016/j.asoc.2020.106263 10.1093/rfs/hhz018 10.1093/rfs/hhab123 10.1093/jfr/fjac012 10.3846/tede.2019.11139 10.1137/1.9781611974560 10.1109/4235.996017 10.3905/jpm.1994.409501".split():
  for j in range(3):
   d[doi]=fetch(doi)[1]
   if d[doi]!=429:break
   time.sleep(4)
  time.sleep(1)
 json.dump(d,open('results/source_check.json','w'),ensure_ascii=False,indent=2)
