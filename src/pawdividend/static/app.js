/* PawDividend Mobile-First PWA Frontend (Safe DOM textContent builders, no raw HTML injection) */

const STATIC_PREVIEW = Boolean(document.querySelector('meta[name="pawdividend-static-preview"]'));

const state = {
  userId: sessionStorage.getItem("paw-role") || "usr_donor_1",
  bootstrap: null,
  activeTab: "donor",
};

function fmtMoney(cents, currency) {
  const sign = cents < 0 ? "-" : "";
  const abs = Math.abs(Number(cents || 0));
  const prefix = currency === "USD" ? "US$ " : "RM ";
  return `${sign}${prefix}${(abs / 100).toFixed(2)}`;
}

function el(tag, className, textContent) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (textContent !== undefined && textContent !== null) {
    node.textContent = String(textContent);
  }
  return node;
}

function clear(node) {
  while (node.firstChild) node.removeChild(node.firstChild);
}

function showToast(message, isError = false) {
  const region = document.getElementById("toast-region");
  clear(region);
  const box = el("div", `toast-msg ${isError ? "toast-err" : ""}`, message);
  region.appendChild(box);
}

async function apiFetch(url, options = {}) {
  const headers = {
    "X-Demo-User-Id": state.userId,
    "X-Sandbox-Intent": "demo",
    ...(options.headers || {}),
  };
  if (options.body && typeof options.body === "string") {
    headers["Content-Type"] = "application/json";
  }
  const resp = await fetch(url, { ...options, headers });
  const text = await resp.text();
  let parsed = null;
  try {
    parsed = JSON.parse(text);
  } catch {
    parsed = text;
  }
  if (!resp.ok) {
    const detail = parsed && parsed.detail ? parsed.detail : `HTTP ${resp.status}`;
    const message = Array.isArray(detail) ? detail.map(item => `${item.loc.at(-1)}: ${item.msg}`).join(". ") : detail;
    const error = new Error(message);
    error.status = resp.status;
    if (resp.status === 401) {
      document.getElementById("btn-reopen-session").hidden = false;
    }
    throw error;
  }
  return parsed;
}

function switchTab(tabName) {
  state.activeTab = tabName;
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    const isMatch = btn.dataset.tab === tabName;
    btn.classList.toggle("active", isMatch);
    btn.setAttribute("aria-selected", isMatch ? "true" : "false");
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    const isMatch = panel.id === `panel-${tabName}`;
    panel.classList.toggle("active", isMatch);
    panel.hidden = !isMatch;
  });
  if (tabName === "research") {
    loadResearchDashboard();
  }
}

const roleForTab = {
  donor: "usr_donor_1", sponsor: "usr_sponsor_1",
  rescuer: "usr_rescuer_1", operator: "usr_operator_1",
};

async function useTab(tab) {
  const persona = roleForTab[tab];
  if (persona && (tab !== "donor" || !state.userId.startsWith("usr_donor_"))) {
    state.userId = persona;
    document.getElementById("role-select").value = persona;
    sessionStorage.setItem("paw-role", persona);
  }
  switchTab(tab);
  await refreshBootstrap();
}

let bootstrapVersion = 0;
async function refreshBootstrap() {
  const version = ++bootstrapVersion;
  const boot = await apiFetch("/api/bootstrap");
  if (version !== bootstrapVersion) return;
  state.bootstrap = boot;
  renderCampaignStrip();
  renderDonorNeeds();
  renderSelectOptions();
  renderSponsorCampaigns();
  renderOperatorPanels();
}

function availablePool(c) {
  return c.settled_budget_cents - c.matched_cents - c.reverted_grant_cents -
    c.unallocated_retained_cents - c.returned_to_sponsor_cents - c.suspended_pending_cents -
    c.reserved_match_cents - c.post_close_pending_cents;
}

function isOpen(c) {
  return c.status === "active" && Date.now() < Date.parse(c.expires_at);
}

function campaignStatusLabel(c) {
  if (isOpen(c)) return "active";
  if (c.status === "active") return "expired, awaiting review";
  return c.status.replaceAll("_", " ");
}

function renderCampaignStrip() {
  const strip = document.getElementById("active-campaigns-strip");
  clear(strip);
  const ordered = [...state.bootstrap.campaigns].sort((a, b) => Number(isOpen(b)) - Number(isOpen(a)));
  for (const c of ordered) {
    const rem = availablePool(c);
    const card = el("div", isOpen(c) ? "card campaign-card" : "card campaign-card is-closed");
    const status = c.status === "active" && !isOpen(c) ? "expired, awaiting review" : c.status.replaceAll("_", " ");
    card.appendChild(el("div", "badge-row")).appendChild(
      el("span", isOpen(c) ? "badge" : "badge badge-dark", `${status} (${c.currency})`)
    );
    card.appendChild(el("h4", "", c.title));
    card.appendChild(
      el(
        "p",
        "muted small",
        `Sponsor: ${c.sponsor_org_name} • Remaining 1:1 Pool: ${fmtMoney(rem, c.currency)} / ${fmtMoney(c.settled_budget_cents, c.currency)}`
      )
    );
    card.appendChild(
      el(
        "p",
        "muted small",
        `Max 1:1 match: ${fmtMoney(c.max_match_per_contrib_cents, c.currency)} per gift • Unspent funds roll to approved needs: ${c.auto_reversion_consent ? "Yes" : "No"}`
      )
    );
    strip.appendChild(card);
  }
}

function bestMatchFor(need) {
  let best = 0;
  for (const c of state.bootstrap.campaigns) {
    if (!isOpen(c) || c.currency !== need.currency) continue;
    best = Math.max(best, Math.min(c.max_match_per_contrib_cents, availablePool(c)));
  }
  return best;
}

function resetCheckoutPlacement() {
  const aside = document.getElementById("donor-checkout-aside");
  const home = window.__pawAsideHome;
  if (aside && home && aside.parentElement !== home.parent) {
    home.parent.insertBefore(aside, home.next);
    const closeBtn = document.getElementById("btn-checkout-close");
    if (closeBtn) closeBtn.hidden = true;
  }
}

