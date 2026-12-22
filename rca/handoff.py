"""Advisory-only Level 02 draft, never invokes a mutation or approval action."""
def approval(report):
    diagnosed=report['status']=='diagnosed'
    ids=report.get('root_cause_evidence_ids',[])
    return {
        'status':'awaiting_human_review' if diagnosed else 'blocked_missing_evidence',
        'decision_options':['approve','reject','request_more_evidence'],
        'execution_permitted':False,
        'proposal': ('Engineer should inspect the cited fault and compare the affected component against the last known-good configuration or code. If confirmed, propose a narrowly scoped reversal or correction in a non-production environment.' if diagnosed else 'Collect missing evidence before proposing a change.'),
        'evidence_ids':ids,
        'impact':{'observed_affected_services':sorted({a['service'] for a in report.get('anomalies',[])}),'expected':'Potential recovery of dependent pipeline metrics; not yet verified.'},
        'risks':['Reverting an unrelated change may introduce regressions.','Replays may duplicate records or violate data contracts.','Incomplete evidence may conceal an independent fault.'],
        'validation':['Reproduce the error against a sanitized sample.','Verify contract compatibility and integrity checks in staging.','Compare error rate, freshness and throughput with baseline; monitor downstream dependencies.'],
        'rollback':['Record current and proposed versions; retain a known-good artifact and recovery plan.','If validation fails, stop and ask an authorized engineer to restore the prior approved state.'],
        'missing_evidence':report.get('missing_evidence',[]),
        'gate':'STOP: no execution tools are present; approval is external to this agent.'}

def human_readable(report):
    p=report['approval_package']; lines=['# Incident approval package','',f"Status: {p['status']}",f"Root cause: {report.get('root_cause','Not established')}",f"Confidence: {report.get('confidence',0):.0%}",f"Evidence: {', '.join(p['evidence_ids'])}",'', '## Proposal',p['proposal'],'','## Impact',str(p['impact']),'']
    for key in ('risks','validation','rollback','missing_evidence','decision_options'):
        lines += ['## '+key.replace('_',' ').title()]+['- '+x for x in p[key]]+['']
    return '\n'.join(lines+[p['gate']])
