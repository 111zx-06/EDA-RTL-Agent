"""Local single-candidate comparison. Linux, trusted single-module designs only."""
import os, sys, csv, shutil, tempfile, random, re, traceback, signal, hashlib, json, subprocess
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parent
with (ROOT/'manifest.csv').open(encoding='utf-8-sig') as f:
 M={r['top']:r for r in csv.DictReader(f)}
if len(sys.argv)!=3 or sys.argv[1] not in M or not __debug__:
 sys.exit("Usage: python3 check_one.py TOP candidate.v")
lib_src=Path(os.environ.get("LIBERTY","NangateOpenCellLibrary_typical.lib")).resolve()
if not lib_src.is_file() or hashlib.sha256(lib_src.read_bytes()).hexdigest()!="8d540a4d4cf6d09d27c87ad067857a9c0c2eeb023ab7a56e058cd3113db4e9b1":
 sys.exit("Set LIBERTY to the matching NangateOpenCellLibrary_typical.lib")
sta=shutil.which(os.environ.get("OPENSTA","sta"))
if not sta:sys.exit("Set OPENSTA to your sta executable")
ENV={"PATH":os.environ["PATH"],"LC_ALL":"C"}
R=Path(tempfile.mkdtemp(prefix="rtl28_",dir="/tmp"))
print("Work directory", R)
lib=R/"cells.lib"
lib.symlink_to(lib_src)
areas={n:float(v) for n,v in re.findall(r'(?ms)^\s*cell\s*\(\s*(\w+)\s*\)\s*\{.*?^\s*area\s*:\s*([\d.]+)',lib.read_text())}
assert len(areas)>70
def sha(x):return hashlib.sha256(x).hexdigest()
def write(p,x):
 q=p.with_suffix('.pending')
 q.write_text(json.dumps(x,indent=2,ensure_ascii=False));q.replace(p)
def read(p):return json.loads(p.read_text())
def cmd(d,args,name,timeout=70):
 with (d/name).open('wb') as log:
  p=subprocess.Popen(args,cwd=d,env={**ENV,'HOME':str(d)},stdout=log,stderr=subprocess.STDOUT, start_new_session=True)
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait();raise
 s=(d/name).read_text(errors='replace')
 if rc:raise ValueError(f'{name} rc={rc} '+s[-490:])
 return s
def signature(v):
 return dict(ports=[[k,p['direction'],len(p['bits']),p.get('signed',0),p.get('offset',0),p.get('upto',0)] for k,p in v['ports'].items()],params=v.get('parameter_default_values',{}))