function renderDonorNeeds() {
  resetCheckoutPlacement();
  const grid = document.getElementById("needs-grid");
  clear(grid);
  const approvedNeeds = state.bootstrap.needs.filter((n) => n.eligibility_status === "approved" && n.route_id)
    .sort((a, b) => b.welfare_need_score - a.welfare_need_score);
  if (!approvedNeeds.length) grid.appendChild(el("p", "muted", "There are no eligible funding needs yet."));

  for (const n of approvedNeeds) {
    const card = el("article", "card animal-card");
    const media = el("div", "portrait-wrap");
    const portraitFile = n.animal_image_filename || n.image_filename;
    if (portraitFile) {
      const img = document.createElement("img");
      img.src = `/static/demo_images/${encodeURIComponent(portraitFile)}`;
      img.alt = `AI-generated image of ${n.animal_name || n.title} — fictional demonstration profile`;
      img.loading = "lazy";
      media.appendChild(img);
      media.appendChild(el("span", "ai-tag", "AI-generated · fictional"));
    } else {
      media.appendChild(el("span", "portrait-placeholder", "Fictional profile · no illustration supplied — still ranked on documented care"));
    }
    card.appendChild(media);

    const body = el("div", "need-body");
    const tags = el("div", "need-tags");
    tags.appendChild(el("span", "tag", n.need_scope === "shared_shelter" ? "Shared shelter" : (n.animal_species || n.species || "Species not recorded")));
    tags.appendChild(el("span", "tag tag-urgent", `Urgency: ${n.urgency_tier.toUpperCase()}`));
    if (n.entity_type === "independent_rescuer") tags.appendChild(el("span", "tag", "Charity-administered rescuer"));
    body.appendChild(tags);

    body.appendChild(el("h3", "", n.animal_name ? `${n.animal_name} — ${n.title}` : n.title));
    body.appendChild(el("p", "org-line", `${n.org_name} (${n.state_region})`));
    body.appendChild(el("p", "welfare-line", "Ranked by documented care need"));

    const cur = n.currency;
    const pct = Math.min(100, Math.round((100 * n.funded_cents) / Math.max(1, n.target_cents)));
    const track = el("div", "progress-track");
    const fill = el("div", "progress-fill");
    fill.style.width = `${pct}%`;
    track.appendChild(fill);
    body.appendChild(track);
    const amounts = el("div", "need-amounts");
    amounts.appendChild(el("span", "", `${fmtMoney(n.funded_cents, cur)} of ${fmtMoney(n.target_cents, cur)} · ${pct}%`));
    amounts.appendChild(el("strong", "", n.remaining_cents > 0 ? `${fmtMoney(n.remaining_cents, cur)} left` : "Fully funded"));
    body.appendChild(amounts);
    const match = bestMatchFor(n);
    body.appendChild(el("p", match > 0 ? "match-avail" : "match-avail no-match",
      match > 0 ? `Sponsor match open: up to ${fmtMoney(match, cur)} per gift (1:1, simulated)` : "No sponsor match open right now — your gift is still recorded to this need"));

    const selectBtn = el("button", "btn btn-primary", n.remaining_cents > 0 ? "Support this need" : "Fully funded");
    selectBtn.type = "button";
    selectBtn.disabled = n.remaining_cents <= 0;
    selectBtn.addEventListener("click", () => {
      document.getElementById("donate-need-id").value = n.id;
      renderDonationCampaigns();
      document.getElementById("donate-amount").value = (Math.min(5000, n.remaining_cents) / 100).toFixed(2);
      updateGiftPreview();
      const aside = document.getElementById("donor-checkout-aside");
      if (window.matchMedia("(max-width: 860px)").matches) {
        // Mobile: open the checkout directly under the chosen animal card.
        card.insertAdjacentElement("afterend", aside);
        const closeBtn = document.getElementById("btn-checkout-close");
        if (closeBtn) closeBtn.hidden = false;
        aside.scrollIntoView({ behavior: "smooth", block: "start" });
      } else {
        aside.scrollIntoView({ behavior: "smooth" });
      }
    });
    body.appendChild(selectBtn);
    card.appendChild(body);
    grid.appendChild(card);
  }
}

function option(select, value, label) {
  const node = el("option", "", label);
  node.value = value;
  select.appendChild(node);
}

function restoreSelection(select, value) {
  if ([...select.options].some(o => o.value === value)) select.value = value;
}

function renderDonationCampaigns() {
  const need = selectedNeed();
  const select = document.getElementById("donate-campaign-id");
  const previous = select.value;
  clear(select);
  if (need) for (const c of state.bootstrap.campaigns.filter(c => c.currency === need.currency && isOpen(c))) {
    option(select, c.id, `${c.title} [${c.currency}]`);
  }
  restoreSelection(select, previous);
  updateGiftPreview();
}

function selectedNeed() {
  return state.bootstrap?.needs.find(n => n.id === document.getElementById("donate-need-id").value);
}

function minorUnits(value) {
  if (!/^\d+(\.\d{1,2})?$/.test(value)) return 0;
  const [major, fraction = ""] = value.split(".");
  return Number(major) * 100 + Number(fraction.padEnd(2, "0"));
}

function updateGiftPreview() {
  const need = selectedNeed();
  const campaign = state.bootstrap?.campaigns.find(c => c.id === document.getElementById("donate-campaign-id").value);
  const amount = minorUnits(document.getElementById("donate-amount").value);
  document.getElementById("donor-currency").textContent = need?.currency || "—";
  const preview = document.getElementById("gift-preview");
  const submit = document.getElementById("btn-submit-donation");
  if (!need || !campaign) {
    preview.textContent = "There is no open campaign in this need’s currency.";
    submit.disabled = true;
    return;
  }
  const states = JSON.parse(campaign.eligible_states_json);
  const categories = JSON.parse(campaign.eligible_categories_json);
  const inScope = [need.org_jurisdiction, "BOTH"].includes(campaign.jurisdiction_scope) &&
    (states.includes("ALL") || states.includes(need.state_region)) &&
    (categories.includes("ALL") || categories.includes(need.category));
  const match = inScope && isOpen(campaign)
    ? Math.max(0, Math.min(amount, availablePool(campaign), campaign.max_match_per_contrib_cents, need.remaining_cents - amount))
    : 0;
  const required = document.getElementById("donate-require-match").checked;
  const outcome = document.getElementById("donate-outcome").value;
  preview.textContent = outcome === "settled"
    ? `Personal gift ${fmtMoney(amount, need.currency)}. Estimated separate sponsor match ${fmtMoney(match, need.currency)}. Availability is checked when you submit.`
    : "This simulated payment will post no gift or match.";
  submit.disabled = submit.dataset.busy === "true" || !amount || amount > need.remaining_cents ||
    (outcome === "settled" && required && match === 0);
}

let plannerContextSignature = null;

