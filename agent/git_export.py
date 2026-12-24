"""Operator-authorized local Git evidence export; no checkout, commits, fetch or writes to Git.
Use a trusted, read-only clone. Output is a NEW JSONL file outside the clone.
"""
import argparse, json, os, re, subprocess
from pathlib import Path
from agent.connectors.bundle import timestamp
from agent.masking import mask_data

SHA=re.compile(r'^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$')

def export(repo,base,head,component,ts,paths,out):
    repo=Path(repo).resolve();out=Path(out).resolve();timestamp(ts)
    if not SHA.fullmatch(base) or not SHA.fullmatch(head): raise ValueError('full immutable commit SHAs required')
    if out==repo or repo in out.parents: raise ValueError('export outside investigated Git clone')
    if not paths or len(paths)>20: raise ValueError('specify 1–20 authorized paths')
    for p in paths:
        if p.startswith(('-',':','/')) or '\0' in p or '..' in Path(p).parts or Path(p).is_absolute():raise ValueError('invalid authorized path')
    env={**os.environ,'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,'GIT_OPTIONAL_LOCKS':'0','GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_LITERAL_PATHSPECS':'1'}
    for key in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_EXTERNAL_DIFF'):
        env.pop(key,None)
    def git(*args):
        cmd=['git','--no-pager','--no-optional-locks','-C',str(repo),*args]
        data=subprocess.check_output(cmd,env=env,stderr=subprocess.DEVNULL,timeout=10)
        if len(data)>256_000: raise ValueError('Git evidence exceeds export limit')
        return data.decode('utf-8','replace')
    for rev in (base,head):
        if git('cat-file','-t',rev).strip()!='commit':raise ValueError('revision must be a commit')
    diff=git('diff','--no-ext-diff','--no-textconv','--no-renames',base,head,'--',*paths)
    message=git('show','-s','--format=%s',head).strip()
    row=mask_data({'ts':ts,'component':component,'commit':head,'base_commit':base,'message':message,'diff':diff,'paths':paths})
    with out.open('x',encoding='utf-8') as f:f.write(json.dumps(row)+'\n')
    return row

def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True);p.add_argument('--base',required=True);p.add_argument('--head',required=True);p.add_argument('--component',required=True);p.add_argument('--ts',required=True);p.add_argument('--path',action='append',required=True);p.add_argument('--out',required=True);a=p.parse_args();export(a.repo,a.base,a.head,a.component,a.ts,a.path,a.out)
if __name__=='__main__':main()
