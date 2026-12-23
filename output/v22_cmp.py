from pathlib import Path
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.optimizer.structures import emit_structure
from src.synthesis.evaluator import run_synthesis,compute_score_j
cfg=AppConfig(use_cache=False)
gold=Path("benchmarks/public/case4/rtl.v")
p,_=analyze_rtl(gold,config=cfg)
print(p.arithmetic["stages"][0])
for plan in ["shared_xor","shared_mux"]:
 wd=Path("output/v22_tune")/plan
 code=emit_structure(gold.read_text(),p,plan,wd,cfg)
 for i,expr in enumerate(["(u[i] & inv[i]) | ((u[i] | inv[i]) & gt)","(u[i] & inv[i]) | ((u[i] ^ inv[i]) & gt)","(u[i] & inv[i]) | (u[i] & gt) | (inv[i] & gt)","(u[i] & inv[i]) | ((inv[i] | u[i]) & gt)"]):
  v=wd/f"c{i}.v"
  v.write_text(code.replace("(u[i] & inv[i]) | ((u[i] | inv[i]) & gt)",expr))
  m,_=run_synthesis(v,p.top,wd/str(i),label=str(i),config=cfg)
  print(plan,i,m.area_um2,m.delay_ps,m.depth_ltp,compute_score_j(m.area_um2,m.delay_ps,840.56,2775.26),flush=True)
