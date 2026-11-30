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

const REMEMBER_KEYS = new Set([
  "max_power",
  "energy_daily",
  "energy_monthly",
  "energy_yearly",
  "earnings_today",
  "earnings_total",
  "peak_power_daily",
]);

const DAILY_KEYS = new Set(["energy_daily", "earnings_today", "peak_power_daily"]);

const INVERTER_WATTS = 2000;
const EVT1000_WATTS = 1000;
const EVT1000_FIRMWARE = "127/125";
const EVT2000SE_FIRMWARE = "164/125";
const PANEL_WATTS = 500;

// Same families as power.py: serial[0] + serial[2]. The last step is the rating.
// This is only a fallback: whenever the inverter entity is reachable, the
// rating is read from its "rated_power" attribute instead, so a new hardware
// family added to power.py cannot leave the card showing a wrong cap.
const LIMIT_PROFILES = {
  "34": [150, 200, 300, 350, 360, 400],
  "35": [300, 400, 600, 700, 720, 800],
  "36": [600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000],
  "37": [300, 400, 600, 700, 720, 800, 820, 900, 1000],
  "38": [600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000],
  "39": [150, 200, 300, 350, 360, 400, 410, 450, 500],
  "40": [600, 800, 1200, 1400, 1440, 1600],
  "41": [600, 800, 1200, 1400, 1440, 1600, 1640, 1800],
  "42": [600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000, 2400],
  "43": [150, 200, 300, 350],
  "44": [150, 200, 300, 350, 360, 400, 410],
  "45": [150, 200, 300, 350, 360, 400, 410, 450],
  "46": [600, 800, 1200, 1400, 1440, 1600, 1640, 1800, 2000, 2400, 2500],
};

const PROFILE_MODELS = {
  "34": "EVT400",
  "35": "EVT800",
  "36": "EVT2000SE",
  "37": "EVT1000",
  "38": "EVT2000SE",
  "39": "EVT500",
  "40": "EVT1600",
  "41": "EVT1800",
  "42": "EVT2400",
  "43": "EVT350",
  "44": "EVT410",
  "45": "EVT450",
  "46": "EVT2500",
};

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
    at: "at",
    perDay: "avg per day",
    ofRated: "share of rated power",
    monthElapsed: "month elapsed",
    yearElapsed: "year elapsed",
    limit: "Power limit",
    model: "Model",
    details: "Panel details",
    history: "Power, last 24 hours",
    days: "Production, last 7 days",
    monthChart: "Production this month",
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
    overview: "Overview",
    names: "Input names",
    cardDescription:
      "Live power, panels, earnings and the power limit for an Envertech inverter. Several inverters open on a combined overview.",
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
    at: "um",
    perDay: "Ø pro Tag",
    ofRated: "Anteil der Nennleistung",
    monthElapsed: "Monat verstrichen",
    yearElapsed: "Jahr verstrichen",
    limit: "Leistungsbegrenzung",
    model: "Modell",
    details: "Panel-Details",
    history: "Leistung, letzte 24 Stunden",
    days: "Produktion, letzte 7 Tage",
    monthChart: "Monatserzeugung",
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
    overview: "Gesamtübersicht",
    names: "Eingangsnamen",
    cardDescription:
      "Live-Leistung, Eingänge, Ertrag und die Leistungsbegrenzung eines Envertech-Wechselrichters. Mehrere Wechselrichter öffnen die Gesamtübersicht.",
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
    at: "o godz.",
    perDay: "średnio na dobę",
    ofRated: "udział mocy znamionowej",
    monthElapsed: "miesiąc upłynął",
    yearElapsed: "rok upłynął",
    limit: "Limit mocy",
    model: "Model",
    details: "Szczegóły paneli",
    history: "Moc, ostatnie 24 godziny",
    days: "Produkcja, ostatnie 7 dni",
    monthChart: "Produkcja w tym miesiącu",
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
    overview: "Podsumowanie",
    names: "Nazwy wejść",
    cardDescription:
      "Moc na żywo, wejścia, uzysk i limit mocy falownika Envertech. Kilka falowników otwiera wspólne podsumowanie.",
  },
};

function languageCode(raw) {
  const code = String(raw || "en").toLowerCase().split(/[-_]/)[0];
  return TEXT[code] ? code : "en";
}