def flow(n,raw,d,recipe):
 d.mkdir(parents=True,exist_ok=True)
 (d/'dut.v').write_bytes(raw)
 clk=M[n]['clock']
 (d/'abc.constr').write_text('set_driving_cell BUF_X1\nset_load 10\n')
 start=f'read_verilog -sv dut.v\nhierarchy -check -top {n}\n'
 if recipe=='A':
  syn=f'synth -flatten -top {n} -noabc\ncheck -assert'
  opt=' -constr abc.constr'
 else:
  syn='proc\nflatten\nmemory_collect\nmemory_map -keepdc\nopt\ntechmap\nopt\ncheck -assert'
  opt=''
 ys=start+syn+f"""
dfflibmap -liberty {lib}
abc -liberty {lib}{opt}
opt_clean
stat -liberty {lib}
write_json mapped.json
write_verilog -noattr -noexpr -nodec -simple-lhs net.v
"""
 (d/'job.ys').write_text(ys)
 logs=cmd(d,['yosys','-s','job.ys'],'map.log')
 v=read(d/'mapped.json')['modules'][n]
 cnt=Counter(q['type'] for q in v['cells'].values())
 unknown=set(cnt)-set(areas)
 if unknown or v.get('memories') or 'Area for cell type' in logs:raise ValueError('unmapped '+str(unknown))
 area=round(sum(areas[k]*qty for k,qty in cnt.items()),6)
 reg=round(sum(areas[k]*qty for k,qty in cnt.items() if k.startswith(('DFF','SDFF','DLH','DLL','TLAT'))),6)
 reported=float(re.findall(r"Chip area for (?:top )?module '[^']+':\s*([\d.]+)",logs)[-1])
 assert abs(reported-area)<1e-4 and area>0,(area,reported)
 abc=re.findall(r'Delay\s*=\s*([\d.]+)\s*ps',logs)
 port=f'[get_ports {clk}]' if clk else ''
 inp=f'[lsearch -all -inline -not -exact [all_inputs] [lindex {port} 0]]' if clk else '[all_inputs]'
 tcl=f"""read_liberty {lib}
read_verilog net.v
link_design {n}
create_clock -period 10 -name core {port}
set data {inp}
set_input_delay -clock core 0 $data
set_output_delay -clock core 0 [all_outputs]
"""
 for slew,cap in [(.05,10 if recipe=='A' else 5),(.1,20)]:
  tcl+=f"""puts BEGIN_{cap}
set_input_transition {slew} $data
set_load {cap} [all_outputs]
foreach side {{max max_rise max_fall}} {{
 puts CHECK_$side
 report_checks -path_delay $side -format end -digits 6 -group_count 16384 -endpoint_count 1 -no_line_splits
}}
"""
 (d/'timing.tcl').write_text(tcl+'exit\n')
 report=cmd(d,[str(sta),'-no_init','-no_splash','-exit','timing.tcl'],'sta.log')
 if re.search(r'(?im)^\s*(?:error|warning):',report):raise ValueError('STA warning/error')
 results=[]
 for part in report.split('BEGIN_')[1:]:
  rows={}
  for block in part.split('CHECK_')[1:]:
   side=block.splitlines()[0]
   data=[z for z in block.split('max_delay/setup group ')[1:] if z.splitlines()[0].strip()=='core']
   assert len(data)==1,(side,block[:100])
   entries=re.findall(r'(?m)^(.+?)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+) \((?:VIOLATED|MET)\)',data[0])
   assert 0<len(entries)<16384 and len({r[0] for r in entries})==len(entries)
   rows[side]={name:(float(x),float(slack)) for name,required,x,slack in entries}
  assert set(rows['max'])==set(rows['max_rise'])|set(rows['max_fall'])
  val,end,side=max((x[0],name,k) for k,a in rows.items() if k!='max' for name,x in a.items())
  assert val>=max(x[0] for x in rows['max'].values())-0.000001
  results.append(dict(ps=round(val*1000,3),pin=end,edge=side,ends=len(rows['max']),rise=len(rows['max_rise']),fall=len(rows['max_fall']),slack_ns=min(x[1] for x in rows['max'].values())))
 assert len(results)==2
 return dict(area=area,reg=reg,cells=sum(cnt.values()),abc_ps=float(abc[-1]) if abc else None,light=results[0],heavy=results[1],iface=signature(v))
def measure(n,raw):
 h=sha(raw);d=R/'audit'/n/h
 dest=d/'ppa.json'
 if dest.exists():return read(dest)
 a={}
 for recipe in ['A','B']:
  try:a[recipe]=flow(n,raw,d/recipe,recipe)
  except Exception as e:
   a[recipe]={'error':str(e)[:350]};(d/recipe/'trace.log').write_text(traceback.format_exc())
   print(n,recipe,str(e)[:130],flush=True)
 write(dest,a);return a
def metrics(n,k):
 gold=(ROOT/'rtl'/(n+'.v')).read_bytes()
 assert sha(gold)==M[n]['sha256']
 if k=='gold':return measure(n,gold)
def rename(src,n,other):
 code,count=re.subn(rb'(\bmodule\s+)'+n.encode()+rb'\b',rb'\1'+other.encode(),src)
 assert count==1,(n,count)
 return code
