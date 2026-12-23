"""Reproduce the two local benchmark diagnostics. No LLM, no edits to inputs."""
import json
import sys
import tempfile
import subprocess
from pathlib import Path
from collections import Counter

dest=Path(__file__).resolve().parent
root=dest.parents[1]
sys.path.insert(0,str(root))
from src.utils.config import AppConfig
from src.utils.rtl_analyzer import analyze_rtl
from src.utils.schemas import EliteCandidate
from src.utils.verilog_utils import rtl_sha256
from src.synthesis.evaluator import run_synthesis,compute_score_j
from src.verifier.l0_lint import discover_valid_alt_params,run_l0_lint
from src.verifier.l1_formal import run_l1_formal
from src.verifier.pipeline import aggregate_verification_status
from src.workflow.elite_pool import ElitePool
from src.workflow.final_verifier import run_final_verification
from src.optimizer.playbook import select_playbook_cards
from src.optimizer.strategy import select_round1_beam_strategies

cfg=AppConfig(use_cache=False)
out=root/'output'
cfg.techlib=root/'pdk/NangateOpenCellLibrary_typical.lib'

def save(name,obj):
    (dest/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def formal(g,c,p,d,params=None):
    ver=run_l1_formal(g,c,p,d,config=cfg,params=params)
    return {'aggregate':aggregate_verification_status(ver)[0],'checks':{k:r.status for k,r in ver.items()}}

def study(case,work):
    gold=root/'benchmarks/public'/case/'rtl.v'
    manual=out/'manual_opt_public/candidates'/(case+'.v')
    agent=out/'live_public_run3'/case
    profile,guard=analyze_rtl(gold,config=cfg)
    bn=json.loads((agent/'pool_state.json').read_text())['candidates']['gold']['bottleneck']
    res={'case':case,'top':profile.top,'cards':select_playbook_cards(bn),'beam':select_round1_beam_strategies(bn,profile.is_sequential),'patterns':bn['rtlil_patterns']}
    params=discover_valid_alt_params(gold,profile,work/'probe',config=cfg)
    res['params']=params
    print('PARAMS',case,params,flush=True)
    if case=='case7':
        res['nondefault_probes']=[]
        for w,t in [(32,8),(56,16),(72,16),(80,20)]:
            ps=dict(DATA_WIDTH=w,STG_WIDTH=t)
            cmd=['iverilog','-g2012','-t','null','-Wall','-s',profile.top]+['-P'+profile.top+'.'+k+'='+str(v) for k,v in ps.items()]
            iv=subprocess.run(cmd+[str(gold)],capture_output=True,text=True)
            ys=subprocess.run(['yosys','-q','-p',f'read_verilog -sv {gold}; chparam -set DATA_WIDTH {w} -set STG_WIDTH {t} {profile.top}; hierarchy -check -top {profile.top}; proc; opt_clean; check -assert'],capture_output=True,text=True)
            info={'params':ps,'iverilog_exit':iv.returncode,'iverilog_notes':iv.stderr.replace(str(root)+'/','').splitlines()[:5],'yosys_exit':ys.returncode,'yosys_notes':ys.stderr.replace(str(root)+'/','').splitlines()[:5]}
            if w in (32,56,80):
                for nm,rt in [('gold',gold),('manual',manual)]:
                    info[nm]=formal(gold,rt,profile,work/f'p{w}_{nm}',ps)
            res['nondefault_probes'].append(info)
            print('probe',w,t,iv.returncode,ys.returncode,info.get('manual'),flush=True)
    rows=[]
    def measure(label,cand,judge=False):
        folder=work/label
        metrics,art=run_synthesis(cand,profile.top,folder/'synth',config=cfg)
        assert metrics.status=='PASS',metrics
        row={'label':label,'source':str(cand.relative_to(root)) if cand.is_relative_to(root) else label+'.v',**metrics.to_dict()}
        counts=json.loads(Path(art['mapped_json_path']).read_text())['modules'][profile.top]['cells']
        row['cells']=dict(Counter(v['type'] for v in counts.values()))
        if not rows: row['j']=.8
        else:
            a,b=rows[0]['area_um2'],rows[0]['delay_ps']
            row['j']=compute_score_j(metrics.area_um2,metrics.delay_ps,a,b)
            l0,_=run_l0_lint(gold,cand,profile,folder/'l0',config=cfg)
            row['l0']=l0.status
            row['l1']=formal(gold,cand,profile,folder/'l1')
            if judge and row['j']<.8 and l0.status=='PROVEN' and row['l1']['aggregate']=='PROVEN':
                pool=ElitePool(folder/'pool.json',a,b)
                pool.init_gold(rtl_sha256(gold.read_text()),str(gold),a,b,rows[0]['depth_ltp'],{})
                e=EliteCandidate(label,rtl_sha256(cand.read_text()),str(cand),'gold','audit',1,'PROVEN','default_l1',1,metrics.area_um2,metrics.delay_ps,metrics.depth_ltp,row['j'])
                assert pool.add_candidate(e)[0]
                final=run_final_verification(pool,gold,profile,folder/'final',case_id=case,is_public_manifest_case=True,config=cfg)
                row['final_status']=final.overall_status
                row['attempts']=final.attempts
                row['gold_returned']=final.delivered_is_gold
                for result in (folder/'final').glob('attempt_*/unified_eval_out/summary.json'):
                    m=json.loads(result.read_text())['cases'][0]
                    row['unified']={k:m[k]['detail'] for k in ['formal','sim']}|{'verdict':m['case_verdict'],'metrics':m['candidate_metrics']}
        rows.append(row)
        res['experiments']=rows
        save(case+'_recheck.json',res)
        print(label,metrics.area_um2,metrics.delay_ps,metrics.depth_ltp,round(row['j'],5),row.get('l0'),row.get('l1',{}).get('aggregate'),row.get('final_status'),flush=True)
    measure('gold',gold)
    measure('manual',manual,True)
    if case=='case7':
        for fn in ['r1_bf148769','r2_fe886c80_p2']:
            measure(fn,out/'live_public_run1/case7/candidates'/(fn+'.v'),True)
        measure('agent3',agent/'candidates/r3_410bb932_p2.v')
        # Same arithmetic and staging, compare reset-only change.
        text=manual.read_text()
        assert text.count('always @(posedge clk) begin')==1
        reset='''always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p1_1 <= 0; p2_1 <= 0; p3_1 <= 0; p4_1 <= 0;
            s1_2 <= 0; s2_2 <= 0; p3_2 <= 0; p4_2 <= 0;
            s1_3 <= 0; s2_3 <= 0; s3_3 <= 0; p4_3 <= 0;
        end else begin'''
        with_reset=text.replace('always @(posedge clk) begin',reset).replace('    assign result =','    end\n    assign result =')
        for label,src in [('internal_reset',with_reset),('simple_presum',text),('simple_presum_reset',with_reset)]:
            if label.startswith('simple'):
                start=src.index('            wire [B0:0]')
                end=src.index('        end\n    endgenerate',start)
                src=src[:start]+"            assign pre[s_idx] = {1'b0,x} + {1'b0,y};\n"+src[end:]
                start=src.index('            wire [LO_W-1:0]')
                end=src.index('        end\n    endgenerate',start)
                src=src[:start]+"            assign inc_out[s_idx] = inc_in[s_idx] + inc_cin[s_idx];\n"+src[end:]
                src='\n'.join(x for x in src.splitlines() if 'localparam integer' not in x and '270-FF' not in x)+'\n'
            cand=work/(label+'.v');cand.write_text(src)
            measure(label,cand,label=='simple_presum_reset')
    else:
        measure('agent2',out/'live_public_run2/case4/candidates/r2_62f9e1df_p1.v')
        measure('agent3',agent/'candidates/r4_e113f39c_p2.v')
        text=manual.read_text()
        for label,rem in [('shared_mux','gt ? (x[7:0] ^ nb ^ c_sub) : x[7:0]'),('operator_mux','gt ? (x[7:0] - B) : x[7:0]'),('operator_xor','x[7:0] ^ ({8{gt}} & (x[7:0] ^ (x[7:0] - B)))')]:
            src=text.replace('x[7:0] ^ ({8{gt}} & (nb ^ c_sub))',rem)
            if label.startswith('operator'):
                src=src[:src.index('            p_or =')]+"            gt = x > {1'b0,B};\n"+src[src.index('            rem_out ='):]
                src=src.replace(' - B)',' - (~nb))').replace("1'b0,B","1'b0,(~nb)")
            cand=work/(label+'.v');cand.write_text(src)
            measure(label,cand,label=='shared_mux')
if __name__=='__main__':
    for case in sys.argv[1:] or ['case7','case4']:
        with tempfile.TemporaryDirectory(prefix='eda_recheck_') as td:
            study(case,Path(td))
