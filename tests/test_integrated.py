"""New regression/adversarial checks, beyond the supplied 100 tests."""
import hashlib, json, shutil, sqlite3, subprocess, sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from agent.pipeline import run,load_config
from agent.connectors.base import Record,Refused
from agent.connectors.bundle import BundleConnector
from agent.connectors.sqlite_live import SQLiteConnector
from agent.guardrails.audit import AuditLog
from agent.live import produce
from agent.masking import mask_data
from agent.stats.candidates import tokens
from agent.triage.anomaly import anomalies
from agent.triage.triage import first_affected,group_alerts,severity
from agent.lineage.graph import Lineage
from agent.llm.base import AnthropicLLM

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'scenarios'/'sc-003'

def clone(tmp):
    dest=tmp/'bundle'; shutil.copytree(BASE,dest,ignore=shutil.ignore_patterns('expected.json')); return dest

def append(bundle,src,row):
    with (bundle/(src+'.jsonl')).open('a') as f: f.write(json.dumps(row)+'\n')

def test_identifier_splitting_and_time_precision():
    assert {'buffer','size','buffer_size'}<=tokens('buffer_size')
    assert 'capacity' in tokens('poolCapacity')

def test_opposite_metric_spikes_not_persistent():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    pts=[((start+timedelta(minutes=i)).isoformat(),v,str(i)) for i,v in enumerate([100]*5+[200,1])]
    assert anomalies(pts,4,2)==[]

def test_duplicate_metric_timestamp_not_persistent():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    pts=[((start+timedelta(minutes=i)).isoformat(),100,str(i)) for i in range(5)]
    pts += [('2026-01-01T00:05:00+00:00',200,'a')]*2
    assert anomalies(pts,4,2)==[]

def test_unrelated_latest_alert_does_not_steal_root(tmp_path):
    b=clone(tmp_path)
    append(b,'alerts',{'ts':'2026-11-11T06:40:00Z','component':'other','name':'probe','summary':'unrelated alert'})
    p=run(b,tmp_path/'report')
    assert len(p['alert_groups'])==2
    assert p['first_affected_component'] is None
    assert p['diagnosis_status']=='insufficient_observations'

def test_old_recovered_error_does_not_steal_root(tmp_path):
    b=clone(tmp_path)
    append(b,'logs',{'ts':'2026-11-01T06:00:00Z','component':'billing_ingest','severity':'ERROR','message':'unrelated old timeout'})
    p=run(b,tmp_path/'report')
    assert 'amount_minor' in p['root_cause']['claim']

def test_readonly_output_cannot_overlap_input(tmp_path):
    b=clone(tmp_path)
    with pytest.raises(ValueError): run(b,b/'reports')
    with pytest.raises(ValueError): run(b,tmp_path)

def test_output_symlink_cannot_truncate_input(tmp_path):
    b=clone(tmp_path); out=tmp_path/'report';out.mkdir()
    before=(b/'logs.jsonl').read_bytes();(out/'package.json').symlink_to(b/'logs.jsonl')
    with pytest.raises(ValueError): run(b,out)
    assert (b/'logs.jsonl').read_bytes()==before

def test_source_symlink_refused(tmp_path):
    b=clone(tmp_path); path=b/'logs.jsonl';path.unlink();path.symlink_to(BASE/'logs.jsonl')
    c=BundleConnector(AuditLog(),b)
    with pytest.raises(Refused): c.query('logs')

def test_secret_configuration_values_masked(tmp_path):
    b=clone(tmp_path)
    append(b,'config',{'ts':'2026-11-11T05:00:00Z','component':'billing_ingest','resource':'auth','key':'private_key','old':'unique-private-old','new':'unique-private-new','actor':'test@example.com'})
    run(b,tmp_path/'report')
    for f in (tmp_path/'report').iterdir():
        assert 'unique-private-old' not in f.read_text() and 'unique-private-new' not in f.read_text()

