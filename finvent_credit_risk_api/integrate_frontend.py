from pathlib import Path
import re
p=Path(__file__).with_name('index.html')
s=p.read_text(encoding='utf-8')
# Replace the previous placeholder/iframe slot with a native dashboard form.
start=s.index('      <div id="ai-risk-app-slot">')
end=s.index('      </div>\n      <p class="ai-disclaimer"', start)+len('      </div>')
replacement='''      <div id="ai-risk-app-slot">
        <form id="credit-risk-form" class="risk-form">
          <div class="risk-form-grid">
            <div class="risk-input-group">
              <h4>Loan information</h4>
              <label>Loan amount (USD)<input name="loan_amnt" type="number" min="1" step="100" value="10000" required></label>
              <label>Loan term<select name="term"><option value=" 36 months" selected>36 months</option><option value=" 60 months">60 months</option></select></label>
              <label>Interest rate (%)<input name="int_rate" type="number" min="0.01" max="100" step="0.01" value="13.5" required></label>
              <label>Monthly instalment (USD)<input name="installment" type="number" min="1" step="1" value="300" required></label>
              <label>Loan grade<select name="grade"><option>A</option><option>B</option><option selected>C</option><option>D</option><option>E</option><option>F</option><option>G</option></select></label>
              <label>Loan sub-grade<select name="sub_grade" id="sub_grade"></select></label>
              <label>Loan purpose<select name="purpose"><option>debt_consolidation</option><option>credit_card</option><option>home_improvement</option><option>major_purchase</option><option>small_business</option><option>car</option><option>medical</option><option>moving</option><option>vacation</option><option>house</option><option>other</option><option>wedding</option><option>renewable_energy</option></select></label>
            </div>
            <div class="risk-input-group">
              <h4>Borrower profile</h4>
              <label>Employment length<select name="emp_length"><option>&lt; 1 year</option><option selected>1 year</option><option>2 years</option><option>3 years</option><option>4 years</option><option>5 years</option><option>6 years</option><option>7 years</option><option>8 years</option><option>9 years</option><option>10+ years</option></select></label>
              <label>Home ownership<select name="home_ownership"><option>RENT</option><option>OWN</option><option selected>MORTGAGE</option><option>OTHER</option></select></label>
              <label>Annual income (USD)<input name="annual_inc" type="number" min="1" value="50000" required></label>
              <label>Verification status<select name="verification_status"><option>Verified</option><option selected>Source Verified</option><option>Not Verified</option></select></label>
              <label>Debt-to-income ratio (%)<input name="dti" type="number" min="0" max="500" step="0.1" value="20" required></label>
              <label>Delinquencies (last 2 years)<input name="delinq_2yrs" type="number" min="0" step="1" value="0" required></label>
              <label>FICO range low<input name="fico_range_low" type="number" min="300" max="850" value="700" required></label>
              <label>FICO range high<input name="fico_range_high" type="number" min="300" max="850" value="704" required></label>
            </div>
            <div class="risk-input-group">
              <h4>Credit history</h4>
              <label>Credit inquiries (last 6 months)<input name="inq_last_6mths" type="number" min="0" value="1" required></label>
              <label>Open accounts<input name="open_acc" type="number" min="0" value="10" required></label>
              <label>Public records<input name="pub_rec" type="number" min="0" value="0" required></label>
              <label>Revolving balance (USD)<input name="revol_bal" type="number" min="0" value="5000" required></label>
              <label>Revolving utilisation (%)<input name="revol_util" type="number" min="0" max="100" step="0.1" value="35" required></label>
              <label>Total accounts<input name="total_acc" type="number" min="0" value="20" required></label>
            </div>
          </div>
          <div class="risk-actions"><button type="submit" id="risk-submit">Assess credit risk <span aria-hidden="true">→</span></button><span id="risk-status" role="status">Enter a sample borrower profile to run the model.</span></div>
        </form>
        <div id="risk-results" class="risk-results" hidden aria-live="polite"></div>
      </div>'''
