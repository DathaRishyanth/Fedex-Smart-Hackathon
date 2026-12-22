"""Level 01 export: separate local result directory, never writes investigated systems."""
import argparse, json, html, sqlite3
from pathlib import Path
from .agent import diagnose

def human(report):
    esc=lambda v:html.escape(str(v))
    items=lambda values:''.join('<li>'+esc(v)+'</li>' for v in values)
    ev=''.join('<tr id="'+esc(e['id'])+'"><td>'+esc(e['id'])+'</td><td>'+esc(e['source'])+'</td><td>'+esc(e['service'])+'</td><td>'+esc(e['ts'])+'</td><td><pre>'+esc(e['detail'])+'</pre></td></tr>' for e in report.get('evidence',[]))
    links=' '.join('<a href="#'+esc(i)+'">'+esc(i)+'</a>' for i in report.get('root_cause_evidence_ids',[]))
    confidence=report.get('confidence'); score='Not available' if confidence is None else f'{confidence:.0%} (heuristic, not calibrated probability)'
    return '<!doctype html><meta charset="utf-8"><title>SignalTrace RCA</title><style>body{font:16px system-ui;max-width:1000px;margin:40px auto;padding:0 24px;color:#152238;background:#f6f8fc}section,details{background:white;padding:20px;margin:16px 0;border:1px solid #dbe2ec;border-radius:10px}th,td{padding:8px;text-align:left;vertical-align:top;border-bottom:1px solid #ddd}pre{white-space:pre-wrap;overflow-wrap:anywhere}table{width:100%}summary{cursor:pointer;font-weight:bold}</style><h1>SignalTrace | Level 01 RCA</h1><section><h2>'+esc(report['status'])+'</h2><p><b>Component:</b> '+esc(report.get('suspected_service','Not established'))+'</p><p><b>What &amp; why:</b> '+esc(report.get('root_cause',report.get('message','')))+'</p><p><b>Confidence:</b> '+score+'</p><p><b>Domain / severity:</b> '+esc(report.get('failure_domain','unknown'))+' / '+esc(report.get('severity','unknown'))+'</p><p><b>Evidence:</b> '+links+'</p><p>'+esc(report.get('severity_basis',''))+'</p></section><details open><summary>Supporting evidence</summary><table><tr><th>ID</th><th>Source</th><th>Component</th><th>Timestamp</th><th>Observation</th></tr>'+ev+'</table></details><details><summary>Investigation details</summary><pre>'+esc(json.dumps({k:report.get(k) for k in ('claims','alternatives','timeline','causal_chain','blast_radius','incident_groups','reinvestigation_loops','security_flags','missing_evidence','usage')},indent=2))+'</pre></details><details><summary>Tool and decision trace</summary><ul>'+items(report.get('trace',[]))+'</ul><pre>'+esc(json.dumps(report.get('audit',[]),indent=2))+'</pre></details><p>Read-only diagnosis. No changes proposed or applied in Level 01.</p>'

def export(path,out,target=None):
    path=Path(path).resolve(); out=Path(out).resolve()
    # Outputs are explicitly chosen local artifacts, not mutations of a source or existing file.
    if out.exists(): raise FileExistsError('Choose a fresh output directory')
    report=diagnose(path,target,include_handoff=False); out.mkdir(parents=True)
    (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (out/'report.html').write_text(human(report),encoding='utf-8')
    (out/'trace.json').write_text(json.dumps({k:report.get(k) for k in ('trace','audit','hypothesis_decisions','reinvestigation_loops','usage','elapsed_seconds')},indent=2),encoding='utf-8')
    return report

def main():
    p=argparse.ArgumentParser(); p.add_argument('input',type=Path); p.add_argument('--out',required=True,type=Path); p.add_argument('--target'); a=p.parse_args(); r=export(a.input,a.out,a.target); print(r['status'],r.get('suspected_service'),r.get('confidence'))
if __name__=='__main__': main()