def test_sla_risk_not_breach():
    r=Record('runs','2026-01-01T00:00:00Z','x',{'status':'failed','sla_deadline':'2026-01-01T02:00:00Z'})
    assert 'breach not established' in severity('x',[],[r],'2026-01-01T01:00:00Z')[1]
    assert 'passed' in severity('x',[],[r],'2026-01-01T03:00:00Z')[1]

def test_first_affected_respects_time_not_just_topology():
    l=Lineage([Record('runs','2026-01-01T00:00:00Z','up',{'outputs':['t']}),Record('runs','2026-01-01T00:00:00Z','down',{'inputs':['t']})])
    assert first_affected({'up':[('2026-01-01T02:00:00Z','x','error')],'down':[('2026-01-01T01:00:00Z','y','error')]},l)=='down'

def test_external_provider_is_opt_in(monkeypatch):
    monkeypatch.delenv('INCIDENT_AGENT_APPROVED_EGRESS',raising=False);monkeypatch.setenv('ANTHROPIC_API_KEY','fake')
    with pytest.raises(RuntimeError): AnthropicLLM(load_config()['models'])

def test_live_sqlite_parity_and_readonly(tmp_path):
    db=tmp_path/'live.sqlite';produce(BASE,db,interval=0)
    p=run(BASE,tmp_path/'bundle_report');q=run(db,tmp_path/'live_report',connect=SQLiteConnector)
    for key in ('failure_domain','first_affected_component','diagnosis_status','observed_downstream_impact'):
        assert p[key]==q[key]
    assert p['root_cause']['claim']==q['root_cause']['claim'] and p['root_cause']['confidence']==q['root_cause']['confidence']
    audit=AuditLog();c=SQLiteConnector(audit,db)
    with pytest.raises(sqlite3.DatabaseError): c.db.execute('DELETE FROM records')
    assert any(not x['allowed'] for x in audit.entries);c.close()
    with pytest.raises(FileExistsError): produce(BASE,db,interval=0)

def test_html_escapes_untrusted_payload(tmp_path):
    b=clone(tmp_path);append(b,'alerts',{'ts':'2026-11-11T06:40:00Z','component':'billing_publish','name':'test','summary':'<script>alert(1)</script>'})
    run(b,tmp_path/'report');h=(tmp_path/'report'/'report.html').read_text()
    assert '<script>alert(1)</script>' not in h and '&lt;script&gt;' in h

def test_evidence_hash_and_citations(tmp_path):
    p=run(BASE,tmp_path/'report'); rows=json.loads((tmp_path/'report'/'ledger.json').read_text())
    for r in rows: assert r['sha256']==hashlib.sha256(r['content'].encode()).hexdigest()
    ids={r['id'] for r in rows}
    assert set(p['evidence'])<=ids
    for h in json.loads((tmp_path/'report'/'hypotheses.json').read_text()):
        assert set(h['supporting_ledger_ids']+h.get('contradicting_ledger_ids',[]))<=ids

def test_immutable_git_export(tmp_path):
    from agent.git_export import export
    repo=tmp_path/'git';repo.mkdir()
    def git(*args): return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL).decode().strip()
    git('init');git('config','maintenance.auto','false');git('config','gc.auto','0');git('config','user.email','test@example.invalid');git('config','user.name','Test')
    p=repo/'pipeline.sql';p.write_text('SELECT amount FROM parcels;\n');git('add','pipeline.sql');git('commit','-m','baseline');base=git('rev-parse','HEAD')
    p.write_text('SELECT amount_cents FROM parcels;\n');git('add','pipeline.sql');git('commit','-m','update units');head=git('rev-parse','HEAD')
    before={str(x.relative_to(repo)):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob('*') if x.is_file()}
    row=export(repo,base,head,'load','2026-01-01T00:00:00Z',['pipeline.sql'],tmp_path/'git.jsonl')
    assert 'amount_cents' in row['diff'] and row['commit']==head
    after={str(x.relative_to(repo)):hashlib.sha256(x.read_bytes()).hexdigest() for x in repo.rglob('*') if x.is_file()}
    assert before==after
    with pytest.raises(ValueError):export(repo,base,head,'load','2026-01-01T00:00:00Z',['pipeline.sql'],repo/'evidence.jsonl')
