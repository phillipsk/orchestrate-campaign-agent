const byId = id => document.getElementById(id);
const money = new Intl.NumberFormat("en-US", {style: "currency", currency: "USD"});
const currency = value => money.format(value);
const human = name => name.replaceAll("_", " ");
const passing = row => Object.values(row.checks).every(Boolean);
const brand = row => row.evidence.deliveries[0]?.brand || row.request.campaign_id;
const isTest = status => row => row.plan.comparisons_json.some(test => test.status === status);
const groups = {
  "All decisions": () => true,
  "Held budget": row => row.plan.unallocated_budget_usd > 0,
  "Full hold": row => row.plan.unallocated_budget_usd > 0 && !row.plan.allocations_json.length,
  "Signed creative rules": row => Object.keys(row.evidence.creative_eligibility || {}).length > 0,
  "Completed comparisons": isTest("analyzed"),
  "Proposed tests": isTest("proposed"),
  "Test costs": row => row.plan.comparisons_json.some(t => t.estimated_cost_usd != null),
  "Projected results": row => row.plan.decision_metrics_json.some(m => m.projection),
  "Peer comparisons": row => row.evidence.peer_deliveries?.length,
  "Pending evidence": row => row.plan.decision_metrics_json.some(m =>
    [m.primary.status, m.secondary.status].some(s => ["partial_window", "pending"].includes(s))),
  "Failed checks": row => !passing(row)
};
let rows = [];
let subset = [];
const params = new URLSearchParams(location.search);
let requestedCase = params.get("case");
const panels = [...byId("tabs").children].map(btn => btn.dataset.panel);
let selectedPanel = panels.includes(params.get("view")) ? params.get("view") : "decision";
if (params.get("run") === "sample") byId("run").value = "sample";
let controller;

function node(tag, text, style) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  if (style) result.className = style;
  return result;
}

function list(items) {
  const result = node("ul");
  for (const value of items) result.append(node("li", value));
  return result;
}

function fold(title, content) {
  const details = node("details");
  details.append(node("summary", title), content);
  return details;
}

function table(names, values) {
  const wrap = node("div", undefined, "scroller");
  const el = node("table");
  const header = el.createTHead().insertRow();
  for (const field of names) header.append(node("th", field));
  const body = el.createTBody();
  for (const data of values) {
    const row = body.insertRow();
    for (const value of data) row.insertCell().textContent = value;
  }
  wrap.append(el);
  return wrap;
}

function decision({plan, evidence, request}, panel) {
  const note = node("div", undefined, "detail");
  note.append(node("strong", "Why this allocation was recommended"), node("p", plan.rationale));
  panel.append(note, node("h3", "Placement decisions"),
    node("p", human(request.objective) + " · " + human(request.secondary_metric) + " " +
      request.secondary_operator + " " + Number(request.secondary_limit_pct) + "%", "muted"));
  const placements = plan.decision_metrics_json.map(m => {
    const row = evidence.deliveries.find(d => d.scope_id === m.scope.scope_id && d.ad_id === m.ad_variant_id);
    const amount = plan.allocations_json.find(a => a.ad_variant_id === row.ad_id && a.scope.scope_id === row.scope_id);
    const {primary, secondary, projection} = m;
    let status = "Eligible";
    if (!row.eligible) status = "Outside scope";
    else if (evidence.creative_eligibility?.[row.delivery_id]?.allowed === false) status = "Creative blocked";
    else if (amount) status = "Funded";
    else if (secondary.meets_limit === false) status = "Limit missed";
    else if (secondary.meets_limit === null) status = human(secondary.status);
    else if (!m.outcomes) status = m.outcomes === 0 ? "Zero outcomes" : human(primary.status);
    else status = "Held";
    let rate = secondary.value == null ? human(secondary.status) : secondary.value.toFixed(2) + "%";
    if (secondary.lower_bound != null) rate = secondary.lower_bound + "–" + secondary.upper_bound + "%";
    let value = primary.value == null ? primary.status :
      primary.unit === "USD" ? currency(primary.value) : primary.value;
    if (projection?.market_rate != null) rate = projection.market_rate.toFixed(2) + "% projected";
    if (projection) value = (projection.net_value_usd == null ? projection.outcomes :
      currency(projection.net_value_usd)) + " projected";
    return [row.region || row.country, row.ad_id, row.scope_id, value, rate, status, currency(amount?.allocation_usd || 0)];
  });
  panel.append(table(["Market", "Ad", "Scope", "Primary", "Secondary", "Decision", "Allocated"], placements));
  const projections = plan.decision_metrics_json.filter(m => m.projection);
  if (projections.length) panel.append(fold("Projected outcomes and booking amounts", list(projections.map(m => {
    const p = m.projection;
    return m.ad_variant_id + " · " + currency(p.price_usd) + " for " + p.outcomes + " outcomes" +
      (p.portfolio_rate == null ? "" : " · " + p.portfolio_rate.toFixed(2) + "% combined");
  }))));
}