function plannerCurrency() {
  return document.getElementById("need-currency")?.textContent === "USD" ? "USD" : "MYR";
}

function plannerInputValue(id) {
  const node = document.getElementById(id);
  return node ? node.value : "";
}

function plannerContext() {
  return JSON.stringify({
    species: plannerInputValue("plan-species"),
    age: plannerInputValue("plan-age"),
    intake: plannerInputValue("plan-intake"),
    condition: plannerInputValue("plan-condition"),
    mixed: plannerInputValue("plan-mixed"),
    neutered: plannerInputValue("plan-neutered"),
    daily: plannerInputValue("plan-daily-cost"),
    scenario: plannerInputValue("plan-scenario"),
    currency: plannerCurrency(),
    animal: plannerInputValue("need-animal"),
    org: plannerInputValue("need-org"),
  });
}

function markPlannerFresh() {
  plannerContextSignature = plannerContext();
  const note = document.getElementById("plan-stale-note");
  if (note) note.classList.add("hidden");
}

function invalidatePlannerIfChanged() {
  const box = document.getElementById("plan-output");
  if (!box || plannerContextSignature === null) return;
  if (plannerContext() !== plannerContextSignature) {
    plannerContextSignature = null;
    clear(box);
    box.classList.add("hidden");
    const note = document.getElementById("plan-stale-note");
    if (note) note.classList.remove("hidden");
  }
}

function plannerDailyCostCents() {
  const value = Number(plannerInputValue("plan-daily-cost"));
  if (!Number.isFinite(value) || value <= 0) return null;
  return Math.round(value * 100);
}

function updateManualBudget() {
  const formula = document.getElementById("plan-manual-formula");
  if (!formula) return;
  const currency = plannerCurrency();
  const cents = plannerDailyCostCents();
  const days = Number(plannerInputValue("plan-manual-days"));
  if (cents === null || !Number.isFinite(days) || days <= 0) {
    formula.textContent = "Enter a daily cost and a care period in days.";
    formula.dataset.targetCents = "";
    return;
  }
  const wholeDays = Math.round(days);
  const targetCents = wholeDays * cents;
  formula.textContent = `${wholeDays} days × ${fmtMoney(cents, currency)}/day = ${fmtMoney(targetCents, currency)}`;
  formula.dataset.targetCents = String(targetCents);
}

function renderNeedAnimals(selected) {
  const org = document.getElementById("need-org").value;
  const animal = document.getElementById("need-animal");
  const prior = selected || animal.value;
  const shared = document.getElementById("need-scope").value === "shared_shelter";
  clear(animal);
  for (const a of state.bootstrap.animals.filter(item => item.organization_id === org)) {
    option(animal, a.id, a.fictional_name);
  }
  restoreSelection(animal, prior);
  animal.disabled = shared;
  animal.required = !shared;
  const orgCurrency = state.bootstrap.organizations.find(o => o.id === org)?.currency;
  document.getElementById("need-currency").textContent = orgCurrency || "—";
  const planCurrencyLabel = document.getElementById("plan-currency");
  if (planCurrencyLabel) planCurrencyLabel.textContent = orgCurrency || "MYR";
  const linkedAnimal = state.bootstrap.animals.find(item => item.id === animal.value);
  const planSpecies = document.getElementById("plan-species");
  if (linkedAnimal && linkedAnimal.species && planSpecies) planSpecies.value = linkedAnimal.species;
  document.getElementById("btn-submit-need").disabled = !org || (!shared && !animal.value);
  invalidatePlannerIfChanged();
  updateManualBudget();
}

function renderSelectOptions() {
  const donateNeed = document.getElementById("donate-need-id");
  const prevNeed = donateNeed.value;
  clear(donateNeed);
  for (const n of state.bootstrap.needs.filter(n => n.route_id && n.eligibility_status === "approved" && n.remaining_cents > 0)) {
    option(donateNeed, n.id, `${n.animal_name || "Shared"}: ${n.title} (${fmtMoney(n.remaining_cents, n.currency)} left)`);
  }
  restoreSelection(donateNeed, prevNeed);
  renderDonationCampaigns();

  const user = state.bootstrap.active_user;
  const allowed = user?.role === "rescuer" ? JSON.parse(user.organization_ids_json) : [];
  for (const name of ["anm-org", "need-org"]) {
    const select = document.getElementById(name);
    const previous = select.value;
    clear(select);
    for (const o of state.bootstrap.organizations.filter(o => user?.role === "charity_operator" || allowed.includes(o.id))) {
      option(select, o.id, o.legal_name);
    }
    restoreSelection(select, previous);
  }
  renderNeedAnimals();
}

function renderSponsorCampaigns() {
  const box = document.getElementById("sponsor-campaigns-list");
  clear(box);
  for (const c of state.bootstrap.campaigns) {
    const card = el("div", "info-box");
    card.appendChild(el("strong", "", `${c.title} (${c.status})`));
    card.appendChild(
      el(
        "div",
        "small",
        `Committed: ${fmtMoney(c.committed_budget_cents, c.currency)} • Settled: ${fmtMoney(c.settled_budget_cents, c.currency)} • Matched: ${fmtMoney(c.matched_cents, c.currency)} • Reverted Grants: ${fmtMoney(c.reverted_grant_cents, c.currency)}`
      )
    );
    card.appendChild(
      el(
        "div",
        "muted small",
        `Unallocated Retained: ${fmtMoney(c.unallocated_retained_cents, c.currency)} • Held: ${fmtMoney(c.suspended_pending_cents, c.currency)} • Returned: ${fmtMoney(c.returned_to_sponsor_cents, c.currency)} • Operating Allowance: ${fmtMoney(c.admin_allowance_cents, c.currency)}`
      )
    );
    box.appendChild(card);
  }
}

