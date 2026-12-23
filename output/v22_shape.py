from src.utils.rtl_analyzer import analyze_rtl,_run_yosys_elaborate_json
from src.utils.arithmetic import _presum,_restore
from tests.test_v22_structures import pipeline,CFG
import tempfile,traceback
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
 for txt in ["module trial(input [3:0] head,input [2:0] dn,input tail,output [2:0] y,output take); wire flag;wire [2:0] r;wire [3:0] step;assign flag = head > dn;assign r = flag ? head - dn : head[2:0];assign step = {r,tail};assign take = step > dn;assign y = take ? step-dn : step[2:0];endmodule",pipeline(2,7)]:
  g=Path(tmp)/'x.v'
  g.write_text(txt)
  p,_=analyze_rtl(g,config=CFG)
  _,mod=_run_yosys_elaborate_json(g,None)
  print(p.arithmetic, p.has_4state_literals,p.has_signed_ops)
  try:
   print(_presum(mod,txt,p) if p.is_sequential else _restore(mod,txt))
  except:
   traceback.print_exc()
   for c in mod['cells'].values(): print(c['type'],c['connections'])
