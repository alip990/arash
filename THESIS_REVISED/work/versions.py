from importlib.metadata import version
import sys
packages=set(x.strip() for x in open('bnpl_thesis_code/requirements.txt') if x.strip() and not x.startswith('#'))
with open('requirements-rerun.txt','w') as f:
 print('# Python',sys.version.replace('\n',' '),file=f)
 for name in sorted(packages|{'lxml','pillow','threadpoolctl','joblib','python-docx'}):
  print(name+'=='+version(name),file=f)
