const GLOBAL_KEYS = [
  "peak_power_daily",
  "power_percentage",
  "earnings_total",
  "earnings_today",
  "energy_monthly",
  "energy_yearly",
  "energy_daily",
  "total_energy",
  "total_power",
  "firmware_version",
  "max_power",
  "power_limit",
  "online",
];

const PANEL_KEYS = [
  "input_voltage",
  "grid_voltage",
  "temperature",
  "frequency",
  "peak_power_daily",
  "energy",
  "power",
  "mi_sn",
];

const PANEL_COLORS = [
  "#3d8bfd",
  "#2f9e44",
  "#ae3ec9",
  "#e03131",
  "#0ca678",
  "#f76707",
  "#4263eb",
  "#f0a202",
];

const TEXT = {
  en: {
    missing: "No Envertech inverter is set up yet.",
    produced: "being produced",
    idle: "No production right now",
    today: "Today",
    todayEnergy: "Produced today",
    todayChart: "Yield today",
    earnings: "Earnings today",
    totalEarnings: "Total earnings",
    peak: "Peak today",
    month: "This month",
    year: "This year",
    limit: "Power limit",
    details: "Panel details",
    history: "Power, last 24 hours",
    days: "Production, last 7 days",
    pick: "Inverter",
    noHistory: "No history yet",
    dc: "DC voltage",
    grid: "Grid voltage",
    freq: "Frequency",
    temp: "Temperature",
    energy: "Energy",
    panelPeak: "Peak",
    load: "Load",
    output: "Output",
    control: "Control",
    total: "Total",
    input: "Input",
    totalPower: "Total power",
    online: "Online",
    offline: "Offline",
    inverter: "Inverter",
    panels: "Inputs",
    expand: "Expand",
    collapse: "Collapse",
  },
  de: {
    missing: "Noch kein Envertech-Wechselrichter eingerichtet.",
    produced: "werden erzeugt",
    idle: "Gerade keine Erzeugung",
    today: "Heute",
    todayEnergy: "Heute erzeugt",
    todayChart: "Tagesertrag",
    earnings: "Heutiger Ertrag",
    totalEarnings: "Gesamtertrag",
    peak: "Spitze heute",
    month: "Dieser Monat",
    year: "Dieses Jahr",
    limit: "Leistungsbegrenzung",
    details: "Panel-Details",
    history: "Leistung, letzte 24 Stunden",
    days: "Produktion, letzte 7 Tage",
    pick: "Wechselrichter",
    noHistory: "Noch keine Historie",
    dc: "DC-Spannung",
    grid: "Netzspannung",
    freq: "Frequenz",
    temp: "Temperatur",
    energy: "Energie",
    panelPeak: "Spitze",
    load: "Auslastung",
    output: "Ausgang",
    control: "Steuerung",
    total: "Gesamt",
    input: "Eingang",
    totalPower: "Gesamtleistung",
    online: "Online",
    offline: "Offline",
    inverter: "Wechselrichter",
    panels: "Eingänge",
    expand: "Aufklappen",
    collapse: "Einklappen",
  },
  pl: {
    missing: "Nie skonfigurowano jeszcze falownika Envertech.",
    produced: "jest wytwarzane",
    idle: "Brak produkcji",
    today: "Dzisiaj",
    todayEnergy: "Wyprodukowano dzisiaj",
    todayChart: "Uzysk dzisiaj",
    earnings: "Zysk dzisiaj",
    totalEarnings: "Zysk łącznie",
    peak: "Szczyt dzisiaj",
    month: "Ten miesiąc",
    year: "Ten rok",
    limit: "Limit mocy",
    details: "Szczegóły paneli",
    history: "Moc, ostatnie 24 godziny",
    days: "Produkcja, ostatnie 7 dni",
    pick: "Falownik",
    noHistory: "Brak historii",
    dc: "Napięcie DC",
    grid: "Napięcie sieci",
    freq: "Częstotliwość",
    temp: "Temperatura",
    energy: "Energia",
    panelPeak: "Szczyt",
    load: "Obciążenie",
    output: "Wyjście",
    control: "Sterowanie",
    total: "Suma",
    input: "Wejście",
    totalPower: "Moc całkowita",
    online: "Online",
    offline: "Offline",
    inverter: "Falownik",
    panels: "Wejścia",
    expand: "Rozwiń",
    collapse: "Zwiń",
  },
};

function language(hass) {
  const code = (hass.locale && hass.locale.language) || hass.language || "en";
  return TEXT[code] ? code : "en";
}

function t(hass, key) {
  return TEXT[language(hass)][key] || TEXT.en[key];
}

