/* IA Segura · Tabbed Workspace Controller (CSP script-src 'self' compliant) */

const state = {
  bootstrap: { metrics: [], algorithms: [], residuals: {}, learning_curve: {}, final_test: {} },
  ui: {},
  auth: { authenticated: false, roles: [] },
  datasets: [],
  jobs: [],
  models: [],
  lastBatchPredictions: [],
  paramValues: {},
  activeTab: "data",
  activeSubTab: "compare",
};

function readBootstrap() {
  const root = document.getElementById("app-root");
  if (!root || !root.dataset.bootstrap) return;
  try {
    state.bootstrap = JSON.parse(root.dataset.bootstrap);
    state.ui = JSON.parse(root.dataset.uiCopy || "{}");
  } catch (err) {
    console.error("Error parsing UI bootstrap payload", err);
  }
}

function uiText(key) {
  return state.ui[key] || key;
}

function formatUiText(key, values) {
  return Object.entries(values).reduce(
    (message, [name, value]) => message.replaceAll(`{${name}}`, String(value)),
    uiText(key)
  );
}

async function getCsrfToken() {
  const response = await fetch("/auth/csrf", { credentials: "same-origin" });
  if (!response.ok) {
    throw new Error("No se pudo crear el token CSRF.");
  }
  const body = await response.json();
  return body.csrf_token;
}

function setOutput(el, text, kind = "neutral") {
  if (!el) return;
  el.textContent = text;
  el.classList.remove("is-error", "is-success");
  if (kind === "error") el.classList.add("is-error");
  if (kind === "success") el.classList.add("is-success");
}

function fmtNum(val, digits = 2) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return uiText("not_available");
  return Number(val).toFixed(digits);
}

function fmtSigned(val, digits = 2) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return uiText("not_available");
  const num = Number(val);
  return `${num >= 0 ? "+" : ""}${num.toFixed(digits)}`;
}

/* ---------------- Tabbed Navigation (Main Tabs & Sub-tabs) ---------------- */

function activateTab(tabId, updateHash = true) {
  const tabs = Array.from(document.querySelectorAll(".main-tab"));
  const panels = Array.from(document.querySelectorAll(".tab-panel"));
  if (!tabs.some((t) => t.dataset.tab === tabId)) tabId = "data";

  state.activeTab = tabId;
  tabs.forEach((btn) => {
    const active = btn.dataset.tab === tabId;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
    btn.tabIndex = active ? 0 : -1;
  });
  panels.forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.tabPanel !== tabId);
  });

  if (updateHash) {
    window.history.replaceState(null, "", `#tab-${tabId}`);
  }

  // Redraw visible charts so Canvas gets true clientWidth after unhiding
  if (tabId === "metrics") {
    redrawActiveMetricsSubpanel();
  }
}

function activateSubTab(subTabId) {
  const tabs = Array.from(document.querySelectorAll(".sub-tab"));
  const panels = Array.from(document.querySelectorAll(".sub-panel"));
  if (!tabs.some((t) => t.dataset.subtab === subTabId)) subTabId = "compare";

  state.activeSubTab = subTabId;
  tabs.forEach((btn) => {
    const active = btn.dataset.subtab === subTabId;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  });
  panels.forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.subpanel !== subTabId);
  });

  redrawActiveMetricsSubpanel();
}

function redrawActiveMetricsSubpanel() {
  if (state.activeTab !== "metrics") return;
  requestAnimationFrame(() => {
    if (state.activeSubTab === "compare") {
      renderMetricsView();
    } else if (state.activeSubTab === "residuals") {
      renderDiagnostics(document.getElementById("diagnostics-source")?.value || "reference");
    } else if (state.activeSubTab === "final") {
      drawLearningCurve("chart-learning-curve", state.bootstrap.learning_curve || {});
    }
  });
}

function setupTabs() {
  const mainTabs = Array.from(document.querySelectorAll(".main-tab"));
  mainTabs.forEach((btn, idx) => {
    btn.addEventListener("click", () => activateTab(btn.dataset.tab));
    btn.addEventListener("keydown", (event) => {
      let nextIdx = null;
      if (event.key === "ArrowRight") nextIdx = (idx + 1) % mainTabs.length;
      if (event.key === "ArrowLeft") nextIdx = (idx - 1 + mainTabs.length) % mainTabs.length;
      if (event.key === "Home") nextIdx = 0;
      if (event.key === "End") nextIdx = mainTabs.length - 1;
      if (nextIdx !== null) {
        event.preventDefault();
        mainTabs[nextIdx].focus();
        activateTab(mainTabs[nextIdx].dataset.tab);
      }
    });
  });

  document.querySelectorAll(".sub-tab").forEach((btn) => {
    btn.addEventListener("click", () => activateSubTab(btn.dataset.subtab));
  });

  const hash = window.location.hash;
  if (hash.startsWith("#tab-")) {
    activateTab(hash.replace("#tab-", ""), false);
  }
}

function setupDisplayPreferences() {
  const root = document.documentElement;
  const themeSelect = document.getElementById("theme-mode");
  const colorSelect = document.getElementById("color-mode");
  const media = window.matchMedia("(prefers-color-scheme: dark)");
  let themeMode = "system";

  try {
    themeMode = localStorage.getItem("ia-segura-theme") || "system";
  } catch (error) {
    console.warn("No se pudo leer la preferencia de tema", error);
  }
  if (!["system", "light", "dark"].includes(themeMode)) themeMode = "system";

  const applyTheme = () => {
    root.dataset.theme = themeMode === "system" ? (media.matches ? "dark" : "light") : themeMode;
  };
  const applyColorMode = (mode) => {
    if (mode === "safe") root.dataset.colorVision = "safe";
    else delete root.dataset.colorVision;
  };

  if (themeSelect) {
    themeSelect.value = themeMode;
    themeSelect.addEventListener("change", () => {
      themeMode = themeSelect.value;
      applyTheme();
      try {
        localStorage.setItem("ia-segura-theme", themeMode);
      } catch (error) {
        console.warn("No se pudo guardar la preferencia de tema", error);
      }
      redrawActiveMetricsSubpanel();
    });
  }
  media.addEventListener("change", () => {
    if (themeMode === "system") {
      applyTheme();
      redrawActiveMetricsSubpanel();
    }
  });
  applyTheme();

  let colorMode = "standard";
  try {
    colorMode = localStorage.getItem("ia-segura-color-mode") || "standard";
  } catch (error) {
    console.warn("No se pudo leer la preferencia de colores", error);
  }
  if (!["standard", "safe"].includes(colorMode)) colorMode = "standard";
  if (colorSelect) {
    colorSelect.value = colorMode;
    colorSelect.addEventListener("change", () => {
      colorMode = colorSelect.value;
      applyColorMode(colorMode);
      try {
        localStorage.setItem("ia-segura-color-mode", colorMode);
      } catch (error) {
        console.warn("No se pudo guardar la preferencia de colores", error);
      }
      redrawActiveMetricsSubpanel();
    });
  }
  applyColorMode(colorMode);
}

