"""Offline diagnostic. Keeps Gold bit selection intact in a derived manual control."""
from recheck import cfg, root, dest, out, save, analyze_rtl, run_synthesis, compute_score_j, run_l0_lint
from src.verifier.l1_formal import _run_sby_seq_prove
from src.workflow.final_verifier import _verify_public_via_unified_eval
from pathlib import Path
import tempfile,subprocess

g=root/'benchmarks/public/case7/rtl.v'
manual=out/'manual_opt_public/candidates/case7.v'
profile,_=analyze_rtl(g,config=cfg)
orig=g.read_text()
txt=manual.read_text()
# Only replace the two input views, with the original RHS and assignment width.
assignments=[s for s in orig.splitlines() if s.startswith(('assign a','assign b')) and ' = add' in s]
assert len(assignments)==8
views=['    wire [STG_WIDTH-1:0] view_a [0:3], view_b [0:3];']
for line in assignments:
    name,expr=line.split(' = ')
    views.append(f'    assign view_{name[-2]}[{int(name[-1])-1}] = {expr}')
txt=txt.replace('    genvar s_idx;','\n'.join(views)+'\n    genvar s_idx;')
for op in ['a','b']:
    txt=txt.replace(f'add{op}[(s_idx+1)*STG_WIDTH-1 : s_idx*STG_WIDTH]',f'view_{op}[s_idx]')
assert txt.count('view_a[s_idx]')==txt.count('view_b[s_idx]')==1
candidate=dest/'preserved_slices.v'
candidate.write_text(txt)
testbench="""module tb;
 reg clk=0, rst_n=0, en=0;
 reg [79:0] a=0,b=0;
 wire [80:0] g,m,p;
 wire gv,mv,pv;
 gold #(80,20) u0(clk,rst_n,en,a,b,g,gv);
 manual #(80,20) u1(clk,rst_n,en,a,b,m,mv);
 preserved #(80,20) u2(clk,rst_n,en,a,b,p,pv);
 always #5 clk=~clk;
 initial begin
    repeat(2) @(negedge clk);
    rst_n=1; en=1; a=80'h10000;
    @(negedge clk); en=0; a=0;
    repeat(3) @(negedge clk);
    $display("valid %b%b%b gold=%h manual=%h preserved=%h",gv,mv,pv,g,m,p);
    if ({gv,mv,pv}!==3'b111 || g!==81'h110000 || m!==81'h10000 || p!==g) $fatal(1);
    @(negedge clk);
    if ({gv,mv,pv}!==3'b000 || p!==g || g!==81'h110000) $fatal(1);
    $finish;
 end
endmodule
"""
def test():
    with tempfile.TemporaryDirectory(prefix='eda_slice_') as td:
        d=Path(td)
        bench=d/'tb.sv'
        bench.write_text('\n'.join(p.read_text().replace('module '+profile.top,'module '+sym,1) for sym,p in [('gold',g),('manual',manual),('preserved',candidate)])+'\n'+testbench)
        subprocess.run(['iverilog','-g2012','-s','tb','-o','sim',bench],cwd=d,check=True)
        row={'directed_80_20':subprocess.check_output(['vvp','sim'],cwd=d,text=True).splitlines()[0]}
        print(row,flush=True)
        row['l0']=run_l0_lint(g,candidate,profile,d/'l0',config=cfg)[0].status
        syn,_=run_synthesis(candidate,profile.top,d/'synth',config=cfg)
        row['metrics']=syn.to_dict()
        row['j']=compute_score_j(syn.area_um2,syn.delay_ps,2498.804,581.7)
        save('slice_check.json',row)
        print(row['l0'],row['j'],flush=True)
        for label,file in [('manual',manual),('preserved',candidate)]:
            ok,st,scope,info=_verify_public_via_unified_eval('case7',file,d/label,cfg)
            row[label]={'pass':ok,'status':st,'scope':scope,'synth':info.get('candidate_metrics')}
            print(label,row[label],flush=True)
            save('slice_check.json',row)
        for tag,file in [('preserved',candidate),('r1_bf148769',out/'live_public_run1/case7/candidates/r1_bf148769.v'),('r2_fe886c80_p2',out/'live_public_run1/case7/candidates/r2_fe886c80_p2.v')]:
            r=_run_sby_seq_prove(g,file,profile,d/('alt_'+tag),dict(DATA_WIDTH=80,STG_WIDTH=20),'smtbmc bitwuzla','prove',12,60,cfg.sby_bin)
            row[tag+'_80_20']={'status':r.status,'scope':r.proof_scope,'detail':r.detail[:150]}
            print(tag,r.status,flush=True)
            save('slice_check.json',row)
if __name__=='__main__':
    test()