function assets({plan, evidence}, panel) {
  const edits = plan.creative_recommendations_json;
  for (const item of edits) {
    const box = node("div", undefined, "detail");
    box.append(node("strong", (item.ad_variant_id || "New concept") + " · " + item.element),
      node("p", item.proposed_change), node("p", item.reference, "muted"));
    if (item.peer_inspiration) box.append(node("p", item.peer_inspiration));
    panel.append(box);
  }
  const seen = new Set();
  const deliveries = evidence.deliveries.concat(evidence.peer_deliveries || []);
  for (const row of deliveries) {
    const obs = evidence.creative_observations?.[row.delivery_id];
    const key = [row.ad_id, obs?.timestamp_ms, row.scope_id].join("/");
    if (seen.has(key)) continue;
    seen.add(key);
    const wrap = node("div", undefined, "media");
    const images = node("div");
    const content = node("div");
    content.append(node("h3", row.brand + " · " + row.ad_id),
      node("p", row.delivery_id + " · " + row.scope_id + " · " + (row.region || row.country), "muted"));
    if (row.ad_copy) content.append(node("p", row.ad_copy));
    if (row.cta) content.append(node("p", "CTA · " + row.cta));
    if (obs?.reason) content.append(node("p", obs.reason, obs.allowed ? "good" : "warn"));
    if (obs?.reference) content.append(fold("Evidence from the asset", node("p", obs.reference)));
    for (const path of row.media_path.split("\n").filter(Boolean)) {
      if (!path.startsWith("media/")) continue;
      const video = path.endsWith(".mp4");
      const asset = node(video ? "video" : "img");
      if (video) {
        asset.controls = true;
        asset.preload = "metadata";
        asset.src = "/" + encodeURI(path) + "#t=" + (obs?.timestamp_ms || 0) / 1000;
      } else {
        asset.src = "/" + encodeURI(path);
        asset.loading = "lazy";
        asset.alt = row.brand + " " + row.ad_id + " creative";
      }
      images.append(asset);
    }
    if (images.childElementCount) wrap.append(images);
    else wrap.className = "detail";
    wrap.append(content);
    panel.append(wrap);
  }
}

function experiments({plan}, panel) {
  if (!plan.comparisons_json.length) panel.append(node("p", "No comparison recorded for this decision."));
  for (const t of plan.comparisons_json) {
    panel.append(node("h3", t.comparison_id || "Proposed test · " + t.base_ad));
    if (t.status === "analyzed") {
      panel.append(node("p", t.finding));
      if (t.observed_creative?.length) panel.append(fold("Observed variants", list(t.observed_creative)));
    } else {
      panel.append(list(t.arms));
      if (t.hypothesis) panel.append(node("p", "Hypothesis · " + t.hypothesis));
      panel.append(node("p", t.assignment), node("p", t.decision_rule));
      if (t.measurement) panel.append(node("p", t.measurement));
      if (t.preflight) panel.append(node("p", t.preflight));
      if (t.funding_status) panel.append(node("p", t.funding_status, "muted"));
      if (t.estimated_cost_usd != null) panel.append(node("p",
        currency(t.estimated_cost_usd) + " required · " + currency(t.available_for_test_usd) + " available · " +
        (t.fits_budget ? "Within budget" : "Over budget"), t.fits_budget ? "good" : "warn"));
      if (t.slots) panel.append(table(["Slot", "Cost", "Required / available per arm", "Result", "Decision"],
        t.slots.map(s => [s.name, currency(s.estimated_cost_usd), s.required_per_arm + " / " + s.available_per_arm,
          s.result_date, s.feasible ? "Feasible" : "Defer"])));
    }
    panel.append(node("p", "Varied · " + t.varied.join(", ")),
      node("p", "Held fixed · " + t.held_fixed.join(", "), "muted"));
  }
}

