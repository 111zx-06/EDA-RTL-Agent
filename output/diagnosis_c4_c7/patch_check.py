"""Isolate a malformed repair from the underlying sequential mismatch."""
from recheck import cfg,root,out,analyze_rtl,save,run_l0_lint,formal
from src.optimizer.patcher import parse_search_replace_blocks,apply_search_replace
from pathlib import Path
import tempfile

def main():
    d=out/'live_public_run3/case7'
    response=(d/'llm_logs/r1_patch2.txt').read_text().split('\n---\n',1)[1]
    p1=(d/'candidates/r1_b2dd023b_p1.v').read_text()
    p2=(d/'candidates/r1_b2dd023b_p2.v').read_text()
    blocks=parse_search_replace_blocks(response)
    ok,replayed,detail=apply_search_replace(p1,blocks)
    record={'search_count':response.count('<<<<<<< SEARCH'),'parsed_count':len(blocks),'parser_success':ok,'matches_archive':replayed.strip()==p2.strip(),'markers_retained':'>>>>>>> REPLACE' in replayed}
    assert ok and not record['matches_archive'] and not record['markers_retained']
    expected=[]
    for fragment in response.split('<<<<<<< SEARCH\n')[1:]:
        lines=fragment.splitlines()
        split=lines.index('=======')
        end=lines.index('>>>>>>> REPLACE')
        expected.append(('\n'.join(lines[:split]),'\n'.join(lines[split+1:end])))
    ok,reference,detail=apply_search_replace(p1,expected)
    assert ok and blocks==expected and len(expected)==2 and expected[0][1]=='' and '>>>>>>>' not in reference
    g=root/'benchmarks/public/case7/rtl.v'
    profile,_=analyze_rtl(g,config=cfg)
    with tempfile.TemporaryDirectory(prefix='eda_patch_') as tmp:
        td=Path(tmp)
        rt=td/'corrected_parse.v'
        rt.write_text(reference)
        record['corrected_parse_l0']=run_l0_lint(g,rt,profile,td/'l0',config=cfg)[0].status
        record['corrected_parse_l1']=formal(g,rt,profile,td/'l1')
    print(record)
    save('patch_check_v22.json',record)
if __name__=='__main__':
    main()
