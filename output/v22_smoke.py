from pathlib import Path
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.optimizer.structures import emit_structure
from src.verifier.l0_lint import run_l0_lint
from src.verifier.l1_formal import run_l1_formal
from src.synthesis.evaluator import run_synthesis
cfg=AppConfig(use_cache=False)
for n,plans in [(4,['shared_mux','shared_xor']),(7,['presum_reset','presum_trim','presum_blocks','presum_blocks_trim'])]:
 gold=Path(f'benchmarks/public/case{n}/rtl.v')
 p,_=analyze_rtl(gold,config=cfg)
 for plan in plans:
  wd=Path('output/v22_smoke')/plan
  wd.mkdir(parents=True,exist_ok=True)
  cand=wd/'cand.v'
  cand.write_text(emit_structure(gold.read_text(),p,plan,wd,cfg))
  r,_=run_l0_lint(gold,cand,p,wd/'l0',cfg)
  print(plan,r.status,r.detail,flush=True)
  if r.status!='PROVEN':print(str(r.extra)[:450]);continue
  print([(k,v.status,v.elapsed_s) for k,v in run_l1_formal(gold,cand,p,wd/'l1',config=cfg).items()],flush=True)
  m,_=run_synthesis(cand,p.top,wd/'syn',label=plan,config=cfg)
  print(m.area_um2,m.delay_ps,m.depth_ltp,flush=True)
