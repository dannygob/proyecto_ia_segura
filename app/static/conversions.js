/* Unit and currency conversion UI. API requests stay same-origin. */

const root = document.getElementById("app-root");
const messages = root?.dataset.uiCopy ? JSON.parse(root.dataset.uiCopy) : {};
const text = (key) => messages[key] || key;
const dimensions = {};
let currencyCodes = ["EUR", "USD"];

const categoryKeys = {
  length: "dimension_length",
  area: "dimension_area",
  volume: "dimension_volume",
  mass: "dimension_mass",
  temperature: "dimension_temperature",
  speed: "dimension_speed",
  force: "dimension_force",
  pressure: "dimension_pressure",
  energy: "dimension_energy",
  power: "dimension_power",
  time: "dimension_time",
};

function makeSelect(label, options, value) {
  const wrapper = document.createElement("div");
  wrapper.className = "form-group";
  const id = `conversion-${Math.random().toString(36).slice(2)}`;
  const caption = document.createElement("label");
  caption.htmlFor = id;
  caption.textContent = label;
  const select = document.createElement("select");
  select.id = id;
  select.className = "control-select";
  options.forEach((option) => {
    const node = document.createElement("option");
    node.value = option.value;
    node.textContent = option.label;
    select.appendChild(node);
  });
  if (value !== undefined) select.value = value;
  wrapper.append(caption, select);
  return { wrapper, select };
}

function makeInput(label, options = {}) {
  const wrapper = document.createElement("div");
  wrapper.className = "form-group";
  const id = `conversion-${Math.random().toString(36).slice(2)}`;
  const caption = document.createElement("label");
  caption.htmlFor = id;
  caption.textContent = label;
  const input = document.createElement("input");
  input.id = id;
  input.className = "control-input";
  input.type = options.type || "text";
  if (options.value !== undefined) input.value = options.value;
  if (options.placeholder) input.placeholder = options.placeholder;
  if (options.min !== undefined) input.min = String(options.min);
  if (options.maxLength !== undefined) input.maxLength = options.maxLength;
  if (options.step !== undefined) input.step = options.step;
  wrapper.append(caption, input);
  return { wrapper, input };
}

function unitOptions(category) {
  return (dimensions[category]?.units || []).map((unit) => ({
    value: unit.code,
    label: unit.code,
  }));
}

function fillDimensionOptions(select) {
  if (!select) return;
  select.replaceChildren();
  Object.keys(dimensions).forEach((category) => {
    const option = document.createElement("option");
    option.value = category;
    option.textContent = text(categoryKeys[category] || category);
    select.appendChild(option);
  });
}

function setUnitSelects(category, fromSelect, toSelect, targetSystem, preferredFrom) {
  const definition = dimensions[category];
  if (!definition) return;
  const options = unitOptions(category);
  const currentFrom = fromSelect.value;
  const currentTo = toSelect.value;
  fromSelect.replaceChildren();
  toSelect.replaceChildren();
  options.forEach(({ value, label }) => {
    const from = document.createElement("option");
    from.value = value;
    from.textContent = label;
    fromSelect.appendChild(from);
    const to = document.createElement("option");
    to.value = value;
    to.textContent = label;
    toSelect.appendChild(to);
  });
  fromSelect.value = options.some((option) => option.value === currentFrom)
    ? currentFrom
    : (preferredFrom || definition.base_unit);
  const targetDefault = definition.targets[targetSystem] || definition.base_unit;
  toSelect.value = options.some((option) => option.value === currentTo)
    ? currentTo
    : targetDefault;
}

async function loadCurrencies() {
  const response = await fetch("/api/conversions/currencies/EUR", { credentials: "same-origin" });
  if (!response.ok) throw new Error("currency-list");
  const data = await response.json();
  currencyCodes = Object.keys(data.rates || {}).sort();
  if (!currencyCodes.includes("EUR")) currencyCodes.unshift("EUR");
  [
    document.getElementById("currency-source"),
    document.getElementById("currency-target"),
    document.getElementById("import-target-currency"),
  ].forEach((select) => {
    if (!select) return;
    const previous = select.value;
    select.replaceChildren();
    currencyCodes.forEach((code) => {
      const option = document.createElement("option");
      option.value = code;
      option.textContent = code;
      select.appendChild(option);
    });
    if (currencyCodes.includes(previous)) select.value = previous;
  });
}