function esc(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function globalKey(uniqueId) {
  if (/_P\d+_/.test(uniqueId)) {
    return null;
  }
  for (const key of GLOBAL_KEYS) {
    if (uniqueId.endsWith(`_${key}`)) {
      return key;
    }
  }
  return null;
}

function panelKey(uniqueId) {
  const match = uniqueId.match(/_P(\d+)_(.+)$/);
  if (!match || !PANEL_KEYS.includes(match[2])) {
    return null;
  }
  return { index: Number(match[1]), key: match[2] };
}

function num(state) {
  if (!state || state.state === "unavailable" || state.state === "unknown") {
    return null;
  }
  const value = Number(state.state);
  return Number.isFinite(value) ? value : null;
}

function pretty(hass, entityId) {
  if (!entityId) {
    return "—";
  }
  const state = hass.states[entityId];
  if (!state || state.state === "unavailable" || state.state === "unknown") {
    return "—";
  }
  if (typeof hass.formatEntityState === "function") {
    return hass.formatEntityState(state);
  }
  const unit = state.attributes.unit_of_measurement;
  return unit ? `${state.state} ${unit}` : state.state;
}

function pointsFromRows(rows) {
  return rows
    .map((row) => {
      const raw = row.s !== undefined ? row.s : row.state;
      const value = Number(raw);
      let time = NaN;
      if (row.last_changed) {
        time = new Date(row.last_changed).getTime();
      } else if (row.lu) {
        time = Number(row.lu) * 1000;
      }
      return { t: time, v: value };
    })
    .filter((point) => Number.isFinite(point.t) && Number.isFinite(point.v));
}

function pointsFromHistory(payload) {
  const rows = Array.isArray(payload) ? payload[0] || [] : [];
  return pointsFromRows(rows);
}

function thin(points, max) {
  const step = Math.max(1, Math.ceil(points.length / max));
  return points.filter((_, index) => index % step === 0);
}

function clockLabel(time, lang) {
  return new Date(time).toLocaleTimeString(lang || "en", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function niceCeiling(value) {
  const steps = [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 1500, 2000, 2500, 3000, 4000, 5000, 8000, 10000];
  const target = value > 0 ? value * 1.05 : 1;
  return steps.find((step) => step >= target) || Math.ceil(target / 1000) * 1000;
}

function axisNumber(value, unit) {
  if (unit === "W") {
    if (value >= 1000) {
      const kw = value / 1000;
      const text = Number.isInteger(kw) ? String(kw) : kw.toFixed(1);
      return `${text} kW`;
    }
    return `${Math.round(value)} W`;
  }
  const text = value >= 10 ? value.toFixed(0) : String(Number(value.toFixed(1)));
  return `${text} ${unit}`;
}

function curve(coords) {
  if (!coords.length) {
    return "";
  }
  let line = `M${coords[0][0].toFixed(1)},${coords[0][1].toFixed(1)}`;
  for (let index = 0; index < coords.length - 1; index += 1) {
    const previous = coords[index === 0 ? 0 : index - 1];
    const current = coords[index];
    const next = coords[index + 1];
    const after = coords[index + 2] || next;
    const c1x = current[0] + (next[0] - previous[0]) / 6;
    const c1y = current[1] + (next[1] - previous[1]) / 6;
    const c2x = next[0] - (after[0] - current[0]) / 6;
    const c2y = next[1] - (after[1] - current[1]) / 6;
    line += ` C${c1x.toFixed(1)},${c1y.toFixed(1)} ${c2x.toFixed(1)},${c2y.toFixed(1)} ${next[0].toFixed(1)},${next[1].toFixed(1)}`;
  }
  return line;
}

function plot(svg, yLabels, xLabels) {
  const y = yLabels.map((label) => `<span>${esc(label)}</span>`).join("");
  const x = xLabels.map((label) => `<span>${esc(label)}</span>`).join("");
  return `<div class="plot"><div class="yaxis">${y}</div><div class="plot-main">${svg}<div class="axis">${x}</div></div></div>`;
}

function sparkline(points, lang) {
  if (points.length < 2) {
    return "";
  }
  const width = 320;
  const height = 120;
  const minT = points[0].t;
  const maxT = points[points.length - 1].t;
  const top = niceCeiling(Math.max(...points.map((point) => point.v)));
  const coords = points.map((point) => {
    const x = ((point.t - minT) / (maxT - minT || 1)) * (width - 4) + 2;
    const y = height - 8 - (point.v / top) * (height - 16);
    return [x, y];
  });
  const line = curve(coords);
  const last = coords[coords.length - 1];
  const area = `${line} L${last[0].toFixed(1)},${height} L${coords[0][0].toFixed(1)},${height} Z`;
  const svg = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="envertech-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f6b21a" stop-opacity="0.45"/><stop offset="100%" stop-color="#f6b21a" stop-opacity="0"/></linearGradient></defs><path d="${area}" fill="url(#envertech-fill)"></path><path d="${line}" class="line" vector-effect="non-scaling-stroke"></path></svg>`;
  const yLabels = [top, top / 2, 0].map((value) => axisNumber(value, "kWh"));
  const xLabels = [0, 0.5, 1].map((part) => clockLabel(minT + (maxT - minT) * part, lang));
  return plot(svg, yLabels, xLabels);
}

function multiChart(series, lang) {
  const width = 360;
  const height = 128;
  const usable = series.filter((item) => item.points.length > 1);
  if (!usable.length) {
    return "";
  }
  const all = usable.flatMap((item) => item.points);
  const minT = Math.min(...all.map((point) => point.t));
  const maxT = Math.max(...all.map((point) => point.t));
  const top = niceCeiling(Math.max(...all.map((point) => point.v)));
  const toCoords = (points) =>
    points.map((point) => [
      ((point.t - minT) / (maxT - minT || 1)) * (width - 8) + 4,
      height - 8 - (point.v / top) * (height - 16),
    ]);
  const grids = [0.25, 0.5, 0.75]
    .map((part) => {
      const y = (height - 8 - part * (height - 16)).toFixed(1);
      return `<line x1="4" y1="${y}" x2="${width - 4}" y2="${y}" class="grid"/>`;
    })
    .join("");
  const ordered = [...usable.filter((item) => !item.wide), ...usable.filter((item) => item.wide)];
  const paths = ordered
    .map((item) => {
      const coords = toCoords(item.points);
      return `<path d="${curve(coords)}" fill="none" stroke="${item.color}" stroke-width="${item.wide ? 2.6 : 1.5}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;
    })
    .join("");
  const total = usable.find((item) => item.wide) || usable[0];
  const areaCoords = toCoords(total.points);
  const end = areaCoords[areaCoords.length - 1];
  const area = `${curve(areaCoords)} L${end[0].toFixed(1)},${height} L${areaCoords[0][0].toFixed(1)},${height} Z`;
  const svg = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="envertech-band" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f6b21a" stop-opacity="0.28"/><stop offset="100%" stop-color="#f6b21a" stop-opacity="0"/></linearGradient></defs><path d="${area}" fill="url(#envertech-band)"></path>${grids}${paths}</svg>`;
  const yLabels = [top, top / 2, 0].map((value) => axisNumber(value, "W"));
  const xLabels = [0, 0.25, 0.5, 0.75, 1].map((part) => clockLabel(minT + (maxT - minT) * part, lang));
  return plot(svg, yLabels, xLabels);
}

function joins(count) {
  const n = Math.max(count, 1);
  let paths = "";
  for (let index = 0; index < n; index += 1) {
    const y = n === 1 ? 50 : ((index + 0.5) / n) * 100;
    paths += `<path d="M0,${y.toFixed(1)} C16,${y.toFixed(1)} 20,50 36,50"/>`;
  }
  return `<svg class="joins" viewBox="0 0 36 100" preserveAspectRatio="none" aria-hidden="true">${paths}</svg>`;
}

function panelRows(panel, index, hass) {
  const specs = [
    ["input_voltage", "dc", "dc", "mdi:current-dc", "#2f9e44"],
    ["grid_voltage", "grid", "grid", "mdi:current-ac", "#f6b21a"],
    ["frequency", "freq", "freq", "mdi:sine-wave", "#ae3ec9"],
    ["temperature", "temp", "temp", "mdi:thermometer", "#e03131"],
    ["energy", "energy", "nrg", "mdi:counter", "#748ffc"],
    ["peak_power_daily", "panelPeak", "ppeak", "mdi:arrow-collapse-up", "#f76707"],
  ];
  return specs
    .map(([key, label, slot, icon, color]) => {
      return `<div data-entity="${esc(panel[key] || "")}" style="--i:${color}"><ha-icon icon="${icon}"></ha-icon><span>${esc(t(hass, label))}</span><strong data-slot="${slot}-${index}"></strong></div>`;
    })
    .join("");
}

class EnvertechInverterCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("envertech-inverter-card-editor");
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    this._hass = hass;
    this._ensureDevices();
    this._render();
  }

  getCardSize() {
    return 10;
  }

  connectedCallback() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
    }
  }

  disconnectedCallback() {
    if (this._timer) {
      clearInterval(this._timer);
      this._timer = null;
    }
  }

  _deviceList() {
    return this._devices || [];
  }

  _selectedDevice() {
    const list = this._deviceList();
    const wanted = (this._config && this._config.device) || this._picked;
    return list.find((device) => device.id === wanted) || list[0] || null;
  }

  _ensureDevices() {
    const now = Date.now();
    if (this._devicesLoaded && now - this._devicesLoaded < 15000) {
      return;
    }
    if (this._devicesLoading) {
      return;
    }
    this._devicesLoading = true;
    this._loadDevices()
      .then((devices) => {
        this._devices = devices;
        this._devicesLoaded = Date.now();
        this._render();
        this._refreshHistory();
      })
      .catch(() => {
        this._devices = this._devices || [];
      })
      .finally(() => {
        this._devicesLoading = false;
      });
  }

  async _loadDevices() {
    const hass = this._hass;
    const [entities, devices] = await Promise.all([
      hass.callWS({ type: "config/entity_registry/list" }),
      hass.callWS({ type: "config/device_registry/list" }),
    ]);
    const grouped = new Map();
    for (const entity of entities) {
      if (entity.platform !== "envertech_inverter" || entity.disabled_by || !entity.device_id) {
        continue;
      }
      if (!grouped.has(entity.device_id)) {
        grouped.set(entity.device_id, []);
      }
      grouped.get(entity.device_id).push(entity);
    }
    return [...grouped.entries()].map(([id, entries]) => {
      const device = devices.find((item) => item.id === id);
      const map = {};
      const panels = new Map();
      for (const entry of entries) {
        const uniqueId = entry.unique_id || "";
        const panel = panelKey(uniqueId);
        if (panel) {
          if (!panels.has(panel.index)) {
            panels.set(panel.index, {});
          }
          panels.get(panel.index)[panel.key] = entry.entity_id;
          continue;
        }
        const key = globalKey(uniqueId);
        if (key) {
          map[key] = entry.entity_id;
        }
      }
      return {
        id,
        name: (device && (device.name_by_user || device.name)) || "Envertech",
        map,
        panels: [...panels.entries()]
          .sort((a, b) => a[0] - b[0])
          .map((entry) => entry[1]),
      };
    });
  }

  _render() {
    if (!this.shadowRoot || !this._hass) {
      return;
    }
    const device = this._selectedDevice();
    const signature = device
      ? `${device.id}:${device.panels.length}:${this._spark}:${(this._days || []).length}`
      : "empty";
    if (signature !== this._signature || !this.shadowRoot.querySelector("ha-card")) {
      this._signature = signature;
      this._paint(device);
    }
    this._fill(device);
  }

  _paint(device) {
    const hass = this._hass;
    const panels = device ? device.panels : [];
    const panelHtml = panels
      .map((panel, index) => {
        const color = PANEL_COLORS[index % PANEL_COLORS.length];
        return `<button type="button" class="src" data-entity="${esc(panel.power || "")}" style="--c:${color}"><ha-icon icon="mdi:solar-panel"></ha-icon><span class="src-main"><span class="src-line"><span data-slot="plabel-${index}"></span><strong data-slot="power-${index}"></strong></span><span class="track"><span class="fill" data-slot="bar-${index}"></span></span></span></button>`;
      })
      .join("");
    const detailHtml = panels
      .map((panel, index) => {
        const color = PANEL_COLORS[index % PANEL_COLORS.length];
        const open = this._panelOpen(index);
        return `<article class="pcell${open ? " open" : ""}" data-panel="${index}" style="--c:${color}"><button type="button" class="phead" aria-expanded="${open ? "true" : "false"}"><ha-icon icon="mdi:solar-panel"></ha-icon><span data-slot="dlabel-${index}"></span><strong data-slot="dpower-${index}"></strong><i class="chev" aria-hidden="true"></i></button><div class="drawer"><div class="rows">${panelRows(panel, index, hass)}</div></div></article>`;
      })
      .join("");
    const choices = this._deviceList()
      .map((item) => `<option value="${esc(item.id)}">${esc(item.name)}</option>`)
      .join("");
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; container-type: inline-size; --accent: #f6b21a; --line: color-mix(in srgb, var(--primary-text-color) 8%, transparent); --tile: color-mix(in srgb, var(--primary-text-color) 5.5%, var(--card-background-color)); }
        ha-card { display: block; padding: 16px 16px 14px; background: var(--card-background-color, transparent); color: var(--primary-text-color); }
        ha-icon { display: inline-flex; align-items: center; justify-content: center; flex: none; --mdc-icon-size: 18px; width: 18px; height: 18px; color: var(--accent); }
        .top, .src, .pill, .stat, .rows div, .control, .scale, .legend, .phead, .src-line, .foldbar { display: flex; }
        .top { justify-content: space-between; gap: 12px; align-items: center; }
        .who { display: flex; gap: 12px; align-items: center; min-width: 0; }
        .mark { width: 42px; height: 42px; border-radius: 14px; display: grid; place-items: center; flex: none; background: color-mix(in srgb, var(--accent) 18%, transparent); }
        .mark ha-icon { --mdc-icon-size: 24px; width: 24px; height: 24px; }
        h2 { margin: 0; font-size: 1.2rem; font-weight: 700; letter-spacing: -0.03em; }
        .sub, .muted, .kicker { color: var(--secondary-text-color); }
        .sub { margin: 2px 0 0; font-size: 0.86rem; }
        .muted { margin: 8px 0; font-size: 0.82rem; }
        .rule { height: 3px; margin: 12px 0 0; border-radius: 99px; background: var(--accent); }
        .stack { display: flex; flex-direction: column; gap: 12px; margin-top: 14px; }
        .pill { align-items: center; gap: 8px; border: 0; border-radius: 999px; padding: 6px 12px 6px 10px; font: inherit; cursor: pointer; }
        .pill-copy { display: flex; flex-direction: column; align-items: flex-start; line-height: 1.15; }
        .pill strong { font-size: 0.84rem; }
        .pill .kicker { font-size: 0.66rem; font-weight: 600; }
        .pill::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; box-shadow: 0 0 0 4px color-mix(in srgb, currentColor 18%, transparent); }
        .pill.on { color: var(--success-color, #2f9e44); background: color-mix(in srgb, var(--success-color, #2f9e44) 14%, transparent); }
        .pill.off { color: var(--error-color, #c62828); background: color-mix(in srgb, var(--error-color, #c62828) 14%, transparent); }
        .stage, .charts, .chips, .pcards { display: grid; gap: 10px; }
        .tile, .stat, .control, .pcell { border: 0; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 7%, transparent); }
        .tile { background: var(--tile); border-radius: 20px; padding: 14px; }
        .flow { display: grid; grid-template-columns: minmax(0, 1.35fr) 34px 52px 18px minmax(92px, 0.72fr); gap: 6px; align-items: stretch; min-height: 156px; }
        .inputs { display: grid; grid-auto-rows: 1fr; min-width: 0; height: 100%; }
        .src { align-items: center; gap: 8px; width: 100%; height: 100%; border: 0; background: transparent; color: inherit; font: inherit; cursor: pointer; text-align: left; padding: 0; }
        .src ha-icon, .phead ha-icon { color: var(--c, var(--accent)); flex: none; }
        .src-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }
        .src-line { align-items: baseline; gap: 8px; }
        .src strong, .rows strong, .phead strong { margin-left: auto; font-variant-numeric: tabular-nums; }
        .track { display: block; height: 3px; border-radius: 99px; background: color-mix(in srgb, var(--c) 22%, transparent); }
        .fill { display: block; height: 100%; width: 0; border-radius: 99px; background: var(--c); }
        .joins { width: 100%; height: 100%; }
        .joins path { fill: none; stroke: var(--accent); stroke-width: 1.7; vector-effect: non-scaling-stroke; }
        .hub, .arrow, .sink { align-self: center; }
        .hub { width: 52px; height: 52px; border-radius: 16px; display: grid; place-items: center; background: color-mix(in srgb, var(--accent) 14%, var(--card-background-color)); border: 1px solid color-mix(in srgb, var(--accent) 50%, transparent); }
        .hub ha-icon { --mdc-icon-size: 26px; width: 26px; height: 26px; }
        .arrow { width: 16px; height: 2px; border-radius: 99px; background: #3ddc84; position: relative; }
        .arrow::after { content: ""; position: absolute; right: -1px; top: -4px; border: 5px solid transparent; border-left-color: #3ddc84; }
        .sink { display: flex; align-items: center; gap: 8px; border: 0; border-radius: 16px; background: color-mix(in srgb, var(--primary-text-color) 4%, var(--card-background-color)); color: inherit; font: inherit; cursor: pointer; padding: 10px; text-align: left; }
        .sink ha-icon { --mdc-icon-size: 26px; width: 26px; height: 26px; }
        .sink strong { display: block; margin-top: 2px; font-size: 1.05rem; font-variant-numeric: tabular-nums; }
        .gauge { display: grid; justify-items: center; align-content: center; gap: 2px; }
        .gtitle { color: var(--primary-text-color); font-weight: 700; font-size: 0.86rem; }
        .gwrap { position: relative; width: min(100%, 230px); }
        .gwrap svg { width: 100%; height: auto; display: block; filter: drop-shadow(0 10px 14px color-mix(in srgb, var(--accent) 22%, transparent)); }
        .garc { fill: none; stroke-width: 12; stroke-linecap: round; }
        .needle { fill: var(--card-background-color); stroke: var(--primary-text-color); stroke-width: 2.5; }
        .gnum { position: absolute; left: 0; right: 0; bottom: 0; text-align: center; font-size: 1.55rem; font-weight: 700; letter-spacing: -0.04em; font-variant-numeric: tabular-nums; cursor: pointer; }
        .scale { width: min(100%, 230px); justify-content: space-between; color: var(--secondary-text-color); font-size: 0.72rem; font-variant-numeric: tabular-nums; }
        .chips { grid-template-columns: repeat(3, minmax(0, 1fr)); }
        .stat { flex-direction: column; align-items: flex-start; gap: 3px; padding: 12px; border-radius: 18px; background: var(--tile); color: inherit; font: inherit; cursor: pointer; text-align: left; }
        .stat span { color: var(--secondary-text-color); font-size: 0.72rem; }
        .stat strong { font-size: 1.08rem; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; }
        .ico { width: 30px; height: 30px; border-radius: 10px; display: grid; place-items: center; margin-bottom: 4px; background: color-mix(in srgb, var(--accent) 16%, transparent); }
        .ico ha-icon { --mdc-icon-size: 16px; width: 16px; height: 16px; }
        .quiet { display: flex; align-items: stretch; }
        .quiet .stat { flex: 1; flex-direction: row; align-items: baseline; gap: 8px; background: transparent; box-shadow: none; border-radius: 0; padding: 0 12px; border-left: 1px solid var(--line); }
        .quiet .stat:first-child { border-left: 0; padding-left: 2px; }
        .quiet .stat strong { font-size: 0.92rem; }
        h3 { display: flex; align-items: center; gap: 6px; margin: 0 0 8px; font-size: 0.86rem; font-weight: 700; }
        .legend { gap: 10px; flex-wrap: wrap; margin: 0 0 6px; color: var(--secondary-text-color); font-size: 0.72rem; }
        .legend i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
        .plot { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: 8px; }
        .yaxis { display: flex; flex-direction: column; justify-content: space-between; height: 132px; color: var(--secondary-text-color); font-size: 0.66rem; font-variant-numeric: tabular-nums; text-align: right; }
        .plot svg { width: 100%; height: 132px; display: block; }
        .axis { display: flex; justify-content: space-between; gap: 4px; margin-top: 3px; color: var(--secondary-text-color); font-size: 0.66rem; font-variant-numeric: tabular-nums; }
        .line { fill: none; stroke: var(--accent); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
        .grid { stroke: color-mix(in srgb, var(--primary-text-color) 12%, transparent); stroke-width: 1; vector-effect: non-scaling-stroke; }
        .today { position: relative; }
        .badge { position: absolute; top: 10px; right: 12px; background: var(--accent); color: #241a04; border-radius: 999px; padding: 3px 8px; font-size: 0.75rem; font-weight: 700; cursor: pointer; }
        .days { display: flex; align-items: flex-end; gap: 6px; height: 148px; }
        .day { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 3px; font-size: 0.66rem; color: var(--secondary-text-color); text-align: center; }
        .day b { font-weight: 700; font-variant-numeric: tabular-nums; color: var(--primary-text-color); }
        .day i { display: block; width: 100%; max-width: 18px; border-radius: 99px; background: linear-gradient(180deg, #ffc14d, #f08c00); }
        .foldbar { align-items: center; justify-content: space-between; gap: 12px; }
        .foldbar h3 { margin: 0; }
        .textbtn { border: 0; border-radius: 999px; padding: 6px 12px; background: color-mix(in srgb, var(--accent) 16%, transparent); color: var(--accent); font: inherit; font-size: 0.75rem; font-weight: 700; cursor: pointer; }
        .pcell { background: var(--tile); border-radius: 18px; padding: 4px 12px; }
        .phead { align-items: center; gap: 8px; width: 100%; border: 0; background: transparent; color: inherit; font: inherit; font-weight: 700; cursor: pointer; text-align: left; padding: 10px 0; }
        .chev { display: inline-block; width: 7px; height: 7px; margin-left: 8px; border-right: 2px solid var(--secondary-text-color); border-bottom: 2px solid var(--secondary-text-color); transform: rotate(45deg); transition: transform 0.18s ease; flex: none; }
        .pcell.open .chev { transform: rotate(225deg); margin-top: 4px; }
        .drawer { display: grid; grid-template-rows: 0fr; transition: grid-template-rows 0.22s ease; }
        .pcell.open .drawer { grid-template-rows: 1fr; }
        .rows { overflow: hidden; min-height: 0; }
        .pcell:not(.open) .rows { pointer-events: none; }
        .rows ha-icon { color: var(--i, var(--accent)); }
        .rows div { align-items: center; gap: 8px; padding: 7px 0; border-top: 1px solid var(--line); cursor: pointer; }
        .rows span { color: var(--secondary-text-color); }
        .control { align-items: center; gap: 12px; padding: 8px 8px 8px 14px; border-radius: 20px; background: var(--tile); }
        .control .who { font-weight: 700; }
        .control label { margin-left: auto; display: flex; flex-direction: column; gap: 4px; min-width: 150px; }
        .control .kicker { display: flex; align-items: center; gap: 4px; }
        label.pick { display: flex; flex-direction: column; gap: 4px; }
        select { width: 100%; padding: 8px 10px; border-radius: 12px; border: 1px solid color-mix(in srgb, var(--primary-text-color) 14%, transparent); background: var(--card-background-color); color: var(--primary-text-color); font: inherit; font-weight: 700; }
        .empty { display: flex; flex-direction: column; align-items: center; gap: 8px; padding: 28px 12px; text-align: center; color: var(--secondary-text-color); }
        @container (min-width: 680px) {
          .stage { grid-template-columns: 1.4fr 0.8fr; }
          .charts { grid-template-columns: 1.15fr 0.85fr; }
          .pcards { grid-template-columns: 1fr 1fr; }
        }
      </style>
      <ha-card>
        ${
          device
            ? `<div class="top"><div class="who"><span class="mark"><ha-icon icon="mdi:solar-power"></ha-icon></span><div><h2 data-slot="name"></h2><p class="sub" data-slot="sub"></p></div></div><button type="button" class="pill" data-entity=""><span class="pill-copy"><span class="kicker">${esc(t(hass, "inverter"))}</span><strong data-slot="online"></strong></span></button></div>
              <div class="rule"></div>
              <div class="stack">
              ${this._deviceList().length > 1 ? `<label class="pick">${esc(t(hass, "pick"))}<select data-slot="device">${choices}</select></label>` : ""}
              <div class="stage">
                <div class="tile flow"><div class="inputs">${panelHtml}</div>${joins(panels.length)}<div class="hub"><ha-icon icon="mdi:sine-wave"></ha-icon></div><div class="arrow"></div><button type="button" class="sink" data-entity=""><ha-icon icon="mdi:home-lightning-bolt"></ha-icon><span><span class="kicker">${esc(t(hass, "output"))}</span><strong data-slot="sink"></strong></span></button></div>
                <div class="tile gauge">
                  <span class="kicker gtitle">${esc(t(hass, "totalPower"))}</span>
                  <div class="gwrap"><svg viewBox="0 0 140 86" aria-hidden="true"><defs><linearGradient id="gauge-ink" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#e8590c"/><stop offset="46%" stop-color="#f6b21a"/><stop offset="100%" stop-color="#37b24d"/></linearGradient></defs><path class="garc" stroke="url(#gauge-ink)" d="M16,74 A54,54 0 0 1 124,74"/><circle class="needle" data-slot="needle" r="6" cx="16" cy="74"/></svg><strong class="gnum" data-entity="" data-slot="total"></strong></div>
                  <div class="scale"><span>0</span><span data-slot="gmax"></span></div>
                  <span class="kicker" data-slot="util"></span>
                </div>
              </div>
              <div class="chips">
                <button type="button" class="stat" data-entity=""><span class="ico"><ha-icon icon="mdi:white-balance-sunny"></ha-icon></span><span>${esc(t(hass, "todayEnergy"))}</span><strong data-slot="today"></strong></button>
                <button type="button" class="stat" data-entity=""><span class="ico"><ha-icon icon="mdi:cash"></ha-icon></span><span>${esc(t(hass, "earnings"))}</span><strong data-slot="earn"></strong></button>
                <button type="button" class="stat" data-entity=""><span class="ico"><ha-icon icon="mdi:piggy-bank-outline"></ha-icon></span><span>${esc(t(hass, "totalEarnings"))}</span><strong data-slot="earntot"></strong></button>
              </div>
              <div class="quiet">
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "peak"))}</span><strong data-slot="peak"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "month"))}</span><strong data-slot="month"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "year"))}</span><strong data-slot="year"></strong></button>
              </div>
              <section class="tile"><h3><ha-icon icon="mdi:flash"></ha-icon>${esc(t(hass, "history"))}</h3><div class="legend" data-slot="legend"></div><div class="chart" data-slot="spark"></div></section>
              <div class="charts">
                <section class="tile today"><h3><ha-icon icon="mdi:chart-areaspline"></ha-icon>${esc(t(hass, "todayChart"))}</h3><strong class="badge" data-slot="todaybadge"></strong><div data-slot="todaychart"></div></section>
                <section class="tile"><h3><ha-icon icon="mdi:chart-bar"></ha-icon>${esc(t(hass, "days"))}</h3><div class="days" data-slot="days"></div></section>
              </div>
              ${panels.length ? `<div class="foldbar"><h3><ha-icon icon="mdi:solar-panel"></ha-icon>${esc(t(hass, "panels"))}</h3><button type="button" class="textbtn" data-slot="fold">${esc(t(hass, "collapse"))}</button></div><div class="pcards">${detailHtml}</div>` : ""}
              <div class="control"><div class="who"><ha-icon icon="mdi:tune-variant"></ha-icon><span>${esc(t(hass, "control"))}</span></div><label><span class="kicker"><ha-icon icon="mdi:speedometer"></ha-icon>${esc(t(hass, "limit"))}</span><select data-slot="limit"></select></label></div>
              </div>`
            : `<div class="empty"><ha-icon icon="mdi:solar-power-variant-outline"></ha-icon><p>${esc(t(hass, "missing"))}</p></div>`
        }
      </ha-card>`;
    const root = this.shadowRoot;
    root.querySelector("ha-card").addEventListener("click", (event) => {
      const head = event.target.closest(".phead");
      if (head) {
        this._togglePanel(head.closest(".pcell"));
        return;
      }
      if (event.target.closest("[data-slot='fold']")) {
        const articles = [...root.querySelectorAll(".pcell")];
        const allOpen = articles.length > 0 && articles.every((article) => article.classList.contains("open"));
        this._setAllPanels(!allOpen);
        return;
      }
      const node = event.target.closest("[data-entity]");
      if (!node || !node.dataset.entity || event.target.closest("select")) {
        return;
      }
      this._more(node.dataset.entity);
    });
    const limit = root.querySelector("[data-slot='limit']");
    if (limit) {
      limit.addEventListener("focus", () => {
        this._selectLock = true;
      });
      limit.addEventListener("blur", () => {
        this._selectLock = false;
      });
      limit.addEventListener("change", () => {
        this._setLimit(limit.value);
      });
    }
    const picker = root.querySelector("[data-slot='device']");
    if (picker) {
      picker.addEventListener("change", () => {
        this._picked = picker.value;
        this._openPanels = null;
        this._signature = "";
        this._historyKey = "";
        this._render();
        this._refreshHistory(true);
      });
    }
  }

  _setText(slot, value) {
    const node = this.shadowRoot.querySelector(`[data-slot="${slot}"]`);
    if (node && node.textContent !== value) {
      node.textContent = value;
    }
    return node;
  }

  _fill(device) {
    if (!device) {
      return;
    }
    const hass = this._hass;
    const map = device.map;
    this._setText("name", device.name);
    const power = num(hass.states[map.total_power]);
    const shown = pretty(hass, map.total_power);
    this._setText("sub", power !== null && power > 1 ? `${shown} ${t(hass, "produced")}` : t(hass, "idle"));
    const total = this.shadowRoot.querySelector("[data-slot='total']");
    if (total) {
      total.textContent = shown;
      total.dataset.entity = map.total_power || "";
    }
    const online = hass.states[map.online];
    const isOn = Boolean(online && online.state === "on");
    this._setText("online", isOn ? t(hass, "online") : t(hass, "offline"));
    const pill = this.shadowRoot.querySelector(".pill");
    if (pill) {
      pill.dataset.entity = map.online || "";
      pill.classList.toggle("on", isOn);
      pill.classList.toggle("off", !isOn);
    }
    const cap = num(hass.states[map.max_power]);
    const width = power === null ? 0 : Math.max(0, Math.min(100, (power / Math.max(cap || power || 1, 1)) * 100));
    const needle = this.shadowRoot.querySelector("[data-slot='needle']");
    if (needle) {
      const angle = Math.PI * (1 - width / 100);
      needle.setAttribute("cx", (70 + 54 * Math.cos(angle)).toFixed(1));
      needle.setAttribute("cy", (74 - 54 * Math.sin(angle)).toFixed(1));
    }
    this._setText("sink", shown);
    const sinkButton = this.shadowRoot.querySelector(".sink");
    if (sinkButton) {
      sinkButton.dataset.entity = map.total_power || "";
    }
    this._setText("gmax", pretty(hass, map.max_power));
    const load = pretty(hass, map.power_percentage);
    this._setText("util", load === "—" ? load : `${t(hass, "load")} ${load}`);
    const links = [
      ["today", "energy_daily"],
      ["earn", "earnings_today"],
      ["peak", "peak_power_daily"],
      ["earntot", "earnings_total"],
      ["month", "energy_monthly"],
      ["year", "energy_yearly"],
    ];
    for (const [slot, key] of links) {
      const node = this._setText(slot, pretty(hass, map[key]));
      if (node && node.parentElement) {
        node.parentElement.dataset.entity = map[key] || "";
      }
    }
    const badge = this._setText("todaybadge", pretty(hass, map.energy_daily));
    if (badge) {
      badge.dataset.entity = map.energy_daily || "";
    }
    const maxPanel = Math.max(
      1,
      ...device.panels.map((panel) => num(hass.states[panel.power]) || 0)
    );
    device.panels.forEach((panel, index) => {
      const state = hass.states[panel.power];
      const label = `${t(hass, "input")} ${index + 1}`;
      this._setText(`plabel-${index}`, label);
      this._setText(`dlabel-${index}`, label);
      this._setText(`power-${index}`, pretty(hass, panel.power));
      this._setText(`dpower-${index}`, pretty(hass, panel.power));
      const bar = this.shadowRoot.querySelector(`[data-slot="bar-${index}"]`);
      const value = num(state);
      if (bar) {
        bar.style.width = `${value ? Math.max(8, (value / maxPanel) * 100) : 0}%`;
      }
      const button = bar && bar.closest(".src");
      if (button) {
        button.dataset.entity = panel.power || "";
      }
      this._setText(`dc-${index}`, pretty(hass, panel.input_voltage));
      this._setText(`grid-${index}`, pretty(hass, panel.grid_voltage));
      this._setText(`freq-${index}`, pretty(hass, panel.frequency));
      this._setText(`temp-${index}`, pretty(hass, panel.temperature));
      this._setText(`nrg-${index}`, pretty(hass, panel.energy));
      this._setText(`ppeak-${index}`, pretty(hass, panel.peak_power_daily));
    });
    const spark = this.shadowRoot.querySelector("[data-slot='spark']");
    if (spark) {
      spark.innerHTML = this._spark || `<p class="muted">${esc(t(hass, "noHistory"))}</p>`;
    }
    const legend = this.shadowRoot.querySelector("[data-slot='legend']");
    if (legend) {
      legend.innerHTML = this._legend || "";
    }
    const todayChart = this.shadowRoot.querySelector("[data-slot='todaychart']");
    if (todayChart) {
      todayChart.innerHTML = this._today || `<p class="muted">${esc(t(hass, "noHistory"))}</p>`;
    }
    const days = this.shadowRoot.querySelector("[data-slot='days']");
    if (days) {
      const rows = this._days || [];
      if (!rows.length) {
        days.innerHTML = `<p class="muted">${esc(t(hass, "noHistory"))}</p>`;
      } else {
        const max = Math.max(...rows.map((row) => row.value), 0.01);
        days.innerHTML = rows
          .map((row) => {
            const height = Math.max(8, (row.value / max) * 96);
            const shown = row.value >= 10 ? row.value.toFixed(0) : row.value.toFixed(1);
            return `<div class="day"><b>${esc(shown)}</b><i style="height:${height}px"></i><span>${esc(row.label)}</span><span>${esc(row.date || "")}</span></div>`;
          })
          .join("");
      }
    }
    const limit = this.shadowRoot.querySelector("[data-slot='limit']");
    if (limit && !this._selectLock && map.power_limit) {
      const state = hass.states[map.power_limit];
      const options = (state && state.attributes.options) || [];
      const current = state ? state.state : "";
      const html = options.map((option) => `<option value="${esc(option)}">${esc(option)}</option>`).join("");
      if (limit.dataset.options !== html) {
        limit.innerHTML = html;
        limit.dataset.options = html;
      }
      if (current && limit.value !== current) {
        limit.value = current;
      }
    }
    const picker = this.shadowRoot.querySelector("[data-slot='device']");
    if (picker && picker.value !== device.id) {
      picker.value = device.id;
    }
    this._syncFoldLabel();
    this._refreshHistory();
  }

  _panelOpen(index) {
    if (!this._openPanels) {
      return true;
    }
    return this._openPanels.has(index);
  }

  _capturePanels() {
    if (this._openPanels) {
      return;
    }
    this._openPanels = new Set(
      [...this.shadowRoot.querySelectorAll(".pcell")].map((article) => Number(article.dataset.panel))
    );
  }

  _applyPanel(article, open) {
    article.classList.toggle("open", open);
    const head = article.querySelector(".phead");
    if (head) {
      head.setAttribute("aria-expanded", open ? "true" : "false");
    }
  }

  _togglePanel(article) {
    if (!article) {
      return;
    }
    const index = Number(article.dataset.panel);
    this._capturePanels();
    const open = !this._openPanels.has(index);
    if (open) {
      this._openPanels.add(index);
    } else {
      this._openPanels.delete(index);
    }
    this._applyPanel(article, open);
    this._syncFoldLabel();
  }

  _setAllPanels(open) {
    const articles = [...this.shadowRoot.querySelectorAll(".pcell")];
    this._openPanels = new Set();
    articles.forEach((article) => {
      const index = Number(article.dataset.panel);
      if (open) {
        this._openPanels.add(index);
      }
      this._applyPanel(article, open);
    });
    this._syncFoldLabel();
  }

  _syncFoldLabel() {
    const articles = [...this.shadowRoot.querySelectorAll(".pcell")];
    if (!articles.length) {
      return;
    }
    const allOpen = articles.every((article) => article.classList.contains("open"));
    this._setText("fold", t(this._hass, allOpen ? "collapse" : "expand"));
  }

  _more(entityId) {
    const event = new Event("hass-more-info", { bubbles: true, composed: true });
    event.detail = { entityId };
    this.dispatchEvent(event);
  }

  async _setLimit(option) {
    const device = this._selectedDevice();
    if (!device || !device.map.power_limit || !option) {
      return;
    }
    await this._hass.callService("select", "select_option", {
      entity_id: device.map.power_limit,
      option,
    });
  }

  _refreshHistory(force) {
    const device = this._selectedDevice();
    if (!device || !this._hass || this._historyLoading) {
      return;
    }
    const panelIds = device.panels.map((panel) => panel.power).filter(Boolean).slice(0, 6);
    const key = `${device.id}:${device.map.total_power || ""}:${panelIds.join(",")}:${device.map.energy_daily || ""}:${device.map.total_energy || ""}`;
    if (!force && this._historyKey === key && Date.now() - (this._historyAt || 0) < 300000) {
      return;
    }
    this._historyLoading = true;
    this._historyKey = key;
    const hass = this._hass;
    const powerId = device.map.total_power;
    const energyId = device.map.total_energy;
    const jobs = [];
    const powerIds = [powerId, ...panelIds].filter(Boolean);
    if (powerIds.length) {
      const start = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
      jobs.push(
        hass
          .callApi(
            "GET",
            `history/period/${start}?filter_entity_id=${encodeURIComponent(powerIds.join(","))}&minimal_response`
          )
          .then((payload) => {
            const lists = Array.isArray(payload) ? payload : [];
            const series = powerIds.map((_, index) => ({
              color: index === 0 ? "#f6b21a" : PANEL_COLORS[(index - 1) % PANEL_COLORS.length],
              wide: index === 0,
              name: index === 0 ? t(hass, "total") : `${t(hass, "input")} ${index}`,
              points: thin(pointsFromRows(lists[index] || []), 160),
            }));
            this._spark = multiChart(series, language(hass));
            this._legend = series
              .map(
                (item) =>
                  `<span><i style="background:${item.color}"></i>${esc(item.name)}</span>`
              )
              .join("");
          })
          .catch(() => {
            this._spark = "";
            this._legend = "";
          })
      );
    }
    if (device.map.energy_daily) {
      const start = new Date();
      start.setHours(0, 0, 0, 0);
      jobs.push(
        hass
          .callApi(
            "GET",
            `history/period/${start.toISOString()}?filter_entity_id=${encodeURIComponent(device.map.energy_daily)}&minimal_response`
          )
          .then((payload) => {
            this._today = sparkline(thin(pointsFromHistory(payload), 180), language(hass));
          })
          .catch(() => {
            this._today = "";
          })
      );
    }
    if (energyId) {
      const start = new Date();
      start.setHours(0, 0, 0, 0);
      start.setDate(start.getDate() - 6);
      jobs.push(
        hass
          .callWS({
            type: "recorder/statistics_during_period",
            start_time: start.toISOString(),
            statistic_ids: [energyId],
            period: "day",
            types: ["change"],
          })
          .then((payload) => {
            const rows = (payload && payload[energyId]) || [];
            const lang = language(hass);
            this._days = rows.map((row) => {
              const when = new Date(row.start);
              return {
                label: when.toLocaleDateString(lang, { weekday: "short" }),
                date: when.toLocaleDateString(lang, { day: "2-digit", month: "2-digit" }),
                value: Number(row.change) || 0,
              };
            });
          })
          .catch(() => {
            this._days = [];
          })
      );
    }
    Promise.all(jobs)
      .then(() => {
        this._historyAt = Date.now();
        this._signature = "";
        this._render();
      })
      .finally(() => {
        this._historyLoading = false;
      });
  }
}

class EnvertechInverterCardEditor extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
    this._paint();
  }

  set hass(hass) {
    this._hass = hass;
    this._paint();
    if (!this._loaded) {
      this._loaded = true;
      hass
        .callWS({ type: "config/device_registry/list" })
        .then(async (devices) => {
          const entities = await hass.callWS({ type: "config/entity_registry/list" });
          const ids = new Set(
            entities
              .filter((entity) => entity.platform === "envertech_inverter" && entity.device_id)
              .map((entity) => entity.device_id)
          );
          this._devices = devices
            .filter((device) => ids.has(device.id))
            .map((device) => ({
              id: device.id,
              name: device.name_by_user || device.name || device.id,
            }));
          this._paint();
        })
        .catch(() => {
          this._devices = [];
          this._paint();
        });
    }
  }

  _paint() {
    if (!this._hass) {
      return;
    }
    const devices = this._devices || [];
    const selected = (this._config && this._config.device) || (devices[0] && devices[0].id) || "";
    const signature = `${devices.map((device) => device.id).join(",")}|${selected}`;
    if (signature === this._signature && this.querySelector("select, p")) {
      return;
    }
    this._signature = signature;
    this.innerHTML = `<div style="padding:16px;display:flex;flex-direction:column;gap:8px"><label>${esc(
      t(this._hass, "pick")
    )}</label><select>${devices
      .map(
        (device) =>
          `<option value="${esc(device.id)}"${device.id === selected ? " selected" : ""}>${esc(device.name)}</option>`
      )
      .join("")}</select><p style="color:var(--secondary-text-color);margin:0">${esc(
      t(this._hass, "missing")
    )}</p></div>`;
    const note = this.querySelector("p");
    if (note) {
      note.hidden = devices.length > 0;
    }
    const select = this.querySelector("select");
    if (!select) {
      return;
    }
    select.hidden = devices.length === 0;
    select.addEventListener("change", () => {
      this.dispatchEvent(
        new CustomEvent("config-changed", {
          detail: { config: { ...(this._config || {}), device: select.value } },
          bubbles: true,
          composed: true,
        })
      );
    });
  }
}

if (!customElements.get("envertech-inverter-card")) {
  customElements.define("envertech-inverter-card", EnvertechInverterCard);
}
if (!customElements.get("envertech-inverter-card-editor")) {
  customElements.define("envertech-inverter-card-editor", EnvertechInverterCardEditor);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "envertech-inverter-card")) {
  window.customCards.push({
    type: "envertech-inverter-card",
    name: "Envertech Inverter",
    description:
      "Live power, panels, earnings and the power limit for one Envertech inverter.",
    preview: true,
    documentationURL: "https://github.com/JImmyB0nes/Envertech_local",
  });
}