function renderOperatorPanels() {
  const rec = state.bootstrap.reconciliation;
  const kpi = document.getElementById("reconcile-summary");
  clear(kpi);
  if (!rec) return;
  const statusCard = el("div", rec.reconciled_exact ? "kpi-card kpi-status" : "kpi-card kpi-status is-fail");
  statusCard.appendChild(el("div", "kpi-label", "Reconciliation"));
  statusCard.appendChild(el("div", "kpi-value", rec.reconciled_exact ? "PASS" : "FAIL"));
  kpi.appendChild(statusCard);
  for (const [currency, totals] of Object.entries(rec.by_currency).sort(([a], [b]) => a.localeCompare(b))) {
    const card = el("div", "kpi-card kpi-currency");
    const head = el("div", "kpi-currency-head");
    head.appendChild(el("span", "", currency));
    head.appendChild(el("span", "", "Ledger balances"));
    card.appendChild(head);
    const rows = el("div", "kpi-rows");
    const entries = [
      ["Restricted charitable balance", fmtMoney(totals.charitable_restricted_net_cents, currency)],
      ["Operating allowance (separate)", fmtMoney(totals.buckets.platform_operating.net_cents, currency)],
    ];
    for (const [label, value] of entries) {
      const row = el("div", "kpi-row");
      row.appendChild(el("span", "kpi-row-label", label));
      row.appendChild(el("span", "kpi-row-value", value));
      rows.appendChild(row);
    }
    card.appendChild(rows);
    kpi.appendChild(card);
  }
  const countCard = el("div", "kpi-card kpi-count");
  countCard.appendChild(el("div", "kpi-label", "Active needs approved"));
  countCard.appendChild(el("div", "kpi-value", String(state.bootstrap.needs.filter((n) => n.eligibility_status === "approved").length)));
  kpi.appendChild(countCard);

  const orgBox = document.getElementById("operator-orgs-list");
  clear(orgBox);
  for (const o of state.bootstrap.organizations) {
    const item = el("div", "info-box");
    item.appendChild(el("strong", "", o.legal_name));
    item.appendChild(el("div", "small muted", `${o.entity_type} • ${o.jurisdiction} • Status: ${o.verification_status} • Tax Receipts Locked: ${!o.official_tax_receipts_enabled}`));
    if (o.verification_status !== "verified") {
      const btn = el("button", "btn btn-secondary", "Verify Organization");
      btn.type = "button";
      btn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/operator/organizations/${o.id}/verify`, {
            method: "POST",
            body: JSON.stringify({ status: "verified", evidence_note: "Verified by operator in sandbox UI" }),
          });
          showToast(`Organization ${o.legal_name} verified.`);
          await refreshBootstrap();
        } catch (err) {
          showToast(err.message, true);
        }
      });
      item.appendChild(btn);
    }
    orgBox.appendChild(item);
  }

  const pendBox = document.getElementById("operator-pending-needs");
  clear(pendBox);
  const pending = state.bootstrap.needs.filter((n) => n.eligibility_status === "pending_review");
  if (pending.length === 0) {
    pendBox.appendChild(el("p", "muted small", "No pending funding needs awaiting review."));
  } else {
    for (const n of pending) {
      const item = el("div", "info-box");
      item.appendChild(el("strong", "", n.title));
      item.appendChild(el("div", "small muted", `${n.org_name} (${n.org_verification_status}) • Welfare Score ${(n.welfare_need_score * 100).toFixed(0)}%`));
      const row = el("div", "btn-row");
      const orgVerified = n.org_verification_status === "verified";
      const approveBtn = el("button", orgVerified ? "btn btn-primary" : "btn btn-secondary", orgVerified ? "Approve Need" : "Blocked: verify organisation first");
      approveBtn.type = "button";
      approveBtn.disabled = !orgVerified;
      if (!orgVerified) {
        item.appendChild(el("div", "small", "This organisation is not verified yet. Verify it in Organization Verification above before approving its needs."));
      }
      approveBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/operator/needs/${n.id}/review`, {
            method: "POST",
            body: JSON.stringify({ decision: "approved", note: "Approved in operator panel" }),
          });
          showToast(`Approved need: ${n.title}`);
          await refreshBootstrap();
        } catch (err) {
          showToast(err.message, true);
        }
      });
      row.appendChild(approveBtn);
      item.appendChild(row);
      pendBox.appendChild(item);
    }
  }

  const opCmps = document.getElementById("operator-campaigns-list");
  clear(opCmps);
  for (const c of state.bootstrap.campaigns) {
    const item = el("div", "info-box");
    item.appendChild(el("strong", "", `${c.title} — ${campaignStatusLabel(c)}`));
    const rem = availablePool(c);
    item.appendChild(el("div", "small muted", `Unused Pool: ${fmtMoney(rem, c.currency)} • Held: ${fmtMoney(c.suspended_pending_cents, c.currency)} • Consent: ${c.auto_reversion_consent ? "YES" : "NO"}`));
    if (["active", "draft_committed", "expired_pending_authorization", "expired_suspended_pending"].includes(c.status)) {
      const early = isOpen(c) || (c.status === "draft_committed" && Date.now() < Date.parse(c.expires_at));
      const settleBtn = el("button", "btn btn-secondary", early ? "Close matching early" : "Review settlement");
      settleBtn.type = "button";
      settleBtn.addEventListener("click", async () => {
        try {
          const reason = early ? window.prompt("Reason for closing this fictional matching window early") : null;
          if (early && (!reason || reason.trim().length < 3)) return;
          const authorize = Boolean(c.auto_reversion_consent) &&
            window.confirm("Authorize unused sponsor funds to go to approved needs in this campaign’s scope?");
          const res = await apiFetch(`/api/operator/campaigns/${c.id}/expire-settle`, {
            method: "POST",
            body: JSON.stringify({ grant_authorized: authorize, early_close_reason: reason }),
          });
          document.getElementById("operator-output-pre").textContent = JSON.stringify(res, null, 2);
          showToast(`Campaign status: ${res.campaign.status.replaceAll("_", " ")}.`);
          await refreshBootstrap();
        } catch (err) {
          showToast(err.message, true);
        }
      });
      item.appendChild(settleBtn);
    }
    opCmps.appendChild(item);
  }
}