def simulate(n,raw,d,iface):
 row=M[n];clk=row['clock'];rst=row['reset'];active=row['reset_level']
 inputs=[(p,w) for p,dr,w,*_ in iface['ports'] if dr=='input' and p!=clk and p!=rst]
 outputs=[(p,w) for p,dr,w,*_ in iface['ports'] if dr=='output']
 w=sum(b for a,b in inputs);ow=sum(b for a,b in outputs);assert (w or rst) and ow
 rng=random.Random(int(row['sha256'][:12],16)^0xEDA1234)
 patterns=['0'*w,'1'*w,('10'*w)[:w],('01'*w)[:w]]
 for i in range(w):
  for b in ['0','1']:patterns.append(b*i+str(1-int(b))+b*(w-1-i))
 def rand():return format(rng.getrandbits(w),f'0{w}b')
 if w<=12:patterns.extend(format(j,f'0{w}b') for j in range(2**w))
 patterns.extend(rand() for _ in range(8192))
 two=len(patterns)
 for i in range(w):
  for b in ['0','1',None]:
   s=b*w if b else rand()
   for c in 'xz':patterns.append(s[:i]+c+s[i+1:])
 for j in range(8192):
  s=rand();p=rng.randrange(w or 1)
  if j%8==7:s=''.join(rng.choices('01xz',weights=[5,5,1,1],k=w))
  else:s=s[:p]+rng.choice('xz')+s[p+1:]
  patterns.append(s)
 if not w:
  patterns=['']*(840004+8192);two=840004
 vectors=[]
 for i,bits in enumerate(patterns):
  if rst:
   r=active if i%131<2 or i in (two,two+1) else str(1-int(active))
   if not w and i<two:r=active if i<2 else str(1-int(active))
   if i>=two and i%131 in [53,96]:r='x' if i%131==53 else 'z'
   bits=r+bits
  vectors.append(bits)
 mem='\n'.join(vectors)+'\n';(d/'vec.mem').write_text(mem)
 (d/'ref.v').write_bytes(rename((ROOT/'rtl'/(n+'.v')).read_bytes(),n,'dut_ref'))
 (d/'new.v').write_bytes(rename(raw,n,'dut_new'))
 pins=([(rst,1)] if rst else [])+inputs
 bundle=lambda t:'{'+','.join(t)+'}'
 b=len(vectors);iw=len(vectors[0])
 lines=['module check_external;',f'reg [{iw-1}:0] stim[0:{b-1}];','integer i,nb,nx;',f'wire [{ow-1}:0] a,b;']
 if clk:lines.append('reg clk_in;')
 for t,z in pins:lines.append(f'reg [{z-1}:0] inp_{t};')
 for side,ident in [('a','ref'),('b','new')]:
  for t,z in outputs:lines.append(f'wire [{z-1}:0] {side}_{t};')
  conn=([f'.{clk}(clk_in)'] if clk else [])+[f'.{t}(inp_{t})' for t,z in pins]+[f'.{t}({side}_{t})' for t,z in outputs]
  lines.extend(['dut_'+ident+' obj_'+side+'('+','.join(conn)+');','assign '+side+'='+bundle(side+'_'+t for t,z in outputs)+';'])
 lines.extend(['task observe; input integer edge_id; begin','if(a!==b) begin',f'if(i<{two}) nb=nb+1;else nx=nx+1;',
 'if(nb+nx<=4) $display("DIFF idx=%0d edge=%0d stim=%b ref=%b new=%b", i,edge_id,stim[i],a,b);','end end endtask',
 'initial begin nb=0;nx=0; $readmemb("vec.mem",stim);'])
 if clk:lines.append('clk_in=0; #1;')
 lines.append(f'for(i=0;i<{b};i=i+1) begin')
 assign=bundle('inp_'+t for t,z in pins)+'=stim[i];'
 if rst and w:lines.append(f'if (i%2==0) begin {assign} #2; end else begin '+bundle('inp_'+t for t,z in inputs)+f'=stim[i][{w-1}:0]; #1; inp_{rst}=stim[i][{w}]; #1; end')
 else:lines.append(assign+' #2;')
 lines.append('observe(0);')
 if clk:lines.append('clk_in=1; #2; observe(1); clk_in=0; #1;')
 lines+=['end','$display("RESULT %0d %0d %0d", i,nb,nx);$finish; end endmodule']
 (d/'check.sv').write_text('\n'.join(lines)+'\n')
 cmd(d,['iverilog','-g2012','-s','check_external','-o','sim','ref.v','new.v','check.sv'],'compile.log',20)
 log=cmd(d,['vvp','sim'],'diff.log',240)
 m=re.findall('^RESULT (\\d+) (\\d+) (\\d+)$',log,re.M)
 assert len(m)==1 and int(m[0][0])==b
 return dict(binary_diff=int(m[0][1]),xz_diff=int(m[0][2]),vectors=b,two=two,compares=b*(2 if clk else 1),stim_sha=sha(mem.encode()),first=next((l for l in log.splitlines() if l.startswith('DIFF ')),''))