/* ---------------- Authentication & RBAC UI Sync ---------------- */

async function syncAuthenticationStatus() {
  const status = document.getElementById("auth-status");
  const loginLink = document.getElementById("login-link");
  const logoutBtn = document.getElementById("logout-btn");
  const protectedForms = document.querySelectorAll("#import-form, #train-form, #predict-form, #predict-csv-form");

  try {
    const response = await fetch("/auth/me", { credentials: "same-origin" });
    if (!response.ok) throw new Error("unauthenticated");
    const body = await response.json();
    state.auth = { authenticated: true, roles: body.roles || [] };

    if (status) {
      status.textContent = `${status.dataset.valid} · ${uiText("roles_label")}: ${(body.roles || []).join(", ") || "—"}`;
      status.classList.remove("status-info", "status-warning");
      status.classList.add("status-success");
    }
    loginLink?.classList.add("hidden");
    logoutBtn?.classList.remove("hidden");

    const isAnalyst = state.auth.roles.includes("analista");
    const canPredict = isAnalyst || state.auth.roles.includes("lector");
    document.querySelectorAll("#import-form button[type='submit'], #train-form button[type='submit']").forEach((btn) => {
      btn.disabled = !isAnalyst;
    });
    document.querySelectorAll("#predict-form button[type='submit'], #predict-csv-form button[type='submit']").forEach((btn) => {
      btn.disabled = !canPredict;
    });

    await Promise.all([loadOwnedDatasets(), loadOwnedJobs(), loadOwnedModels()]);
  } catch (err) {
    state.auth = { authenticated: false, roles: [] };
    if (status) {
      status.textContent = status.dataset.required;
      status.classList.remove("status-info", "status-success");
      status.classList.add("status-warning");
    }
    loginLink?.classList.remove("hidden");
    logoutBtn?.classList.add("hidden");
    protectedForms.forEach((form) => {
      form.querySelectorAll("button[type='submit']").forEach((btn) => {
        btn.disabled = true;
      });
    });
  }
}

document.getElementById("logout-btn")?.addEventListener("click", async () => {
  try {
    const csrfToken = await getCsrfToken();
    await fetch("/auth/logout", {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRF-Token": csrfToken },
    });
  } finally {
    window.location.href = "/ui/";
  }
});

/* ---------------- Contextual Help Toggle ---------------- */

document.getElementById("toggle-help-btn")?.addEventListener("click", (event) => {
  const btn = event.currentTarget;
  const expanded = btn.getAttribute("aria-expanded") === "true";
  btn.setAttribute("aria-expanded", String(!expanded));
  document.querySelectorAll(".contextual-help").forEach((node) => {
    node.classList.toggle("hidden", expanded);
  });
});

/* ---------------- Models Explorer (Tab 2) ---------------- */

function activateAlgoFamilyTab(groupId) {
  const tabs = Array.from(document.querySelectorAll(".algo-family-tab"));
  const panels = Array.from(document.querySelectorAll(".algo-family-panel"));
  if (!tabs.some((tab) => tab.dataset.algoFamilyTab === groupId)) return;

  tabs.forEach((tab) => {
    const active = tab.dataset.algoFamilyTab === groupId;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  });
  panels.forEach((panel) => {
    panel.classList.toggle("hidden", panel.dataset.algoFamilyPanel !== groupId);
  });
}

function localizedFamily(family) {
  const labels = {
    Referencia: uiText("family_baseline"),
    Lineales: uiText("family_linear"),
    Árboles: uiText("family_trees"),
    "Sensibles al escalado": uiText("family_scaled"),
    "Polinómicos / Log / Robustos": uiText("family_extensions"),
  };
  return labels[family] || family || uiText("family");
}

function renderAlgorithmShowcase(algoId) {
  const algos = state.bootstrap.algorithms || [];
  const meta = algos.find((a) => a.id === algoId) || algos[0];
  if (!meta) return;

  const algoButtons = Array.from(document.querySelectorAll(".algo-list-btn"));
  algoButtons.forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.algoInfo === meta.id);
  });
  const selectedButton = algoButtons.find((btn) => btn.dataset.algoInfo === meta.id);
  if (selectedButton) activateAlgoFamilyTab(selectedButton.dataset.algoFamily);

  document.getElementById("algo-info-family").textContent = localizedFamily(meta.family);
  const scopeBadge = document.getElementById("algo-info-scope");
  if (scopeBadge) {
    const isCore = meta.scope !== "ampliacion";
    scopeBadge.textContent = isCore ? uiText("model_scope") : uiText("algorithm_extension");
    scopeBadge.className = `badge ${isCore ? "badge-success" : "badge-info"}`;
  }
  document.getElementById("algo-info-name").textContent = meta.name;
  document.getElementById("algo-info-summary").textContent = meta.summary;
  document.getElementById("algo-info-scaling").textContent = meta.scaling_note;

  const ctaBtn = document.getElementById("use-algo-in-train-btn");
  if (ctaBtn) ctaBtn.dataset.algoId = meta.id;

  const figure = document.getElementById("algo-image-figure");
  const formulaCard = document.getElementById("algo-formula-card");
  if (meta.image) {
    figure?.classList.remove("hidden");
    formulaCard?.classList.add("hidden");
    const img = document.getElementById("algo-info-image");
    img.src = meta.image;
    img.alt = formatUiText("model_diagram_alt", { model: meta.name });
    document.getElementById("algo-info-caption").textContent =
      `${uiText("model_image_caption")} (${meta.name})`;
  } else {
    figure?.classList.add("hidden");
    formulaCard?.classList.remove("hidden");
    document.getElementById("algo-info-formula").textContent = meta.formula || meta.name;
  }

  const paramsContainer = document.getElementById("algo-info-params");
  paramsContainer.replaceChildren();
  if (!meta.parameters || meta.parameters.length === 0) {
    const p = document.createElement("p");
    p.className = "muted small-text";
    p.textContent = uiText("no_model_parameters");
    paramsContainer.appendChild(p);
    return;
  }
  meta.parameters.forEach((param) => {
    const row = document.createElement("div");
    const strong = document.createElement("strong");
    strong.textContent = `${param.label} (${param.name}): `;
    const span = document.createElement("span");
    span.className = "muted";
    span.textContent = param.help;
    row.append(strong, span);
    paramsContainer.appendChild(row);
  });
}

