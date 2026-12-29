"""Rebuild all bundled runs or process a directory of new, normalized incidents."""
import argparse
import html
import json
from pathlib import Path
import subprocess
import sys

from agent.pipeline import run
from agent.review import verify
from eval.harness import run_one
from verify_submission import replay, read, ROOT


def report_index(entries, totals, output):
    e = html.escape
    rows = []
    for item in entries:
        key = item["folder"]
        cells = [key, item["mode"], item["domain"].replace("_"," "), item["diagnosis"].replace("_"," "),
                 item["kind"].replace("_"," "), str(item["reads"])]
        links = " ".join(f'<a href="{key}/{name}">{label}</a>' for name,label in
                         [("report.html","Review"),("package.json","JSON"),("trace.json","Trace")])
        rows.append("<tr>" + "".join("<td>"+e(v)+"</td>" for v in cells) + "<td>"+links+"</td></tr>")
    intro = ("The first five reports replay saved Qwen choices against freshly read records. The remaining reports use the deterministic baseline."
             if entries[0]["mode"]=="replay" else "Each report records the planner mode and usage for its investigation.")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SignalTrace | Review queue</title><style>
body{{max-width:1140px;margin:0 auto;padding:4vw 3vw;background:#f6f7fc;color:#1d2940;font:15px/1.55 system-ui}}
h1{{letter-spacing:-1px;line-height:1.2}}strong,a{{color:#56318c}}th,td{{padding:12px;border-bottom:1px solid #e5e6ef;text-align:left}}
th{{color:#fff;background:#22324c}}table{{font-size:14px;background:white;border-collapse:collapse;width:100%}}
div{{overflow:auto;margin-top:24px}}td:last-child{{white-space:nowrap}}a{{margin-right:6px}}span{{color:#00624d;font-weight:650}}
</style><strong>SignalTrace &nbsp; / &nbsp; Level 02</strong><h1>Investigations awaiting human review</h1>
<p>{intro}</p><p><span>{len(entries)} pending · No changes applied</span> &nbsp; / &nbsp; {totals['reads']} evidence reads &nbsp; / &nbsp; {totals['model_calls']} new inference calls</p>
<div><table><thead><tr><th>Run</th><th>Mode</th><th>Domain</th><th>Finding</th><th>Action</th><th>Reads</th><th>Exports</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></html>"""
    (output/"index.html").write_text(page, encoding="utf-8")


def batch(output, incoming=None, model=None):
    if incoming:
        incoming = incoming.resolve()
        if incoming == output or incoming in output.parents or output in incoming.parents:
            raise ValueError("keep exports outside the input directory")
        jobs = [(f"run-{n:03}", d, "local" if model else "baseline")
                for n,d in enumerate(sorted(incoming.iterdir()),1)
                if not d.is_symlink() and d.is_dir() and (d/"manifest.json").is_file()]
        if not jobs:
            raise ValueError("expected child directories containing manifest.json")
    else:
        if model:
            raise ValueError("--model requires --incoming")
        jobs = [("clock",ROOT/"examples/clock","replay")]
        jobs += [(b.name,b,"replay") for b in sorted((ROOT/"evidence/inputs").iterdir()) if b.is_dir()]
        jobs += [(b.name,b,"regression") for suite in ("scenarios","scenarios_heldout")
                 for b in sorted((ROOT/suite).iterdir()) if b.is_dir()]
    output.mkdir(parents=True,exist_ok=False)
    entries = []
    for key, bundle, mode in jobs:
        folder = output/key
        scores = None
        if mode == "replay":
            replay(bundle, ROOT/"evidence"/key, folder)
        elif mode == "regression":
            _, scores = run_one(bundle, folder)
        elif mode == "local":
            subprocess.run([sys.executable,"-X","utf8",str(ROOT/"run_ollama_cpu_v6.py"),str(bundle),
                            "--model",model,"--out",str(folder)],check=True)
        else:
            run(bundle, folder)
        p = read(folder/"package.json")
        u = p["usage"]
        item = dict(folder=key, mode=u["mode"], domain=p["failure_domain"], diagnosis=p["diagnosis_status"],
                    kind=p["remediation"]["kind"], review_sha256=verify(folder), reads=u["tool_calls"],
                    model_calls=u["model_calls"], input=u["tokens"]["input"], output=u["tokens"]["output"],
                    planner_turns=u.get("planner_turns",0), seconds=u["wall_clock_s"], scores=scores)
        if mode == "local":
            item["cpu_diagnostics"] = "ollama_cpu.json"
        entries.append(item)
        print(key, item["diagnosis"], item["kind"], "· verified")
        totals = {k: round(sum(t[k] for t in entries), 3) for k in ("reads","input","output","model_calls","planner_turns","seconds")}
        (output/"usage.json").write_text(json.dumps({"totals":totals,"runs":entries},indent=2),encoding="utf-8")
    report_index(entries,totals,output)
    print("Investigation totals (preflights separate)",totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--incoming",type=Path)
    parser.add_argument("--model",help="Run local Ollama on new inputs. Omit for the offline baseline.")
    args = parser.parse_args()
    batch(args.out.resolve(),args.incoming,args.model)
