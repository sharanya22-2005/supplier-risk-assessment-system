let authToken = localStorage.getItem("srm_token") || "";
let currentUser = JSON.parse(localStorage.getItem("srm_user") || "null");
let activeSupplierCode = null;

function showToast(msg, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = `fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl shadow-lg text-sm font-medium transition ${
    isError ? "bg-rose-600 text-white" : "bg-slate-900 text-white"
  }`;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 3200);
}

async function apiFetch(url, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
    ...(options.headers || {}),
  };
  const res = await fetch(url, { ...options, headers });
  if (res.status === 401) {
    handleLogout();
    throw new Error("Session expired. Please log in again.");
  }
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || "Request failed");
  }
  return data;
}

function fillDemoLogin(email, password) {
  document.getElementById("login-email").value = email;
  document.getElementById("login-password").value = password;
}

document.getElementById("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const errBox = document.getElementById("login-error");
  errBox.classList.add("hidden");

  try {
    const data = await apiFetch("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: document.getElementById("login-email").value,
        password: document.getElementById("login-password").value,
      }),
    });
    authToken = data.access_token;
    currentUser = data.user;
    localStorage.setItem("srm_token", authToken);
    localStorage.setItem("srm_user", JSON.stringify(currentUser));
    enterApp();
  } catch (err) {
    errBox.textContent = err.message;
    errBox.classList.remove("hidden");
  }
});

function handleLogout() {
  authToken = "";
  currentUser = null;
  localStorage.removeItem("srm_token");
  localStorage.removeItem("srm_user");
  document.getElementById("app-shell").classList.add("hidden");
  document.getElementById("login-screen").classList.remove("hidden");
}

function enterApp() {
  document.getElementById("login-screen").classList.add("hidden");
  document.getElementById("app-shell").classList.remove("hidden");
  document.getElementById("user-name-badge").textContent = currentUser.full_name;
  document.getElementById("user-role-badge").textContent = currentUser.role;

  const adminNav = document.getElementById("nav-admin");
  if (currentUser.role === "Admin") {
    adminNav.classList.remove("hidden");
  } else {
    adminNav.classList.add("hidden");
  }

  switchTab("dashboard");
}

function switchTab(tabName) {
  ["dashboard", "directory", "onboard", "admin"].forEach((t) => {
    document.getElementById(`tab-${t}`).classList.add("hidden");
    const btn = document.getElementById(`nav-${t}`);
    if (btn) {
      btn.classList.remove("bg-indigo-600", "text-white");
      btn.classList.add("text-slate-300");
    }
  });

  document.getElementById(`tab-${tabName}`).classList.remove("hidden");
  const activeBtn = document.getElementById(`nav-${tabName}`);
  if (activeBtn) {
    activeBtn.classList.add("bg-indigo-600", "text-white");
    activeBtn.classList.remove("text-slate-300");
  }

  if (tabName === "dashboard") loadDashboard();
  if (tabName === "directory") loadDirectory();
  if (tabName === "admin") loadAdminConsole();
}

function riskBadgeHTML(level, score) {
  const styles = {
    "Low Risk": "bg-emerald-100 text-emerald-800",
    "Medium Risk": "bg-amber-100 text-amber-800",
    "High Risk": "bg-rose-100 text-rose-800",
    "Not Assessed": "bg-slate-100 text-slate-600",
  };
  const label = score !== null && score !== undefined ? `${level} (${score})` : level;
  return `<span class="px-2.5 py-1 rounded-full text-xs font-bold ${styles[level] || styles["Not Assessed"]}">${label}</span>`;
}

function statusBadgeHTML(status) {
  const styles = {
    Approved: "bg-emerald-100 text-emerald-800",
    "Pending Review": "bg-indigo-100 text-indigo-800",
    Pending: "bg-slate-100 text-slate-700",
    "Docs Requested": "bg-amber-100 text-amber-800",
    Rejected: "bg-rose-100 text-rose-800",
  };
  return `<span class="px-2.5 py-1 rounded-full text-xs font-bold ${styles[status] || styles.Pending}">${status}</span>`;
}