function sources({plan, evidence}, panel) {
  const brief = node("div");
  for (const line of evidence.brief.text.split("\n").filter(Boolean)) {
    brief.append(node(line.startsWith("#") ? "h3" : "p", line.replace(/^#+ /, "").replaceAll("**", "").replaceAll("\x60", "")));
  }
  panel.append(fold("Campaign brief", brief));
  if (evidence.limits.length) panel.append(fold("Approval history", list(evidence.limits.map(item =>
    item.limit_id + " · " + item.effective_on + " · " + item.ad_id + " · " + item.reason))));
  if (evidence.comparisons.length) panel.append(fold("Assignment audits", list(evidence.comparisons.map(item =>
    item.delivery_id + " · " + item.arm_id + " · " + item.assignment_method))));
  panel.append(node("h3", "Cited evidence (" + plan.evidence_refs_json.length + ")"));
  for (const ref of plan.evidence_refs_json) {
    const line = node("p");
    line.append(node("strong", ref.source_id + " · "), ref.detail);
    panel.append(line);
  }
}

function agentReview(row, panel) {
  const calls = row.language_calls || [];
  const ev = row.evidence;
  panel.append(node("h3", "Evidence retrieval"), node("p",
    ev.deliveries.length + " client deliveries · " + (ev.peer_deliveries?.length || 0) + " peer records · " +
    Object.values(ev.media || {}).flat().length + " visual observations"),
    node("h3", "Design and review"));
  if (!calls.length) panel.append(node("p", "No language model needed for this decision."));
  for (const call of calls) {
    const status = call.accepted == null ? "" : call.accepted ? " · Accepted" : " · Withheld";
    panel.append(fold(call.role + " · " + call.mode + status, list([
      call.input_tokens + " input tokens · " + call.output_tokens + " output tokens", call.output
    ])));
  }
  panel.append(node("h3", "Independent checks"), node("p",
    "These checks verify source records and constraints. Review the visual interpretation and test hypothesis separately.", "muted"));
  for (const [name, pass] of Object.entries(row.checks))
    panel.append(node("div", (pass ? "Pass · " : "Review · ") + human(name), pass ? "good" : "warn"));
}

function render() {
  const index = byId("case").selectedIndex;
  const row = subset[index];
  byId("prev").disabled = index <= 0;
  byId("next").disabled = index >= subset.length - 1;
  const {request, plan} = row;
  const route = new URLSearchParams({run: byId("run").value, case: request.case_id, view: selectedPanel});
  history.replaceState(null, "", "?" + route);
  byId("case-meta").textContent = request.case_id + " · Cutoff " + request.as_of + " · Decide by " + request.decision_deadline;
  byId("heading").textContent = row.evidence.brief.text.split("\n")[0].replace(/^# /, "");
  byId("question").textContent = request.question;
  byId("verdict").textContent = passing(row) ? "Local checks passed" : "Review required";
  byId("verdict").className = passing(row) ? "good" : "warn";
  const spent = plan.allocations_json.reduce((total, a) => total + a.allocation_usd, 0);
  byId("spend").textContent = currency(spent);
  byId("unspent").textContent = currency(plan.unallocated_budget_usd);
  byId("allocation").style.width = (Number(request.budget_usd) ? 100 * spent / request.budget_usd : 0) + "%";
  for (const button of byId("tabs").children) button.setAttribute("aria-pressed", button.dataset.panel === selectedPanel);
  const panel = byId("panel");
  panel.replaceChildren();
  const sections = {decision, assets, tests: experiments, sources, checks: agentReview};
  sections[selectedPanel](row, panel);
}

function filter() {
  const prior = requestedCase || byId("case").value;
  requestedCase = null;
  subset = rows.filter(groups[byId("filter").value]);
  byId("case").replaceChildren(...subset.map(r =>
    new Option(r.request.case_id + " · " + brand(r) + " · " + human(r.request.objective), r.request.case_id)));
  if (subset.some(r => r.request.case_id === prior)) byId("case").value = prior;
  render();
}

async function load() {
  controller?.abort();
  controller = new AbortController();
  byId("summary").textContent = "Reading campaign plans…";
  byId("inspector").hidden = true;
  byId("overview-stats").replaceChildren();
  try {
    const response = await fetch("/" + byId("run").value + ".json", {signal: controller.signal});
    if (!response.ok) throw Error();
    rows = await response.json();
    const tests = rows.flatMap(r => r.plan.comparisons_json);
    const calls = rows.flatMap(r => r.language_calls || []);
    const total = calls.reduce((sum, c) => sum + c.input_tokens + c.output_tokens, 0);
    const batches = new Map();
    for (const row of rows) {
      for (const frames of Object.values(row.evidence.media)) {
        for (const {scene} of frames) if (scene) batches.set(scene.batch, scene.tokens);
      }
    }
    const sceneTokens = [...batches.values()].reduce((a, b) => a + b, 0);
    const summary = rows.length + " separate requests across " + new Set(rows.map(r => r.request.campaign_id)).size + " client campaigns";
    byId("summary").textContent = summary + " · " + total.toLocaleString() + " language model tokens";
    byId("methods-summary").textContent = summary + ". " + calls.filter(c => c.mode === "local").length +
      " language calls across " + total.toLocaleString() + " tokens. " + batches.size +
      " recorded SigLIP batches used " + sceneTokens.toLocaleString() + " text tokens. Estimated metered cost $0.";
    const decisions = calls.filter(call => call.role === "creative reviewer");
    const accepted = decisions.filter(call => call.accepted).length;
    const judgments = tests.filter(t => t.status === "analyzed");
    const count = category => judgments.filter(t => t.support === category).length;
    const drafts = calls.filter(call => call.role === "experiment designer").length;
    byId("method-counts").textContent = drafts + " drafts. " + decisions.length +
      " reached model review and " + accepted +
      " were included. The designer and reviewer use the same local model with separate prompts.";
    byId("support-counts").textContent = judgments.length + " completed comparisons. " +
      count("single change") + " involved a single change, " + count("whole ad") + " compared complete variants, " +
      count("incomplete") + " had incomplete reporting and " + count("separate cohorts") + " required separate cohorts.";
    const metrics = [
      [rows.filter(passing).length + " / " + rows.length, "Local checks passed"],
      [rows.filter(groups["Held budget"]).length, "Cases with funds left"],
      [tests.filter(t => t.status === "analyzed").length, "Completed comparisons"],
      [tests.filter(t => t.status === "proposed").length, "Tests proposed"]
    ];
    for (const [value, title] of metrics) {
      const box = node("div", undefined, "stat");
      box.append(node("strong", value), node("span", title, "muted"));
      byId("overview-stats").append(box);
    }
    const prior = byId("filter").value;
    byId("filter").replaceChildren();
    for (const [key, predicate] of Object.entries(groups)) {
      const count = rows.filter(predicate).length;
      if (count) byId("filter").add(new Option(key + " (" + count + ")", key, false, prior === key));
    }
    byId("examples").hidden = byId("run").value !== "scored";
    filter();
    byId("inspector").hidden = false;
  } catch (error) {
    if (error.name === "AbortError") return;
    byId("summary").textContent = "Run unavailable. Generate it with code/main.py, then reload.";
  }
}

async function openMethods() {
  const panel = byId("reading");
  byId("methods").showModal();
  if (panel.childElementCount) return;
  const response = await fetch("/methods.md");
  for (const line of (await response.text()).split("\n").filter(Boolean)) {
    if (line.startsWith("# ")) continue;
    const link = line.match(/\[([^\]]+)\]\((https:\/\/[^)]+)\)/);
    const block = node(line.startsWith("## ") ? "h3" : "p",
      line.replace(/^## /, "").replaceAll("**", "").replace(link?.[0] || "", ""));
    if (link) {
      const a = node("a", link[1]);
      a.href = link[2];
      a.target = "_blank";
      a.rel = "noreferrer";
      block.append(a);
    }
    panel.append(block);
  }
}

for (const link of byId("examples").querySelectorAll("a")) {
  link.onclick = event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    const target = new URL(link.href).searchParams;
    byId("filter").selectedIndex = 0;
    selectedPanel = target.get("view");
    requestedCase = target.get("case");
    filter();
    byId("inspector").scrollIntoView({block: "start"});
  };
}
byId("prev").onclick = () => { byId("case").selectedIndex -= 1; render(); };
byId("next").onclick = () => { byId("case").selectedIndex += 1; render(); };
byId("filter").onchange = filter;
byId("case").onchange = render;
byId("run").onchange = load;
byId("refresh").onclick = load;
byId("methods-button").onclick = openMethods;
byId("close").onclick = () => byId("methods").close();
for (const button of byId("tabs").children) {
  button.onclick = () => { selectedPanel = button.dataset.panel; render(); };
}
load();