s=s[:start]+replacement+s[end:]
# Replace old iframe bootstrap script with API connection and native form behavior.
old='''// When the Gradio app is publicly hosted, set this to its HTTPS Space URL.
// The AI Credit Risk tab remains part of this dashboard; only the model runtime is hosted separately.
const CREDIT_RISK_APP_URL = "";
if (CREDIT_RISK_APP_URL) {
  const slot = document.getElementById("ai-risk-app-slot");
  const frame = document.createElement("iframe");
  frame.className = "ai-embed";
  frame.title = "AI Credit Risk assessment application";
  frame.loading = "lazy";
  frame.referrerPolicy = "strict-origin-when-cross-origin";
  frame.src = CREDIT_RISK_APP_URL;
  slot.replaceChildren(frame);
}
'''
new='''// Set this to the deployed FastAPI base URL. For local testing use http://127.0.0.1:7860.
const CREDIT_RISK_API_URL = "";

const riskForm = document.getElementById("credit-risk-form");
const riskStatus = document.getElementById("risk-status");
const riskSubmit = document.getElementById("risk-submit");
const riskResults = document.getElementById("risk-results");
const gradeSelect = riskForm.elements.grade;
const subGradeSelect = document.getElementById("sub_grade");
function refreshSubGrades() {
  const grade = gradeSelect.value;
  const previous = subGradeSelect.value;
  subGradeSelect.innerHTML = "";
  for (let i = 1; i <= 5; i++) {
    const option = document.createElement("option");
    option.value = `${grade}${i}`;
    option.textContent = `${grade}${i}`;
    subGradeSelect.appendChild(option);
  }
  if (previous.startsWith(grade)) subGradeSelect.value = previous;
  else subGradeSelect.value = `${grade}3`;
}
gradeSelect.addEventListener("change", refreshSubGrades);
refreshSubGrades();
function safeText(value) { return String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch])); }
function renderRiskResults(data) {
  const probability = Number(data.calibrated_probability) * 100;
  const higher = data.risk_label === "Higher risk";
  const bars = (data.top_contributors || []).map(item => {
    const magnitude = Math.min(100, Math.abs(Number(item.value)) / (Math.max(...(data.top_contributors || []).map(x => Math.abs(Number(x.value))), 0.001)) * 100);
    const positive = Number(item.value) > 0;
    return `<div class="shap-row"><div class="shap-label"><span>${safeText(item.feature)}</span><b>${positive ? "+" : ""}${Number(item.value).toFixed(3)}</b></div><div class="shap-track"><span class="${positive ? "shap-positive" : "shap-negative"}" style="width:${magnitude}%"></span></div></div>`;
  }).join("");
  riskResults.innerHTML = `<div class="risk-result-head"><div><div class="ai-kicker">Model assessment</div><h3>${higher ? "Higher risk" : "Lower risk"}</h3><p>Calibrated default-related probability</p></div><div class="risk-probability">${probability.toFixed(1)}<small>%</small></div></div><div class="risk-meter"><span style="width:${Math.max(0,Math.min(100,probability))}%"></span></div><p class="risk-threshold-note">Classification threshold: ${Number(data.threshold * 100).toFixed(0)}% · ${higher ? "Above" : "Below"} threshold</p><h4>What influenced the model output?</h4><p class="shap-note">SHAP contributions below explain the underlying XGBoost output, not the calibrated probability. Positive values push the model output higher; negative values push it lower.</p>${bars}<p class="risk-api-notice">${safeText(data.research_notice || "Research prototype; not validated for IDFC FIRST Bank lending decisions.")}</p>`;
  riskResults.hidden = false;
}
riskForm.addEventListener("submit", async event => {
  event.preventDefault();
  if (!CREDIT_RISK_API_URL) {
    riskStatus.textContent = "The model API has not been deployed yet. Set CREDIT_RISK_API_URL after hosting the API.";
    return;
  }
  const payload = Object.fromEntries(new FormData(riskForm).entries());
  for (const [key, value] of Object.entries(payload)) {
    const field = riskForm.elements.namedItem(key);
    if (field && field.type === "number") payload[key] = Number(value);
  }
  riskSubmit.disabled = true;
  riskSubmit.textContent = "Assessing…";
  riskStatus.textContent = "Connecting to the model…";
  try {
    const response = await fetch(`${CREDIT_RISK_API_URL.replace(/\\/$/, "")}/predict`, {
      method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(payload)
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "The model could not process this profile.");
    renderRiskResults(result);
    riskStatus.textContent = "Assessment complete.";
  } catch (error) {
    riskStatus.textContent = error.message || "Unable to reach the model API. Please try again.";
  } finally {
    riskSubmit.disabled = false;
    riskSubmit.innerHTML = 'Assess credit risk <span aria-hidden="true">→</span>';
  }
});
'''
if old not in s: raise SystemExit('Expected old iframe bootstrap not found')
s=s.replace(old,new)
# Add styling for the native form and results.
css='''
/* Native AI Credit Risk form */
.risk-form-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.risk-input-group{background:#faf9f7;border:1px solid var(--line);border-radius:12px;padding:16px;display:grid;align-content:start;gap:11px}
.risk-input-group h4{margin:0 0 4px;font-size:13px;letter-spacing:.04em;text-transform:uppercase;color:var(--teal)}
.risk-input-group label{display:grid;gap:5px;font-size:11px;color:var(--ink2);font-weight:600}
.risk-input-group input,.risk-input-group select{width:100%;min-width:0;border:1px solid #d6d3ce;border-radius:7px;background:#fff;padding:9px 10px;font:12px inherit;color:var(--ink);outline-color:var(--teal)}
.risk-actions{display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-top:18px}
.risk-actions button{border:0;border-radius:8px;background:var(--tealDeep);color:#fff;padding:12px 18px;font:600 13px inherit;cursor:pointer}
.risk-actions button:disabled{opacity:.6;cursor:wait}
#risk-status{font-size:12px;color:var(--ink2)}
.risk-results{margin-top:22px;padding:22px;border:1px solid var(--line);border-radius:12px;background:#fff}
.risk-result-head{display:flex;justify-content:space-between;align-items:center;gap:18px}
.risk-result-head h3{margin:3px 0;font-size:24px}
.risk-result-head p,.risk-threshold-note,.shap-note,.risk-api-notice{font-size:12px;color:var(--ink2)}
.risk-probability{font-size:42px;font-weight:700;color:var(--tealDeep);white-space:nowrap}
.risk-probability small{font-size:20px}
.risk-meter,.shap-track{height:9px;background:#eeeae6;border-radius:99px;overflow:hidden}
.risk-meter{margin-top:16px}
.risk-meter span{display:block;height:100%;background:var(--teal);border-radius:99px}
.risk-results h4{margin:22px 0 4px;font-size:14px}
.shap-note{margin:0 0 14px;line-height:1.6}
.shap-row{margin:11px 0}
.shap-label{display:flex;justify-content:space-between;gap:12px;font-size:11px;margin-bottom:5px}
.shap-label span{overflow-wrap:anywhere}
.shap-label b{font-variant-numeric:tabular-nums}
.shap-track span{display:block;height:100%;border-radius:99px}
.shap-positive{background:#a34b50}.shap-negative{background:#8b9b91}
.risk-api-notice{margin:18px 0 0;padding-top:14px;border-top:1px solid var(--line);line-height:1.6}
@media(max-width:900px){.risk-form-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.risk-form-grid{grid-template-columns:1fr}.risk-result-head{align-items:flex-start}.risk-probability{font-size:34px}}
'''
s=s.replace('/* AI Credit Risk dashboard section */', '/* AI Credit Risk dashboard section */'+css)
p.write_text(s,encoding='utf-8')
