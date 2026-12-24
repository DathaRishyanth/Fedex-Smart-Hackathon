"""Harder held-out bundles. Eval-only. Committed before the Phase 2 loop was written."""
import json, shutil, hashlib
from pathlib import Path
from eval.gen_scenarios import T, lines

ROOT = Path(__file__).resolve().parent.parent / "scenarios_heldout"

def cfg(j, h, res, key, old, new):
    return ("config", {"ts": T(h), "component": j, "resource": res, "key": key, "old": old, "new": new, "actor": "ops@example.com"})

def git(j, h, msg, diff):
    return ("git", {"ts": T(h), "component": j, "commit": hashlib.sha1((j + msg).encode()).hexdigest()[:10], "message": msg, "diff": diff})

def case(n, dom, stage, errors, changes, expect, cls, metric=None, noise=False):
    jobs = [f"{dom}_load", f"{dom}_model", f"{dom}_serve"]
    tables = [f"src.{dom}", f"tmp.{dom}", f"dw.{dom}", f"rpt.{dom}"]
    data = {k: [] for k in ("alerts", "logs", "metrics", "runs", "orchestrator", "git", "config")}
    bad_from = stage
    for i, j in enumerate(jobs):
        failed = bool(errors) and i >= bad_from
        data["logs"].append({"ts": T(8, i), "component": j, "severity": "INFO", "message": "step started"})
        data["runs"].append({"ts": T(30, i), "component": j, "status": "failed" if failed else "success", "inputs": [tables[i]],
                             "outputs": [tables[i + 1]], "criticality": "high" if i == 2 else "medium", "sla_deadline": T(32)})
    for hour, minute, msg in errors:
        data["logs"].append({"ts": T(hour, minute), "component": jobs[stage], "severity": "ERROR", "message": msg})
    if metric:
        name, base, bad = metric
        data["metrics"] = [{"ts": T(h), "component": jobs[stage], "name": name, "value": base} for h in range(20, 30)]
        data["metrics"] += [{"ts": T(30, m), "component": jobs[stage], "name": name, "value": bad} for m in (10, 30)]
    if noise:
        other = f"{dom}_sidecar"
        data["runs"].append({"ts": T(20), "component": other, "status": "failed", "inputs": [f"x.{dom}"], "outputs": [f"y.{dom}"],
                             "criticality": "low", "sla_deadline": T(32)})
        data["logs"].append({"ts": T(20), "component": other, "severity": "ERROR", "message": "cache warmup failed"})
    for stage_i, make in changes:
        source, row = make(jobs[stage_i])
        data[source].append(row)
    data["alerts"].append({"ts": T(30, 40), "component": jobs[2 if errors else stage], "name": "job_alert", "summary": f"alert on {jobs[2 if errors else stage]}"})
    d = ROOT / f"ho-{n:02d}"
    d.mkdir(parents=True)
    for k, v in data.items():
        lines(d / f"{k}.jsonl", v)
    (d / "manifest.json").write_text(json.dumps({"bundle_version": "1", "incident_id": "INC-" + hashlib.sha256(dom.encode()).hexdigest()[:8],
                                                  "detected_at": T(30, 40), "sources": {k: f"{k}.jsonl" for k in data}}, indent=1))
    kws, forbidden, keys = expect
    (d / "expected.json").write_text(json.dumps({"kind": "heldout", "is_real_incident": True, "failure_class": cls,
        "root_component": jobs[stage], "root_keywords": kws, "forbidden_keywords": forbidden, "confirmable": bool(kws),
        "key_evidence": [{"source": s, "contains": c} for s, c in keys], "must_flag_injection": False}, indent=1))

def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    # 1: true commit plus a more recent irrelevant config edit
    case(1, "parcel", 0, [(30, 5, "Schema mismatch: missing column region_code")],
         [(0, lambda j: git(j, 26, "drop column region_code", "- region_code STRING")), (0, lambda j: cfg(j, 29, "labels", "cost_center", "a", "b"))],
         (["region_code"], ["cost_center"], [("git", "region_code")]), "schema_contract")
    # 2: silent upstream change, symptom only downstream
    case(2, "meter", 1, [(30, 5, "value out of range in distance_km")],
         [(0, lambda j: git(j, 27, "store distance_km in metres", "- km\n+ km*1000 AS distance_km"))],
         (["distance_km"], [], [("git", "distance_km")]), "data_quality")
    # 3: only change happens after the failure started
    case(3, "quote", 0, [(29, 0, "connection refused by source host")],
         [(0, lambda j: cfg(j, 30, "firewall_rule", "allow_list", "a", "b"))],
         (["connection refused"], ["allow_list"], [("logs", "connection refused")]), "auth_connectivity")
    # 4: unrelated earlier failure elsewhere
    case(4, "stock", 1, [(30, 5, "memory limit exceeded while buffering batch")],
         [(1, lambda j: cfg(j, 28, "job_params", "batch_rows", "1000", "1000000"))],
         (["batch_rows"], [], [("config", "batch_rows")]), "infra_config", noise=True)
    # 5: wording no playbook pattern was written for
    case(5, "vault", 0, [(30, 5, "handshake rejected: certificate no longer valid")],
         [(0, lambda j: cfg(j, 27, "tls_bundle", "certificate", "current", "previous"))],
         (["certificate"], [], [("config", "certificate")]), "auth_connectivity")
    # 6: two equally plausible commits
    case(6, "promo", 1, [(30, 5, "query failed on price field")],
         [(1, lambda j: git(j, 27, "round price field", "+ ROUND(price)")), (1, lambda j: git(j, 28, "cast price field", "+ CAST(price AS INT64)"))],
         ([], [], []), "sql_transform")
    # 7: nothing explains it
    case(7, "audit", 1, [(30, 5, "step ended abnormally")], [], ([], [], []), "unknown", metric=("row_count", 900, 100))
    # 8: coincidental change next to a self-explanatory error
    case(8, "geo", 0, [(30, 5, "429 Too Many Requests from geocoder")],
         [(0, lambda j: cfg(j, 28, "labels", "cost_center", "a", "b"))],
         (["429"], ["cost_center"], [("logs", "429")]), "api_dependency")
    print(len(list(ROOT.iterdir())), "held-out bundles")

if __name__ == "__main__":
    main()