async function loadDashboard() {
  try {
    const stats = await apiFetch("/api/suppliers/stats");
    document.getElementById("kpi-total").textContent = stats.total_suppliers;
    document.getElementById("kpi-approved").textContent = stats.approved_suppliers;
    document.getElementById("kpi-pending").textContent = stats.pending_suppliers;
    document.getElementById("kpi-high-risk").textContent = stats.high_risk_suppliers;

    const total = Math.max(stats.total_suppliers, 1);
    const bars = [
      { label: "Low Risk", count: stats.low_risk_suppliers, color: "bg-emerald-500" },
      { label: "Medium Risk", count: stats.medium_risk_suppliers, color: "bg-amber-500" },
      { label: "High Risk", count: stats.high_risk_suppliers, color: "bg-rose-500" },
    ];
    document.getElementById("risk-bars").innerHTML = bars
      .map((b) => {
        const pct = Math.round((b.count / total) * 100);
        return `
          <div>
            <div class="flex justify-between text-xs font-semibold mb-1">
              <span>${b.label}</span>
              <span>${b.count} suppliers (${pct}%)</span>
            </div>
            <div class="w-full bg-slate-100 rounded-full h-2.5">
              <div class="${b.color} h-2.5 rounded-full" style="width: ${pct}%"></div>
            </div>
          </div>`;
      })
      .join("");

    document.getElementById("category-cards").innerHTML = Object.entries(stats.by_category)
      .map(
        ([cat, info]) => `
        <div class="flex items-center justify-between p-3 bg-slate-50 rounded-lg border border-slate-100">
          <div>
            <div class="font-semibold text-sm text-slate-800">${cat}</div>
            <div class="text-xs text-slate-500">${info.approved} approved of ${info.total} total</div>
          </div>
          <span class="px-2.5 py-1 rounded-full text-xs font-bold bg-rose-100 text-rose-700">
            ${info.high_risk} High Risk
          </span>
        </div>`
      )
      .join("");

    const alertsEl = document.getElementById("alerts-list");
    if (stats.high_risk_alerts.length === 0) {
      alertsEl.innerHTML = `<div class="p-6 text-sm text-slate-500 text-center">No unresolved high-risk supplier alerts.</div>`;
    } else {
      alertsEl.innerHTML = stats.high_risk_alerts
        .map(
          (s) => `
          <div class="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50">
            <div>
              <div class="flex items-center space-x-2">
                <span class="font-bold text-sm text-slate-900">${s.name}</span>
                <span class="text-xs text-slate-400">${s.category}</span>
              </div>
              <p class="text-xs text-rose-700 mt-0.5">${s.risk_report.reasons[0] || ""}</p>
            </div>
            <div class="flex items-center space-x-2">
              ${riskBadgeHTML(s.risk_report.risk_level, s.risk_report.risk_score)}
              <button onclick="openReviewModal('${s.supplier_code}')"
                class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg">
                Inspect &amp; Decide
              </button>
            </div>
          </div>`
        )
        .join("");
    }
  } catch (err) {
    showToast(err.message, true);
  }
}

function quickFilterDirectory(risk, status) {
  document.getElementById("filter-search").value = "";
  document.getElementById("filter-category").value = "All";
  document.getElementById("filter-risk").value = risk;
  document.getElementById("filter-status").value = status;
  switchTab("directory");
}

function resetDirectoryFilters() {
  quickFilterDirectory("All", "All");
}