document.querySelectorAll(".algo-list-btn").forEach((btn) => {
  btn.addEventListener("click", () => renderAlgorithmShowcase(btn.dataset.algoInfo));
});

const algoFamilyTabs = Array.from(document.querySelectorAll(".algo-family-tab"));
algoFamilyTabs.forEach((tab, idx) => {
  tab.addEventListener("click", () => {
    const panel = document.getElementById(tab.getAttribute("aria-controls"));
    const firstAlgo = panel?.querySelector(".algo-list-btn");
    if (firstAlgo) renderAlgorithmShowcase(firstAlgo.dataset.algoInfo);
  });
  tab.addEventListener("keydown", (event) => {
    let nextIdx = null;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") {
      nextIdx = (idx + 1) % algoFamilyTabs.length;
    }
    if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
      nextIdx = (idx - 1 + algoFamilyTabs.length) % algoFamilyTabs.length;
    }
    if (event.key === "Home") nextIdx = 0;
    if (event.key === "End") nextIdx = algoFamilyTabs.length - 1;
    if (nextIdx !== null) {
      event.preventDefault();
      algoFamilyTabs[nextIdx].focus();
      algoFamilyTabs[nextIdx].click();
    }
  });
});

document.getElementById("use-algo-in-train-btn")?.addEventListener("click", (event) => {
  const algoId = event.currentTarget.dataset.algoId;
  const select = document.getElementById("algorithm");
  if (select && algoId) {
    select.value = algoId;
    renderAlgorithmParameters(algoId);
  }
  activateTab("train");
});

/* ---------------- Conditional Hyperparameter Controls ---------------- */

function getAlgorithmMeta(algoId) {
  return (state.bootstrap.algorithms || []).find((a) => a.id === algoId);
}

function getDefaultParamValue(meta, paramName) {
  const found = (meta.parameters || []).find((p) => p.name === paramName);
  return found ? found.default : "";
}

function updateConditionalVisibility(algoId) {
  const meta = getAlgorithmMeta(algoId);
  if (!meta) return;
  const current = state.paramValues[algoId] || {};
  (meta.parameters || []).forEach((param) => {
    if (!param.visible_when) return;
    const wrapper = document.querySelector(`[data-param-wrapper="${algoId}:${param.name}"]`);
    const input = document.getElementById(`param-${algoId}-${param.name}`);
    if (!wrapper || !input) return;
    const refVal = current[param.visible_when.field] ?? getDefaultParamValue(meta, param.visible_when.field);
    const visible = param.visible_when.in.includes(String(refVal));
    wrapper.classList.toggle("hidden", !visible);
    input.disabled = !visible;
  });
}

function parseInputParam(input) {
  const type = input.dataset.paramType;
  if (type === "integer") return parseInt(input.value, 10);
  if (type === "number") return parseFloat(input.value);
  if (type === "boolean") return input.value === "true";
  return input.value;
}

function renderAlgorithmParameters(algoId) {
  const container = document.getElementById("algorithm-params");
  if (!container) return;
  container.replaceChildren();

  const meta = getAlgorithmMeta(algoId);
  if (!meta || !meta.parameters || meta.parameters.length === 0) {
    const empty = document.createElement("p");
    empty.className = "muted small-text";
    empty.textContent = uiText("parameter_none");
    container.appendChild(empty);
    return;
  }

  if (!state.paramValues[algoId]) state.paramValues[algoId] = {};

  meta.parameters.forEach((param) => {
    const savedValue = state.paramValues[algoId][param.name] ?? param.default;
    state.paramValues[algoId][param.name] = savedValue;

    const wrapper = document.createElement("div");
    wrapper.className = "form-group";
    wrapper.dataset.paramWrapper = `${algoId}:${param.name}`;

    const label = document.createElement("label");
    label.htmlFor = `param-${algoId}-${param.name}`;
    label.textContent = param.label;
    wrapper.appendChild(label);

    let input;
    if (param.type === "select") {
      input = document.createElement("select");
      input.className = "control-select";
      (param.options || []).forEach((opt) => {
        const option = document.createElement("option");
        option.value = opt;
        option.textContent = opt;
        if (String(savedValue) === String(opt)) option.selected = true;
        input.appendChild(option);
      });
    } else if (param.type === "boolean") {
      input = document.createElement("select");
      input.className = "control-select";
      [["true", "Sí (activado)"], ["false", "No (desactivado)"]].forEach(([val, txt]) => {
        const option = document.createElement("option");
        option.value = val;
        option.textContent = txt;
        if (String(savedValue) === val) option.selected = true;
        input.appendChild(option);
      });
    } else {
      input = document.createElement("input");
      input.type = "number";
      input.className = "control-input";
      if (param.min !== undefined) input.min = String(param.min);
      if (param.max !== undefined) input.max = String(param.max);
      if (param.step !== undefined) input.step = String(param.step);
      input.value = String(savedValue);
    }

    input.id = `param-${algoId}-${param.name}`;
    input.name = param.name;
    input.dataset.paramType = param.type;
    input.setAttribute("aria-describedby", `help-${algoId}-${param.name}`);
    input.addEventListener("change", () => {
      state.paramValues[algoId][param.name] = parseInputParam(input);
      updateConditionalVisibility(algoId);
    });
    wrapper.appendChild(input);

    const help = document.createElement("p");
    help.id = `help-${algoId}-${param.name}`;
    help.className = "param-help";
    help.textContent = param.help;
    wrapper.appendChild(help);

    container.appendChild(wrapper);
  });

  updateConditionalVisibility(algoId);
}