async function loadResearchDashboard() {
  const budgetPct = Number(document.getElementById("res-budget").value) / 100.0;
  const lam = Number(document.getElementById("res-lambda").value);
  const regime = document.getElementById("res-regime").value;
  document.getElementById("res-budget-val").textContent = `${Math.round(budgetPct * 100)}%`;
  document.getElementById("res-lambda-val").textContent = lam.toFixed(2);

  try {
    const data = await apiFetch(
      `/api/research/allocation-compare?budget_pct=${budgetPct}&pareto_lambda=${lam}&cohort=${encodeURIComponent(regime)}`
    );
    const policies = data.comparison.policies;

    // Draw clean SVG bar comparison chart
    const svgBox = document.getElementById("research-svg-container");
    clear(svgBox);
    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 600 ${policies.length * 40 + 8}`);
    svg.setAttribute("width", "100%");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", "Synthetic adoption-risk and welfare coverage across allocation policies");

    policies.forEach((p, idx) => {
      const y = 16 + idx * 40;
      const lbl = document.createElementNS(svgNS, "text");
      lbl.setAttribute("x", "6");
      lbl.setAttribute("y", String(y + 15));
      lbl.setAttribute("font-size", "12");
      lbl.setAttribute("fill", "#16211e");
      lbl.textContent = p.policy;
      svg.appendChild(lbl);

      const barRisk = document.createElementNS(svgNS, "rect");
      barRisk.setAttribute("x", "160");
      barRisk.setAttribute("y", String(y));
      barRisk.setAttribute("width", String(Math.max(2, p.high_adoption_risk_coverage_pct * 3.8)));
      barRisk.setAttribute("height", "12");
      barRisk.setAttribute("fill", "#0e4d45");
      svg.appendChild(barRisk);

      const barWelf = document.createElementNS(svgNS, "rect");
      barWelf.setAttribute("x", "160");
      barWelf.setAttribute("y", String(y + 14));
      barWelf.setAttribute("width", String(Math.max(2, p.welfare_need_coverage_pct * 3.8)));
      barWelf.setAttribute("height", "12");
      barWelf.setAttribute("fill", "#d97706");
      svg.appendChild(barWelf);

      const valTxt = document.createElementNS(svgNS, "text");
      valTxt.setAttribute("x", "550");
      valTxt.setAttribute("y", String(y + 16));
      valTxt.setAttribute("font-size", "11");
      valTxt.setAttribute("fill", "#16211e");
      valTxt.textContent = `${p.high_adoption_risk_coverage_pct}%`;
      svg.appendChild(valTxt);
    });
    svgBox.appendChild(svg);

    const tbody = document.querySelector("#research-policy-table tbody");
    clear(tbody);
    for (const p of policies) {
      const tr = document.createElement("tr");
      tr.appendChild(el("td", "", p.policy));
      tr.appendChild(el("td", "", `${p.overall_funding_coverage_pct}%`));
      tr.appendChild(el("td", "", `${p.high_adoption_risk_coverage_pct}%`));
      tr.appendChild(el("td", "", `${p.welfare_need_coverage_pct}%`));
      tr.appendChild(el("td", "", String(p.rescuer_gini)));
      tr.appendChild(el("td", "", String(p.overspend_cents)));
      tbody.appendChild(tr);
    }

    const econBox = document.getElementById("economics-summary-box");
    clear(econBox);
    if (data.economics_and_benchmarks) {
      const local = data.economics_and_benchmarks.observed_local_workspace;
      const bCard = el("div", "info-box");
      bCard.appendChild(el("strong", "", "Local sandbox measurements"));
      bCard.appendChild(el("div", "small", `${local.sessions} isolated sessions. Median checkout ${local.median_gift_ms} ms on one test machine.`));
      econBox.appendChild(bCard);
      for (const tier of data.economics_and_benchmarks.estimated_economics) {
        const card = el("div", "info-box");
        card.appendChild(el("strong", "", `${tier.scenario} scenario at ${tier.mau.toLocaleString()} monthly users`));
        card.appendChild(el("div", "small", `Estimated monthly cost: US$ ${tier.standalone_total_estimated_usd.toFixed(2)} standalone, US$ ${tier.integrated_total_estimated_usd.toFixed(2)} integrated.`));
        card.appendChild(el("div", "muted small", `Hypothetical separate sponsor allowance: US$ ${tier.separate_sponsor_allowance_hypothetical_usd.toFixed(2)}.`));
        econBox.appendChild(card);
      }
    }
  } catch (err) {
    showToast(err.message, true);
  }
}

function setWorkspaceState(mode, message) {
  document.body.dataset.workspaceState = mode;
  const box = document.getElementById("workspace-state");
  const loading = document.getElementById("workspace-state-loading");
  const error = document.getElementById("workspace-error");
  if (mode === "loading") { box.hidden = false; loading.hidden = false; error.hidden = true; return; }
  if (mode === "ready") { loading.hidden = true; error.hidden = true; box.hidden = true; return; }
  box.hidden = false; loading.hidden = true; error.hidden = false;
  const preview = mode === "preview";
  document.getElementById("workspace-error-title").textContent = preview
    ? "This is a static design preview"
    : "The workspace could not open yet";
  document.getElementById("workspace-error-detail").textContent = message || "";
  document.getElementById("btn-retry-boot").hidden = preview;
  document.getElementById("btn-open-session-inline").hidden = preview;
}

async function bootWorkspace() {
  if (STATIC_PREVIEW) {
    document.getElementById("btn-reopen-session").hidden = true;
    setWorkspaceState("preview",
      "You are looking at the static build of the interface, so no sandbox workspace is attached. " +
      "Open https://pawdividend.elasticbanana.com/ to use the working simulated sandbox, or run " +
      "scripts/run_pawdividend_app.py locally.");
    return;
  }
  setWorkspaceState("loading");
  try {
    await apiFetch("/api/session", { method: "POST" });
    await refreshBootstrap();
    setWorkspaceState("ready");
  } catch (err) {
    setWorkspaceState("error",
      (err.message || "The sandbox server did not respond.") +
      " Check your connection and press Try again. If your session expired, open a new sandbox session.");
    document.getElementById("btn-reopen-session").hidden = false;
    showToast(err.message || "Workspace unavailable", true);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if ("serviceWorker" in navigator && !STATIC_PREVIEW) {
    const hadController = Boolean(navigator.serviceWorker.controller);
    let reloadedForServiceWorker = false;
    if (hadController) {
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        if (reloadedForServiceWorker) return;
        reloadedForServiceWorker = true;
        window.location.reload();
      });
    }
    navigator.serviceWorker.register("/sw.js", { updateViaCache: "none" })
      .then((registration) => registration.update().catch(() => {}))
      .catch(() => {});
  }

  document.getElementById("role-select").addEventListener("change", async (e) => {
    state.userId = e.target.value;
    sessionStorage.setItem("paw-role", state.userId);
    const tab = state.userId.startsWith("usr_donor_") ? "donor" :
      Object.keys(roleForTab).find(key => roleForTab[key] === state.userId);
    try {
      if (tab) switchTab(tab);
      await refreshBootstrap();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("donate-need-id").addEventListener("change", renderDonationCampaigns);
  ["donate-campaign-id", "donate-outcome", "donate-require-match"].forEach(id =>
    document.getElementById(id).addEventListener("change", updateGiftPreview));
  document.getElementById("donate-amount").addEventListener("input", updateGiftPreview);
  ["need-org", "need-scope"].forEach(id =>
    document.getElementById(id).addEventListener("change", () => renderNeedAnimals()));
  document.getElementById("need-animal").addEventListener("change", () => {
    const chosen = (state.bootstrap?.animals || []).find(item => item.id === document.getElementById("need-animal").value);
    const planSpecies = document.getElementById("plan-species");
    if (chosen && chosen.species && planSpecies) planSpecies.value = chosen.species;
    invalidatePlannerIfChanged();
  });
  ["plan-species", "plan-age", "plan-intake", "plan-condition", "plan-mixed",
   "plan-neutered", "plan-daily-cost", "plan-scenario"].forEach(id => {
    const node = document.getElementById(id);
    if (!node) return;
    node.addEventListener("input", () => { invalidatePlannerIfChanged(); updateManualBudget(); });
    node.addEventListener("change", () => { invalidatePlannerIfChanged(); updateManualBudget(); });
  });
  document.getElementById("plan-manual-days").addEventListener("input", updateManualBudget);
  document.getElementById("btn-plan-manual-apply").addEventListener("click", () => {
    updateManualBudget();
    const formula = document.getElementById("plan-manual-formula");
    const cents = Number(formula?.dataset.targetCents || 0);
    if (!cents) { showToast("Enter a daily cost and a care period in days first.", true); return; }
    document.getElementById("need-target").value = String(cents);
    showToast(`Target set to ${fmtMoney(cents, plannerCurrency())} (manual budget: care days × your daily cost).`);
  });
  updateManualBudget();
  document.getElementById("btn-reopen-session").addEventListener("click", async () => {
    try {
      await apiFetch("/api/session", { method: "POST" });
      sessionStorage.removeItem("paw-pending-gift");
      await refreshBootstrap();
      document.getElementById("btn-reopen-session").hidden = true;
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.querySelectorAll(".tab-btn").forEach((btn, idx, list) => {
    btn.addEventListener("click", () => useTab(btn.dataset.tab).catch(err => showToast(err.message, true)));
    btn.addEventListener("keydown", (ev) => {
      if (ev.key === "ArrowRight") {
        const next = list[(idx + 1) % list.length];
        next.focus();
        useTab(next.dataset.tab).catch(err => showToast(err.message, true));
      } else if (ev.key === "ArrowLeft") {
        const prev = list[(idx - 1 + list.length) % list.length];
        prev.focus();
        useTab(prev.dataset.tab).catch(err => showToast(err.message, true));
      }
    });
  });

  document.getElementById("donate-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = document.getElementById("btn-submit-donation");
    if (button.disabled) return;
    button.dataset.busy = "true";
    button.disabled = true;
    try {
      const details = {
        campaign_id: document.getElementById("donate-campaign-id").value,
        need_id: selectedNeed().id,
        currency: selectedNeed().currency,
        donor_amount_cents: minorUnits(document.getElementById("donate-amount").value),
        payment_outcome: document.getElementById("donate-outcome").value,
        require_match: document.getElementById("donate-require-match").checked,
      };
      const intent = JSON.stringify([state.userId, details]);
      const pending = JSON.parse(sessionStorage.getItem("paw-pending-gift") || "null");
      details.idempotency_key = pending?.intent === intent ? pending.key : crypto.randomUUID();
      sessionStorage.setItem("paw-pending-gift", JSON.stringify({intent, key: details.idempotency_key}));
      const res = await apiFetch("/api/donor/contribute", {
        method: "POST", body: JSON.stringify(details),
      });
      sessionStorage.removeItem("paw-pending-gift");
      const rBox = document.getElementById("receipt-output");
      rBox.classList.remove("hidden");
      clear(rBox);
      if (res.receipt) {
        rBox.appendChild(el("strong", "", res.receipt.watermark));
        rBox.appendChild(el("div", "small", `Receipt ID: ${res.receipt.id} (${res.receipt.jurisdiction} Template)`));
        rBox.appendChild(el("div", "small", `Personal Gift (Donor Receipt Total): ${fmtMoney(res.receipt.donor_gift_cents, res.receipt.currency)}`));
        rBox.appendChild(el("div", "muted small", `Sponsor Matched Separately (NOT included in donor gift): ${fmtMoney(res.receipt.sponsor_match_info_cents, res.receipt.currency)}`));
      } else {
        rBox.appendChild(el("strong", "", `No Receipt Issued — Gateway State: ${res.contribution.payment_state}`));
      }
      showToast(`Transaction state: ${res.contribution.payment_state}`);
      await refreshBootstrap();
    } catch (err) {
      showToast(err.message, true);
    } finally {
      delete button.dataset.busy;
      updateGiftPreview();
    }
  });

  document.getElementById("btn-annual-stmt").addEventListener("click", async () => {
    try {
      const yr = new Date().getUTCFullYear();
      const stmt = await apiFetch(`/api/donor/annual-statement/${yr}`);
      const box = document.getElementById("annual-stmt-output");
      box.classList.remove("hidden");
      clear(box);
      box.appendChild(el("strong", "", stmt.watermark));
      box.appendChild(el("div", "small", `Statement ${stmt.statement_id} • Receipts: ${stmt.receipt_count}`));
      for (const [currency, amount] of Object.entries(stmt.net_personal_gifts_cents)) {
        box.appendChild(el("div", "small", `Personal gifts (${currency}): ${fmtMoney(amount, currency)}`));
      }
      box.appendChild(el("div", "muted small", `Sponsor Match Context (Excluded): ${JSON.stringify(stmt.sponsor_matched_informational_only_cents)}`));
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-preview-campaign").addEventListener("click", async () => {
    try {
      const res = await apiFetch("/api/sponsor/preview", {
        method: "POST",
        body: JSON.stringify({
          committed_budget_cents: Number(document.getElementById("sp-budget").value),
          admin_allowance_cents: Number(document.getElementById("sp-admin").value),
          auto_reversion_consent: document.getElementById("sp-consent").checked,
          currency: document.getElementById("sp-currency").value,
        }),
      });
      const box = document.getElementById("sponsor-preview-box");
      clear(box);
      const sc = res.scenarios_comparison;
      box.appendChild(el("div", "small", `Direct Grant Counterfactual: ${fmtMoney(sc.unconditional_direct_grant_cents, res.currency)} reaches rescues directly.`));
      box.appendChild(el("div", "small", `50% Claimed Match + Automatic Reversion: ${fmtMoney(sc.matched_1to1_if_50pct_claimed_with_reversion.total_reaching_verified_needs_cents, res.currency)} (Consent: ${sc.matched_1to1_if_50pct_claimed_with_reversion.enabled ? "ON" : "OFF"}).`));
      box.appendChild(el("div", "muted small", res.evidence_disclaimer));
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("sponsor-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const states = document.getElementById("sp-states").value.split(",").map((s) => s.trim()).filter(Boolean);
      const res = await apiFetch("/api/sponsor/campaigns", {
        method: "POST",
        body: JSON.stringify({
          sponsor_org_name: document.getElementById("sp-org").value,
          title: document.getElementById("sp-title").value,
          currency: document.getElementById("sp-currency").value,
          jurisdiction_scope: document.getElementById("sp-jurisdiction").value,
          eligible_states: states.length ? states : ["ALL"],
          eligible_categories: ["ALL"],
          max_match_per_contrib_cents: Number(document.getElementById("sp-cap").value),
          committed_budget_cents: Number(document.getElementById("sp-budget").value),
          admin_allowance_cents: Number(document.getElementById("sp-admin").value),
          auto_reversion_consent: document.getElementById("sp-consent").checked,
          settle_immediately: true,
          duration_days: Number(document.getElementById("sp-duration").value),
        }),
      });
      showToast(`Activated simulated campaign: ${res.campaign.title}`);
      await refreshBootstrap();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("animal-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const ageRaw = document.getElementById("anm-age").value;
      const res = await apiFetch("/api/rescuer/animals", {
        method: "POST",
        body: JSON.stringify({
          organization_id: document.getElementById("anm-org").value,
          fictional_name: document.getElementById("anm-name").value,
          species: document.getElementById("anm-species").value || null,
          age_months: ageRaw === "" ? null : Number(ageRaw),
          is_mixed_breed: null,
          is_stray_intake: null,
          sterilized_or_vaccinated: true,
          state_region: document.getElementById("anm-state").value,
          bio_summary: document.getElementById("anm-bio").value,
          image_filename: document.getElementById("anm-img").value || null,
        }),
      });
      const box = document.getElementById("rescuer-intel-preview");
      box.classList.remove("hidden");
      clear(box);
      box.appendChild(el("strong", "", `Profile saved: ${res.animal.fictional_name}`));
      box.appendChild(el("div", "small", "Next: add the funding need in section 2. Needs stay hidden from donors until a charity operator approves them."));
      const care = (res.animal.intelligence && res.animal.intelligence.documented_welfare_need) || {};
      if (typeof care.documented_welfare_need_score === "number") {
        box.appendChild(el("div", "small", `Documented-care rules signal: ${Math.round(care.documented_welfare_need_score * 100)}% of a fully documented need, based on the intake data supplied. Human review still required.`));
      }
      const adv = res.advisory_comparator || {};
      if (adv.advisory_available) {
        const adoptionProb = adv.adopted_within_30d_probability !== undefined
          ? Number(adv.adopted_within_30d_probability)
          : 1 - Number(adv.comparator_probability || 0);
        const pct = Math.round(adoptionProb * 100);
        box.appendChild(el("div", "small", `Advisory comparator (Austin, TX comparison data): ${adv.band_label} — about ${pct}% adopted within 30 days. Research comparison only: it never sets eligibility, priority or funding.`));
      } else {
        box.appendChild(el("div", "small", "Advisory comparator: abstained for these inputs, so documented-care rules are used instead."));
      }
      box.appendChild(el("div", "small muted", `Reference: ${res.animal.id}`));
      showToast(`Created fictional profile: ${res.animal.fictional_name}`);
      await refreshBootstrap();
      document.getElementById("need-org").value = res.animal.organization_id;
      document.getElementById("need-scope").value = "animal_specific";
      renderNeedAnimals(res.animal.id);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("need-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/api/rescuer/needs", {
        method: "POST",
        body: JSON.stringify({
          animal_id: document.getElementById("need-scope").value === "animal_specific"
            ? document.getElementById("need-animal").value : null,
          organization_id: document.getElementById("need-org").value,
          need_scope: document.getElementById("need-scope").value,
          category: document.getElementById("need-cat").value,
          title: document.getElementById("need-title").value,
          target_cents: Number(document.getElementById("need-target").value),
          currency: document.getElementById("need-currency").textContent,
          urgency_tier: document.getElementById("need-urg").value,
          has_supporting_doc: Boolean(document.getElementById("need-doc").value.trim()),
          supporting_doc_ref: document.getElementById("need-doc").value.trim(),
        }),
      });
      showToast(`Submitted need (${res.need.eligibility_status}) — awaiting human review.`);
      await refreshBootstrap();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-plan-runway").addEventListener("click", async () => {
    try {
      const dailyCostCents = plannerDailyCostCents();
      if (dailyCostCents === null) {
        showToast("Enter your daily care cost in normal currency units (for example 25.00).", true);
        return;
      }
      const ageRaw = plannerInputValue("plan-age");
      const manualRaw = plannerInputValue("plan-manual-days");
      const res = await apiFetch("/api/research/care-runway", {
        method: "POST",
        body: JSON.stringify({
          species: plannerInputValue("plan-species"),
          age_months: ageRaw === "" ? null : Number(ageRaw),
          is_mixed_breed: plannerInputValue("plan-mixed") === "" ? null : plannerInputValue("plan-mixed") === "true",
          is_neutered: plannerInputValue("plan-neutered") === "" ? null : plannerInputValue("plan-neutered") === "true",
          intake_type: plannerInputValue("plan-intake") || null,
          intake_condition: plannerInputValue("plan-condition") || null,
          daily_cost_cents: dailyCostCents,
          currency: plannerCurrency(),
          scenario: plannerInputValue("plan-scenario"),
          manual_care_days: manualRaw === "" ? null : Number(manualRaw),
        }),
      });
      const box = document.getElementById("plan-output");
      box.classList.remove("hidden");
      clear(box);
      if (!res.planning_available) {
        box.appendChild(el("div", "small muted", res.fallback || "Planning estimate unavailable."));
        return;
      }
      markPlannerFresh();
      const currency = res.currency;
      const pct = (value) => `${Math.round(Number(value || 0) * 100)}%`;
      const completenessLabel = {
        complete: "Complete inputs",
        partial: "Partial inputs — sensitivity to missing inputs checked",
        low_information: "Low-information profile — no model-generated target",
      }[res.input_completeness] || res.input_completeness;
      box.appendChild(el("strong", "", `Planning estimate — ${completenessLabel}`));
      box.appendChild(el("div", "small", `You supplied daily care cost: ${fmtMoney(res.daily_cost_cents, currency)}/day (operator-supplied, not a model estimate).`));
      const quantiles = res.quantiles || {};
      const qText = (label, key) => {
        const item = quantiles[key] || {};
        return item.reached_within_horizon ? `${label} ${item.days} days` : `${label} not reached within 84 days`;
      };
      box.appendChild(el("div", "small", `Model estimate (days from intake, restricted to the ${res.expected_days_horizon_days || 84}-day horizon): expected ${res.expected_days} days in care • ${qText("median", "p50")} • ${qText("80th percentile", "p80")} • ${qText("90th percentile", "p90")}. Quantile days are upper weekly boundaries.`));
      box.appendChild(el("div", "small", `Adoption by 28 days: ~${pct(res.adoption_by_day.day_28)} • by 84 days: ~${pct(res.adoption_by_day.day_84)} • Any other exit by 84 days: ~${pct(res.other_exit_by_84)}.`));
      if (res.target_decision === "recommended" && res.suggested_target_cents !== null && res.suggested_target_cents !== undefined) {
        box.appendChild(el("div", "small", `Suggested target = ${res.suggested_days} days × ${fmtMoney(res.daily_cost_cents, currency)}/day = ${fmtMoney(res.suggested_target_cents, currency)} (${res.scenario_label}).`));
        box.appendChild(el("div", "small", `Typical buffer (80th pct): ${fmtMoney(res.typical_target_cents, currency)} • Conservative buffer (90th pct): ${fmtMoney(res.conservative_target_cents, currency)} • Expected cost (expected days × your daily cost): ${fmtMoney(res.expected_cost_cents, currency)}.`));
        const apply = el("button", "btn btn-secondary", `Use suggested target (${fmtMoney(res.suggested_target_cents, currency)})`);
        apply.type = "button";
        apply.addEventListener("click", () => {
          document.getElementById("need-target").value = String(res.suggested_target_cents);
          showToast(`Target set to ${fmtMoney(res.suggested_target_cents, currency)} (operator-editable planning suggestion).`);
        });
        box.appendChild(apply);
      } else {
        box.appendChild(el("div", "small", `No model-generated target recommended — ${res.abstention_reason || "manual target selection required."}`));
      }
      if (res.sensitivity) {
        const sense = res.sensitivity;
        const parts = [];
        if (sense.typical_target_cents && sense.typical_target_cents.min !== null) {
          parts.push(`typical ${fmtMoney(sense.typical_target_cents.min, currency)} to ${fmtMoney(sense.typical_target_cents.max, currency)}`);
        }
        if (sense.conservative_target_cents && sense.conservative_target_cents.min !== null) {
          parts.push(`conservative ${fmtMoney(sense.conservative_target_cents.min, currency)} to ${fmtMoney(sense.conservative_target_cents.max, currency)}`);
        }
        box.appendChild(el("div", "small", `Sensitivity to missing inputs (${sense.missing_inputs.join(", ")}): ${parts.join("; ") || "an alternative quantile is not reached within 84 days"} — ${sense.material ? "material, so manual target selection is required." : "not material."}`));
      }
      if (res.input_quality_note) box.appendChild(el("div", "small muted", res.input_quality_note));
      box.appendChild(el("div", "small muted", "Manual budgeting alternative: choose care days × your daily cost in the panel below — no model estimate is used."));
      box.appendChild(el("div", "small muted", "A shelter exit (especially a transfer) does not necessarily end all care obligations. The model estimates duration from intake, not remaining care time for an animal already in care. A quantile not reached within 84 days is not an exit at day 84."));
      box.appendChild(el("div", "small muted", "Planning estimate from US public shelter data (Austin, Long Beach, Louisville) — not a Malaysian prediction and not a guarantee of fundraising coverage. It never sets eligibility, priority or funding. Edit the target freely."));
      updateManualBudget();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-export-csv").addEventListener("click", async () => {
    try {
      const csvText = await apiFetch("/api/operator/export/csv");
      document.getElementById("operator-output-pre").textContent = csvText;
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-privacy-export").addEventListener("click", async () => {
    try {
      const data = await apiFetch("/api/privacy/export");
      document.getElementById("operator-output-pre").textContent = JSON.stringify(data, null, 2);
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-privacy-erase").addEventListener("click", async () => {
    try {
      const data = await apiFetch("/api/privacy/erase", { method: "POST" });
      document.getElementById("operator-output-pre").textContent = JSON.stringify(data, null, 2);
      showToast("User metadata anonymized while preserving financial reconciliation ledger.");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.getElementById("btn-reset-demo").addEventListener("click", async () => {
    if (!window.confirm("Reset this workspace and discard its fictional changes?")) return;
    try {
      const res = await apiFetch("/api/admin/reset-demo", { method: "POST" });
      document.getElementById("operator-output-pre").textContent = JSON.stringify(res, null, 2);
      showToast("Deterministic synthetic database reset complete.");
      await refreshBootstrap();
    } catch (err) {
      showToast(err.message, true);
    }
  });

  ["res-budget", "res-lambda", "res-regime"].forEach((id) => {
    document.getElementById(id).addEventListener("input", loadResearchDashboard);
    document.getElementById(id).addEventListener("change", loadResearchDashboard);
  });

  document.getElementById("role-select").value = state.userId;
  const initialTab = Object.keys(roleForTab).find(tab => roleForTab[tab] === state.userId) || "donor";
  switchTab(initialTab);

  const asideNode = document.getElementById("donor-checkout-aside");
  window.__pawAsideHome = { parent: asideNode.parentElement, next: asideNode.nextElementSibling };
  document.getElementById("btn-checkout-close").addEventListener("click", () => {
    resetCheckoutPlacement();
    asideNode.scrollIntoView({ behavior: "smooth", block: "center" });
  });

  const exploreLink = document.getElementById("btn-explore-needs");
  if (exploreLink) exploreLink.addEventListener("click", (ev) => {
    ev.preventDefault();
    document.getElementById("needs-grid").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  document.getElementById("btn-retry-boot").addEventListener("click", () => bootWorkspace());
  document.getElementById("btn-open-session-inline").addEventListener("click", async () => {
    try {
      await apiFetch("/api/session", { method: "POST" });
      await bootWorkspace();
    } catch (err) {
      setWorkspaceState("error", err.message);
    }
  });
  bootWorkspace();
});
