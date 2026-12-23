from src.utils.rtl_analyzer import analyze_rtl,_run_yosys_elaborate_json
from src.utils.arithmetic import _presum,_restore
from src.utils.config import AppConfig
from src.workflow.final_verifier import prepare_parameter_checks
from pathlib import Path
for n in [4,7]:
 path=Path(f'benchmarks/public/case{n}/rtl.v')
 prof,_=analyze_rtl(path,config=AppConfig())
 print(n,prof.has_signed_ops,prof.has_4state_literals,prof.arithmetic.get("kind"),prof.arithmetic.get("stages",[])[:1],flush=True)
 if not prof.arithmetic:
  import traceback
  try:
   _,mod=_run_yosys_elaborate_json(path,None)
   print(_presum(mod,path.read_text(),prof) if n==7 else _restore(mod,path.read_text()))
  except: traceback.print_exc()
 if n==7:
  print([(r['params'],r['status'],r.get('reason')) for r in prepare_parameter_checks(path,prof,Path('output/v22_probes'),AppConfig())])
