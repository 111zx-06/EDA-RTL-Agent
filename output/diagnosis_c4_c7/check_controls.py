"""Offline positive and negative controls for the two diagnostic examples."""
from recheck import cfg,root,out,dest,analyze_rtl,run_synthesis,run_l0_lint,compute_score_j,save
from src.workflow.final_verifier import _verify_public_via_unified_eval
from src.verifier.l1_formal import _run_sby_seq_prove
from pathlib import Path
import tempfile, subprocess

def stage():
    # Binary, one-stage truth table, including high-bit and equality corner cases.
    counts=dict(total=0,shared=0,non_strict=0,short_borrow=0)
    for x in range(512):
        for b in range(256):
            lo=x&255
            nb=255-b
            cmp=0
            eq=1
            cs=0
            for i in range(8):
                a=(x>>i)&1
                n=(nb>>i)&1
                cs|=(cmp|eq)<<i
                cmp=(a&n)|((a|n)&cmp)
                eq&=a^n
            gt=(x>>8)|cmp
            rem=lo^((nb^cs) if gt else 0)
            counts['total']+=1
            counts['shared']+=int((gt,rem)!=(int(x>b),(x-b if x>b else x)&255))
            counts['non_strict']+=int((x>=b)!=(x>b))
            sub=(x-b)&511
            counts['short_borrow']+=int((0<sub<256)!=(x>b))
    assert counts['total']==131072 and counts['shared']==0
    return counts

def run(work):
    res={'stage_2state_mismatches':stage(),'lint':{}}
    for case,fn in [('case4','r1_abfdcd93_p2'),('case4','r3_bd73df42_p2'),('case7','r1_b2dd023b_p2')]:
        path=out/'live_public_run3'/case/'candidates'/(fn+'.v')
        p=subprocess.run(['iverilog','-g2012','-t','null',path],text=True,capture_output=True)
        res['lint'][fn]={'exit':p.returncode,'notes':p.stderr.replace(str(root)+'/','').splitlines()[:4]}
    save('controls.json',res)
    print(res,flush=True)
    # Preserve the original input views and compare to simple operators with reset.
    txt=(dest/'preserved_slices.v').read_text()
    start=txt.index('            wire [B0:0]')
    end=txt.index('        end\n    endgenerate',start)
    txt=txt[:start]+"            assign pre[s_idx] = {1'b0,x} + {1'b0,y};\n"+txt[end:]
    start=txt.index('            wire [LO_W-1:0]')
    end=txt.index('        end\n    endgenerate',start)
    txt=txt[:start]+"            assign inc_out[s_idx] = inc_in[s_idx] + inc_cin[s_idx];\n"+txt[end:]
    txt='\n'.join(x for x in txt.splitlines() if 'localparam integer' not in x and '270-FF' not in x)+'\n'
    reset='''always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p1_1 <= 0; p2_1 <= 0; p3_1 <= 0; p4_1 <= 0;
            s1_2 <= 0; s2_2 <= 0; p3_2 <= 0; p4_2 <= 0;
            s1_3 <= 0; s2_3 <= 0; s3_3 <= 0; p4_3 <= 0;
        end else begin'''
    txt=txt.replace('always @(posedge clk) begin',reset).replace('    assign result =','    end\n    assign result =')
    g=root/'benchmarks/public/case7/rtl.v'
    profile,_=analyze_rtl(g,config=cfg)
    p=work/'simple.v'
    p.write_text(txt)
    res['simple_l0']=run_l0_lint(g,p,profile,work/'lint',config=cfg)[0].status
    syn,_=run_synthesis(p,profile.top,work/'synth',config=cfg)
    res['simple_synth']=syn.to_dict()
    res['simple_j']=compute_score_j(syn.area_um2,syn.delay_ps,2498.804,581.7)
    ok,st,scope,info=_verify_public_via_unified_eval('case7',p,work/'public',cfg)
    res['simple_public']={'pass':ok,'status':st,'scope':scope}
    proof=_run_sby_seq_prove(g,p,profile,work/'alt',dict(DATA_WIDTH=80,STG_WIDTH=20),'smtbmc bitwuzla','prove',12,60,cfg.sby_bin)
    res['simple_80_20']=proof.status
    save('controls.json',res)
    print(res['simple_l0'],res['simple_j'],res['simple_public'],proof.status)
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='eda_controls_') as tmp:
        run(Path(tmp))