async function loadDirectory() {
  const params = new URLSearchParams({
    search: document.getElementById("filter-search").value,
    category: document.getElementById("filter-category").value,
    risk_level: document.getElementById("filter-risk").value,
    approval_status: document.getElementById("filter-status").value,
  });

  try {
    const data = await apiFetch(`/api/suppliers?${params.toString()}`);
    document.getElementById("directory-count").textContent = `Showing ${data.count} matching suppliers`;

    const tbody = document.getElementById("directory-tbody");
    if (data.items.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="p-8 text-center text-slate-500">No suppliers match your current filters.</td></tr>`;
      return;
    }

    tbody.innerHTML = data.items
      .map((s) => {
        const d = s.documents;
        const docsOk = d.gst_registered && d.business_license && d.mandatory_certifications;
        return `
          <tr class="hover:bg-slate-50 transition">
            <td class="px-4 py-3">
              <div class="font-semibold text-slate-900">${s.name}</div>
              <div class="text-xs text-slate-500">${s.supplier_code} &bull; ${s.registration_number}</div>
            </td>
            <td class="px-4 py-3">
              <div class="text-slate-800">${s.category}</div>
              <div class="text-xs text-slate-500">${s.location}</div>
            </td>
            <td class="px-4 py-3 text-xs">
              ${
                docsOk
                  ? `<span class="text-emerald-700 font-semibold">&#10003; Complete (3/3)</span>`
                  : `<span class="text-rose-600 font-semibold">&#9888; Incomplete Docs</span>`
              }
            </td>
            <td class="px-4 py-3">${riskBadgeHTML(s.risk_report.risk_level, s.risk_report.risk_score)}</td>
            <td class="px-4 py-3">${statusBadgeHTML(s.approval_status)}</td>
            <td class="px-4 py-3 text-right">
              <button onclick="openReviewModal('${s.supplier_code}')"
                class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg">
                Review
              </button>
            </td>
          </tr>`;
      })
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

document.getElementById("onboard-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    // 1. Register Supplier
    const created = await apiFetch("/api/suppliers", {
      method: "POST",
      body: JSON.stringify({
        name: document.getElementById("ob-name").value,
        registration_number: document.getElementById("ob-reg").value,
        category: document.getElementById("ob-category").value,
        location: document.getElementById("ob-location").value,
        contact_person: document.getElementById("ob-contact").value,
        contact_email: document.getElementById("ob-email").value,
        contact_phone: document.getElementById("ob-phone").value,
      }),
    });

    // 2. Save Document Verification
    await apiFetch(`/api/suppliers/${created.supplier_code}/documents`, {
      method: "PUT",
      body: JSON.stringify({
        gst_registered: document.getElementById("ob-gst").checked,
        gst_number: document.getElementById("ob-gst-num").value,
        business_license: document.getElementById("ob-license").checked,
        mandatory_certifications: document.getElementById("ob-certs").checked,
        certification_details: document.getElementById("ob-cert-details").value,
      }),
    });

    // 3. Submit Assessment & Trigger AI Risk Engine
    const assessed = await apiFetch(`/api/suppliers/${created.supplier_code}/assessment`, {
      method: "POST",
      body: JSON.stringify({
        delivery_capability_score: Number(document.getElementById("ob-deliv-cap").value),
        on_time_delivery_rate: Number(document.getElementById("ob-otd").value),
        quality_complaints_count: Number(document.getElementById("ob-complaints").value),
        quality_rating: Number(document.getElementById("ob-qual-rating").value),
        financial_stability_rating: document.getElementById("ob-finance").value,
        meets_minimum_compliance: document.getElementById("ob-min-comp").checked,
        assessor_notes: document.getElementById("ob-notes").value,
      }),
    });

    document.getElementById("onboard-form").reset();
    showToast(`Supplier ${assessed.supplier_code} assessed as ${assessed.risk_report.risk_level}!`);
    switchTab("directory");
    openReviewModal(assessed.supplier_code);
  } catch (err) {
    showToast(err.message, true);
  }
});

async function openReviewModal(supplierCode) {
  activeSupplierCode = supplierCode;
  try {
    const s = await apiFetch(`/api/suppliers/${supplierCode}`);
    document.getElementById("modal-sup-code").textContent = s.supplier_code;
    document.getElementById("modal-status-badge").outerHTML = `<span id="modal-status-badge">${statusBadgeHTML(s.approval_status)}</span>`;
    document.getElementById("modal-sup-name").textContent = s.name;
    document.getElementById("modal-sup-meta").textContent = `${s.category} • ${s.location} • Reg: ${s.registration_number} • Contact: ${s.contact_person} (${s.contact_email})`;

    const riskBox = document.getElementById("modal-risk-box");
    const lvl = s.risk_report.risk_level;
    riskBox.className = `p-4 rounded-xl border space-y-3 ${
      lvl === "High Risk"
        ? "bg-rose-50/70 border-rose-200 text-rose-950"
        : lvl === "Medium Risk"
        ? "bg-amber-50/70 border-amber-200 text-amber-950"
        : "bg-emerald-50/70 border-emerald-200 text-emerald-950"
    }`;

    document.getElementById("modal-risk-badge").outerHTML = `<span id="modal-risk-badge">${riskBadgeHTML(lvl, s.risk_report.risk_score)}</span>`;
    document.getElementById("modal-risk-reasons").innerHTML = s.risk_report.reasons.map((r) => `<li>${r}</li>`).join("");
    document.getElementById("modal-risk-factors").innerHTML = (s.risk_report.factor_breakdown || [])
      .map(
        (f) =>
          `<span class="px-2 py-0.5 rounded bg-white/80 border text-xs font-medium">${f.factor}: <strong>${f.impact}</strong></span>`
      )
      .join("");

    document.getElementById("m-doc-gst").checked = s.documents.gst_registered;
    document.getElementById("m-doc-lic").checked = s.documents.business_license;
    document.getElementById("m-doc-cert").checked = s.documents.mandatory_certifications;

    if (s.assessment) {
      document.getElementById("modal-metrics-summary").innerHTML = `
        <div>Delivery Capability: <strong>${s.assessment.delivery_capability_score}/10</strong> (${s.assessment.on_time_delivery_rate}% OTD)</div>
        <div>Quality Rating: <strong>${s.assessment.quality_rating}/10</strong> (${s.assessment.quality_complaints_count} complaints)</div>
        <div>Financial Stability: <strong>${s.assessment.financial_stability_rating}</strong></div>
        <div>Minimum Compliance: <strong>${s.assessment.meets_minimum_compliance ? "Passed" : "Failed"}</strong></div>
      `;
    } else {
      document.getElementById("modal-metrics-summary").innerHTML = `<div>No performance metrics submitted yet.</div>`;
    }

    const logsEl = document.getElementById("modal-audit-logs");
    if (!s.approval_logs || s.approval_logs.length === 0) {
      logsEl.innerHTML = `<div class="text-slate-400">No manager decisions logged yet.</div>`;
    } else {
      logsEl.innerHTML = s.approval_logs
        .map(
          (l) => `
          <div class="p-2.5 bg-slate-50 rounded border border-slate-100">
            <div class="font-semibold text-slate-800">${l.previous_status} &rarr; ${l.new_status} <span class="font-normal text-slate-400">by ${l.manager_id}</span></div>
            <div class="text-slate-600 mt-0.5">"${l.remarks}"</div>
          </div>`
        )
        .join("");
    }

    document.getElementById("review-modal").classList.remove("hidden");
  } catch (err) {
    showToast(err.message, true);
  }
}

function closeReviewModal() {
  document.getElementById("review-modal").classList.add("hidden");
  activeSupplierCode = null;
}

async function saveModalDocuments() {
  if (!activeSupplierCode) return;
  try {
    await apiFetch(`/api/suppliers/${activeSupplierCode}/documents`, {
      method: "PUT",
      body: JSON.stringify({
        gst_registered: document.getElementById("m-doc-gst").checked,
        business_license: document.getElementById("m-doc-lic").checked,
        mandatory_certifications: document.getElementById("m-doc-cert").checked,
      }),
    });
    showToast("Documents updated & AI risk score recalculated.");
    openReviewModal(activeSupplierCode);
    loadDirectory();
  } catch (err) {
    showToast(err.message, true);
  }
}

document.getElementById("modal-decision-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!activeSupplierCode) return;
  try {
    const decision = document.getElementById("m-decision-select").value;
    const remarks = document.getElementById("m-decision-remarks").value;
    await apiFetch(`/api/suppliers/${activeSupplierCode}/decision`, {
      method: "PATCH",
      body: JSON.stringify({ decision, remarks }),
    });
    document.getElementById("m-decision-remarks").value = "";
    showToast(`Supplier status updated to ${decision}.`);
    openReviewModal(activeSupplierCode);
    loadDirectory();
    loadDashboard();
  } catch (err) {
    showToast(err.message, true);
  }
});

async function loadAdminConsole() {
  try {
    const cfg = await apiFetch("/api/auth/risk-config");
    document.getElementById("cfg-med").value = cfg.medium_risk_threshold;
    document.getElementById("cfg-high").value = cfg.high_risk_threshold;

    const users = await apiFetch("/api/auth/users");
    document.getElementById("admin-users-list").innerHTML = users
      .map(
        (u) => `
        <div class="py-2.5 flex items-center justify-between">
          <div>
            <div class="font-semibold text-slate-800">${u.full_name}</div>
            <div class="text-xs text-slate-500">${u.email}</div>
          </div>
          <span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700">${u.role}</span>
        </div>`
      )
      .join("");
  } catch (err) {
    showToast(err.message, true);
  }
}

document.getElementById("risk-config-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await apiFetch("/api/auth/risk-config", {
      method: "PUT",
      body: JSON.stringify({
        medium_risk_threshold: Number(document.getElementById("cfg-med").value),
        high_risk_threshold: Number(document.getElementById("cfg-high").value),
      }),
    });
    showToast("AI risk scoring thresholds updated.");
  } catch (err) {
    showToast(err.message, true);
  }
});

// Auto-resume session if token exists
if (authToken && currentUser) {
  enterApp();
}