function collectActiveParameters() {
  const container = document.getElementById("algorithm-params");
  const result = {};
  container?.querySelectorAll("[name]").forEach((el) => {
    if (!el.disabled) {
      result[el.name] = parseInputParam(el);
    }
  });
  return result;
}

document.getElementById("algorithm")?.addEventListener("change", (event) => {
  renderAlgorithmParameters(event.target.value);
});

/* ---------------- Datasets Import & Listing ---------------- */

function renderDatasetPreview(columns, preview) {
  const container = document.getElementById("dataset-preview-container");
  const table = document.getElementById("dataset-preview-table");
  if (!container || !table) return;

  if (!preview || preview.length === 0) {
    container.classList.add("hidden");
    return;
  }

  const thead = table.querySelector("thead");
  const tbody = table.querySelector("tbody");
  thead.replaceChildren();
  tbody.replaceChildren();

  const headerRow = document.createElement("tr");
  columns.forEach((col) => {
    const th = document.createElement("th");
    th.textContent = col;
    headerRow.appendChild(th);
  });
  thead.appendChild(headerRow);

  preview.forEach((row) => {
    const tr = document.createElement("tr");
    columns.forEach((col) => {
      const td = document.createElement("td");
      const v = row[col];
      td.textContent = v === null || v === undefined ? "—" : String(v);
      tr.appendChild(td);
    });
    tbody.appendChild(tr);
  });

  container.classList.remove("hidden");
}

async function loadOwnedDatasets() {
  if (!state.auth.authenticated) return;
  try {
    const response = await fetch("/api/datasets", { credentials: "same-origin" });
    if (!response.ok) return;
    const body = await response.json();
    state.datasets = body.datasets || [];
    renderOwnedDatasets();
  } catch (err) {
    console.warn("No se pudieron cargar datasets", err);
  }
}

function renderOwnedDatasets() {
  const empty = document.getElementById("datasets-empty");
  const wrap = document.getElementById("datasets-table-wrap");
  const tbody = document.getElementById("datasets-table-body");
  const select = document.getElementById("dataset-select");
  if (!tbody || !select) return;

  tbody.replaceChildren();
  select.length = 1;

  if (state.datasets.length === 0) {
    empty?.classList.remove("hidden");
    wrap?.classList.add("hidden");
    return;
  }

  empty?.classList.add("hidden");
  wrap?.classList.remove("hidden");

  state.datasets.forEach((ds) => {
    const option = document.createElement("option");
    option.value = ds.id;
    option.textContent = `${ds.name} (${ds.row_count} ${uiText("rows").toLowerCase()} · ${ds.target_column})`;
    select.appendChild(option);

    const tr = document.createElement("tr");
    const tdName = document.createElement("td");
    tdName.textContent = ds.name;
    const tdRows = document.createElement("td");
    tdRows.className = "num";
    tdRows.textContent = String(ds.row_count);
    const tdTarget = document.createElement("td");
    tdTarget.textContent = ds.target_column || "precio";
    const tdAct = document.createElement("td");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-secondary btn-xs";
    btn.textContent = uiText("action_train");
    btn.addEventListener("click", () => {
      document.getElementById("dataset-id").value = ds.id;
      document.getElementById("dataset-select").value = ds.id;
      activateTab("train");
    });
    tdAct.appendChild(btn);

    tr.append(tdName, tdRows, tdTarget, tdAct);
    tbody.appendChild(tr);
  });
}

document.getElementById("dataset-select")?.addEventListener("change", (event) => {
  if (event.target.value) {
    document.getElementById("dataset-id").value = event.target.value;
  }
});

document.getElementById("refresh-datasets-btn")?.addEventListener("click", loadOwnedDatasets);

document.getElementById("import-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const output = document.getElementById("import-result");
  const fileInput = document.getElementById("csv-file");
  const dictInput = document.getElementById("dictionary-file");
  const target = document.getElementById("target").value.trim() || "precio";
  const separator = document.getElementById("separator").value;
  const decimal = document.getElementById("decimal").value;

  form.setAttribute("aria-busy", "true");
  setOutput(output, uiText("import_loading"));

  try {
    const formData = new FormData();
    if (fileInput.files[0]) formData.append("file", fileInput.files[0]);
    if (dictInput.files[0]) formData.append("dictionary_file", dictInput.files[0]);
    formData.append("conversions_json", JSON.stringify(window.collectImportConversions?.() || {}));

    const params = new URLSearchParams({ target_column: target, separator, decimal });
    const csrfToken = await getCsrfToken();
    const response = await fetch(`/api/datasets?${params.toString()}`, {
      method: "POST",
      body: formData,
      credentials: "same-origin",
      headers: { "X-CSRF-Token": csrfToken },
    });
    const body = await response.json();
    if (!response.ok) {
      setOutput(output, body.detail || uiText("import_error"), "error");
      return;
    }

    const importMessage = formatUiText("dataset_import_success", {
      id: body.id,
      rows: body.row_count,
      columns: body.column_count,
      excluded: (body.excluded_columns || []).join(", ") || uiText("none"),
    });
    const conversionMessage = Object.keys(body.unit_conversions || {}).length
      ? ` ${uiText("converter_import_summary")}: ${Object.keys(body.unit_conversions).join(", ")}.`
      : "";
    setOutput(output, `${importMessage}${conversionMessage}`, "success");
    document.getElementById("dataset-id").value = body.id;
    renderDatasetPreview(body.columns || [], body.preview || []);
    await loadOwnedDatasets();
  } catch (error) {
    setOutput(output, uiText("import_failed"), "error");
  } finally {
    form.removeAttribute("aria-busy");
  }
});

/* ---------------- Training & Jobs ---------------- */

async function loadOwnedJobs() {
  if (!state.auth.authenticated) return;
  try {
    const response = await fetch("/api/jobs", { credentials: "same-origin" });
    if (!response.ok) return;
    const body = await response.json();
    state.jobs = body.jobs || [];
    renderJobsTable();
  } catch (err) {
    console.warn("No se pudieron cargar trabajos", err);
  }
}

