"""Build the small review package with an explicit allowlist."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib
core=['Revised_Master_Thesis.docx','Revised_Master_Thesis.pdf','Progress_Report_Update.docx','Progress_Report_Update.pdf','README.md','requirements-rerun.txt']
files=[Path(n) for n in core]+sorted(Path('.').glob('0[0-7]_*.md'))
assert len(files)==14
work='additional alignment bridge build check_refs decision evaluate_s6 finalize front graphics legacy matrix mlp models package policy prepare progress qa render respond robustness scenarios stability test_alignment versions view weekly'.split()
files.extend(Path('work/'+n+'.py') for n in work)
files.extend(Path('work/'+n) for n in 'industry.json example.json refresh.sh run.sh qa.log policy.log before.sha256 replay.log'.split())
for pat in ['bnpl_thesis_code/code/*.py','bnpl_thesis_code/requirements.txt','bnpl_thesis_code/results/stage1_benchmark_lc.csv','bnpl_thesis_code/results/v2/ga_best.json','bnpl_thesis_code/results/v2/behavior_gain.csv','bnpl_thesis_code/results/v2/bnpl_like_ga.csv','bnpl_thesis_code/results/v2/strategy_table.csv']:
 files.extend(sorted(Path('.').glob(pat)))
names='age.csv bridge.csv bridge.txt citation_map.json front.csv front_stability.csv frozen.csv latency.json legacy.txt mlp.csv net_grid.csv s6_grid.csv s6_test.csv scenarios.log selected.json short.csv signed.csv source_check.json stability.csv weekly.csv weekly_info.json'.split()
for key in ('time','main'):
 names.extend(key+'_'+suffix+'.csv' for suffix in 'benchmark contrasts fair grade models policies valid_grade valid_year year'.split())
files.extend(Path('results')/n for n in names)
assert len(files)==len(set(files))
for p in files:
 assert p.is_file() and not p.is_symlink() and (p.stat().st_size<300000 or p.name in core)
out=Path('Revision_Review_Package.zip')
tmp=out.with_suffix('.tmp')
with ZipFile(tmp,'w',ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:z.write(p)
 z.writestr('CONTENTS.sha256',''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p)+'\n' for p in files))
with ZipFile(tmp) as z:
 assert z.testzip() is None
 assert all(z.read(str(p))==p.read_bytes() for p in files)
tmp.replace(out)
print(len(files),'files verified, bytes',out.stat().st_size)