function language(hass) {
  const raw = (hass && hass.locale && hass.locale.language) || (hass && hass.language) || "en";
  return languageCode(raw);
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

function pointsFromRows(rows, zeroMissing) {
  if (!Array.isArray(rows)) {
    return [];
  }
  return rows
    .map((row) => {
      if (!row || typeof row !== "object") {
        return null;
      }
      const raw = row.s !== undefined ? row.s : row.state;
      let value = Number(raw);
      if (!Number.isFinite(value)) {
        if (zeroMissing && (raw === "unavailable" || raw === "unknown")) {
          value = 0;
        } else {
          return null;
        }
      }
      let time = NaN;
      if (row.last_changed) {
        time = new Date(row.last_changed).getTime();
      } else if (row.last_updated) {
        time = new Date(row.last_updated).getTime();
      } else if (row.lu !== undefined || row.lc !== undefined) {
        time = stampMs(row.lu !== undefined ? row.lu : row.lc);
      }
      return { t: time, v: value };
    })
    .filter((point) => point && Number.isFinite(point.t) && Number.isFinite(point.v));
}

function stampMs(value) {
  if (typeof value === "number") {
    return value < 1e12 ? value * 1000 : value;
  }
  const numeric = Number(value);
  if (Number.isFinite(numeric) && String(value).trim() !== "" && !String(value).includes("-")) {
    return numeric < 1e12 ? numeric * 1000 : numeric;
  }
  const parsed = new Date(value).getTime();
  return parsed;
}

function thin(points, max) {
  if (points.length <= max) {
    return points;
  }
  const step = Math.ceil(points.length / max);
  const kept = points.filter((_, index) => index % step === 0);
  const last = points[points.length - 1];
  if (kept[kept.length - 1] !== last) {
    kept.push(last);
  }
  return kept;
}

function sortedPoints(rows, zeroMissing) {
  return pointsFromRows(rows, zeroMissing).sort((a, b) => a.t - b.t);
}

function rowsForIds(payload, ids) {
  const lists = Array.isArray(payload) ? payload : [];
  const nonempty = lists.filter((rows) => Array.isArray(rows) && rows.length);
  const located = new Map();
  let identified = 0;
  for (const rows of nonempty) {
    const id = rows[0] && rows[0].entity_id;
    if (id) {
      located.set(String(id).toLowerCase(), rows);
      identified += 1;
    }
  }
  if (nonempty.length && identified === nonempty.length) {
    return ids.map((id) => located.get(String(id).toLowerCase()) || []);
  }
  if (lists.length === ids.length) {
    return ids.map((_, index) => (Array.isArray(lists[index]) ? lists[index] : []));
  }
  return ids.map(() => []);
}

function holdSum(series) {
  const stamps = [];
  const seen = new Set();
  for (const points of series) {
    for (const point of points) {
      if (!seen.has(point.t)) {
        seen.add(point.t);
        stamps.push(point.t);
      }
    }
  }
  stamps.sort((a, b) => a - b);
  const cursor = series.map(() => 0);
  const last = series.map(() => 0);
  const started = series.map(() => false);
  const out = [];
  for (const time of stamps) {
    let total = 0;
    for (let index = 0; index < series.length; index += 1) {
      const points = series[index];
      while (cursor[index] < points.length && points[cursor[index]].t <= time) {
        last[index] = points[cursor[index]].v;
        started[index] = true;
        cursor[index] += 1;
      }
      if (started[index]) {
        total += last[index];
      }
    }
    out.push({ t: time, v: total });
  }
  return out;
}

function peakSince(points, midnight) {
  let peak = null;
  for (const point of points) {
    if (point.t < midnight) {
      continue;
    }
    if (peak === null || point.v > peak.v) {
      peak = point;
    }
  }
  return peak;
}

function peakMoment(shown, stored, storedAt, live) {
  if (!Number.isFinite(shown)) {
    return null;
  }
  if (Number.isFinite(stored) && Number.isFinite(storedAt) && Math.abs(shown - stored) < 0.5) {
    return storedAt;
  }
  if (
    Number.isFinite(stored) &&
    Number.isFinite(live) &&
    shown > stored + 0.5 &&
    Math.abs(shown - live) < 0.5
  ) {
    return Date.now();
  }
  return null;
}

function dayFraction(start, end) {
  const span = end - start;
  if (!(span > 0)) {
    return 0;
  }
  return Math.max(0, Math.min(100, ((Date.now() - start.getTime()) / span) * 100));
}

function wholeDay(now) {
  const day = new Date(now);
  day.setHours(0, 0, 0, 0);
  return day;
}

function daysInto(start, now) {
  return Math.max(1, Math.round((wholeDay(now) - wholeDay(start)) / 86400000) + 1);
}

function localMidnight() {
  const start = new Date();
  start.setHours(0, 0, 0, 0);
  return start.getTime();
}

function freshPeak(stored, storedAt, midnight) {
  if (!Number.isFinite(stored) || !Number.isFinite(storedAt) || !Number.isFinite(midnight)) {
    return null;
  }
  if (storedAt < midnight) {
    return null;
  }
  return { value: stored, at: storedAt };
}

function livePanels(panels, isLive) {
  const list = Array.isArray(panels) ? panels : [];
  const tagged = list.map((panel, index) => {
    const base = panel && typeof panel === "object" ? panel : {};
    const known = Number.isInteger(base.panelIndex) ? base.panelIndex : index;
    return Object.assign({}, base, { hardwareIndex: known });
  });
  // Nothing answering means nothing to show. Falling back to the whole
  // registry made the input count follow whatever was ever registered, so a
  // phantom that only ever existed in the registry appeared every night.
  return tagged.filter((panel) => isLive(panel, panel.hardwareIndex));
}

function rowMate(index, count) {
  if (!Number.isInteger(index) || index < 0 || index >= count || count < 2) {
    return null;
  }
  const mate = index % 2 === 0 ? index + 1 : index - 1;
  return mate >= 0 && mate < count ? mate : null;
}

function monthSoFar(now) {
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  start.setDate(1);
  const today = new Date(now);
  today.setHours(0, 0, 0, 0);
  const count = Math.round((today.getTime() - start.getTime()) / 86400000) + 1;
  return { start, count: Math.max(1, count) };
}

function daySeries(origin, count, buckets, lang, withWeekday) {
  const bag = buckets || new Map();
  return Array.from({ length: count }, (_, index) => {
    const when = new Date(origin);
    when.setDate(origin.getDate() + index);
    when.setHours(0, 0, 0, 0);
    return {
      label: withWeekday ? when.toLocaleDateString(lang, { weekday: "short" }) : String(when.getDate()),
      date: when.toLocaleDateString(lang, { day: "2-digit", month: "2-digit" }),
      value: bag.get(when.getTime()) || 0,
    };
  });
}

function dayBars(rows, lang) {
  if (!rows.length) {
    return "";
  }
  const max = Math.max(...rows.map((row) => row.value), 0.01);
  return rows
    .map((row) => {
      const height = Math.max(4, (Math.max(row.value, 0) / max) * 96);
      const digits = Math.abs(row.value) >= 10 ? 0 : 1;
      const shown = row.value.toLocaleString(lang || "en", {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
      const tip = `${row.label} ${row.date || ""}`.trim();
      return `<div class="day" data-tip="${esc(tip)}" data-value="${esc(`${shown} kWh`)}"><b>${esc(shown)}</b><i style="height:${height}px"></i><span>${esc(row.label)}</span><span>${esc(row.date || "")}</span></div>`;
    })
    .join("");
}

function shareWidth(value, full) {
  if (!Number.isFinite(value) || value <= 0 || !(full > 0)) {
    return 0;
  }
  return Math.min(100, (value / full) * 100);
}

function profileKey(serial) {
  const text = String(serial == null ? "" : serial).trim();
  if (text.length < 3) {
    return "";
  }
  const key = text.charAt(0) + text.charAt(2);
  return Object.prototype.hasOwnProperty.call(LIMIT_PROFILES, key) ? key : "";
}

function serialFromUniqueId(uniqueId) {
  const match = String(uniqueId || "").match(/_([0-9A-Fa-f]{8})_(?:P\d+_)?[a-z0-9_]+$/);
  return match ? match[1] : "";
}

function inverterWatts(serial, firmware) {
  const steps = LIMIT_PROFILES[profileKey(serial)];
  if (steps) {
    return steps[steps.length - 1];
  }
  return firmware === EVT1000_FIRMWARE ? EVT1000_WATTS : INVERTER_WATTS;
}

function ratedPowerOf(hass, device) {
  const entity = device && device.map && device.map.max_power;
  const state = entity && hass && hass.states ? hass.states[entity] : null;
  const raw = state && state.attributes ? state.attributes.rated_power : null;
  // A number published as a string must not silently fall back to the model
  // profile, so a numeric text is read as a number here.
  const value = typeof raw === "string" ? Number(raw.trim()) : raw;
  return Number.isFinite(value) ? Number(value) : null;
}

function deviceRatedWatts(hass, device) {
  const published = ratedPowerOf(hass, device);
  if (published !== null) {
    return published;
  }
  return inverterWatts(device && device.serial, firmwareOf(hass, device));
}

function inverterModel(serial, firmware, registryModel) {
  const named = PROFILE_MODELS[profileKey(serial)];
  if (named) {
    return named;
  }
  if (firmware === EVT1000_FIRMWARE) {
    return "EVT1000";
  }
  if (firmware === EVT2000SE_FIRMWARE) {
    return "EVT2000SE";
  }
  if (typeof registryModel === "string" && registryModel.startsWith("EVT")) {
    return registryModel;
  }
  return "";
}

function firmwareOf(hass, device) {
  const entity = device && device.map && device.map.firmware_version;
  const state = entity && hass && hass.states ? hass.states[entity] : null;
  if (!state || state.state === "unknown" || state.state === "unavailable") {
    return "";
  }
  return state.state;
}

function ratedWatts(inverters, hass) {
  if (Array.isArray(inverters)) {
    return inverters.reduce(
      (sum, device) => sum + deviceRatedWatts(hass, device),
      0
    );
  }
  const count = Number.isFinite(inverters) && inverters > 0 ? inverters : 0;
  return count * INVERTER_WATTS;
}

function firstEntity(devices, key) {
  for (const device of devices) {
    if (device.map[key]) {
      return device.map[key];
    }
  }
  return "";
}

function formatLike(hass, entityId, value) {
  if (!Number.isFinite(value)) {
    return "—";
  }
  const state = entityId && hass.states[entityId];
  if (state && typeof hass.formatEntityState === "function") {
    const override = String(Math.round(value * 1000) / 1000);
    try {
      const formatted = hass.formatEntityState(state, override);
      const dead = state.state === "unavailable" || state.state === "unknown";
      const ignored = dead && formatted === hass.formatEntityState(state);
      if (formatted && !ignored) {
        return formatted;
      }
    } catch (err) {
      return formatPlain(hass, state, value);
    }
  }
  return formatPlain(hass, state, value);
}

function formatPlain(hass, state, value) {
  const attributes = (state && state.attributes) || {};
  const unit = attributes.unit_of_measurement || "";
  const lang = language(hass);
  if (attributes.device_class === "monetary") {
    const fromUnit = /^[A-Z]{3}$/.test(unit) ? unit : "";
    const currency = fromUnit || (hass.config && hass.config.currency) || "";
    if (/^[A-Z]{3}$/.test(currency)) {
      try {
        return value.toLocaleString(lang, {
          style: "currency",
          currency,
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        });
      } catch (err) {
        return unit ? `${value.toLocaleString(lang)} ${unit}` : value.toLocaleString(lang);
      }
    }
  }
  const digits = unit === "W" ? 0 : unit === "%" ? 1 : 2;
  const text = value.toLocaleString(lang, {
    minimumFractionDigits: unit === "%" ? 0 : digits,
    maximumFractionDigits: digits,
  });
  return unit ? `${text} ${unit}` : text;
}

function formatMeasure(value, unit, lang) {
  if (!Number.isFinite(value)) {
    return "—";
  }
  const locale = lang || "en";
  if (unit === "W") {
    if (Math.abs(value) >= 1000) {
      return `${(value / 1000).toLocaleString(locale, { maximumFractionDigits: 2 })} kW`;
    }
    return `${Math.round(value).toLocaleString(locale)} W`;
  }
  return `${value.toLocaleString(locale, { maximumFractionDigits: 2 })} ${unit}`;
}

function valueAt(points, time) {
  if (!points.length || time < points[0].t) {
    return null;
  }
  let last = null;
  for (const point of points) {
    if (point.t <= time + 1) {
      last = point.v;
    } else {
      break;
    }
  }
  return last;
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

function axisNumber(value, unit, lang) {
  const locale = lang || "en";
  if (unit === "W") {
    if (value >= 1000) {
      return `${(value / 1000).toLocaleString(locale, { maximumFractionDigits: 1 })} kW`;
    }
    return `${Math.round(value).toLocaleString(locale)} W`;
  }
  const digits = value >= 10 ? 0 : 1;
  return `${value.toLocaleString(locale, { maximumFractionDigits: digits })} ${unit}`;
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
    const low = Math.min(current[1], next[1]);
    const high = Math.max(current[1], next[1]);
    const clampY = (value) => Math.min(high, Math.max(low, value));
    const c1x = current[0] + (next[0] - previous[0]) / 6;
    const c1y = clampY(current[1] + (next[1] - previous[1]) / 6);
    const c2x = next[0] - (after[0] - current[0]) / 6;
    const c2y = clampY(next[1] - (after[1] - current[1]) / 6);
    line += ` C${c1x.toFixed(1)},${c1y.toFixed(1)} ${c2x.toFixed(1)},${c2y.toFixed(1)} ${next[0].toFixed(1)},${next[1].toFixed(1)}`;
  }
  return line;
}

const PANEL_STORE = "envertech-inverter-card-panels";

function readPanelStore() {
  try {
    const parsed = JSON.parse(localStorage.getItem(PANEL_STORE) || "{}");
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      return {};
    }
    return parsed;
  } catch (err) {
    return {};
  }
}

function writePanelStore(map) {
  try {
    localStorage.setItem(PANEL_STORE, JSON.stringify(map));
  } catch (err) {
    return;
  }
}

function plot(svg, yLabels, xLabels) {
  const y = yLabels.map((label) => `<span>${esc(label)}</span>`).join("");
  const x = xLabels.map((label) => `<span>${esc(label)}</span>`).join("");
  return `<div class="plot"><div class="yaxis">${y}</div><div class="plot-main">${svg}<div class="hair"></div><div class="axis">${x}</div></div></div>`;
}

function sparkline(points, lang, name) {
  if (points.length < 2) {
    return { html: "", meta: null };
  }
  const width = 320;
  const height = 120;
  const pad = 2;
  const minT = points[0].t;
  const maxT = points[points.length - 1].t;
  const top = niceCeiling(Math.max(...points.map((point) => point.v)));
  const coords = points.map((point) => {
    const x = ((point.t - minT) / (maxT - minT || 1)) * (width - pad * 2) + pad;
    const y = height - 8 - (point.v / top) * (height - 16);
    return [x, y];
  });
  const line = curve(coords);
  const last = coords[coords.length - 1];
  const area = `${line} L${last[0].toFixed(1)},${height} L${coords[0][0].toFixed(1)},${height} Z`;
  const svg = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="envertech-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f6b21a" stop-opacity="0.45"/><stop offset="100%" stop-color="#f6b21a" stop-opacity="0"/></linearGradient></defs><path d="${area}" fill="url(#envertech-fill)"></path><path d="${line}" class="line" vector-effect="non-scaling-stroke"></path></svg>`;
  const yLabels = [top, top / 2, 0].map((value) => axisNumber(value, "kWh", lang));
  const xLabels = [0, 0.5, 1].map((part) => clockLabel(minT + (maxT - minT) * part, lang));
  return {
    html: plot(svg, yLabels, xLabels),
    meta: {
      width,
      pad,
      minT,
      maxT,
      unit: "kWh",
      series: [{ name: name || "", color: "#f6b21a", points }],
    },
  };
}

function multiChart(series, lang) {
  const width = 360;
  const height = 128;
  const pad = 4;
  const usable = series.filter((item) => item.points.length > 1);
  if (!usable.length) {
    return { html: "", meta: null };
  }
  const all = usable.flatMap((item) => item.points);
  const minT = Math.min(...all.map((point) => point.t));
  const maxT = Math.max(...all.map((point) => point.t));
  const top = niceCeiling(Math.max(...all.map((point) => point.v)));
  const toCoords = (points) =>
    points.map((point) => [
      ((point.t - minT) / (maxT - minT || 1)) * (width - pad * 2) + pad,
      height - 8 - (point.v / top) * (height - 16),
    ]);
  const grids = [0.25, 0.5, 0.75]
    .map((part) => {
      const y = (height - 8 - part * (height - 16)).toFixed(1);
      return `<line x1="${pad}" y1="${y}" x2="${width - pad}" y2="${y}" class="grid"/>`;
    })
    .join("");
  const ordered = [...usable.filter((item) => !item.wide), ...usable.filter((item) => item.wide)];
  const paths = ordered
    .map((item) => {
      const coords = toCoords(item.points);
      return `<path d="${curve(coords)}" fill="none" stroke="${item.color}" stroke-width="${item.wide ? 2.6 : 1.5}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;
    })
    .join("");
  const total = usable.find((item) => item.wide);
  let area = "";
  if (total) {
    const areaCoords = toCoords(total.points);
    const end = areaCoords[areaCoords.length - 1];
    area = `<path d="${curve(areaCoords)} L${end[0].toFixed(1)},${height} L${areaCoords[0][0].toFixed(1)},${height} Z" fill="url(#envertech-band)"></path>`;
  }
  const svg = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="envertech-band" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#f6b21a" stop-opacity="0.28"/><stop offset="100%" stop-color="#f6b21a" stop-opacity="0"/></linearGradient></defs>${area}${grids}${paths}</svg>`;
  const yLabels = [top, top / 2, 0].map((value) => axisNumber(value, "W", lang));
  const xLabels = [0, 0.25, 0.5, 0.75, 1].map((part) => clockLabel(minT + (maxT - minT) * part, lang));
  return {
    html: plot(svg, yLabels, xLabels),
    meta: {
      width,
      pad,
      minT,
      maxT,
      unit: "W",
      series: usable.map((item) => ({
        name: item.name,
        color: item.color,
        points: item.points,
        panelIndex: item.panelIndex,
      })),
    },
  };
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
    const next = config || {};
    const previous = (this._config && this._config.device) || "";
    const saved = next.device || "";
    this._config = next;
    if (previous !== saved) {
      this._picked = "";
      this._panelDevice = "";
      this._spark = "";
      this._sparkMeta = null;
      this._today = "";
      this._todayMeta = null;
      this._days = [];
      this._month = [];
      this._legend = "";
      this._combinedPeak = null;
      this._combinedPeakAt = null;
      this._historyKey = "";
      this._signature = "";
    }
    if (this.shadowRoot && this._hass) {
      const blocked = this._historyLoading;
      this._render();
      if (blocked) {
        this._refreshHistory(true);
      }
    }
  }

  set hass(hass) {
    this._hass = hass;
    this._armClock();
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
    this._armClock();
    if (this._hass) {
      this._render();
    }
  }

  disconnectedCallback() {
    if (this._timer) {
      clearInterval(this._timer);
      this._timer = null;
    }
    if (this._widthWatch) {
      this._widthWatch.disconnect();
      this._widthWatch = null;
    }
  }

  _armClock() {
    if (this._timer) {
      return;
    }
    this._clockDay = new Date().toDateString();
    this._timer = setInterval(() => this._onClock(), 30000);
  }

  _onClock() {
    if (!this._hass || !this.shadowRoot) {
      return;
    }
    const day = new Date().toDateString();
    if (day !== this._clockDay) {
      this._clockDay = day;
      this._historyAt = 0;
      this._signature = "";
    }
    this._render();
  }

  _storedPeak() {
    const peak = freshPeak(
      Number.isFinite(this._combinedPeak) ? this._combinedPeak : null,
      Number.isFinite(this._combinedPeakAt) ? this._combinedPeakAt : null,
      localMidnight()
    );
    return peak || { value: null, at: null };
  }

  _deviceList() {
    return this._devices || [];
  }

  _wantedId() {
    if (this._picked) {
      return this._picked;
    }
    if (this._config && this._config.device) {
      return this._config.device;
    }
    return "";
  }

  _view() {
    const devices = this._deviceList();
    const wanted = this._wantedId();
    const known = devices.some((item) => item.id === wanted);
    if (devices.length > 1 && (!wanted || wanted === "all" || !known)) {
      return { overview: true, device: null, devices };
    }
    const device = devices.find((item) => item.id === wanted) || devices[0] || null;
    return { overview: false, device, devices };
  }

  _read(entityId, key) {
    const state = entityId && this._hass.states[entityId];
    const value = num(state);
    const keep = REMEMBER_KEYS.has(key);
    if (!this._lastGood) {
      this._lastGood = new Map();
    }
    const day = DAILY_KEYS.has(key) ? new Date().toDateString() : "";
    if (value !== null) {
      if (keep) {
        this._lastGood.set(entityId, { value, day });
      }
      return value;
    }
    if (!keep) {
      return null;
    }
    const saved = this._lastGood.get(entityId);
    // An entity that no longer exists must not report its last value forever.
    const stillThere = Boolean(entityId && this._hass && this._hass.states[entityId]);
    if (saved && saved.day === day && stillThere) {
      return saved.value;
    }
    return null;
  }

  _sum(devices, key) {
    let total = 0;
    let any = false;
    for (const device of devices) {
      const value = this._read(device.map[key], key);
      if (value === null) {
        continue;
      }
      any = true;
      total += value;
    }
    return any ? total : null;
  }

  _selectedDevice() {
    return this._view().device;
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
    // A registry call that never settles would otherwise leave the card
    // without devices until it is mounted again.
    const within = (promise, ms) =>
      Promise.race([
        promise,
        new Promise((_resolve, reject) => {
          setTimeout(() => reject(new Error("registry call timed out")), ms);
        }),
      ]);
    const [entities, devices] = await Promise.all([
      within(hass.callWS({ type: "config/entity_registry/list" }), 15000),
      within(hass.callWS({ type: "config/device_registry/list" }), 15000),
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
      let serial = "";
      for (const entry of entries) {
        const uniqueId = entry.unique_id || "";
        if (!serial) {
          serial = serialFromUniqueId(uniqueId);
        }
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
        serial,
        model: (device && device.model) || "",
        map,
        panels: [...panels.entries()]
          .sort((a, b) => a[0] - b[0])
          .map(([index, fields]) => Object.assign({ panelIndex: index }, fields)),
      };
    });
  }

  _shownPanels(device) {
    if (!device) {
      return [];
    }
    const hass = this._hass;
    return livePanels(device.panels, (panel) => num(hass.states[panel.power]) !== null);
  }

  _inputName(device, index) {
    const stored = this._config && this._config.inputs && device && this._config.inputs[device.id];
    const custom = stored && stored[index];
    const text = typeof custom === "string" ? custom.trim().slice(0, 40) : "";
    return text || `${t(this._hass, "input")} ${index + 1}`;
  }

  _syncPanelDevice(deviceId) {
    if (!deviceId || this._panelDevice === deviceId) {
      return;
    }
    this._panelDevice = deviceId;
    const saved = readPanelStore()[deviceId];
    if (!Array.isArray(saved)) {
      this._openPanels = null;
      return;
    }
    this._openPanels = new Set(
      saved.filter((index) => Number.isInteger(index) && index >= 0 && index < 32)
    );
  }

  _rememberPanels() {
    const id = this._panelDevice;
    if (!id) {
      return;
    }
    const map = readPanelStore();
    map[id] = this._openPanels ? [...this._openPanels].sort((left, right) => left - right) : [];
    writePanelStore(map);
  }

  _showDevice(id) {
    if (!id || id === this._wantedId()) {
      return;
    }
    this._picked = id;
    this._panelDevice = "";
    this._spark = "";
    this._sparkMeta = null;
    this._today = "";
    this._todayMeta = null;
    this._days = [];
    this._month = [];
    this._legend = "";
    this._combinedPeak = null;
    this._combinedPeakAt = null;
    this._signature = "";
    this._historyKey = "";
    const blocked = this._historyLoading;
    this._render();
    if (blocked) {
      this._refreshHistory(true);
    }
  }

  _nameSeries(view) {
    if (!view || view.overview || !view.device || !this._sparkMeta || !this._sparkMeta.series) {
      return;
    }
    this._sparkMeta.series.forEach((item) => {
      if (item.panelIndex !== undefined) {
        item.name = this._inputName(view.device, item.panelIndex);
      }
    });
    this._legend = this._sparkMeta.series
      .map((item) => `<span><i style="background:${item.color}"></i>${esc(item.name)}</span>`)
      .join("");
  }

  _render() {
    if (!this.shadowRoot || !this._hass) {
      return;
    }
    const view = this._view();
    if (view.device) {
      this._syncPanelDevice(view.device.id);
    }
    const device = view.device;
    const lang = language(this._hass);
    const signature = view.overview
      ? `all:${lang}:${view.devices.map((item) => item.id).join(",")}:${this._spark || ""}:${(this._days || []).length}:${(this._month || []).length}`
      : device
        ? `${device.id}:${lang}:${this._shownPanels(device).length}:${this._spark || ""}:${(this._days || []).length}:${(this._month || []).length}`
        : "empty";
    if (signature !== this._signature || !this.shadowRoot.querySelector("ha-card")) {
      this._signature = signature;
      this._paint(view);
    }
    this._fill(view);
    this._watchWidth();
    this._pairOpenRows();
  }

  _paint(view) {
    const hass = this._hass;
    const overview = Boolean(view && view.overview);
    const device = view && view.device;
    const devices = (view && view.devices) || this._deviceList();
    const panels = !overview && device ? this._shownPanels(device) : [];
    const sources = overview ? devices : panels;
    const sourceHtml = sources
      .map((source, index) => {
        const hw = Number.isInteger(source.hardwareIndex) ? source.hardwareIndex : index;
        const color = PANEL_COLORS[hw % PANEL_COLORS.length];
        const entity = overview ? source.map.total_power || "" : source.power || "";
        const icon = overview ? "mdi:solar-power" : "mdi:solar-panel";
        const jump = overview ? ` data-device="${esc(source.id)}"` : "";
        const cap = overview
          ? `<span class="src-meta"><span class="cap model" data-slot="pmodel-${index}" hidden></span><span class="cap" data-slot="pcap-${index}" hidden></span></span>`
          : "";
        return `<button type="button" class="src"${jump} data-entity="${esc(entity)}" style="--c:${color}"><ha-icon icon="${icon}"></ha-icon><span class="src-main"><span class="src-line"><span class="src-name" data-slot="plabel-${index}"></span><strong data-slot="power-${index}"></strong>${cap}</span><span class="track"><span class="fill" data-slot="bar-${index}"></span></span></span></button>`;
      })
      .join("");
    const detailHtml = panels
      .map((panel, index) => {
        const hw = Number.isInteger(panel.hardwareIndex) ? panel.hardwareIndex : index;
        const color = PANEL_COLORS[hw % PANEL_COLORS.length];
        const open = this._panelOpen(hw);
        return `<article class="pcell${open ? " open" : ""}" data-panel="${index}" data-hw="${hw}" style="--c:${color}"><button type="button" class="phead" aria-expanded="${open ? "true" : "false"}"><ha-icon icon="mdi:solar-panel"></ha-icon><span data-slot="dlabel-${index}"></span><strong data-slot="dpower-${index}"></strong><i class="chev" aria-hidden="true"></i></button><div class="drawer"><div class="rows">${panelRows(panel, index, hass)}</div></div></article>`;
      })
      .join("");
    const choices = [
      devices.length > 1 ? `<option value="all">${esc(t(hass, "overview"))}</option>` : "",
      ...devices.map((item) => `<option value="${esc(item.id)}">${esc(item.name)}</option>`),
    ].join("");
    const ready = overview || Boolean(device);
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; container-type: inline-size; --accent: #f6b21a; --line: color-mix(in srgb, var(--primary-text-color) 8%, transparent); --tile: color-mix(in srgb, var(--primary-text-color) 5.5%, var(--card-background-color)); }
        ha-card { position: relative; display: block; padding: 16px 16px 14px; background: var(--card-background-color, transparent); color: var(--primary-text-color); }
        ha-icon { display: inline-flex; align-items: center; justify-content: center; flex: none; --mdc-icon-size: 18px; width: 18px; height: 18px; color: var(--accent); }
        .top, .src, .pill, .stat, .rows div, .control, .scale, .legend, .phead, .src-line, .foldbar { display: flex; }
        .top { justify-content: space-between; gap: 12px; align-items: center; }
        .who { display: flex; gap: 12px; align-items: center; min-width: 0; }
        .mark { width: 42px; height: 42px; border-radius: 14px; display: grid; place-items: center; flex: none; background: color-mix(in srgb, var(--accent) 18%, transparent); }
        .mark ha-icon { --mdc-icon-size: 24px; width: 24px; height: 24px; }
        .who > div { min-width: 0; }
        h2 { margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 1.2rem; font-weight: 700; letter-spacing: -0.03em; }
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
        .pill.mix { color: var(--accent); background: color-mix(in srgb, var(--accent) 16%, transparent); }
        .stage, .charts, .chips, .pcards { display: grid; gap: 10px; }
        .tile, .stat, .control, .pcell { border: 0; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 7%, transparent); }
        .tile { background: var(--tile); border-radius: 20px; padding: 14px; }
        .flow { display: grid; grid-template-columns: minmax(0, 1.35fr) 34px 52px 18px minmax(92px, 0.72fr); gap: 6px; align-items: stretch; min-height: 156px; }
        .inputs { display: grid; grid-auto-rows: 1fr; min-width: 0; height: 100%; }
        .src { align-items: center; gap: 8px; width: 100%; height: 100%; border: 0; background: transparent; color: inherit; font: inherit; cursor: pointer; text-align: left; padding: 0; }
        .src ha-icon, .phead ha-icon { color: var(--c, var(--accent)); flex: none; }
        .src-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; }
        .src-line { align-items: center; gap: 4px 8px; min-width: 0; flex-wrap: wrap; }
        .src-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1 1 auto; min-width: 3.2rem; }
        .src-meta { display: flex; flex-wrap: wrap; gap: 4px; flex: 1 0 100%; }
        .src-meta:not(:has(.cap:not([hidden]))) { display: none; }
        .cap { flex: none; padding: 1px 7px; border-radius: 999px; background: color-mix(in srgb, var(--c, var(--accent)) 16%, transparent); color: var(--secondary-text-color); font-size: 0.68rem; font-weight: 700; font-variant-numeric: tabular-nums; }
        .cap[hidden] { display: none; }
        .src strong, .rows strong, .phead strong { margin-left: auto; font-variant-numeric: tabular-nums; white-space: nowrap; }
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
        .gnum { position: absolute; left: 0; right: 0; bottom: 0; text-align: center; font-size: clamp(1.05rem, 4.2cqi, 1.55rem); font-weight: 700; letter-spacing: -0.04em; font-variant-numeric: tabular-nums; cursor: pointer; }
        .scale { width: min(100%, 230px); justify-content: space-between; color: var(--secondary-text-color); font-size: 0.72rem; font-variant-numeric: tabular-nums; }
        .chips { grid-template-columns: repeat(3, minmax(0, 1fr)); }
        .stat { flex-direction: column; align-items: flex-start; gap: 3px; padding: 12px; border-radius: 18px; background: var(--tile); color: inherit; font: inherit; cursor: pointer; text-align: left; }
        .stat span { color: var(--secondary-text-color); font-size: 0.72rem; }
        .stat strong { max-width: 100%; overflow-wrap: anywhere; font-size: 1.08rem; font-variant-numeric: tabular-nums; letter-spacing: -0.03em; }
        .ico { width: 30px; height: 30px; border-radius: 10px; display: grid; place-items: center; margin-bottom: 4px; background: color-mix(in srgb, var(--accent) 16%, transparent); }
        .ico ha-icon { --mdc-icon-size: 16px; width: 16px; height: 16px; }
        .quiet { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
        .quiet .stat { flex-direction: column; align-items: flex-start; gap: 4px; padding: 10px 12px 12px; border-radius: 16px; background: color-mix(in srgb, var(--primary-text-color) 3%, var(--card-background-color)); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 7%, transparent); }
        .quiet .stat .qhead { display: flex; align-items: center; gap: 6px; }
        .quiet .stat .qhead ha-icon { --mdc-icon-size: 14px; width: 14px; height: 14px; color: var(--accent); }
        .quiet .stat .qhead span { color: var(--secondary-text-color); font-size: 0.72rem; }
        .quiet .stat strong { font-size: 1rem; }
        .quiet .stat .qsub { color: var(--secondary-text-color); font-size: 0.7rem; min-height: 1em; font-variant-numeric: tabular-nums; }
        .quiet .stat .qsub[hidden] { display: none; }
        .quiet .meter { width: 100%; height: 4px; margin-top: 2px; border-radius: 99px; overflow: hidden; background: color-mix(in srgb, var(--primary-text-color) 12%, transparent); }
        .quiet .meter i { display: block; height: 100%; border-radius: 99px; background: var(--accent); transition: width 0.3s ease; }
        .quiet .meter.ink i { background: linear-gradient(90deg, #f6b21a, #37b24d); }
        h3 { display: flex; align-items: center; gap: 6px; margin: 0 0 8px; font-size: 0.86rem; font-weight: 700; }
        .legend { gap: 10px; flex-wrap: wrap; margin: 0 0 6px; color: var(--secondary-text-color); font-size: 0.72rem; }
        .legend i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
        .plot { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: 8px; }
        .plot-main { position: relative; }
        .hair { position: absolute; top: 0; width: 1px; height: 132px; background: color-mix(in srgb, var(--primary-text-color) 55%, transparent); pointer-events: none; display: none; }
        .tip { position: absolute; z-index: 6; pointer-events: none; min-width: 148px; max-width: 260px; padding: 8px 10px; border-radius: 12px; background: var(--card-background-color); color: var(--primary-text-color); box-shadow: 0 10px 28px color-mix(in srgb, #000 32%, transparent), inset 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 14%, transparent); font-size: 0.75rem; }
        .tip[hidden] { display: none; }
        .tip strong { display: block; margin-bottom: 4px; }
        .tip span { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 1px 0; }
        .tip i { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 6px; flex: none; }
        .tip b { font-variant-numeric: tabular-nums; }
        .yaxis { display: flex; flex-direction: column; justify-content: space-between; height: 132px; color: var(--secondary-text-color); font-size: 0.66rem; font-variant-numeric: tabular-nums; text-align: right; }
        .plot svg { width: 100%; height: 132px; display: block; }
        .axis { display: flex; justify-content: space-between; gap: 4px; margin-top: 3px; color: var(--secondary-text-color); font-size: 0.66rem; font-variant-numeric: tabular-nums; }
        .line { fill: none; stroke: var(--accent); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
        .grid { stroke: color-mix(in srgb, var(--primary-text-color) 12%, transparent); stroke-width: 1; vector-effect: non-scaling-stroke; }
        .today { position: relative; }
        .badge { position: absolute; top: 10px; right: 12px; background: var(--accent); color: #241a04; border-radius: 999px; padding: 3px 8px; font-size: 0.75rem; font-weight: 700; cursor: pointer; }
        .days { display: flex; align-items: flex-end; gap: 6px; height: 148px; }
        .monthbox { position: relative; }
        .days.month { height: 112px; gap: 2px; }
        .days.month .day { gap: 2px; }
        .days.month b, .days.month .day span + span { display: none; }
        .days.month .day i { max-width: none; }
        .day { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; height: 100%; gap: 3px; font-size: 0.66rem; color: var(--secondary-text-color); text-align: center; cursor: default; }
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
        @container (max-width: 520px) {
          .chips { grid-template-columns: 1fr; }
          .quiet { grid-template-columns: 1fr; }
          .control { flex-wrap: wrap; }
          .control label { width: 100%; min-width: 0; margin-left: 0; }
        }
        @container (min-width: 680px) {
          .stage { grid-template-columns: 1.4fr 0.8fr; }
          .charts { grid-template-columns: 1.15fr 0.85fr; }
          .pcards { grid-template-columns: 1fr 1fr; }
        }
      </style>
      <ha-card>
        ${
          ready
            ? `<div class="tip" data-slot="tip" hidden></div><div class="top"><div class="who"><span class="mark"><ha-icon icon="mdi:solar-power"></ha-icon></span><div><h2 data-slot="name"></h2><p class="sub" data-slot="sub"></p></div></div><button type="button" class="pill" data-entity=""><span class="pill-copy"><span class="kicker">${esc(t(hass, "inverter"))}</span><strong data-slot="online"></strong></span></button></div>
              <div class="rule"></div>
              <div class="stack">
              ${devices.length > 1 ? `<label class="pick">${esc(t(hass, "pick"))}<select data-slot="device">${choices}</select></label>` : ""}
              <div class="stage">
                <div class="tile flow"><div class="inputs">${sourceHtml}</div>${joins(sources.length)}<div class="hub"><ha-icon icon="mdi:sine-wave"></ha-icon></div><div class="arrow"></div><button type="button" class="sink" data-entity=""><ha-icon icon="mdi:home-lightning-bolt"></ha-icon><span><span class="kicker">${esc(t(hass, "output"))}</span><strong data-slot="sink"></strong></span></button></div>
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
                <button type="button" class="stat" data-entity=""><span class="qhead"><ha-icon icon="mdi:arrow-collapse-up"></ha-icon><span>${esc(t(hass, "peak"))}</span></span><strong data-slot="peak"></strong><span class="qsub" data-slot="peaksub" hidden></span><span class="meter ink"><i data-slot="peakbar" style="width:0%"></i></span></button>
                <button type="button" class="stat" data-entity=""><span class="qhead"><ha-icon icon="mdi:calendar-range"></ha-icon><span>${esc(t(hass, "month"))}</span></span><strong data-slot="month"></strong><span class="qsub" data-slot="monthsub" hidden></span><span class="meter"><i data-slot="monthbar" style="width:0%"></i></span></button>
                <button type="button" class="stat" data-entity=""><span class="qhead"><ha-icon icon="mdi:calendar-blank"></ha-icon><span>${esc(t(hass, "year"))}</span></span><strong data-slot="year"></strong><span class="qsub" data-slot="yearsub" hidden></span><span class="meter"><i data-slot="yearbar" style="width:0%"></i></span></button>
              </div>
              <section class="tile"><h3><ha-icon icon="mdi:flash"></ha-icon>${esc(t(hass, "history"))}</h3><div class="legend" data-slot="legend"></div><div class="chart" data-slot="spark"></div></section>
              <div class="charts">
                <section class="tile today"><h3><ha-icon icon="mdi:chart-areaspline"></ha-icon>${esc(t(hass, "todayChart"))}</h3><strong class="badge" data-slot="todaybadge"></strong><div data-slot="todaychart"></div></section>
                <section class="tile"><h3><ha-icon icon="mdi:chart-bar"></ha-icon>${esc(t(hass, "days"))}</h3><div class="days" data-slot="days"></div></section>
              </div>
              <section class="tile monthbox"><h3><ha-icon icon="mdi:calendar-month"></ha-icon>${esc(t(hass, "monthChart"))}</h3><strong class="badge" data-slot="monthbadge" hidden></strong><div class="days month" data-slot="monthdays"></div></section>
              ${panels.length ? `<div class="foldbar"><h3><ha-icon icon="mdi:solar-panel"></ha-icon>${esc(t(hass, "panels"))}</h3><button type="button" class="textbtn" data-slot="fold">${esc(t(hass, "expand"))}</button></div><div class="pcards">${detailHtml}</div>` : ""}
              ${overview ? "" : `<div class="control"><div class="who"><ha-icon icon="mdi:tune-variant"></ha-icon><span>${esc(t(hass, "control"))}</span></div><label><span class="kicker"><ha-icon icon="mdi:speedometer"></ha-icon>${esc(t(hass, "limit"))}</span><select data-slot="limit"></select></label></div>`}
              </div>`
            : `<div class="empty"><ha-icon icon="mdi:solar-power-variant-outline"></ha-icon><p>${esc(t(hass, "missing"))}</p></div>`
        }
      </ha-card>`;
    const root = this.shadowRoot;
    const card = root.querySelector("ha-card");
    card.addEventListener("pointermove", (event) => this._hover(event));
    card.addEventListener("pointerleave", () => this._hideTip());
    card.addEventListener("click", (event) => {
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
      const source = event.target.closest(".src");
      if (source && source.dataset.device) {
        this._showDevice(source.dataset.device);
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
        this._showDevice(picker.value);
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

  _setHtml(node, html) {
    if (!node || node._html === html) {
      return;
    }
    node._html = html;
    node.innerHTML = html;
  }

  _quietValue(devices, map, overview, key) {
    if (overview) {
      return this._sum(devices, key);
    }
    return num(this._hass.states[map[key]]);
  }

  _quietMeter(slot, percent, label) {
    const bar = this.shadowRoot.querySelector(`[data-slot="${slot}"]`);
    if (!bar) {
      return;
    }
    const width = Number.isFinite(percent) ? `${Math.max(0, Math.min(100, percent)).toFixed(1)}%` : "0%";
    if (bar.style.width !== width) {
      bar.style.width = width;
    }
    const owner = bar.closest(".stat");
    if (owner) {
      owner.title = Number.isFinite(percent) ? `${label} ${Math.round(percent)} %` : "";
    }
  }

  _quietSub(slot, text) {
    const node = this.shadowRoot.querySelector(`[data-slot="${slot}"]`);
    if (!node) {
      return;
    }
    const value = text || "";
    if (node.textContent !== value) {
      node.textContent = value;
    }
    node.hidden = !value;
  }

  _fillQuiet(hass, overview, devices, map, cap) {
    const lang = language(hass);
    const now = new Date();
    const live = overview ? this._sum(devices, "total_power") : num(hass.states[map.total_power]);
    const todayPeak = this._storedPeak();
    const stored = todayPeak.value;
    const peak = overview
      ? (Number.isFinite(live) ? (stored === null ? live : Math.max(stored, live)) : stored)
      : num(hass.states[map.peak_power_daily]);
    const peakShare = peak === null || !cap ? null : (peak / cap) * 100;
    const peakAt = peakMoment(peak, stored, todayPeak.at, live);
    if (peak === null) {
      this._quietSub("peaksub", "");
    } else {
      const share = peakShare === null ? "" : `${peakShare < 10 ? peakShare.toFixed(0) : Math.round(peakShare)} % ${t(hass, "ofRated")}`;
      const when = peakAt === null ? "" : `${t(hass, "at")} ${clockLabel(peakAt, lang)}`;
      this._quietSub("peaksub", [when, share].filter(Boolean).join(" · "));
    }
    this._quietMeter("peakbar", peakShare, t(hass, "ofRated"));

    const monthStart = monthSoFar(now).start;
    const monthDays = daysInto(monthStart, now);
    const monthTotal = this._quietValue(devices, map, overview, "energy_monthly");
    const monthPerDay = monthTotal === null ? null : monthTotal / monthDays;
    const monthEntity = overview ? firstEntity(devices, "energy_monthly") : map.energy_monthly;
    this._quietSub(
      "monthsub",
      monthPerDay === null
        ? ""
        : `${t(hass, "perDay")} ${formatLike(hass, monthEntity, monthPerDay)}`
    );
    this._quietMeter("monthbar", dayFraction(monthStart, new Date(now.getFullYear(), now.getMonth() + 1, 1)), t(hass, "monthElapsed"));

    const yearStart = new Date(now.getFullYear(), 0, 1);
    const yearDays = daysInto(yearStart, now);
    const yearTotal = this._quietValue(devices, map, overview, "energy_yearly");
    const yearPerDay = yearTotal === null ? null : yearTotal / yearDays;
    const yearEntity = overview ? firstEntity(devices, "energy_yearly") : map.energy_yearly;
    this._quietSub(
      "yearsub",
      yearPerDay === null
        ? ""
        : `${t(hass, "perDay")} ${formatLike(hass, yearEntity, yearPerDay)}`
    );
    this._quietMeter("yearbar", dayFraction(yearStart, new Date(now.getFullYear() + 1, 0, 1)), t(hass, "yearElapsed"));
  }

  _fill(view) {
    if (!view || (!view.overview && !view.device)) {
      return;
    }
    const hass = this._hass;
    const overview = view.overview;
    const device = view.device;
    const devices = overview ? view.devices : [device];
    const map = device ? device.map : {};
    this._setText("name", overview ? t(hass, "overview") : device.name);
    const power = overview ? this._sum(devices, "total_power") : num(hass.states[map.total_power]);
    const powerEntity = overview ? firstEntity(devices, "total_power") : map.total_power;
    const shown = overview ? formatLike(hass, powerEntity, power) : pretty(hass, map.total_power);
    const status = power !== null && power > 1 ? `${shown} ${t(hass, "produced")}` : t(hass, "idle");
    const model = overview || !device ? "" : inverterModel(device.serial, firmwareOf(hass, device), device.model);
    this._setText("sub", model ? `${model} · ${status}` : status);
    const total = this.shadowRoot.querySelector("[data-slot='total']");
    if (total) {
      total.textContent = shown;
      total.dataset.entity = overview ? "" : map.total_power || "";
    }
    const pill = this.shadowRoot.querySelector(".pill");
    if (overview) {
      const onCount = devices.filter((item) => {
        const state = hass.states[item.map.online];
        return Boolean(state && state.state === "on");
      }).length;
      let label = t(hass, "offline");
      let mode = "off";
      if (devices.length && onCount === devices.length) {
        label = t(hass, "online");
        mode = "on";
      } else if (onCount > 0) {
        label = `${onCount}/${devices.length}`;
        mode = "mix";
      }
      this._setText("online", label);
      if (pill) {
        pill.dataset.entity = "";
        pill.classList.toggle("on", mode === "on");
        pill.classList.toggle("off", mode === "off");
        pill.classList.toggle("mix", mode === "mix");
      }
    } else {
      const online = hass.states[map.online];
      const isOn = Boolean(online && online.state === "on");
      this._setText("online", isOn ? t(hass, "online") : t(hass, "offline"));
      if (pill) {
        pill.dataset.entity = map.online || "";
        pill.classList.toggle("on", isOn);
        pill.classList.toggle("off", !isOn);
        pill.classList.toggle("mix", false);
      }
    }
    const gaugeCap = overview ? ratedWatts(devices, hass) : num(hass.states[map.max_power]);
    const ratedCap = overview || !device ? gaugeCap : deviceRatedWatts(hass, device);
    const width = power === null || !gaugeCap ? 0 : Math.max(0, Math.min(100, (power / gaugeCap) * 100));
    const needle = this.shadowRoot.querySelector("[data-slot='needle']");
    if (needle) {
      const angle = Math.PI * (1 - width / 100);
      needle.setAttribute("cx", (70 + 54 * Math.cos(angle)).toFixed(1));
      needle.setAttribute("cy", (74 - 54 * Math.sin(angle)).toFixed(1));
    }
    this._setText("sink", shown);
    const sinkButton = this.shadowRoot.querySelector(".sink");
    if (sinkButton) {
      sinkButton.dataset.entity = overview ? "" : map.total_power || "";
    }
    this._setText(
      "gmax",
      overview ? formatLike(hass, firstEntity(devices, "total_power"), gaugeCap) : pretty(hass, map.max_power)
    );
    if (overview) {
      const pct = power === null || !gaugeCap ? null : Math.max(0, Math.min(100, (power / gaugeCap) * 100));
      const load = pct === null ? "—" : formatLike(hass, firstEntity(devices, "power_percentage"), pct);
      this._setText("util", load === "—" ? load : `${t(hass, "load")} ${load}`);
    } else {
      const load = pretty(hass, map.power_percentage);
      this._setText("util", load === "—" ? load : `${t(hass, "load")} ${load}`);
    }
    const links = [
      ["today", "energy_daily"],
      ["earn", "earnings_today"],
      ["peak", "peak_power_daily"],
      ["earntot", "earnings_total"],
      ["month", "energy_monthly"],
      ["year", "energy_yearly"],
    ];
    for (const [slot, key] of links) {
      let text;
      let entity = "";
      if (overview) {
        let value = this._sum(devices, key);
        if (key === "peak_power_daily") {
          const current = this._sum(devices, "total_power");
          const storedPeak = this._storedPeak().value;
          if (Number.isFinite(storedPeak)) {
            value = storedPeak;
          }
          if (Number.isFinite(current)) {
            value = Number.isFinite(value) ? Math.max(value, current) : current;
          }
        }
        text = formatLike(hass, firstEntity(devices, key) || powerEntity, value);
      } else {
        text = pretty(hass, map[key]);
        entity = map[key] || "";
      }
      const node = this._setText(slot, text);
      if (node && node.parentElement) {
        node.parentElement.dataset.entity = entity;
      }
    }
    this._fillQuiet(hass, overview, devices, map, ratedCap);
    const badgeValue = overview ? this._sum(devices, "energy_daily") : null;
    const badge = this._setText(
      "todaybadge",
      overview ? formatLike(hass, firstEntity(devices, "energy_daily"), badgeValue) : pretty(hass, map.energy_daily)
    );
    if (badge) {
      badge.dataset.entity = overview ? "" : map.energy_daily || "";
    }
    if (overview) {
      devices.forEach((item, index) => {
        this._setText(`plabel-${index}`, item.name);
        this._setText(`power-${index}`, pretty(hass, item.map.total_power));
        const modelNode = this.shadowRoot.querySelector(`[data-slot="pmodel-${index}"]`);
        if (modelNode) {
          const name = inverterModel(item.serial, firmwareOf(hass, item), item.model);
          modelNode.textContent = name;
          modelNode.hidden = !name;
          modelNode.title = t(hass, "model");
        }
        const cap = this.shadowRoot.querySelector(`[data-slot="pcap-${index}"]`);
        if (cap) {
          const text = pretty(hass, item.map.power_limit);
          cap.textContent = text;
          cap.hidden = text === "—";
          cap.title = t(hass, "limit");
        }
        const bar = this.shadowRoot.querySelector(`[data-slot="bar-${index}"]`);
        const value = num(hass.states[item.map.total_power]);
        if (bar) {
          bar.style.width = `${shareWidth(value, deviceRatedWatts(hass, item))}%`;
        }
        const button = bar && bar.closest(".src");
        if (button) {
          button.dataset.entity = item.map.total_power || "";
        }
      });
    } else {
      this._shownPanels(device).forEach((panel, index) => {
        const state = hass.states[panel.power];
        const hw = Number.isInteger(panel.hardwareIndex) ? panel.hardwareIndex : index;
        const label = this._inputName(device, hw);
        this._setText(`plabel-${index}`, label);
        this._setText(`dlabel-${index}`, label);
        this._setText(`power-${index}`, pretty(hass, panel.power));
        this._setText(`dpower-${index}`, pretty(hass, panel.power));
        const bar = this.shadowRoot.querySelector(`[data-slot="bar-${index}"]`);
        const value = num(state);
        if (bar) {
          bar.style.width = `${shareWidth(value, PANEL_WATTS)}%`;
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
    }
    const spark = this.shadowRoot.querySelector("[data-slot='spark']");
    this._setHtml(spark, this._spark || `<p class="muted">${esc(t(hass, "noHistory"))}</p>`);
    this._nameSeries(view);
    const legend = this.shadowRoot.querySelector("[data-slot='legend']");
    this._setHtml(legend, this._legend || "");
    const todayChart = this.shadowRoot.querySelector("[data-slot='todaychart']");
    this._setHtml(todayChart, this._today || `<p class="muted">${esc(t(hass, "noHistory"))}</p>`);
    const days = this.shadowRoot.querySelector("[data-slot='days']");
    if (days) {
      const rows = this._days || [];
      this._setHtml(days, rows.length ? dayBars(rows, language(hass)) : `<p class="muted">${esc(t(hass, "noHistory"))}</p>`);
    }
    const monthDays = this.shadowRoot.querySelector("[data-slot='monthdays']");
    const monthRows = this._month || [];
    if (monthDays) {
      this._setHtml(
        monthDays,
        monthRows.length ? dayBars(monthRows, language(hass)) : `<p class="muted">${esc(t(hass, "noHistory"))}</p>`
      );
    }
    const monthBadge = this.shadowRoot.querySelector("[data-slot='monthbadge']");
    if (monthBadge) {
      const total = monthRows.reduce((sum, row) => sum + (Number(row.value) || 0), 0);
      const entity = overview
        ? firstEntity(devices, "energy_monthly") || firstEntity(devices, "energy_daily")
        : map.energy_monthly || map.energy_daily;
      monthBadge.textContent = monthRows.length ? formatLike(hass, entity, total) : "";
      monthBadge.hidden = !monthRows.length;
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
    const picked = overview ? "all" : device.id;
    if (picker && picker.value !== picked) {
      picker.value = picked;
    }
    this._syncFoldLabel();
    this._refreshHistory();
  }

  _panelOpen(index) {
    if (!this._openPanels) {
      return false;
    }
    return this._openPanels.has(index);
  }

  _capturePanels() {
    if (this._openPanels) {
      return;
    }
    this._openPanels = new Set(
      [...this.shadowRoot.querySelectorAll(".pcell.open")].map((article) =>
        Number(article.dataset.hw ?? article.dataset.panel)
      )
    );
  }

  _applyPanel(article, open) {
    article.classList.toggle("open", open);
    const head = article.querySelector(".phead");
    if (head) {
      head.setAttribute("aria-expanded", open ? "true" : "false");
    }
  }

  _columnCount() {
    const grid = this.shadowRoot && this.shadowRoot.querySelector(".pcards");
    if (!grid || typeof getComputedStyle !== "function") {
      return 1;
    }
    return getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean).length;
  }

  _watchWidth() {
    if (this._widthWatch || typeof ResizeObserver === "undefined") {
      return;
    }
    this._widthWatch = new ResizeObserver(() => this._pairOpenRows());
    this._widthWatch.observe(this);
  }

  _pairOpenRows() {
    const articles = [...this.shadowRoot.querySelectorAll(".pcell")];
    if (this._columnCount() < 2 || !this._openPanels) {
      return;
    }
    let changed = false;
    articles.forEach((article) => {
      if (!article.classList.contains("open")) {
        return;
      }
      const mate = rowMate(Number(article.dataset.panel), articles.length);
      const node = mate === null ? null : this.shadowRoot.querySelector(`.pcell[data-panel="${mate}"]`);
      if (!node) {
        return;
      }
      const mateHw = Number(node.dataset.hw ?? mate);
      if (this._openPanels.has(mateHw)) {
        return;
      }
      this._openPanels.add(mateHw);
      this._applyPanel(node, true);
      changed = true;
    });
    if (changed) {
      this._syncFoldLabel();
      this._rememberPanels();
    }
  }

  _togglePanel(article) {
    if (!article) {
      return;
    }
    const index = Number(article.dataset.panel);
    const hw = Number(article.dataset.hw ?? index);
    this._capturePanels();
    const open = !this._openPanels.has(hw);
    const count = this.shadowRoot.querySelectorAll(".pcell").length;
    const mate = this._columnCount() >= 2 ? rowMate(index, count) : null;
    const mateNode = mate === null ? null : this.shadowRoot.querySelector(`.pcell[data-panel="${mate}"]`);
    [
      [article, hw],
      [mateNode, mateNode ? Number(mateNode.dataset.hw ?? mate) : null],
    ].forEach(([node, item]) => {
      if (!node || item === null) {
        return;
      }
      if (open) {
        this._openPanels.add(item);
      } else {
        this._openPanels.delete(item);
      }
      this._applyPanel(node, open);
    });
    this._syncFoldLabel();
    this._rememberPanels();
  }

  _setAllPanels(open) {
    const articles = [...this.shadowRoot.querySelectorAll(".pcell")];
    this._openPanels = new Set();
    articles.forEach((article) => {
      const hw = Number(article.dataset.hw ?? article.dataset.panel);
      if (open) {
        this._openPanels.add(hw);
      }
      this._applyPanel(article, open);
    });
    this._syncFoldLabel();
    this._rememberPanels();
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
    try {
      await this._hass.callService("select", "select_option", {
        entity_id: device.map.power_limit,
        option,
      });
    } catch (err) {
      this._signature = "";
      this._render();
    }
  }

  _hideTip() {
    const tip = this.shadowRoot && this.shadowRoot.querySelector("[data-slot='tip']");
    if (tip) {
      tip.hidden = true;
    }
    if (this.shadowRoot) {
      this.shadowRoot.querySelectorAll(".hair").forEach((hair) => {
        hair.style.display = "none";
      });
    }
  }

  _showTip(event, html) {
    const card = this.shadowRoot.querySelector("ha-card");
    const tip = card && card.querySelector("[data-slot='tip']");
    if (!tip) {
      return;
    }
    tip.innerHTML = html;
    tip.hidden = false;
    const cardRect = card.getBoundingClientRect();
    const width = tip.offsetWidth;
    const height = tip.offsetHeight;
    let left = event.clientX - cardRect.left + 14;
    let top = event.clientY - cardRect.top + 14;
    if (left + width > cardRect.width - 8) {
      left = event.clientX - cardRect.left - width - 14;
    }
    if (top + height > cardRect.height - 8) {
      top = event.clientY - cardRect.top - height - 14;
    }
    tip.style.left = `${Math.max(8, left)}px`;
    tip.style.top = `${Math.max(8, top)}px`;
  }

  _hover(event) {
    const day = event.target.closest && event.target.closest(".day");
    if (day && day.dataset.value) {
      this.shadowRoot.querySelectorAll(".hair").forEach((hair) => {
        hair.style.display = "none";
      });
      this._showTip(event, `<strong>${esc(day.dataset.tip || "")}</strong><span><b>${esc(day.dataset.value)}</b></span>`);
      return;
    }
    const slot = event.target.closest && event.target.closest("[data-slot='spark'], [data-slot='todaychart']");
    if (!slot) {
      this._hideTip();
      return;
    }
    const svg = slot.querySelector("svg");
    const meta = slot.dataset.slot === "spark" ? this._sparkMeta : this._todayMeta;
    if (!svg || !meta || !meta.series.length) {
      this._hideTip();
      return;
    }
    const rect = svg.getBoundingClientRect();
    if (!rect.width) {
      this._hideTip();
      return;
    }
    const viewX = ((event.clientX - rect.left) / rect.width) * meta.width;
    const span = meta.width - meta.pad * 2;
    const ratio = Math.max(0, Math.min(1, (viewX - meta.pad) / (span || 1)));
    const time = meta.minT + ratio * (meta.maxT - meta.minT || 0);
    const lang = language(this._hass);
    const rows = meta.series
      .map((series) => {
        const value = valueAt(series.points, time);
        const label = series.name
          ? `<i style="background:${series.color}"></i>${esc(series.name)}`
          : esc(t(this._hass, "todayChart"));
        return `<span>${label}<b>${esc(formatMeasure(value, meta.unit, lang))}</b></span>`;
      })
      .join("");
    this._showTip(event, `<strong>${esc(clockLabel(time, lang))}</strong>${rows}`);
    const hair = slot.querySelector(".hair");
    if (hair && hair.parentElement) {
      const host = hair.parentElement.getBoundingClientRect();
      this.shadowRoot.querySelectorAll(".hair").forEach((node) => {
        node.style.display = "none";
      });
      hair.style.display = "block";
      hair.style.left = `${Math.max(0, event.clientX - host.left)}px`;
    }
  }

  _refreshHistory(force) {
    const view = this._view();
    const overview = view.overview;
    const devices = overview ? view.devices : view.device ? [view.device] : [];
    if (!devices.length || !this._hass || this._historyLoading) {
      if (this._historyLoading && force) {
        this._historyPending = true;
      }
      return;
    }
    const shownPanels = overview
      ? []
      : this._shownPanels(view.device).filter((panel) => panel.power).slice(0, 6);
    const powerIds = overview
      ? devices.map((item) => item.map.total_power).filter(Boolean)
      : [view.device.map.total_power, ...shownPanels.map((panel) => panel.power)].filter(Boolean);
    const dailyIds = devices.map((item) => item.map.energy_daily).filter(Boolean);
    const totalIds = devices.map((item) => item.map.total_energy).filter(Boolean);
    const key = `${overview ? "all" : view.device.id}|${powerIds.join(",")}|${dailyIds.join(",")}|${totalIds.join(",")}`;
    if (!force && this._historyKey === key && Date.now() - (this._historyAt || 0) < 300000) {
      return;
    }
    const previousKey = this._historyKey;
    this._historyLoading = true;
    this._historyKey = key;
    if (previousKey && previousKey !== key) {
      this._spark = "";
      this._sparkMeta = null;
      this._today = "";
      this._todayMeta = null;
      this._days = [];
      this._month = [];
      this._legend = "";
      this._combinedPeak = null;
      this._combinedPeakAt = null;
      this._signature = "";
      this._render();
    }
    const hass = this._hass;
    const jobs = [];
    if (powerIds.length) {
      const start = new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString();
      jobs.push(
        hass
          .callApi(
            "GET",
            `history/period/${start}?filter_entity_id=${encodeURIComponent(powerIds.join(","))}&minimal_response`
          )
          .then((payload) => {
            if (this._historyKey !== key) {
              return;
            }
            const full = rowsForIds(payload, powerIds).map((rows) => sortedPoints(rows, true));
            let series;
            if (overview) {
              const summed = holdSum(full);
              const peakPoint = peakSince(summed, localMidnight());
              this._combinedPeak = peakPoint ? peakPoint.v : null;
              this._combinedPeakAt = peakPoint ? peakPoint.t : null;
              const byPower = new Map(powerIds.map((id, index) => [id, full[index]]));
              series = [
                {
                  color: "#f6b21a",
                  wide: true,
                  name: t(hass, "total"),
                  points: thin(summed, 160),
                },
                ...devices.map((item, index) => ({
                  color: PANEL_COLORS[index % PANEL_COLORS.length],
                  wide: false,
                  name: item.name || `${t(hass, "inverter")} ${index + 1}`,
                  points: thin(byPower.get(item.map.total_power) || [], 160),
                })),
              ];
            } else {
              const peakPoint = peakSince(full[0] || [], localMidnight());
              this._combinedPeak = peakPoint ? peakPoint.v : null;
              this._combinedPeakAt = peakPoint ? peakPoint.t : null;
              series = powerIds.map((_, index) => {
                const panel = shownPanels[index - 1];
                const hw = panel && Number.isInteger(panel.hardwareIndex) ? panel.hardwareIndex : index - 1;
                return {
                  color: index === 0 ? "#f6b21a" : PANEL_COLORS[hw % PANEL_COLORS.length],
                  wide: index === 0,
                  name: index === 0 ? t(hass, "total") : this._inputName(view.device, hw),
                  panelIndex: index === 0 ? undefined : hw,
                  points: thin(full[index], 160),
                };
              });
            }
            const drawn = multiChart(series, language(hass));
            this._spark = drawn.html;
            this._sparkMeta = drawn.meta;
            const visible = (drawn.meta && drawn.meta.series) || [];
            this._legend = visible
              .map((item) => `<span><i style="background:${item.color}"></i>${esc(item.name)}</span>`)
              .join("");
          })
          .catch(() => {
            if (this._historyKey !== key) {
              return;
            }
            this._spark = "";
            this._sparkMeta = null;
            this._legend = "";
            this._combinedPeak = null;
            this._combinedPeakAt = null;
          })
      );
    }
    if (dailyIds.length) {
      const start = new Date();
      start.setHours(0, 0, 0, 0);
      jobs.push(
        hass
          .callApi(
            "GET",
            `history/period/${start.toISOString()}?filter_entity_id=${encodeURIComponent(dailyIds.join(","))}&minimal_response`
          )
          .then((payload) => {
            if (this._historyKey !== key) {
              return;
            }
            const midnight = start.getTime();
            const full = rowsForIds(payload, dailyIds).map((rows) =>
              sortedPoints(rows).filter((point) => point.t >= midnight)
            );
            const points = overview || dailyIds.length > 1 ? holdSum(full) : full[0] || [];
            const drawn = sparkline(thin(points, 180), language(hass), t(hass, "todayChart"));
            this._today = drawn.html;
            this._todayMeta = drawn.meta;
          })
          .catch(() => {
            if (this._historyKey !== key) {
              return;
            }
            this._today = "";
            this._todayMeta = null;
          })
      );
    }
    if (totalIds.length) {
      const week = new Date();
      week.setHours(0, 0, 0, 0);
      week.setDate(week.getDate() - 6);
      const month = monthSoFar(new Date());
      const start = week < month.start ? week : month.start;
      jobs.push(
        hass
          .callWS({
            type: "recorder/statistics_during_period",
            start_time: start.toISOString(),
            statistic_ids: totalIds,
            period: "day",
            types: ["change"],
          })
          .then((payload) => {
            if (this._historyKey !== key) {
              return;
            }
            const buckets = new Map();
            let any = false;
            const table = payload && !Array.isArray(payload) ? payload : {};
            for (const id of totalIds) {
              const rows = table[id] || [];
              for (const row of rows) {
                if (!row) {
                  continue;
                }
                const stamp = stampMs(row.start);
                if (!Number.isFinite(stamp)) {
                  continue;
                }
                any = true;
                const when = new Date(stamp);
                when.setHours(0, 0, 0, 0);
                const day = when.getTime();
                buckets.set(day, (buckets.get(day) || 0) + (Number(row.change) || 0));
              }
            }
            if (!any) {
              this._days = [];
              this._month = [];
              return;
            }
            const lang = language(hass);
            this._days = daySeries(week, 7, buckets, lang, true);
            this._month = daySeries(month.start, month.count, buckets, lang, false);
          })
          .catch(() => {
            if (this._historyKey !== key) {
              return;
            }
            this._days = [];
            this._month = [];
          })
      );
    }
    Promise.all(jobs)
      .then(() => {
        if (this._historyKey !== key) {
          return;
        }
        this._historyAt = Date.now();
        this._signature = "";
        this._render();
      })
      .finally(() => {
        this._historyLoading = false;
        if (this._historyPending) {
          this._historyPending = false;
          this._refreshHistory(true);
        }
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
          const ids = new Set();
          this._counts = {};
          for (const entity of entities) {
            if (entity.platform !== "envertech_inverter" || !entity.device_id) {
              continue;
            }
            ids.add(entity.device_id);
            const panel = panelKey(entity.unique_id || "");
            if (!panel) {
              continue;
            }
            this._counts[entity.device_id] = Math.max(this._counts[entity.device_id] || 0, panel.index + 1);
          }
          this._devices = devices
            .filter((device) => ids.has(device.id))
            .map((device) => ({
              id: device.id,
              name: device.name_by_user || device.name || device.id,
            }));
          this._signature = "";
          this._paint();
        })
        .catch(() => {
          this._devices = [];
          this._counts = {};
          this._paint();
        });
    }
  }

  _emit(config) {
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config },
        bubbles: true,
        composed: true,
      })
    );
  }

  _rename() {
    const inputs = {};
    this.querySelectorAll("input[data-device]").forEach((field) => {
      const id = field.dataset.device;
      const index = Number(field.dataset.index);
      if (!inputs[id]) {
        inputs[id] = [];
      }
      inputs[id][index] = field.value.trim().slice(0, 40);
    });
    for (const id of Object.keys(inputs)) {
      const list = inputs[id];
      while (list.length && !list[list.length - 1]) {
        list.pop();
      }
      if (!list.some((item) => item)) {
        delete inputs[id];
      }
    }
    const config = { ...(this._config || {}) };
    if (Object.keys(inputs).length) {
      config.inputs = inputs;
    } else {
      delete config.inputs;
    }
    this._emit(config);
  }

  _paint() {
    if (!this._hass) {
      return;
    }
    const devices = this._devices || [];
    const counts = this._counts || {};
    const multiple = devices.length > 1;
    const configured = (this._config && this._config.device) || "";
    const known = devices.some((device) => device.id === configured);
    const selected = known ? configured : multiple ? "all" : (devices[0] && devices[0].id) || "";
    const signature = `${devices.map((device) => `${device.id}:${counts[device.id] || 0}`).join(",")}|${selected}`;
    if (signature === this._signature && this.querySelector("select, p")) {
      return;
    }
    this._signature = signature;
    const saved = (this._config && this._config.inputs) || {};
    const options = [
      multiple
        ? `<option value="all"${selected === "all" ? " selected" : ""}>${esc(t(this._hass, "overview"))}</option>`
        : "",
      ...devices.map(
        (device) =>
          `<option value="${esc(device.id)}"${device.id === selected ? " selected" : ""}>${esc(device.name)}</option>`
      ),
    ].join("");
    const blocks = devices
      .map((device) => {
        const count = counts[device.id] || 0;
        if (!count) {
          return "";
        }
        const fields = [];
        for (let index = 0; index < count; index += 1) {
          const fallback = `${t(this._hass, "input")} ${index + 1}`;
          const value = (saved[device.id] && saved[device.id][index]) || "";
          fields.push(
            `<label>${esc(fallback)}<input data-device="${esc(device.id)}" data-index="${index}" value="${esc(value)}" maxlength="40" placeholder="${esc(fallback)}"></label>`
          );
        }
        const title = devices.length > 1 ? `<strong>${esc(device.name)}</strong>` : "";
        return `${title}${fields.join("")}`;
      })
      .join("");
    const names = blocks
      ? `<div class="names"><strong>${esc(t(this._hass, "names"))}</strong>${blocks}</div>`
      : "";
    this.innerHTML = `<style>.names{display:flex;flex-direction:column;gap:8px}.names label{display:flex;flex-direction:column;gap:4px}.names input{width:100%;box-sizing:border-box;padding:8px 10px;border-radius:12px;border:1px solid color-mix(in srgb, var(--primary-text-color) 14%, transparent);background:var(--card-background-color);color:var(--primary-text-color);font:inherit}</style><div style="padding:16px;display:flex;flex-direction:column;gap:8px"><label>${esc(
      t(this._hass, "pick")
    )}</label><select>${options}</select>${names}<p style="color:var(--secondary-text-color);margin:0">${esc(
      t(this._hass, "missing")
    )}</p></div>`;
    const note = this.querySelector("p");
    if (note) {
      note.hidden = devices.length > 0;
    }
    const select = this.querySelector("select");
    if (select) {
      select.hidden = devices.length === 0;
      select.addEventListener("change", () => {
        this._emit({ ...(this._config || {}), device: select.value });
      });
    }
    this.querySelectorAll("input[data-device]").forEach((field) => {
      field.addEventListener("input", () => this._rename());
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
    description: TEXT[languageCode(typeof navigator !== "undefined" ? navigator.language : "en")].cardDescription,
    preview: true,
    documentationURL: "https://github.com/JImmyB0nes/Envertech_local",
  });
}