function stateBadgeClass(jobState) {
  if (jobState === "completed") return "badge-success";
  if (jobState === "running" || jobState === "pending") return "badge-info";
  if (jobState === "cancelled") return "badge-warning";
  return "badge-danger";
}

function renderJobsTable() {
  const empty = document.getElementById("jobs-empty");
  const wrap = document.getElementById("jobs-table-wrap");
  const tbody = document.getElementById("jobs-table-body");
  if (!tbody) return;
  tbody.replaceChildren();

  if (state.jobs.length === 0) {
    empty?.classList.remove("hidden");
    wrap?.classList.add("hidden");
    return;
  }

  empty?.classList.add("hidden");
  wrap?.classList.remove("hidden");

  state.jobs.forEach((job) => {
    const tr = document.createElement("tr");
    const tdId = document.createElement("td");
    tdId.className = "mono small-text";
    tdId.textContent = job.id.slice(0, 8) + "…";
    tdId.title = job.id;

    const tdAlgo = document.createElement("td");
    tdAlgo.textContent = job.algorithm;

    const tdState = document.createElement("td");
    const badge = document.createElement("span");
    badge.className = `badge ${stateBadgeClass(job.state)}`;
    badge.textContent = job.state;
    tdState.appendChild(badge);
    if (job.message) {
      const msg = document.createElement("div");
      msg.className = "param-help";
      msg.textContent = job.message;
      tdState.appendChild(msg);
    }

    const tdAction = document.createElement("td");
    if ((job.state === "pending" || job.state === "running") && state.auth.roles.includes("analista")) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-danger btn-xs";
      btn.textContent = uiText("action_cancel");
      btn.addEventListener("click", () => cancelJob(job.id));
      tdAction.appendChild(btn);
    } else if (job.state === "completed") {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-secondary btn-xs";
      btn.textContent = uiText("action_predict");
      btn.addEventListener("click", () => {
        document.getElementById("model-id").value = job.id;
        syncModelContractUI(job.id);
        activateTab("predict");
      });
      tdAction.appendChild(btn);
    } else {
      tdAction.textContent = "—";
    }

    tr.append(tdId, tdAlgo, tdState, tdAction);
    tbody.appendChild(tr);
  });
}

async function cancelJob(jobId) {
  try {
    const csrfToken = await getCsrfToken();
    const response = await fetch(`/api/jobs/${encodeURIComponent(jobId)}/cancel`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRF-Token": csrfToken },
    });
    if (response.ok) {
      await loadOwnedJobs();
    }
  } catch (err) {
    console.error("Error cancelando trabajo", err);
  }
}

document.getElementById("refresh-jobs-btn")?.addEventListener("click", async () => {
  await loadOwnedJobs();
  await loadOwnedModels();
});

document.getElementById("train-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const output = document.getElementById("train-result");
  const datasetId = document.getElementById("dataset-id").value.trim();
  const algorithm = document.getElementById("algorithm").value;
  const parameters = collectActiveParameters();

  form.setAttribute("aria-busy", "true");
  setOutput(output, `${uiText("train")} (${algorithm})...`);

  try {
    const key = `ui-${crypto.randomUUID()}`;
    const csrfToken = await getCsrfToken();
    const response = await fetch("/api/experiments", {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "Idempotency-Key": key,
        "X-CSRF-Token": csrfToken,
      },
      body: JSON.stringify({ dataset_id: datasetId, algorithm, parameters }),
    });
    const body = await response.json();
    if (!response.ok) {
      setOutput(output, body.detail || uiText("job_failed"), "error");
      return;
    }

    setOutput(output, `${uiText("job_created")}: ${body.id} · ${body.state}.`, "success");
    await loadOwnedJobs();
    pollJobUntilSettled(body.id);
  } catch (error) {
    setOutput(output, uiText("job_failed"), "error");
  } finally {
    form.removeAttribute("aria-busy");
  }
});

async function pollJobUntilSettled(jobId) {
  for (let i = 0; i < 20; i += 1) {
    await new Promise((resolve) => setTimeout(resolve, 2000));
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, { credentials: "same-origin" });
      if (!res.ok) break;
      const job = await res.json();
      if (!["pending", "running"].includes(job.state)) {
        await loadOwnedJobs();
        await loadOwnedModels();
        break;
      }
    } catch {
      break;
    }
  }
}

/* ---------------- Owned Models, Metrics & Diagnostics ---------------- */

async function loadOwnedModels() {
  if (!state.auth.authenticated) return;
  try {
    const response = await fetch("/api/models", { credentials: "same-origin" });
    if (!response.ok) return;
    const body = await response.json();
    state.models = body.models || [];
    renderOwnedModelSelectors();
    if (state.activeTab === "metrics") {
      redrawActiveMetricsSubpanel();
    }
  } catch (err) {
    console.warn("No se pudieron cargar modelos", err);
  }
}

function renderOwnedModelSelectors() {
  const predictSelect = document.getElementById("model-select-owned");
  const diagSelect = document.getElementById("diagnostics-source");

  if (predictSelect) {
    predictSelect.length = 1;
    state.models.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.id;
      const rmse = m.validation_metrics?.rmse != null
        ? `${fmtNum(m.validation_metrics.rmse)} ${m.units}`
        : uiText("not_available");
      opt.textContent = `${m.algorithm_name || m.algorithm} (${m.id.slice(0, 8)}…) · RMSE ${rmse}`;
      predictSelect.appendChild(opt);
    });
  }

  if (diagSelect) {
    diagSelect.length = 1;
    state.models.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = `${m.algorithm_name || m.algorithm} (${m.id.slice(0, 8)}…) · Propio`;
      diagSelect.appendChild(opt);
    });
  }
}

function getActiveMetricsRows() {
  const source = document.getElementById("metrics-source")?.value || "all";
  if (source === "owned") {
    return state.models.map((m) => {
      const vm = m.validation_metrics || {};
      return {
        id: m.id,
        name: `${m.algorithm_name || m.algorithm} (${m.id.slice(0, 8)})`,
        family: "Propio",
        scope: "propio",
        mae: vm.mae,
        rmse: vm.rmse,
        r2: vm.r2,
        bias: vm.bias,
        pearson: vm.pearson,
      };
    });
  }
  const all = state.bootstrap.metrics || [];
  if (source === "core") {
    return all.filter((m) => m.scope !== "ampliacion");
  }
  return all;
}

