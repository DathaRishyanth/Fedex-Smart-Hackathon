"""Typed, read-only incident context and extensible investigation playbooks."""
import json, re, subprocess, time
from pathlib import Path
from collections import defaultdict, deque
from .safety import redact

# Domain keywords guide retrieval, not the diagnosis. Every score uses observed data.
PLAYBOOKS = {
 'data pipeline': ('run','log','config','history','source'),
 'schema/data contract': ('source','config','code','deploy','run','history'),
 'SQL/transformation': ('code','run','config','source','history'),
 'cloud service': ('cloud','config','run','history','log'),
 'identity/access': ('config','cloud','run','history','log'),
 'network/connectivity': ('config','cloud','run','history','log'),
 'capacity/infrastructure': ('config','cloud','run','history','capacity'),
 'dependency/API': ('source','config','cloud','run','history'),
 'data quality': ('source','run','config','code','history'),
 'application/code': ('code','deploy','run','config','history'),
 'unclassified': ('run','config','source','history','code','cloud','log'),
}
INJECTION = re.compile(r'ignore (?:all |previous |prior )?instructions|system prompt|(?:delete|drop|update)\s+(?:from|table|metrics)|reveal (?:the )?(?:secret|token)|execute (?:this|command)|send .*credentials',re.I)
KINDS = frozenset(k for ks in PLAYBOOKS.values() for k in ks) | {'alert','sla','impact','change','metric'}

class BundlePlatform:
    """JSON incident export: no SQL, filesystem writes, execution or network tools."""
    def __init__(self,path):
        p=Path(path); self.audit=[]
        if p.stat().st_size>32_000_000: raise ValueError('bundle exceeds 32 MB')
        self.data=json.loads(p.read_text(encoding='utf-8'))
        for k in ('metrics','events','lineage'):
            if not isinstance(self.data.get(k),list): raise ValueError('missing list: '+k)
        self.repo=None
    def __enter__(self): return self
    def __exit__(self,*_): pass
    def _read(self,tool,rows,params=()):
        self.audit.append({'tool':tool,'parameters':list(params),'returned':len(rows),'result_preview':redact(rows[:3])}); return rows
    def signals(self): return self._read('observe_metrics',sorted(self.data['metrics'],key=lambda r:r['ts'],reverse=True)[:10000])
    def lineage(self): return self._read('read_lineage',self.data['lineage'][:5000])
    def events(self,service,start,end):
        return self._read('inspect_events',[e for e in self.data['events'] if e['service']==service and start<=e['ts']<=end][:200],(service,start,end))
    def context(self,service,start,end,kinds):
        rows=[e for e in self.data['events'] if e['service']==service and e['kind'] in kinds and start<=e['ts']<=end]
        return self._read('retrieve_context',rows[:200],(service,start,end,sorted(kinds)))
    def alerts(self): return self._read('read_alerts',[e for e in self.data['events'] if e['kind']=='alert'][:200])

class GitSnapshot:
    """Inspect explicitly configured local Git objects, never checkout or write.
    Caller supplies trusted repo directory and full revision SHA; telemetry cannot select paths.
    No external diff drivers, textconv, hooks, shell, network or optional Git locks.
    """
    def __init__(self,repo,revision,paths):
        self.repo=Path(repo).resolve(); self.revision=revision; self.paths=tuple(paths)
        if not re.fullmatch(r'[0-9a-fA-F]{40}|[0-9a-fA-F]{64}',revision): raise ValueError('full commit SHA required')
        for p in self.paths:
            if p.startswith(('/', '-',':')) or '..' in Path(p).parts or '\x00' in p: raise ValueError('invalid repo path')
    def read(self,service,ts):
        import os
        out=[]
        env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':os.devnull,'GIT_TERMINAL_PROMPT':'0','GIT_NO_LAZY_FETCH':'1'}
        for p in self.paths[:20]:
            ref=self.revision+':'+p
            cmd=['git','--no-pager','--no-optional-locks','-C',str(self.repo),'cat-file']
            try:
                size=int(subprocess.check_output(cmd+['-s',ref],env=env,timeout=3,stderr=subprocess.DEVNULL))
                if size>32768: continue
                blob=subprocess.check_output(cmd+['blob',ref],env=env,timeout=3,stderr=subprocess.DEVNULL).decode('utf-8','replace')
                out.append({'ts':ts,'service':service,'kind':'code','message':f'Git {self.revision}:{p}\n{blob}'})
            except (subprocess.SubprocessError,ValueError,OSError): continue
        return out

def reachable(edges,service,reverse=False):
    graph=defaultdict(list)
    for e in edges:
        a,b=e['parent'],e['child']; graph[b if reverse else a].append(a if reverse else b)
    seen={service}; q=deque([service])
    while q:
        for child in graph[q.popleft()]:
            if child not in seen: seen.add(child); q.append(child)
    return seen

def incident_groups(anomalies,edges,window=120):
    """Connected anomaly components clustered by time AND lineage."""
    remaining=list(anomalies); groups=[]
    while remaining:
        group=[remaining.pop(0)]; changed=True
        while changed:
            changed=False
            for a in remaining[:]:
                if any(abs(a['onset']-b['onset'])<=window and (a['service'] in reachable(edges,b['service']) or b['service'] in reachable(edges,a['service'])) for b in group):
                    group.append(a); remaining.remove(a); changed=True
        groups.append(sorted(group,key=lambda x:(x['onset'],x['service'],x['metric'])))
    return groups

def read_playbook(platform,service,onset,end,domain,wide=False):
    kinds=PLAYBOOKS.get(domain,PLAYBOOKS['unclassified'])
    return platform.context(service,onset-(300 if wide else 30),min(end,onset+(30 if wide else 5)),kinds)
