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
  "#f0a202",
  "#3d8bfd",
  "#2f9e44",
  "#ae3ec9",
  "#e03131",
  "#0ca678",
  "#f76707",
  "#4263eb",
];

const TEXT = {
  en: {
    missing: "No Envertech inverter is set up yet.",
    produced: "being produced",
    idle: "No production right now",
    today: "Today",
    earnings: "Earnings today",
    totalEarnings: "Total earnings",
    peak: "Peak today",
    month: "This month",
    year: "This year",
    limit: "Power limit",
    details: "Panel details",
    history: "Power, last 24 hours",
    days: "Energy, last 7 days",
    pick: "Inverter",
    noHistory: "No history yet",
    dc: "DC voltage",
    grid: "Grid voltage",
    freq: "Frequency",
    temp: "Temperature",
    energy: "Energy",
    panelPeak: "Peak",
  },
  de: {
    missing: "Noch kein Envertech-Wechselrichter eingerichtet.",
    produced: "werden erzeugt",
    idle: "Gerade keine Erzeugung",
    today: "Heute",
    earnings: "Ertrag heute",
    totalEarnings: "Ertrag gesamt",
    peak: "Spitze heute",
    month: "Dieser Monat",
    year: "Dieses Jahr",
    limit: "Leistungsgrenze",
    details: "Panel-Details",
    history: "Leistung, letzte 24 Stunden",
    days: "Energie, letzte 7 Tage",
    pick: "Wechselrichter",
    noHistory: "Noch keine Historie",
    dc: "DC-Spannung",
    grid: "Netzspannung",
    freq: "Frequenz",
    temp: "Temperatur",
    energy: "Energie",
    panelPeak: "Spitze",
  },
  pl: {
    missing: "Nie skonfigurowano jeszcze falownika Envertech.",
    produced: "jest wytwarzane",
    idle: "Brak produkcji",
    today: "Dzisiaj",
    earnings: "Zysk dzisiaj",
    totalEarnings: "Zysk łącznie",
    peak: "Szczyt dzisiaj",
    month: "Ten miesiąc",
    year: "Ten rok",
    limit: "Limit mocy",
    details: "Szczegóły paneli",
    history: "Moc, ostatnie 24 godziny",
    days: "Energia, ostatnie 7 dni",
    pick: "Falownik",
    noHistory: "Brak historii",
    dc: "Napięcie DC",
    grid: "Napięcie sieci",
    freq: "Częstotliwość",
    temp: "Temperatura",
    energy: "Energia",
    panelPeak: "Szczyt",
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

function pointsFromHistory(payload) {
  const rows = Array.isArray(payload) ? payload[0] || [] : [];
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

function sparkline(points) {
  if (points.length < 2) {
    return "";
  }
  const width = 320;
  const height = 96;
  const minT = points[0].t;
  const maxT = points[points.length - 1].t;
  const maxV = Math.max(...points.map((point) => point.v), 1);
  const coords = points.map((point) => {
    const x = ((point.t - minT) / (maxT - minT || 1)) * (width - 4) + 2;
    const y = height - 6 - (point.v / maxV) * (height - 12);
    return [x, y];
  });
  const line = coords
    .map((coord, index) => `${index ? "L" : "M"}${coord[0].toFixed(1)},${coord[1].toFixed(1)}`)
    .join(" ");
  const last = coords[coords.length - 1];
  const area = `${line} L${last[0].toFixed(1)},${height} L${coords[0][0].toFixed(1)},${height} Z`;
  return `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><path d="${area}" class="area"></path><path d="${line}" class="line"></path></svg>`;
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
        return `<button type="button" class="panel" data-entity="${esc(panel.power || "")}" style="--c:${color}"><span class="track"><span class="fill" data-slot="bar-${index}"></span></span><span data-slot="plabel-${index}"></span><strong data-slot="power-${index}"></strong></button>`;
      })
      .join("");
    const detailHtml = panels
      .map((panel, index) => {
        return `<details><summary data-slot="dlabel-${index}"></summary><div class="rows">
          <div><span>${esc(t(hass, "dc"))}</span><strong data-slot="dc-${index}"></strong></div>
          <div><span>${esc(t(hass, "grid"))}</span><strong data-slot="grid-${index}"></strong></div>
          <div><span>${esc(t(hass, "freq"))}</span><strong data-slot="freq-${index}"></strong></div>
          <div><span>${esc(t(hass, "temp"))}</span><strong data-slot="temp-${index}"></strong></div>
          <div><span>${esc(t(hass, "energy"))}</span><strong data-slot="nrg-${index}"></strong></div>
          <div><span>${esc(t(hass, "panelPeak"))}</span><strong data-slot="ppeak-${index}"></strong></div>
        </div></details>`;
      })
      .join("");
    const choices = this._deviceList()
      .map((item) => `<option value="${esc(item.id)}">${esc(item.name)}</option>`)
      .join("");
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        ha-card { padding: 16px; }
        .top, .stat, .panel, .rows div { display: flex; }
        .top { justify-content: space-between; gap: 12px; align-items: flex-start; }
        h2 { margin: 0; font-size: 1.15rem; font-weight: 600; }
        .sub, .muted { color: var(--secondary-text-color); }
        .sub { margin: 4px 0 0; }
        .pill { border-radius: 999px; padding: 4px 10px; font-size: 0.85rem; background: var(--secondary-background-color); cursor: pointer; }
        .pill.on { color: var(--success-color, #2f9e44); }
        .pill.off { color: var(--error-color, #e03131); }
        .power { margin: 14px 0 6px; font-size: 2rem; font-weight: 700; letter-spacing: -0.03em; cursor: pointer; }
        .meter { height: 8px; border-radius: 999px; background: var(--divider-color); overflow: hidden; }
        .meter > span { display: block; height: 100%; width: 0; background: #f0a202; }
        .stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 14px 0; }
        .stat { flex-direction: column; gap: 2px; padding: 8px; border-radius: 12px; background: var(--secondary-background-color); cursor: pointer; text-align: left; border: 0; color: inherit; font: inherit; }
        .stat strong { font-size: 1rem; }
        .panels { display: grid; grid-template-columns: repeat(auto-fit, minmax(72px, 1fr)); gap: 8px; margin: 8px 0 14px; }
        .panel { flex-direction: column; align-items: center; gap: 4px; border: 0; background: transparent; color: inherit; font: inherit; cursor: pointer; }
        .track { width: 18px; height: 72px; border-radius: 999px; background: var(--divider-color); display: flex; align-items: flex-end; overflow: hidden; }
        .fill { width: 100%; height: 0; background: var(--c); }
        h3 { margin: 12px 0 6px; font-size: 0.95rem; font-weight: 600; }
        svg { width: 100%; height: 96px; display: block; }
        .area { fill: color-mix(in srgb, #f0a202 35%, transparent); }
        .line { fill: none; stroke: #f0a202; stroke-width: 2; }
        .days { display: flex; align-items: flex-end; gap: 6px; height: 96px; }
        .day { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 4px; font-size: 0.75rem; color: var(--secondary-text-color); }
        .day i { display: block; width: 100%; border-radius: 6px 6px 2px 2px; background: #f0a202; height: 0; }
        details { margin-top: 6px; }
        summary { cursor: pointer; }
        .rows { flex-direction: column; gap: 4px; padding: 6px 0 8px; }
        .rows div { justify-content: space-between; gap: 12px; }
        label.limit, label.pick { display: flex; flex-direction: column; gap: 4px; margin-top: 12px; }
        select { width: 100%; padding: 8px; border-radius: 8px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
        .empty { padding: 8px 0; }
      </style>
      <ha-card>
        ${
          device
            ? `<div class="top"><div><h2 data-slot="name"></h2><p class="sub" data-slot="sub"></p></div><button type="button" class="pill" data-entity="" data-slot="online"></button></div>
              ${this._deviceList().length > 1 ? `<label class="pick">${esc(t(hass, "pick"))}<select data-slot="device">${choices}</select></label>` : ""}
              <div class="power" data-entity="" data-slot="total"></div>
              <div class="meter"><span data-slot="meter"></span></div>
              <p class="muted" data-slot="util"></p>
              <div class="panels">${panelHtml}</div>
              <div class="stats">
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "today"))}</span><strong data-slot="today"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "earnings"))}</span><strong data-slot="earn"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "peak"))}</span><strong data-slot="peak"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "totalEarnings"))}</span><strong data-slot="earntot"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "month"))}</span><strong data-slot="month"></strong></button>
                <button type="button" class="stat" data-entity=""><span>${esc(t(hass, "year"))}</span><strong data-slot="year"></strong></button>
              </div>
              <h3>${esc(t(hass, "history"))}</h3>
              <div data-slot="spark"></div>
              <h3>${esc(t(hass, "days"))}</h3>
              <div class="days" data-slot="days"></div>
              <h3>${esc(t(hass, "details"))}</h3>
              ${detailHtml}
              <label class="limit">${esc(t(hass, "limit"))}<select data-slot="limit"></select></label>`
            : `<p class="empty">${esc(t(hass, "missing"))}</p>`
        }
      </ha-card>`;
    const root = this.shadowRoot;
    root.querySelector("ha-card").addEventListener("click", (event) => {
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
    const pill = this._setText("online", pretty(hass, map.online));
    if (pill) {
      pill.dataset.entity = map.online || "";
      pill.classList.toggle("on", online && online.state === "on");
      pill.classList.toggle("off", !online || online.state !== "on");
    }
    const cap = num(hass.states[map.max_power]);
    const width = power === null ? 0 : Math.max(0, Math.min(100, (power / Math.max(cap || power || 1, 1)) * 100));
    const meter = this.shadowRoot.querySelector("[data-slot='meter']");
    if (meter) {
      meter.style.width = `${width}%`;
    }
    this._setText("util", pretty(hass, map.power_percentage));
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
    const maxPanel = Math.max(
      1,
      ...device.panels.map((panel) => num(hass.states[panel.power]) || 0)
    );
    device.panels.forEach((panel, index) => {
      const state = hass.states[panel.power];
      const name = state && state.attributes.friendly_name;
      const match = name && name.match(/P\d+/i);
      this._setText(`plabel-${index}`, match ? match[0].toUpperCase() : `P${index + 1}`);
      this._setText(`dlabel-${index}`, match ? match[0].toUpperCase() : `P${index + 1}`);
      this._setText(`power-${index}`, pretty(hass, panel.power));
      const bar = this.shadowRoot.querySelector(`[data-slot="bar-${index}"]`);
      const value = num(state);
      if (bar) {
        bar.style.height = `${value ? Math.max(4, (value / maxPanel) * 100) : 0}%`;
      }
      const button = bar && bar.closest(".panel");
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
    const days = this.shadowRoot.querySelector("[data-slot='days']");
    if (days) {
      const rows = this._days || [];
      if (!rows.length) {
        days.innerHTML = `<p class="muted">${esc(t(hass, "noHistory"))}</p>`;
      } else {
        const max = Math.max(...rows.map((row) => row.value), 0.01);
        days.innerHTML = rows
          .map((row) => {
            const height = Math.max(4, (row.value / max) * 72);
            return `<div class="day"><i style="height:${height}px"></i><span>${esc(row.label)}</span></div>`;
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
    this._refreshHistory();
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
    const key = `${device.id}:${device.map.total_power || ""}:${device.map.total_energy || ""}`;
    if (!force && this._historyKey === key && Date.now() - (this._historyAt || 0) < 300000) {
      return;
    }
    this._historyLoading = true;
    this._historyKey = key;
    const hass = this._hass;
    const powerId = device.map.total_power;
    const energyId = device.map.total_energy;
    const jobs = [];
    if (powerId) {
      const start = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
      jobs.push(
        hass
          .callApi(
            "GET",
            `history/period/${start}?filter_entity_id=${encodeURIComponent(powerId)}&minimal_response`
          )
          .then((payload) => {
            const points = pointsFromHistory(payload);
            const step = Math.max(1, Math.ceil(points.length / 240));
            const slim = points.filter((_, index) => index % step === 0);
            this._spark = sparkline(slim);
          })
          .catch(() => {
            this._spark = "";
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
            this._days = rows.map((row) => ({
              label: new Date(row.start).toLocaleDateString(language(hass), { weekday: "short" }),
              value: Number(row.change) || 0,
            }));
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