function renderMetricsView() {
  const rows = getActiveMetricsRows();
  const tbody = document.getElementById("metrics-table-body");
  if (tbody) {
    tbody.replaceChildren();
    if (rows.length === 0) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 7;
      td.className = "muted";
      td.textContent = uiText("no_owned_models");
      tr.appendChild(td);
      tbody.appendChild(tr);
    } else {
      rows.forEach((m) => {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = m.name + " ";
        if (m.scope === "ampliacion") {
          const b = document.createElement("span");
          b.className = "badge badge-info";
          b.textContent = uiText("algorithm_extension");
          th.appendChild(b);
        }

        const tdFam = document.createElement("td");
        const famBadge = document.createElement("span");
        famBadge.className = "badge badge-neutral";
        famBadge.textContent = localizedFamily(m.family);
        tdFam.appendChild(famBadge);

        const tdMae = document.createElement("td");
        tdMae.className = "num";
        tdMae.textContent = fmtNum(m.mae, 2);

        const tdRmse = document.createElement("td");
        tdRmse.className = "num";
        tdRmse.textContent = fmtNum(m.rmse, 2);

        const tdR2 = document.createElement("td");
        tdR2.className = "num";
        tdR2.textContent = fmtNum(m.r2, 5);

        const tdBias = document.createElement("td");
        tdBias.className = "num";
        tdBias.textContent = fmtSigned(m.bias, 2);

        const tdPearson = document.createElement("td");
        tdPearson.className = "num";
        tdPearson.textContent = fmtNum(m.pearson, 5);

        tr.append(th, tdFam, tdMae, tdRmse, tdR2, tdBias, tdPearson);
        tbody.appendChild(tr);
      });
    }
  }
  drawComparisonChart(rows);
}

document.getElementById("metrics-source")?.addEventListener("change", renderMetricsView);

/* ---------------- Canvas Charting Helpers ---------------- */

function prepareCanvas(canvasId) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || canvas.clientWidth === 0) return null;
  const ctx = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const cssWidth = canvas.clientWidth;
  const cssHeight = Number(canvas.getAttribute("height")) || 280;
  canvas.width = Math.round(cssWidth * dpr);
  canvas.height = Math.round(cssHeight * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssWidth, cssHeight);
  return { ctx, w: cssWidth, h: cssHeight };
}

function chartPalette() {
  const styles = getComputedStyle(document.documentElement);
  const color = (name, fallback) => styles.getPropertyValue(name).trim() || fallback;
  return {
    text: color("--chart-text", "#1e293b"),
    muted: color("--chart-muted", "#64748b"),
    grid: color("--chart-grid", "#e2e8f0"),
    bar: color("--chart-primary", "#1d4ed8"),
    baseline: color("--chart-warning", "#d97706"),
    accent: color("--chart-accent", "#059669"),
    danger: color("--chart-danger", "#dc2626"),
  };
}

function drawComparisonChart(rows) {
  const prep = prepareCanvas("comparison-chart");
  if (!prep) return;
  const { ctx, w, h } = prep;
  const pal = chartPalette();

  const valid = (rows || []).filter((r) => typeof r.rmse === "number");
  if (valid.length === 0) {
    ctx.fillStyle = pal.muted;
    ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(uiText("no_models_chart"), 20, h / 2);
    return;
  }

  const sorted = [...valid].sort((a, b) => a.rmse - b.rmse);
  const pad = { top: 14, right: 75, bottom: 18, left: 155 };
  const plotW = Math.max(80, w - pad.left - pad.right);
  const plotH = h - pad.top - pad.bottom;
  const maxRmse = Math.max(...sorted.map((r) => r.rmse), 1);
  const rowH = plotH / sorted.length;

  ctx.font = "11px system-ui, sans-serif";
  sorted.forEach((item, idx) => {
    const y = pad.top + idx * rowH;
    const barH = Math.max(8, rowH * 0.62);
    const barW = (item.rmse / maxRmse) * plotW;

    ctx.fillStyle = pal.text;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    const shortName = item.name.replace("Regressor", "").replace("Regression", "");
    ctx.fillText(shortName, pad.left - 8, y + barH / 2 + 2);

    ctx.fillStyle = item.id === "dummy" ? pal.baseline : item.scope === "ampliacion" ? pal.accent : pal.bar;
    ctx.fillRect(pad.left, y + 2, barW, barH);

    ctx.fillStyle = pal.muted;
    ctx.textAlign = "left";
    ctx.fillText(`${Math.round(item.rmse).toLocaleString()} €`, pad.left + barW + 6, y + barH / 2 + 2);
  });
}