function initializeUnitConverter() {
  const category = document.getElementById("conversion-dimension");
  const source = document.getElementById("conversion-source-unit");
  const target = document.getElementById("conversion-target-unit");
  const targetSystem = document.getElementById("conversion-target-system");
  if (!category || !source || !target || !targetSystem) return;

  fillDimensionOptions(category);
  setUnitSelects(category.value, source, target, targetSystem.value);
  category.addEventListener("change", () => {
    setUnitSelects(category.value, source, target, targetSystem.value);
  });
  targetSystem.addEventListener("change", () => {
    const definition = dimensions[category.value];
    if (definition) target.value = definition.targets[targetSystem.value] || definition.base_unit;
  });

  document.getElementById("unit-convert-btn")?.addEventListener("click", () => {
    const amount = Number(document.getElementById("conversion-amount").value);
    const output = document.getElementById("unit-conversion-result");
    if (!Number.isFinite(amount)) {
      output.textContent = text("converter_invalid_amount");
      output.classList.add("is-error");
      return;
    }
    const units = Object.fromEntries(
      (dimensions[category.value]?.units || []).map((unit) => [unit.code, unit])
    );
    const from = units[source.value];
    const to = units[target.value];
    if (!from || !to) {
      output.textContent = text("converter_select_units");
      output.classList.add("is-error");
      return;
    }
    const baseValue = amount * from.factor + from.offset;
    const result = (baseValue - to.offset) / to.factor;
    output.textContent = `${text("converted_result")}: ${new Intl.NumberFormat(
      document.documentElement.lang
    ).format(result)} ${target.value}`;
    output.classList.remove("is-error");
  });
}

async function initializeCurrencyConverter() {
  const source = document.getElementById("currency-source");
  const target = document.getElementById("currency-target");
  const amountInput = document.getElementById("currency-amount");
  const rateInfo = document.getElementById("currency-rate-info");
  const output = document.getElementById("currency-conversion-result");
  if (!source || !target || !amountInput || !output || !rateInfo) return;

  document.getElementById("currency-convert-btn")?.addEventListener("click", async () => {
    const amount = Number(amountInput.value);
    if (!Number.isFinite(amount)) {
      output.textContent = text("converter_invalid_amount");
      output.classList.add("is-error");
      return;
    }
    const manualRate = document.getElementById("currency-manual-rate").value.trim();
    try {
      let rate;
      let provenance;
      if (manualRate !== "") {
        rate = Number(manualRate);
        if (!Number.isFinite(rate) || rate <= 0) throw new Error("manual-rate");
        provenance = text("manual_rate");
      } else {
        const response = await fetch(
          `/api/conversions/currencies/${encodeURIComponent(source.value)}`,
          { credentials: "same-origin" }
        );
        if (!response.ok) throw new Error("currency-rates");
        const quote = await response.json();
        rate = Number(quote.rates[target.value]);
        if (!Number.isFinite(rate) || rate <= 0) throw new Error("currency-rate-missing");
        provenance = `${quote.source} · ${text("last_updated")}: ${quote.updated_at}`;
      }
      const result = amount * rate;
      output.textContent = `${text("converted_result")}: ${new Intl.NumberFormat(
        document.documentElement.lang,
        { maximumFractionDigits: 4 }
      ).format(result)} ${target.value}`;
      output.classList.remove("is-error");
      rateInfo.textContent = `${text("currency_source")}: ${provenance} · 1 ${source.value} = ${rate} ${target.value}`;
    } catch (error) {
      output.textContent = text("converter_rate_error");
      output.classList.add("is-error");
      rateInfo.textContent = "";
    }
  });
}

function makeImportConversionRow(column) {
  const row = document.createElement("div");
  row.className = "import-conversion-row";
  row.dataset.importColumn = column;

  const name = document.createElement("strong");
  name.className = "import-conversion-name";
  name.textContent = column;

  const typeOptions = [
    { value: "", label: text("no_conversion") },
    { value: "unit", label: text("physical") },
    { value: "currency", label: text("currency") },
  ];
  const typeField = makeSelect(text("conversion_type"), typeOptions, "");
  const details = document.createElement("div");
  details.className = "import-conversion-details hidden";

  row.append(name, typeField.wrapper, details);

  const renderDetails = () => {
    details.replaceChildren();
    details.classList.toggle("hidden", !typeField.select.value);
    if (typeField.select.value === "unit") {
      const categoryField = makeSelect(
        text("category"),
        Object.keys(dimensions).map((key) => ({
          value: key,
          label: text(categoryKeys[key] || key),
        })),
        "length"
      );
      const sourceField = makeSelect(text("source_unit"), unitOptions(categoryField.select.value));
      const targetField = makeSelect(text("target_unit"), unitOptions(categoryField.select.value));
      const fill = () => {
        setUnitSelects(
          categoryField.select.value,
          sourceField.select,
          targetField.select,
          document.getElementById("import-target-system").value
        );
      };
      categoryField.select.addEventListener("change", fill);
      document.getElementById("import-target-system").addEventListener("change", () => {
        const definition = dimensions[categoryField.select.value];
        if (definition) targetField.select.value = definition.targets[
          document.getElementById("import-target-system").value
        ] || definition.base_unit;
      });
      fill();
      details.append(categoryField.wrapper, sourceField.wrapper, targetField.wrapper);
    } else if (typeField.select.value === "currency") {
      const sourceField = makeSelect(
        text("source_unit"),
        currencyCodes.map((code) => ({ value: code, label: code })),
        "EUR"
      );
      const manualRateField = makeInput(text("manual_rate"), {
        type: "number",
        min: 0,
        step: "any",
      });
      details.append(sourceField.wrapper, manualRateField.wrapper);
    }
  };
  typeField.select.addEventListener("change", renderDetails);

  return row;
}

