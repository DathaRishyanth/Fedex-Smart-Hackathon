"""One-command live replay. Writer and investigator run in distinct processes.
The fixture is streamed by timestamp into a newly created SQLite database;
only the producer has write access. The dashboard only issues bounded reads.
"""
import argparse, collections, json, sqlite3, subprocess, sys, tempfile, time, webbrowser
from datetime import timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from agent.connectors.base import SOURCES
from agent.connectors.bundle import BundleConnector, timestamp
from agent.connectors.sqlite_live import SQLiteConnector
from agent.guardrails.audit import AuditLog
from agent.pipeline import run
from agent.llm.planner import select_planner

ROOT=Path(__file__).resolve().parents[1]

def canon(ts): return timestamp(ts).isoformat(timespec='microseconds').replace('+00:00','Z')

def produce(bundle,db,interval=.65,prewarm_hours=3):
    connector=BundleConnector(AuditLog(),bundle)
    records=[]
    for source in SOURCES:
        records.extend(connector.query(source,{'until':connector.manifest['detected_at']}))
    if not records: raise ValueError('empty telemetry fixture')
    db=Path(db); db.touch(exist_ok=False)  # never reset or overwrite any existing system
    con=sqlite3.connect(db)
    try:
        con.executescript('PRAGMA journal_mode=WAL; CREATE TABLE meta(name TEXT PRIMARY KEY,value TEXT); CREATE TABLE records(id INTEGER PRIMARY KEY,source TEXT,ts TEXT,component TEXT,data TEXT); CREATE INDEX lookup ON records(source,component,ts);')
        batches=collections.defaultdict(list)
        for r in records: batches[canon(r.ts)].append((r.source,canon(r.ts),r.component,json.dumps(r.data)))
        end=timestamp(connector.manifest['detected_at']); warm=end-timedelta(hours=prewarm_hours)
        def publish(ts,rows):
            con.executemany('INSERT INTO records(source,ts,component,data) VALUES(?,?,?,?)',rows)
            m={**connector.manifest,'detected_at':ts}
            con.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',('manifest',json.dumps(m)));con.commit()
        earlier=[t for t in sorted(batches) if timestamp(t)<warm]
        if earlier: publish(earlier[-1],[r for t in earlier for r in batches[t]])
        for t in sorted(set(batches)-set(earlier)):
            publish(t,batches[t]);time.sleep(interval)
        publish(canon(connector.manifest['detected_at']),[])
        # Keep WAL sidecars available until readers have consumed the completed stream.
    finally: con.close()

PAGE='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SignalTrace | Live replay</title><style>body{margin:0;font:15px system-ui;background:#eff3f8;color:#172b4d}header{padding:14px 24px;background:#172b4d;color:white;display:flex;justify-content:space-between;align-items:center;gap:12px}a{color:#fff}iframe{width:100%;height:calc(100vh - 65px);border:0}button{padding:8px 12px;border:0;border-radius:6px;cursor:pointer}</style><header><div><strong>SignalTrace · Live telemetry</strong><div id="state">Waiting for telemetry</div></div><div><button id="toggle">Pause refresh</button> <a href="/api/report">JSON</a></div></header><iframe id="report" title="Live diagnosis" sandbox="allow-scripts allow-downloads allow-forms"></iframe><script>let paused=false;const b=document.getElementById('toggle'),f=document.getElementById('report');b.onclick=()=>{paused=!paused;b.textContent=paused?'Resume refresh':'Pause refresh'};async function poll(){if(!paused){try{let r=await fetch('/api/report',{cache:'no-store'});let p=await r.json();document.getElementById('state').textContent=(p.diagnosis_status||p.status)+' · '+(p.detected_at||'');if(r.ok&&p.diagnosis_status&&f.dataset.stamp!==p.detected_at){f.dataset.stamp=p.detected_at;let h=await fetch('/report',{cache:'no-store'});if(h.ok)f.srcdoc=await h.text()}}catch(e){document.getElementById('state').textContent='Waiting for telemetry'}}setTimeout(poll,1500)}poll();</script></html>'''

def serve(db,port,outputs,planner=None,producer=None):
    latest={}
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path=self.path.split('?',1)[0];code=200
            if path=='/': body=PAGE.encode();kind='text/html; charset=utf-8'
            elif path=='/api/report':
                try:
                    # Never re-bill an investigation on repeated GETs or incomplete telemetry.
                    complete = producer is None or producer.poll() == 0
                    if "final" in latest:
                        body = latest["final"]
                    elif not complete and planner and planner.name != "none":
                        body = json.dumps({"status": "Collecting telemetry for a single planner run"}).encode()
                    else:
                        with tempfile.TemporaryDirectory(dir=outputs) as d:
                            p = run(db, d, llm=planner, connect=SQLiteConnector)
                            latest["report"] = Path(d, "report.html").read_bytes()
                            body = json.dumps(p).encode()
                            if complete:
                                latest["final"] = body
                except (sqlite3.Error,ValueError,FileNotFoundError): body=json.dumps({'status':'waiting_or_unavailable'}).encode();code=503
                kind='application/json; charset=utf-8'
            elif path=='/report' and 'report' in latest: body=latest['report'];kind='text/html; charset=utf-8'
            else: self.send_error(404);return
            self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-src 'self' about:; base-uri 'none'; frame-ancestors 'self'");self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def do_POST(self): self.send_error(405,'Read-only dashboard')
        do_PUT=do_PATCH=do_DELETE=do_POST
    print(f'Live SignalTrace: http://127.0.0.1:{port}',flush=True)
    with HTTPServer(('127.0.0.1',port),Handler) as server: server.serve_forever()

def main():
    p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--port',type=int,default=8000);p.add_argument('--interval',type=float,default=.65);p.add_argument('--no-browser',action='store_true');p.add_argument('--produce',action='store_true');p.add_argument('--db')
    p.add_argument('--llm', choices=['none', 'local'])
    p.add_argument('--model')
    a=p.parse_args()
    if a.produce: produce(a.bundle,a.db,a.interval);return
    try:
        planner = select_planner(a.llm, a.model)
    except ValueError as exc:
        p.error(str(exc))
    with tempfile.TemporaryDirectory(prefix='signaltrace-live-') as d:
        db=Path(d)/'live.sqlite';outputs=Path(d)/'reports';outputs.mkdir()
        proc=subprocess.Popen([sys.executable,'-m','agent.live','--produce','--bundle',a.bundle,'--db',str(db),'--interval',str(a.interval)])
        try:
            if not a.no_browser: webbrowser.open(f'http://127.0.0.1:{a.port}')
            serve(db,a.port,outputs,planner,proc)
        except KeyboardInterrupt: pass
        finally:
            if proc.poll() is None: proc.terminate();proc.wait(timeout=5)
if __name__=='__main__': main()
