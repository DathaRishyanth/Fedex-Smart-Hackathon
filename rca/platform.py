"""Independent demo data platform. ONLY this simulator writes telemetry."""
import argparse, random, sqlite3, time
from pathlib import Path

GRAPH = {'scanner': [], 'ingest': ['scanner'], 'transform': ['ingest'], 'warehouse': ['transform'], 'dashboard': ['warehouse']}
METRICS = {'scanner': {'throughput': 100}, 'ingest': {'throughput': 100, 'lag': 2, 'errors': 1}, 'transform': {'throughput': 100, 'errors': 1, 'latency': 10}, 'warehouse': {'throughput': 100, 'latency': 12}, 'dashboard': {'freshness': 5}}
SCENARIOS = {
 'schema': ('transform','errors', 'ERROR schema validation: required field tracking_id missing', 'deploy', 'schema v2 deployed; tracking_id renamed'),
 'backpressure': ('ingest','lag','ERROR consumer queue saturated; backlog growing','capacity','consumer workers reduced'),
 'warehouse': ('warehouse','latency','ERROR warehouse query timeout; connection pool exhausted','capacity','warehouse pool capacity reduced'),
 'permission': ('ingest','errors','ERROR permission denied: service account missing read role','config','IAM role changed'),
 'api_limit': ('scanner','throughput','ERROR API rate limit 429; retry budget exhausted','config','provider quota changed'),
 'quality': ('transform','errors','ERROR duplicate records violate quality constraint','deploy','source contract changed'),
 'sql': ('warehouse','latency','ERROR SQL syntax error in query compilation','deploy','warehouse query updated'),
 'network': ('ingest','lag','ERROR DNS connection refused to upstream endpoint','config','endpoint updated'),
 'cloud': ('warehouse','latency','ERROR GCP BigQuery service unavailable; request failed','config','regional service routing changed'),
 'application': ('transform','errors','ERROR application runtime exception; serializer crashed','deploy','serializer release updated'),
 'pipeline': ('ingest','lag','ERROR pipeline run failed; checkpoint unavailable','config','checkpoint location changed'),
 'unknown': ('transform','errors',None,None,None),
 'healthy': (None,None,None,None,None),
}

def generate(path, scenario='schema', seed=7, live=False, interval=.5, steps=16):
    rng=random.Random(seed); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(path); db.executescript('''PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS metrics(ts INTEGER, service TEXT, metric TEXT, value REAL, PRIMARY KEY(ts,service,metric));
    CREATE TABLE IF NOT EXISTS events(ts INTEGER, service TEXT, kind TEXT, message TEXT);
    CREATE TABLE IF NOT EXISTS lineage(parent TEXT, child TEXT, PRIMARY KEY(parent,child));
    DELETE FROM metrics; DELETE FROM events; DELETE FROM lineage;''')
    db.executemany('INSERT INTO lineage VALUES (?,?)',[(p,c) for c,ps in GRAPH.items() for p in ps]); db.commit()
    start=int(time.time())-40; root,metric,log,kind,change=SCENARIOS[scenario]
    order=list(GRAPH); root_index=order.index(root) if root else 99
    for tick in range(40+steps):
        ts=start+tick; rows=[]
        for svc, metrics in METRICS.items():
            for name,base in metrics.items():
                value=max(0,base+rng.gauss(0,max(.15,base*.025)))
                if root and tick>=40+order.index(svc)-root_index and order.index(svc)>=root_index:
                    if svc==root and name==metric: value+=max(10,base*7)
                    elif svc!=root and name=='throughput': value*=.4
                    elif svc!=root and name=='freshness': value+=80
                rows.append((ts,svc,name,round(value,3)))
        db.executemany('INSERT INTO metrics VALUES (?,?,?,?)',rows)
        if root and tick==39 and change: db.execute('INSERT INTO events VALUES (?,?,?,?)',(ts,root,kind,change))
        if root and tick==40 and log: db.execute('INSERT INTO events VALUES (?,?,?,?)',(ts,root,'log',log))
        if root and tick==40 and log:
            context=[('run','Execution status FAILED; '+log),('config','Current settings differ from previous version: '+str(change)),('history','Prior incident record: compare the previous successful execution to current failed execution.'),('source','Source validation / sample statistics recorded for affected component.'),('code','Repository snapshot: pipeline/'+root+'.py; inspect current version and last known-good release.'),('sla','SLA breached: shipment freshness objective exceeded'),('impact','Business impact: shipment visibility delayed for downstream consumers'),('alert','Persistent abnormal signal: '+metric)]
            if scenario=='cloud': context.append(('cloud','GCP service health: regional availability degraded'))
            db.executemany('INSERT INTO events VALUES (?,?,?,?)',[(ts,root,k,m) for k,m in context])
        db.commit()
        if live and tick>=39: time.sleep(interval)
    db.close()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default='telemetry.db'); p.add_argument('--scenario',choices=SCENARIOS,default='schema'); p.add_argument('--seed',type=int,default=7); p.add_argument('--live',action='store_true'); p.add_argument('--interval',type=float,default=.5); p.add_argument('--steps',type=int,default=16); a=p.parse_args(); generate(a.db,a.scenario,a.seed,a.live,a.interval,a.steps)
if __name__=='__main__': main()