function drawScatter(canvasId, points, xKey, yKey, xLabel, yLabel, mode) {
  const prep = prepareCanvas(canvasId);
  if (!prep) return;
  const { ctx, w, h } = prep;
  const pal = chartPalette();

  if (!points || points.length === 0) {
    ctx.fillStyle = pal.muted;
    ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(uiText("no_diagnostics_chart"), 20, h / 2);
    return;
  }

  const pad = { top: 16, right: 18, bottom: 36, left: 62 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const xs = points.map((p) => Number(p[xKey]));
  const ys = points.map((p) => Number(p[yKey]));
  let minX = Math.min(...xs);
  let maxX = Math.max(...xs);
  let minY = Math.min(...ys);
  let maxY = Math.max(...ys);

  if (mode === "diagonal") {
    minX = minY = Math.min(minX, minY);
    maxX = maxY = Math.max(maxX, maxY);
  } else if (mode === "zero-line") {
    const absY = Math.max(Math.abs(minY), Math.abs(maxY), 1);
    minY = -absY;
    maxY = absY;
  }

  const spanX = maxX - minX || 1;
  const spanY = maxY - minY || 1;
  const toX = (v) => pad.left + ((v - minX) / spanX) * plotW;
  const toY = (v) => pad.top + plotH - ((v - minY) / spanY) * plotH;

  ctx.strokeStyle = pal.grid;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad.left, pad.top);
  ctx.lineTo(pad.left, pad.top + plotH);
  ctx.lineTo(pad.left + plotW, pad.top + plotH);
  ctx.stroke();

  ctx.save();
  ctx.strokeStyle = pal.danger;
  ctx.setLineDash([5, 4]);
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  if (mode === "diagonal") {
    ctx.moveTo(toX(minX), toY(minY));
    ctx.lineTo(toX(maxX), toY(maxY));
  } else if (mode === "zero-line") {
    const y0 = toY(0);
    ctx.moveTo(pad.left, y0);
    ctx.lineTo(pad.left + plotW, y0);
  }
  ctx.stroke();
  ctx.restore();

  ctx.fillStyle = pal.bar;
  ctx.globalAlpha = 0.65;
  points.forEach((p) => {
    ctx.beginPath();
    ctx.arc(toX(Number(p[xKey])), toY(Number(p[yKey])), 2.5, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.globalAlpha = 1;

  ctx.fillStyle = pal.muted;
  ctx.font = "11px system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(xLabel, pad.left + plotW / 2, h - 8);

  ctx.save();
  ctx.translate(14, pad.top + plotH / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.fillText(yLabel, 0, 0);
  ctx.restore();
}

function drawHistogram(canvasId, bins) {
  const prep = prepareCanvas(canvasId);
  if (!prep) return;
  const { ctx, w, h } = prep;
  const pal = chartPalette();

  if (!bins || bins.length === 0) {
    ctx.fillStyle = pal.muted;
    ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(uiText("no_histogram_chart"), 20, h / 2);
    return;
  }

  const pad = { top: 16, right: 16, bottom: 34, left: 46 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;
  const maxCount = Math.max(...bins.map((b) => b.count), 1);
  const barW = plotW / bins.length;

  ctx.strokeStyle = pal.grid;
  ctx.beginPath();
  ctx.moveTo(pad.left, pad.top);
  ctx.lineTo(pad.left, pad.top + plotH);
  ctx.lineTo(pad.left + plotW, pad.top + plotH);
  ctx.stroke();

  ctx.fillStyle = pal.accent;
  bins.forEach((b, i) => {
    const bh = (b.count / maxCount) * plotH;
    ctx.fillRect(pad.left + i * barW + 1, pad.top + plotH - bh, Math.max(2, barW - 2), bh);
  });

  ctx.fillStyle = pal.muted;
  ctx.font = "11px system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(uiText("histogram_axis"), pad.left + plotW / 2, h - 8);
  ctx.textAlign = "left";
  ctx.fillText(`${Math.round(bins[0].left).toLocaleString()} €`, pad.left, h - 20);
  ctx.textAlign = "right";
  ctx.fillText(`${Math.round(bins[bins.length - 1].right).toLocaleString()} €`, pad.left + plotW, h - 20);
}

function drawLearningCurve(canvasId, lc) {
  const prep = prepareCanvas(canvasId);
  if (!prep) return;
  const { ctx, w, h } = prep;
  const pal = chartPalette();

  if (!lc || !lc.train_sizes || lc.train_sizes.length === 0) {
    ctx.fillStyle = pal.muted;
    ctx.font = "13px system-ui, sans-serif";
    ctx.fillText(uiText("no_learning_chart"), 20, h / 2);
    return;
  }

  const pad = { top: 24, right: 24, bottom: 38, left: 68 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;
  const sizes = lc.train_sizes;
  const trainMae = lc.train_mae_mean || [];
  const valMae = lc.validation_mae_mean || [];
  const allVals = [...trainMae, ...valMae];
  const minX = Math.min(...sizes);
  const maxX = Math.max(...sizes);
  const minY = Math.min(...allVals) * 0.92;
  const maxY = Math.max(...allVals) * 1.08;

  const toX = (v) => pad.left + ((v - minX) / (maxX - minX || 1)) * plotW;
  const toY = (v) => pad.top + plotH - ((v - minY) / (maxY - minY || 1)) * plotH;

  ctx.strokeStyle = pal.grid;
  ctx.beginPath();
  ctx.moveTo(pad.left, pad.top);
  ctx.lineTo(pad.left, pad.top + plotH);
  ctx.lineTo(pad.left + plotW, pad.top + plotH);
  ctx.stroke();

  const drawSeries = (vals, color) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    vals.forEach((v, i) => {
      const x = toX(sizes[i]);
      const y = toY(v);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.fillStyle = color;
    vals.forEach((v, i) => {
      ctx.beginPath();
      ctx.arc(toX(sizes[i]), toY(v), 3.5, 0, Math.PI * 2);
      ctx.fill();
    });
  };

  drawSeries(trainMae, pal.accent);
  drawSeries(valMae, pal.bar);

  ctx.font = "11px system-ui, sans-serif";
  ctx.fillStyle = pal.accent;
  ctx.fillText(uiText("training_mae_legend"), pad.left + 8, pad.top + 12);
  ctx.fillStyle = pal.bar;
  ctx.fillText(uiText("validation_mae_legend"), pad.left + 150, pad.top + 12);

  ctx.fillStyle = pal.muted;
  ctx.textAlign = "center";
  ctx.fillText(uiText("training_axis"), pad.left + plotW / 2, h - 8);
}

function renderDiagnostics(sourceKey) {
  let diag = state.bootstrap.residuals || {};
  if (sourceKey && sourceKey !== "reference") {
    const model = state.models.find((m) => m.id === sourceKey);
    if (model && model.diagnostics) {
      diag = model.diagnostics;
    }
  }
  drawScatter("chart-obs-pred", diag.points || [], "predicted", "observed", uiText("predicted_eur"), uiText("observed_eur"), "diagonal");
  drawScatter("chart-residuals", diag.points || [], "predicted", "residual", uiText("predicted_eur"), uiText("histogram_axis"), "zero-line");
  drawHistogram("chart-histogram", diag.histogram || []);
  drawScatter("chart-qq", diag.qq_points || [], "theoretical", "observed", uiText("normal_quantile_theoretical"), uiText("residual_quantile_observed"), "diagonal");
}

document.getElementById("diagnostics-source")?.addEventListener("change", (event) => {
  renderDiagnostics(event.target.value);
});

/* ---------------- Prediction (JSON & Batch CSV) ---------------- */

function syncModelContractUI(modelId) {
  const info = document.getElementById("selected-model-info");
  const model = state.models.find((m) => m.id === modelId);
  if (!info) return;
  if (!model) {
    info.textContent = uiText("manual_uuid_info");
    document.querySelectorAll("[data-base-label]").forEach((label) => {
      label.textContent = label.dataset.baseLabel;
    });
    return;
  }
  const featureUnits = model.feature_units || {};
  const features = (model.feature_columns || []).map((column) =>
    featureUnits[column] ? `${column} (${featureUnits[column]})` : column
  );
  info.textContent = `${model.algorithm_name || model.algorithm} · ${uiText("objective")}: ${model.target} (${model.units}) · ${uiText("features_short")}: ${features.join(", ")}`;

  const formFieldIds = {
    superficie: "surface",
    edad: "age",
    habitaciones: "rooms",
  };
  Object.entries(formFieldIds).forEach(([column, inputId]) => {
    const label = document.querySelector(`label[for="${inputId}"]`);
    if (!label) return;
    const unit = featureUnits[column];
    label.textContent = unit
      ? `${label.dataset.baseLabel} (${unit})`
      : label.dataset.baseLabel;
  });
  const batchHelp = document.getElementById("batch-feature-units");
  if (batchHelp) {
    batchHelp.textContent = `${uiText("features_contract")} ${features.join(", ")}`;
  }
}

document.getElementById("model-select-owned")?.addEventListener("change", (event) => {
  const id = event.target.value;
  if (id) {
    document.getElementById("model-id").value = id;
    syncModelContractUI(id);
  }
});

document.getElementById("predict-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const output = document.getElementById("predict-result");
  const modelId = document.getElementById("model-id").value.trim();

  if (!modelId) {
    setOutput(output, uiText("model_uuid_required"), "error");
    return;
  }

  const data = new FormData(form);
  const payload = {
    rows: [
      {
        row_id: "ui-1",
        features: {
          superficie: Number(data.get("superficie")),
          edad: Number(data.get("edad")),
          zona: String(data.get("zona")),
          habitaciones: Number(data.get("habitaciones")),
        },
      },
    ],
  };

  form.setAttribute("aria-busy", "true");
  setOutput(output, uiText("prediction_loading"));

  try {
    const response = await fetch(`/api/models/${encodeURIComponent(modelId)}/predict`, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": await getCsrfToken(),
      },
      body: JSON.stringify(payload),
    });
    const body = await response.json();
    if (!response.ok) {
      setOutput(output, body.detail || uiText("prediction_failed"), "error");
      return;
    }
    const item = body.predictions[0];
    setOutput(
      output,
      formatUiText("prediction_success", {
        value: item.prediction.toFixed(2),
        unit: item.units,
        id: body.model_id.slice(0, 8),
        version: body.version,
      }),
      "success"
    );
  } catch (error) {
    setOutput(output, uiText("prediction_failed"), "error");
  } finally {
    form.removeAttribute("aria-busy");
  }
});

document.getElementById("predict-csv-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const output = document.getElementById("predict-csv-result");
  const tableWrap = document.getElementById("predict-csv-table-wrap");
  const tbody = document.getElementById("predict-csv-table-body");
  const downloadBtn = document.getElementById("download-predictions-btn");
  const modelId = document.getElementById("model-id").value.trim();
  const fileInput = document.getElementById("predict-csv-file");

  if (!modelId) {
    setOutput(output, uiText("model_uuid_required_batch"), "error");
    return;
  }

  form.setAttribute("aria-busy", "true");
  setOutput(output, uiText("batch_loading"));
  tableWrap?.classList.add("hidden");
  downloadBtn.disabled = true;

  try {
    const formData = new FormData();
    if (fileInput.files[0]) formData.append("file", fileInput.files[0]);

    const params = new URLSearchParams({
      separator: document.getElementById("predict-separator").value,
      decimal: document.getElementById("predict-decimal").value,
    });
    const response = await fetch(`/api/models/${encodeURIComponent(modelId)}/predict-csv?${params.toString()}`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRF-Token": await getCsrfToken() },
      body: formData,
    });
    const body = await response.json();
    if (!response.ok) {
      setOutput(output, body.detail || "Error en predicción por lotes.", "error");
      return;
    }

    state.lastBatchPredictions = body.predictions || [];
    setOutput(
      output,
      `Lote completado: ${state.lastBatchPredictions.length} predicciones (modelo v${body.version}).`,
      "success"
    );

    tbody.replaceChildren();
    state.lastBatchPredictions.slice(0, 50).forEach((item) => {
      const tr = document.createElement("tr");
      const tdId = document.createElement("td");
      tdId.textContent = item.row_id;
      const tdVal = document.createElement("td");
      tdVal.className = "num";
      tdVal.textContent = Number(item.prediction).toFixed(2);
      const tdUnit = document.createElement("td");
      tdUnit.textContent = item.units;
      tr.append(tdId, tdVal, tdUnit);
      tbody.appendChild(tr);
    });
    tableWrap?.classList.remove("hidden");
    downloadBtn.disabled = state.lastBatchPredictions.length === 0;
  } catch (error) {
    setOutput(output, uiText("batch_failed"), "error");
  } finally {
    form.removeAttribute("aria-busy");
  }
});

document.getElementById("download-predictions-btn")?.addEventListener("click", () => {
  if (!state.lastBatchPredictions.length) return;
  const lines = ["row_id;prediction;units"];
  state.lastBatchPredictions.forEach((item) => {
    lines.push(`${String(item.row_id).replace(/;/g, "_")};${Number(item.prediction).toFixed(2)};${item.units}`);
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "predicciones_lote.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
});

/* ---------------- Init ---------------- */

document.addEventListener("DOMContentLoaded", () => {
  readBootstrap();
  setupDisplayPreferences();
  setupTabs();
  const initialAlgo = document.getElementById("algorithm")?.value || "ridge";
  renderAlgorithmShowcase("dummy");
  renderAlgorithmParameters(initialAlgo);
  syncAuthenticationStatus();
});