def proof(n,d,seqsteps=10):
 x=M[n];clk=x['clock'];rst=x['reset'];level=x['reset_level']
 extra=''
 if clk:
  extra=f'-seq {seqsteps} -set-init-undef'
  if rst:extra+=f' -set-at 1 in_{rst} {level} -prove-skip 1'
 lines="""read_verilog -sv ref.v new.v
proc
memory_collect
memory_map -keepdc
opt_clean
miter -equiv -make_outputs -flatten dut_ref dut_new cmp_all
hierarchy -check -top cmp_all
async2sync
opt -keepdc
check -assert
"""+f'sat -enable_undef -set-def-inputs {extra} -timeout 22 -prove trigger 0 -show-inputs -show-outputs cmp_all\n'
 (d/'proof.ys').write_text(lines)
 try:
  s=cmd(d,['yosys','-s','proof.ys'],'proof.log',55)
  if 'SAT proof finished - no model found: SUCCESS!' in s:return f'BMC{seqsteps}' if clk else 'SAT'
  if 'SAT proof finished - model found: FAIL!' in s:return 'FAIL'
  if 'timeout' in s.lower().split('solving problem')[-1]:return 'TIMEOUT'
  return 'ERROR'
 except subprocess.TimeoutExpired:return 'TIMEOUT'
 except Exception:return 'ERROR'
def check(n,raw):
 h=sha(raw); wd=R/'audit'/n/h
 dest=wd/'check.json'
 if dest.exists():return read(dest)
 if h==M[n]['sha256']:return {'proof':'IDENTICAL','pass':True}
 gold=metrics(n,'gold');test=measure(n,raw); result={'proof':'ERROR','pass':False}
 try:
  iface=gold['A']['iface']
  if iface!=test['A']['iface']:result['proof']='INTERFACE'
  else:
   result.update(simulate(n,raw,wd,iface))
   result['proof']=proof(n,wd)
   result['pass']=not (result['binary_diff'] or result['xz_diff']) and result['proof'] in ('SAT','BMC10')
 except Exception as ex:
  result['error']=str(ex)[:180]
  (wd/'failure.log').write_text(traceback.format_exc())
 write(dest,result);return result

n=sys.argv[1]
raw=Path(sys.argv[2]).read_bytes()
a=metrics(n,"gold")
b=measure(n,raw)
check_result=check(n,raw)
out={"verification":check_result,"scores":{}}
for flow_name in ("A","B"):
 u,w=a[flow_name],b[flow_name]
 if "error" in u or "error" in w:
  out["scores"][flow_name]={"error":u.get("error") or w.get("error")}
  continue
 area=100*(1-w["area"]/u["area"])
 delay=100*(1-w["light"]["ps"]/u["light"]["ps"])
 out["scores"][flow_name]={"area":[u["area"],w["area"]],"ps":[u["light"]["ps"],w["light"]["ps"]],
  "raw_area_pct":area,"raw_delay_pct":delay,"strict_g":(5*area+3*delay)/8 if check_result["pass"] else 0}
write(R/"result.json",out)
print(json.dumps(out,indent=2))
sys.exit(0 if check_result["pass"] and "error" not in out["scores"]["A"] else 1)
