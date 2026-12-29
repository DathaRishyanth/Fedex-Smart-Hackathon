"""One local download on explicit human input. No telemetry or service endpoints."""
from base64 import b64encode
from hashlib import sha256

SCRIPT = """
const form = document.getElementById('review');
const choose = form.elements.decision, why = form.elements.reason;
choose.onchange = () => {
  why.disabled = choose.value === 'approve';
  why.value = why.disabled ? 'evidence_supports_plan' : '';
};
form.onsubmit = event => {
  event.preventDefault();
  if (!form.reportValidity() || !choose.value) return;
  const receipt = {review_sha256: form.dataset.digest, decision: choose.value,
      reviewed_at: new Date().toISOString(), reviewer: form.elements.reviewer.value,
      status: 'NOT APPLIED', reason: why.value};
  const url = URL.createObjectURL(new Blob([JSON.stringify(receipt, null, 2)], {type:'application/json'}));
  const save = document.createElement('a');
  save.href = url;
  save.download = 'review-' + receipt.review_sha256.slice(0,12) + '.json';
  save.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
  form.querySelector('fieldset').disabled = true;
  document.getElementById('result').textContent = 'Decision recorded for download: ' +
    choose.selectedOptions[0].text + '. No system changes. Keep the JSON receipt with this report.';
};
"""
CSP_HASH = b64encode(sha256(SCRIPT.encode()).digest()).decode()
STYLE = """
.plan{background:#e9f6f1;border-left:4px solid #07816a;padding:14px 16px;margin:14px 0}
.plan .overline{color:#076452}.plan p{white-space:pre-line;margin:4px 0}
fieldset{margin:12px 0;border:0;padding:0;display:flex;gap:10px;flex-wrap:wrap;align-items:end}
label{display:grid;gap:5px;font-size:13px;font-weight:650}
input,select,button{font:inherit;max-width:100%;padding:10px;border-radius:6px;border:1px solid #adb9ca;background:white;color:#18253b}
button{background:#492485;color:white;border:0;cursor:pointer;font-weight:600}
button:disabled{opacity:.55}#result{color:#09634e;font-weight:650}
dt{font-weight:650;margin-top:10px}dd{margin:2px 0 8px}#gate{scroll-margin:15px}
@media print{form{display:none}}
"""


def gate(digest):
    return f"""<section id="gate"><h2>Human decision</h2>
    <p>Review the proposal only. Your browser downloads a separate receipt. No decision triggers a change or contacts a service.</p>
    <form id="review" data-digest="{digest}" autocomplete="off"><fieldset>
    <label>Reviewer initials<input name="reviewer" required pattern="[A-Za-z]{{2,8}}" minlength="2" maxlength="8" size="10" placeholder="Initials"></label>
    <label>Decision<select name="decision" required><option value="">Choose a decision</option>
    <option value="approve">Approve recommendation</option><option value="reject">Reject</option>
    <option value="request_more_investigation">Request more investigation</option></select></label>
    <label>Reason<select name="reason" required><option value="">Select a reason</option>
    <option value="evidence_supports_plan" disabled>Evidence supports plan</option>
    <option value="risk_unacceptable">Unacceptable risk</option><option value="wrong_target">Wrong target</option>
    <option value="missing_control">Need a control run</option><option value="missing_revision">Need the exact revision</option>
    <option value="conflicting_signals">Conflicting signals</option><option value="validation_gap">Validation gap</option></select></label>
    <button type="submit">Download decision</button></fieldset></form>
    <p id="result" role="status"></p><small>Review ID &nbsp; {digest}</small>
    <noscript>Open the saved report in a browser with JavaScript enabled to export the decision.</noscript>
    </section><script>{SCRIPT}</script>"""