function parseCsvHeader(textContent, separator) {
  const fields = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < textContent.length; index += 1) {
    const char = textContent[index];
    if (char === '"') {
      if (quoted && textContent[index + 1] === '"') {
        field += '"';
        index += 1;
      } else {
        quoted = !quoted;
      }
    } else if (!quoted && (char === "\n" || char === "\r")) {
      break;
    } else if (!quoted && char === separator) {
      fields.push(field.trim());
      field = "";
    } else {
      field += char;
    }
  }
  fields.push(field.trim());
  if (fields[0]?.startsWith("\uFEFF")) fields[0] = fields[0].slice(1);
  return fields.filter(Boolean);
}

async function setupImportConversions() {
  const fileInput = document.getElementById("csv-file");
  const container = document.getElementById("import-conversion-columns");
  if (!fileInput || !container) return;
  const render = async () => {
    container.replaceChildren();
    const file = fileInput.files?.[0];
    if (!file) {
      const note = document.createElement("p");
      note.className = "muted small-text";
      note.textContent = text("converter_no_columns");
      container.appendChild(note);
      return;
    }
    const headers = parseCsvHeader(
      await file.slice(0, 64 * 1024).text(),
      document.getElementById("separator").value
    );
    // Show a read‑only badge with the column name; conversion happens internally for charts
    headers.forEach((column) => {
      const row = document.createElement("div");
      row.className = "import-conversion-row read-only";
      row.dataset.importColumn = column;
      row.innerHTML = `<strong>${column}</strong><span class="muted small-text">Unidad interna (solo graficos)</span>`;
      container.appendChild(row);
    });
  };
  fileInput.addEventListener("change", render);
  document.getElementById("separator")?.addEventListener("change", render);
  window.collectImportConversions = () => {
    const conversions = {};
    container.querySelectorAll(".import-conversion-row").forEach((row) => {
      const type = row.querySelector("select")?.value;
      if (!type) return;
      const selects = Array.from(row.querySelectorAll(".import-conversion-details select"));
      if (type === "unit" && selects.length === 3) {
        conversions[row.dataset.importColumn] = {
          type,
          category: selects[0].value,
          from_unit: selects[1].value,
          to_unit: selects[2].value,
        };
      } else if (type === "currency" && selects.length === 1) {
        const manualRate = row.querySelector('input[type="number"]')?.value.trim();
        const config = {
          type,
          from_unit: selects[0].value,
          to_unit: document.getElementById("import-target-currency").value,
        };
        if (manualRate) config.manual_rate = Number(manualRate);
        conversions[row.dataset.importColumn] = config;
      }
    });
    return conversions;
  };
}

function setupConversionTabs() {
  const tabs = Array.from(document.querySelectorAll(".conversion-tab"));
  const panels = Array.from(document.querySelectorAll(".conversion-panel"));
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((item) => {
        const active = item === tab;
        item.classList.toggle("is-active", active);
        item.setAttribute("aria-selected", String(active));
      });
      panels.forEach((panel) => {
        panel.classList.toggle("hidden", panel.dataset.conversionPanel !== tab.dataset.conversionTab);
      });
    });
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  setupConversionTabs();
  initializeCurrencyConverter();
  try {
    const response = await fetch("/api/conversions/units", { credentials: "same-origin" });
    if (!response.ok) throw new Error("unit-catalog");
    Object.assign(dimensions, (await response.json()).dimensions || {});
    initializeUnitConverter();
  } catch (error) {
    console.error("No se pudo cargar el catálogo de unidades", error);
  }
  try {
    await loadCurrencies();
  } catch (error) {
    console.warn("No se pudieron cargar las divisas disponibles", error);
    const result = document.getElementById("currency-rate-info");
    if (result) result.textContent = text("converter_rate_error");
  }
  await setupImportConversions();
});
