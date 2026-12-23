"""Replay fixed RTL through the actual graph without making any API calls."""
from pathlib import Path
import tempfile,time
from recheck import cfg,root,out,dest,save,analyze_rtl
from src.workflow.graph import run_optimization_case
from src.optimizer.llm_client import MockLLMClient,LLMResponse
from src.verifier.l1_formal import _run_sby_seq_prove
from src.utils.verilog_utils import rtl_sha256

def replay():
    report={}
    for tag,case,path in [
        ('historical','case7',out/'live_public_run1/case7/candidates/r1_bf148769.v'),
        ('preserved','case7',dest/'preserved_slices.v'),
        ('manual','case4',out/'manual_opt_public/candidates/case4.v')]:
        g=root/'benchmarks/public'/case/'rtl.v'
        profile,_=analyze_rtl(g,config=cfg)
        resp=LLMResponse(content=path.read_text(),prompt_tokens=0,completion_tokens=0,elapsed_s=0,model='fixed-replay',finish_reason='stop')
        mock=MockLLMClient(responses=[resp])
        row={'case':case,'input':str(path.relative_to(root))}
        with tempfile.TemporaryDirectory(prefix='eda_mock_replay_') as tmp:
            folder=Path(tmp)
            if case=='case7':
                t0=time.monotonic()
                proof=_run_sby_seq_prove(g,path,profile,folder/'engine_test',None,'smtbmc bitwuzla','prove',12,30,cfg.sby_bin)
                row['alternative_engine']={'engine':'smtbmc bitwuzla prove','status':proof.status,'seconds':round(time.monotonic()-t0,3)}
            state=run_optimization_case(g,folder/'graph',case_id=case,is_public_case=True,max_rounds=1,init_beam_k=1,llm_client=mock,config=cfg)
            row.update({'mock_calls':len(mock.calls),'stop':state.get('stop_reason'),'elapsed':state.get('elapsed_seconds'),'history':state.get('sliding_history'),'tokens':[state.get('prompt_tokens_used'),state.get('completion_tokens_used')]})
            v=state.get('final_verdict',{})
            row['final']={k:v.get(k) for k in ('overall_status','delivered_is_gold','area_um2','delay_ps','depth_ltp','score_j','proof_scope','attempts')}
            if (folder/'graph/optimized.v').is_file():
                row['same_as_supplied']=rtl_sha256(path.read_text())==rtl_sha256((folder/'graph/optimized.v').read_text())
            row['steps']={k:v['status'] for k,v in state.get('subcheck_results',{}).items()}
            report[tag]=row
            save('replay.json',report)
            print(tag,row.get('alternative_engine'),row['steps'],row['final']['score_j'],row.get('same_as_supplied'),flush=True)
if __name__=='__main__': replay()
