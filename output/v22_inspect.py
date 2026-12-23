from src.utils.rtl_analyzer import _run_yosys_elaborate_json
from pathlib import Path
for n in [4,7]:
 top,mod=_run_yosys_elaborate_json(Path(f'benchmarks/public/case{n}/rtl.v'),None)
 names={tuple(i['bits']):k for k,i in mod['netnames'].items() if not i['hide_name']}
 def bits(v):
  if tuple(v) in names:return names[tuple(v)]
  if len(v)>4:return [v[:2],v[-2:]]
  return v
 for cell in mod['cells'].values():
  print(cell['type'],{k:bits(v) for k,v in cell['connections'].items()})
 print(names if n==4 else '')
