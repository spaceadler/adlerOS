// Home: your rooms and what's in them, from Home Assistant, which talks to
// the devices. adlerOS's server keeps its token and only passes on the
// changes this window has buttons for (features/hass.py, DO).
// Everything is asked for again every few seconds while the window is open.
// A card is only drawn again when what it shows has changed, and never
// while your finger is on it. Adding devices, rooms, automations and a
// card's own menu are in hass-setup.js.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, toggleWindow, sideToggle, confirmDialog, isOpen, winLoad,
// winSave, and Mail's form styles (ml-).
"use strict";

const HA_ICONS = {
  calendar: ["M4 6h16v14H4z", "M4 10h16", "M8 3v4", "M16 3v4"],
  all: ["M3 11 12 4l9 7v9H3z", "M10 20v-6h4v6"], on: ["M12 3v8", "M6.5 7a8 8 0 1 0 11 0"], room: ["M5 21V4h11v17", "M3 21h18", "M12.5 12.5h.01"], none: ["M12 12h.01", "M5 12h.01", "M19 12h.01"], scene: ["m12 4 2 6 6 2-6 2-2 6-2-6-6-2 6-2z"],
  light: ["M9 18h6", "M10 21h4", "M12 3a6 6 0 0 0-3.5 10.9c.5.4.5 1.1.5 2.1h6c0-1 0-1.7.5-2.1A6 6 0 0 0 12 3z"], switch: ["M9 3v5", "M15 3v5", "M6 8h12v3a6 6 0 0 1-12 0z", "M12 17v4"], fan: ["M12 12c-5-1-6-8-1-8 3 0 2 5 1 8zm0 0c1-5 8-6 8-1 0 3-5 2-8 1zm0 0c5 1 6 8 1 8-3 0-2-5-1-8zm0 0c-1 5-8 6-8 1 0-3 5-2 8-1z"],
  humidifier: ["M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"], cover: ["M4 4h16", "M6 4v16h12V4", "M6 9h12", "M6 14h12"], valve: ["M4 14h16", "M12 14V6", "M8 6h8", "M4 11v6", "M20 11v6"], lock: ["M6 11h12v9H6z", "M8.5 11V8a3.5 3.5 0 0 1 7 0v3"],
  climate: ["M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0z", "M12 9v8"], media: ["M4 5h16v11H4z", "M9 20h6", "m10.5 8 4 2.5-4 2.5z"], vacuum: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M7 9h10", "M12 15h.01"], number: ["M4 8h16", "M4 16h16", "M9 6v4", "M15 14v4"],
  select: ["M4 7h16", "M4 12h10", "M4 17h7"], press: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"], sensor: ["M4 18a8 8 0 1 1 16 0", "m12 18 4-6"], update: ["M12 4v11", "m7 10 5 5 5-5", "M5 20h14"], automation: ["M13 3 5 14h6l-1 7 8-11h-6z"], star: ["m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"], plus: ["M12 5v14", "M5 12h14"], gear: ["M4 7h10", "M18 7h2", "M4 17h2", "M10 17h10", "M16 5v4", "M8 15v4"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"],
  camera: ["M3 7h12v10H3z", "m15 11 6-3v8l-6-3z"], alarm: ["M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z"],
  person: ["M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M5 20a7 7 0 0 1 14 0"], weather: ["M7 18a4 4 0 0 1 0-8 5 5 0 0 1 9.5 1.5A3.5 3.5 0 0 1 17 18z"], link: ["M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1", "M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"],
  close: ["M18 6 6 18", "M6 6l12 12"], search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"], prev: ["M18 6v12l-9-6z", "M6 6v12"], next: ["M6 6v12l9-6z", "M18 6v12"], play: ["M8 5v14l11-7z"], pause: ["M8 5v14", "M16 5v14"],
};
const HA_ICON = { input_boolean: "switch", siren: "alarm", water_heater: "climate", media_player: "media", lawn_mower: "vacuum", input_number: "number", input_select: "select", button: "press", input_button: "press", script: "press", binary_sensor: "sensor", alarm_control_panel: "alarm" };
const HA_GROUPS = [["Lights", "light"], ["Switches", "switch input_boolean siren"], ["Climate", "climate fan humidifier water_heater weather"], ["Doors and blinds", "cover lock valve"], ["Media", "media_player"], ["Cameras", "camera"],
  ["Cleaning", "vacuum lawn_mower"], ["Scenes and scripts", "scene script button input_button"], ["Automations", "automation"], ["Updates", "update"], ["Settings", "number input_number select input_select"], ["People and alarms", "person alarm_control_panel"], ["Readings", "sensor binary_sensor"]].map(([name, kinds]) => ({ name, kinds: kinds.split(" ") }));
const HA_ONOFF = ["light", "switch", "input_boolean", "siren", "fan", "humidifier", "automation"];
const HA_PRESS = ["scene", "script", "button", "input_button"];
// A yes/no sensor's own two words, by what it watches: [on, off].
const HA_WORDS = { door: ["Open", "Closed"], window: ["Open", "Closed"], garage_door: ["Open", "Closed"], opening: ["Open", "Closed"], motion: ["Motion", "No motion"], occupancy: ["Someone's there", "Nobody"], presence: ["Home", "Away"], moisture: ["Wet", "Dry"], smoke: ["Smoke", "No smoke"], gas: ["Gas", "No gas"],
  carbon_monoxide: ["Carbon monoxide", "Clear"], battery: ["Low", "Fine"], battery_charging: ["Charging", "Not charging"], connectivity: ["Connected", "Disconnected"], power: ["Power", "No power"], plug: ["Plugged in", "Unplugged"], lock: ["Unlocked", "Locked"], problem: ["Problem", "Fine"], safety: ["Unsafe", "Safe"], sound: ["Sound", "Quiet"], vibration: ["Vibration", "Still"], light: ["Light", "Dark"], cold: ["Cold", "Fine"], heat: ["Hot", "Fine"], running: ["Running", "Not running"], tamper: ["Tampered with", "Fine"], update: ["Update there", "Up to date"] };
const HA_EVERY = 5000;
const ha = { built: false, status: null, rooms: [], devices: [], view: "all", q: "", page: "home", cards: new Map(), ask: 0, soon: 0, down: false };

async function haApi(path, body) {
  const got = await api(`/api/hass/${path}`, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined).catch(() => ({ status: 0 }));
  if (got.status === 401) { showLock(); throw new Error("Log in again"); }
  if (got.status !== 200) throw Object.assign(new Error(got.body?.error || "Home can't reach adlerOS's server right now"), { status: got.status, refused: got.body?.refused });
  return got.body;
}

// ------------------------------------------------------------- the window

async function openHass() {
  haBuild();
  openWindow("hass");
  if (ha.devices.length && ha.page === "home") return haRefresh();
  await haLoad();
}
function toggleHass() { toggleWindow("hass", () => openHass()); }
function closeHass() { closeWindow("hass"); }

function haBuild() {
  if (ha.built) return;
  ha.built = true;
  ha.view = winLoad("adleros.hass", {}).view || "all";
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Home" }, svg(HA_ICONS.close));
  close.addEventListener("click", closeHass);
  const search = el("input", { class: "field-input mu-search", id: "ha-search", type: "search", placeholder: "Search your home", spellcheck: "false", autocomplete: "off" });
  search.addEventListener("input", () => { ha.q = search.value.trim().toLowerCase(); if (ha.page === "home" && ha.status?.connected) haDraw(); });
  const section = el("section", { id: "hass", class: "sheet music-app hass-app", "aria-label": "Home", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "ha-shell" },
      el("aside", { class: "mu-side" }, el("label", { class: "mu-search-box" }, svg(HA_ICONS.search), search), el("nav", { class: "mu-side-nav", id: "ha-side", "aria-label": "Rooms" })),
      el("main", { class: "mu-main", id: "ha-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("ha-shell").append(sideToggle(section, "hass"));
  registerWindow("hass", { title: "Home", close: closeHass, hide: () => closeWindow("hass"), dock: "hass", size: [1080, 740] });
  setInterval(() => { if (isOpen("hass") && !document.hidden && ha.page === "home" && ha.status?.connected) haRefresh(); }, HA_EVERY);
}

function haSay(text, again) {
  const box = el("div", { class: "mu-empty" }, el("p", {}, text));
  if (again) { const b = el("button", { type: "button", class: "mu-button secondary" }, "Try again"); b.addEventListener("click", again); box.append(b); }
  ha.cards.clear();
  $("ha-main").replaceChildren(box);
}
async function haLoad() {
  haLeave();
  ha.page = "home";
  haSay("Looking at your home…");
  try {
    ha.status = await haApi("status");
    if (!ha.status.connected) return haConnectPage();
    Object.assign(ha, await haApi("home"));
  } catch (e) { return e.status === 409 ? haConnectPage(e.refused ? "Home Assistant no longer takes the token you gave. Paste a new one." : "") : haSay(`${e.message}.`, haLoad); }
  if (ha.view === "favourites" && !ha.favourites?.length) ha.view = "all";
  if (ha.view.startsWith("room-") && !ha.rooms.some((r) => `room-${r.id}` === ha.view)) ha.view = "all";
  haDraw();
}
async function haRefresh() {
  const ask = ++ha.ask;
  try {
    const got = await haApi("home");
    if (ask !== ha.ask || ha.page !== "home") return;
    Object.assign(ha, got, { down: false });
  } catch (e) {
    if (ask !== ha.ask || ha.page !== "home") return;
    if (e.refused) return haConnectPage("Home Assistant no longer takes the token you gave. Paste a new one.");
    ha.down = e.message;
  }
  haDraw();
}

// ------------------------------------------------------------- what's shown

const haDead = (d) => d.state === "unavailable";
function haIsOn(d) {
  if (d.kind === "automation") return d.state === "on";
  if (HA_ONOFF.includes(d.kind)) return d.state === "on";
  if (d.kind === "media_player") return ["playing", "paused", "on", "buffering", "idle"].includes(d.state);
  if (d.kind === "climate" || d.kind === "water_heater") return !["off", "unavailable", "unknown"].includes(d.state);
  if (d.kind === "cover" || d.kind === "valve") return ["open", "opening", "closing"].includes(d.state);
  if (d.kind === "lock") return ["unlocked", "unlocking", "open", "opening", "jammed"].includes(d.state);
  if (d.kind === "vacuum") return ["cleaning", "returning"].includes(d.state);
  return d.kind === "lawn_mower" && ["mowing", "returning"].includes(d.state);
}
function haIn(view) {
  if (ha.q) return ha.devices.filter((d) => `${d.name} ${ha.rooms.find((r) => r.id === d.room)?.name || ""}`.toLowerCase().includes(ha.q));
  const things = ha.devices.filter((d) => d.kind !== "automation" && (d.kind !== "update" || d.state === "on"));
  if (view === "on") return things.filter(haIsOn);
  if (view === "none") return things.filter((d) => !d.room);
  if (view === "favourites") return ha.devices.filter((d) => ha.favourites?.includes(d.id));
  if (view === "auto") return ha.devices.filter((d) => ["automation", "scene", "script"].includes(d.kind));
  return view === "all" ? things : things.filter((d) => `room-${d.room}` === view);
}
const haCap = (s) => s.charAt(0).toUpperCase() + s.slice(1).replaceAll("_", " ");
const haRound = (n) => (Number.isFinite(Number(n)) ? Number(Number(n).toFixed(Math.abs(n) >= 100 ? 0 : 1)).toLocaleString() : String(n));
function haSaid(d) {
  if (haDead(d)) return "Not reachable";
  if (d.state === "unknown" || d.state === null) return HA_PRESS.includes(d.kind) ? "" : "Not known yet";
  if (d.kind === "binary_sensor") return (HA_WORDS[d.device_class] || ["On", "Off"])[d.state === "on" ? 0 : 1];
  if (d.kind === "sensor") {
    if (d.device_class === "timestamp" && !Number.isNaN(Date.parse(d.state))) return new Date(d.state).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" });
    return d.state !== "" && Number.isFinite(Number(d.state)) ? `${haRound(d.state)}${d.unit_of_measurement ? ` ${d.unit_of_measurement}` : ""}` : haCap(d.state);
  }
  if (d.kind === "automation") return d.state === "off" ? "Off" : d.last_triggered ? `Last ran ${new Date(d.last_triggered).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" })}` : "Hasn't run yet";
  if (d.kind === "update") return d.in_progress ? "Installing…" : d.state === "on" ? `${d.latest_version || "A new version"} is out, you have ${d.installed_version || "an older one"}` : "Up to date";
  if (HA_PRESS.includes(d.kind)) return d.kind === "script" && d.state === "on" ? "Running" : "";
  if (d.kind === "light" && d.state === "on" && d.brightness) return `${Math.max(1, Math.round(d.brightness / 2.55))}%`;
  if (d.kind === "fan" && d.state === "on" && d.percentage) return `${Math.round(d.percentage)}%`;
  if (d.kind === "cover" && d.state === "open" && d.current_position < 100) return `${d.current_position}% open`;
  if (d.kind === "climate") return [d.current_temperature !== undefined ? `${haRound(d.current_temperature)}° now` : "", haCap(d.hvac_action || d.state)].filter(Boolean).join(", ");
  if (d.kind === "media_player") return [d.media_title, d.media_artist].filter(Boolean).join(", ") || haCap(d.state);
  if (d.kind === "person") return { home: "Home", not_home: "Away" }[d.state] || d.state;
  if (d.kind === "weather") return [d.temperature !== undefined ? `${haRound(d.temperature)}${d.temperature_unit || "°"}` : "", haCap(d.state)].filter(Boolean).join(", ");
  if (d.kind === "alarm_control_panel") return haCap(d.state);
  if (["number", "input_number"].includes(d.kind)) return `${haRound(d.state)}${d.unit_of_measurement ? ` ${d.unit_of_measurement}` : ""}`;
  return haCap(d.state);
}

function haSide() {
  const row = (view, icon, name, count) => {
    const b = el("button", { type: "button", class: `mu-nav${ha.page === "home" && !ha.q && ha.view === view ? " on" : ""}` }, svg(HA_ICONS[icon]), el("span", { dir: "auto" }, name), count ? el("em", { class: "ml-count" }, String(count)) : "");
    b.addEventListener("click", () => haGo(view));
    return b;
  };
  const page = (name, icon, label, run) => { const b = el("button", { type: "button", class: `mu-nav${ha.page === name ? " on" : ""}` }, svg(HA_ICONS[icon]), el("span", {}, label)); b.addEventListener("click", run); return b; };
  const on = (list) => list.filter((d) => d.kind !== "automation" && haIsOn(d)).length;
  const loose = ha.devices.filter((d) => !d.room && d.kind !== "automation");
  $("ha-side").replaceChildren(...(ha.status?.connected ? [...(ha.favourites?.length ? [row("favourites", "star", "Favourites")] : []), row("all", "all", "Everything"), row("on", "on", "On now", on(ha.devices)), row("auto", "automation", "Scenes and automations"), ...(ha.rooms.length ? [el("p", { class: "mu-side-title" }, "Rooms"), ...ha.rooms.map((r) => row(`room-${r.id}`, "room", r.name, on(ha.devices.filter((d) => d.room === r.id))))] : []),
    ...(ha.rooms.length && loose.length ? [row("none", "none", "Not in a room", on(loose))] : []),
    el("p", { class: "mu-side-title" }, "Set up"), page("add", "plus", "Add a device", () => haAddPage()), page("calendar", "calendar", "With your calendar", () => hcPage()), page("setup", "gear", "Rooms and settings", () => haSetupPage())] : [page("connect", "link", "Connect Home Assistant", () => haConnectPage())]));
}

function haGo(view) {
  haLeave();
  Object.assign(ha, { view, q: "", page: "home" });
  $("ha-search").value = "";
  winSave("adleros.hass", { view });
  haDraw(true);
}

// The page: a group of cards for each sort of thing. Cards are kept between
// draws (ha.cards), so a slider you're holding isn't taken from under you.
function haDraw(top = false) {
  if (ha.page !== "home") return;
  haSide();
  const list = haIn(ha.view), main = $("ha-main"), had = main.scrollTop;
  const name = ha.q ? "Search" : { all: "Everything", on: "On now", none: "Not in a room", favourites: "Favourites", auto: "Scenes and automations" }[ha.view] || ha.rooms.find((r) => `room-${r.id}` === ha.view)?.name || "Home";
  const lights = list.filter((d) => d.kind === "light" && d.state === "on"), off = el("button", { type: "button", class: "mu-button secondary" }, lights.length === 1 ? "Turn the light off" : `Turn ${lights.length} lights off`);
  off.addEventListener("click", () => haLightsOff(lights));
  const tools = lights.length ? [off] : [];
  if (!ha.q && ha.view === "auto") tools.push(haButton("New automation", () => haAutomationPage(), "primary"));
  if (!ha.q && ha.view.startsWith("room-") && list.some((d) => ["light", "switch", "cover", "climate", "fan"].includes(d.kind))) tools.push(haButton("Save as a scene", () => haSaveScene(list)));
  const groups = HA_GROUPS.map((g) => ({ ...g, list: list.filter((d) => g.kinds.includes(d.kind)) })).filter((g) => g.list.length);
  const page = el("div", { class: "mu-page" }, el("header", { class: "mu-head" }, el("div", {}, el("h1", { dir: "auto" }, name), ha.down ? el("p", { class: "mu-head-sub ml-problem", role: "status" }, `${ha.down}. This is how it was.`) : ""), tools.length ? el("div", { class: "mu-head-actions" }, ...tools) : ""),
    ...groups.map((g) => el("section", { class: "ha-group", "aria-label": g.name }, el("h2", {}, g.name), el("div", { class: `ha-cards${g.name === "Readings" ? " ha-readings" : ""}` }, ...g.list.map(haCard)))),
    ...(groups.length ? [] : [el("p", { class: "ml-note" }, ha.q ? "Nothing found." : ha.view === "on" ? "Everything is off." : ha.view === "auto" ? "Things your home does by itself, like a lamp at sunset. Make the first one with New automation. A room's Save as a scene keeps its lights as they are." : ha.view === "all" ? "Nothing here yet." : "Nothing here yet. Add a device, or put one in this room under Rooms and settings.")]),
    ...(ha.view === "all" && !ha.q && !ha.devices.some((d) => HA_ONOFF.includes(d.kind) && d.kind !== "automation" || ["cover", "climate", "lock", "media_player", "camera", "vacuum"].includes(d.kind)) ? [el("div", { class: "mu-head-actions" }, haButton("Add your first device", () => haAddPage(), "primary"))] : []));
  const held = document.activeElement, holding = main.contains(held) && held !== main;
  main.replaceChildren(page);
  main.scrollTop = top ? 0 : had;
  if (holding && held.isConnected) held.focus({ preventScroll: true });
}

// ------------------------------------------------------------- a card

function haCard(d) {
  const sig = JSON.stringify(d), kept = ha.cards.get(d.id);
  if (kept && (kept.sig === sig || kept.held)) return kept.node;
  const card = { sig, held: false, node: haDrawCard(d) };
  // Held from the press until a moment after letting go: the new state is on its way.
  card.node.addEventListener("pointerdown", () => { card.held = true; const free = () => { removeEventListener("pointerup", free, true); removeEventListener("pointercancel", free, true); setTimeout(() => { card.held = false; }, 900); }; addEventListener("pointerup", free, true); addEventListener("pointercancel", free, true); });
  ha.cards.set(d.id, card);
  return card.node;
}
function haDrawCard(d) {
  const dead = haDead(d), on = haIsOn(d), icon = svg(HA_ICONS[HA_ICON[d.kind] || d.kind] || HA_ICONS.sensor);
  const face = el("span", { class: "ha-icon", "aria-hidden": "true" }, icon), said = haSaid(d);
  if (d.kind === "light" && on && d.rgb_color) face.style.color = `rgb(${d.rgb_color.map(Number).join(" ")})`;
  const words = el("span", { class: "ha-words" }, el("b", { dir: "auto", title: d.name }, d.name), said ? el("small", { dir: "auto" }, said) : "");
  const send = (what, value) => haDo(d, what, value);
  const btn = (label, what, i, off = false) => { const b = el("button", { type: "button", class: i ? "mu-icon" : "ha-button", title: label, "aria-label": `${label}: ${d.name}`, ...(off ? { disabled: "" } : {}) }, i ? svg(HA_ICONS[i]) : label); b.addEventListener("click", () => send(what)); return b; };
  const slide = (label, what, min, max, value, step = 1, unit = "%", to = (v) => v) => {
    const said2 = el("output", {}, `${haRound(value)}${unit}`), input = el("input", { type: "range", min, max, step, "aria-label": `${label}: ${d.name}` });
    input.value = value;
    input.addEventListener("input", () => { said2.textContent = `${haRound(input.value)}${unit}`; });
    input.addEventListener("change", () => send(what, to(Number(input.value))));
    return el("label", { class: "ha-slide", title: label }, input, said2);
  };
  const choose = (label, what, options, value) => { const s = el("select", { class: "ha-select", "aria-label": `${label}: ${d.name}` }, ...(options.includes(value) ? [] : [el("option", { value: "", disabled: "" }, "Not set")]), ...options.map((o) => el("option", { value: o }, haCap(o)))); s.value = options.includes(value) ? value : ""; s.addEventListener("change", () => send(what, s.value)); return s; };
  const can = (bit) => d.supported_features === undefined || Boolean(d.supported_features & bit);
  let top = null; const more = [];
  if (HA_ONOFF.includes(d.kind) || (d.kind === "media_player" && can(128) && can(256))) {
    top = el("button", { type: "button", class: "ha-switch", role: "switch", "aria-checked": String(on), "aria-label": d.name, ...(dead ? { disabled: "" } : {}) });
    top.addEventListener("click", () => send(on ? "off" : "on"));
  }
  if (HA_PRESS.includes(d.kind)) top = btn(d.kind === "script" ? "Run" : d.kind === "scene" ? "Set" : "Press", "press", null, dead);
  if (dead) { /* nothing more to do with it */ }
  else if (d.kind === "light" && on) {
    const modes = d.supported_color_modes || [];
    if (modes.some((m) => m !== "onoff")) more.push(slide("Brightness", "brightness", 1, 100, Math.max(1, Math.round((d.brightness || 0) / 2.55))));
    if (modes.includes("color_temp") && d.min_color_temp_kelvin) more.push(slide("Warmth", "kelvin", d.min_color_temp_kelvin, d.max_color_temp_kelvin, d.color_temp_kelvin || 4000, 50, " K"));
    if (modes.some((m) => /^(hs|xy|rgb|rgbw|rgbww)$/.test(m))) {
      const c = el("input", { type: "color", class: "ha-color", "aria-label": `Colour: ${d.name}`, title: "Colour" });
      c.value = `#${(d.rgb_color || [255, 255, 255]).map((n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, "0")).join("")}`;
      c.addEventListener("change", () => send("color", [1, 3, 5].map((i) => parseInt(c.value.slice(i, i + 2), 16))));
      more.push(c);
    }
  } else if (d.kind === "fan" && on && d.percentage_step) more.push(slide("Speed", "speed", 0, 100, d.percentage || 0, d.percentage_step));
  else if (d.kind === "humidifier" && on && d.max_humidity) more.push(slide("Humidity", "humidity", d.min_humidity || 0, d.max_humidity, d.humidity || 0));
  else if (d.kind === "cover") {
    more.push(el("div", { class: "ha-buttons" }, ...(can(1) ? [btn("Open", "open", null, d.state === "open" && (d.current_position ?? 100) === 100)] : []), ...(can(8) ? [btn("Stop", "stop")] : []), ...(can(2) ? [btn("Close", "close", null, d.state === "closed")] : [])));
    if (can(4) && d.current_position !== undefined) more.push(slide("How far open", "position", 0, 100, d.current_position));
  } else if (d.kind === "valve") more.push(el("div", { class: "ha-buttons" }, ...(can(1) ? [btn("Open", "open", null, d.state === "open")] : []), ...(can(2) ? [btn("Close", "close", null, d.state === "closed")] : [])));
  else if (d.kind === "lock") top = d.state === "locked" ? btn("Unlock", "unlock") : btn("Lock", "lock", null, d.state === "locking");
  else if (d.kind === "climate" || d.kind === "water_heater") {
    if (d.temperature !== undefined && d.max_temp) {
      const step = d.target_temp_step || 0.5, by = (n) => { const b = el("button", { type: "button", class: "ha-round", "aria-label": `${n < 0 ? "Cooler" : "Warmer"}: ${d.name}` }, n < 0 ? "−" : "+"); b.addEventListener("click", () => { const to = Math.min(d.max_temp, Math.max(d.min_temp, Number((d.temperature + n * step).toFixed(2)))); if (to === d.temperature) return; d.temperature = to; goal.textContent = `${haRound(to)}°`; clearTimeout(wait); wait = setTimeout(() => send("temperature", to), 600); }); return b; };
      let wait = 0;
      const goal = el("strong", {}, `${haRound(d.temperature)}°`);
      more.push(el("div", { class: "ha-goal" }, by(-1), goal, by(1)));
    }
    if (d.hvac_modes?.length) more.push(choose("Mode", "mode", d.hvac_modes, d.state));
    if (d.kind === "climate" && d.preset_modes?.length) more.push(choose("Preset", "preset", d.preset_modes, d.preset_mode));
  } else if (d.kind === "media_player" && on) {
    more.push(el("div", { class: "ha-buttons" }, ...(can(16) ? [btn("Previous", "previous", "prev")] : []), ...(d.state === "playing" ? (can(1) ? [btn("Pause", "pause", "pause")] : []) : can(16384) ? [btn("Play", "play", "play")] : []), ...(can(32) ? [btn("Next", "next", "next")] : [])));
    if (can(4) && d.volume_level !== undefined) more.push(slide("Volume", "volume", 0, 100, Math.round(d.volume_level * 100), 1, "%", (v) => v / 100));
    if (can(2048) && d.source_list?.length) more.push(choose("Source", "source", d.source_list, d.source));
  } else if (d.kind === "vacuum" || d.kind === "lawn_mower") {
    const mower = d.kind === "lawn_mower", busy = haIsOn(d) && d.state !== "returning";
    more.push(el("div", { class: "ha-buttons" }, busy ? (can(mower ? 2 : 4) ? btn("Pause", "pause") : "") : can(mower ? 1 : 8192) ? btn("Start", "start") : "", can(mower ? 4 : 16) ? btn("Back to its dock", "dock", null, d.state === "docked") : ""));
  } else if (["number", "input_number"].includes(d.kind) && d.max !== undefined && Number.isFinite(Number(d.state))) more.push(slide("Value", "set", d.min, d.max, Number(d.state), d.step || 1, d.unit_of_measurement ? ` ${d.unit_of_measurement}` : ""));
  else if (["select", "input_select"].includes(d.kind) && d.options?.length) more.push(choose("Choice", "choose", d.options, d.state));
  else if (d.kind === "camera") more.push(haCamera(d));
  else if (d.kind === "update" && d.state === "on" && can(1) && d.supported_features) top = btn("Install", "install", null, Boolean(d.in_progress));
  else if (d.kind === "alarm_control_panel") {
    const arm = (label, what) => { const b = el("button", { type: "button", class: "ha-button" }, label); b.addEventListener("click", async () => { const code = what === "disarm" || d.code_arm_required ? await haCode(d, `${label} ${d.name}`) : null; if (code !== undefined) send(what, code ?? undefined); }); return b; };
    more.push(el("div", { class: "ha-buttons" }, ...(d.state === "disarmed" ? [...(d.supported_features & 1 ? [arm("Arm at home", "home")] : []), ...(d.supported_features & 2 ? [arm("Arm away", "away")] : []), ...(d.supported_features & 4 ? [arm("Arm at night", "night")] : [])] : [arm("Disarm", "disarm")])));
  }
  const dots = el("button", { type: "button", class: "ha-dots", title: "More", "aria-label": `More: ${d.name}` }, svg(HA_ICONS.more));
  dots.addEventListener("click", () => { const r = dots.getBoundingClientRect(); haCardMenu(d, r.left, r.bottom + 4); });
  const card = el("div", { class: `ha-card ha-is-${d.kind}${on ? " on" : ""}${dead ? " dead" : ""}`, "data-id": d.id }, el("div", { class: "ha-top" }, face, words, top || "", dots), ...more);
  card.addEventListener("contextmenu", (e) => { if (e.target.closest("input, select")) return; e.preventDefault(); haCardMenu(d, e.clientX, e.clientY); });
  return card;
}
// A camera's picture, looked at again while you can see it.
function haCamera(d) {
  const img = el("img", { class: "ha-camera-picture", alt: `What ${d.name} sees`, loading: "lazy" }), src = () => `/api/hass/camera?id=${encodeURIComponent(d.id)}&at=${Date.now()}`;
  let timer = 0;
  const again = () => { clearTimeout(timer); timer = setTimeout(() => { if (!img.isConnected && ha.cards.get(d.id)?.node.contains(img) !== true) return; if (img.isConnected && isOpen("hass") && !document.hidden) img.src = src(); else again(); }, 10000); };
  img.addEventListener("load", () => { img.classList.remove("gone"); again(); });
  img.addEventListener("error", () => { img.classList.add("gone"); again(); });
  img.src = src();
  return img;
}

// ------------------------------------------------------------- doing it

async function haDo(d, what, value) {
  const outside = d.kind === "cover" && ["garage", "gate", "door"].includes(d.device_class) && (what === "open" || (what === "position" && value > (d.current_position || 0)));
  if (what === "install" && !(await confirmDialog({ title: `Install ${d.name}?`, body: "It may restart while it does.", button: "Install" }))) return;
  if (what === "unlock" || outside) {
    if (!(await confirmDialog({ title: `${what === "unlock" ? "Unlock" : "Open"} ${d.name}?`, body: "", button: what === "unlock" ? "Unlock" : "Open" }))) { ha.cards.delete(d.id); return haDraw(); }
  }
  const card = ha.cards.get(d.id)?.node;
  card?.classList.add("busy");
  try { await haApi("do", { id: d.id, do: what, ...(value === undefined ? {} : { value }) }); } catch (e) {
    if (e.refused) return haConnectPage("Home Assistant no longer takes the token you gave. Paste a new one.");
    toast(`${d.name}: ${e.message}.`);
  }
  card?.classList.remove("busy");
  if (ha.cards.get(d.id)) Object.assign(ha.cards.get(d.id), { sig: "", held: false }); // drawn as it is now, whatever that is
  await haRefresh();
  clearTimeout(ha.soon);
  ha.soon = setTimeout(() => { if (isOpen("hass") && ha.page === "home") haRefresh(); }, 1200); // some take a moment
}
async function haLightsOff(lights) {
  const failed = (await Promise.all(lights.map((d) => haApi("do", { id: d.id, do: "off" }).then(() => "", () => d.name)))).filter(Boolean);
  if (failed.length) toast(`Still on, Home Assistant couldn't: ${failed.join(", ")}.`);
  haRefresh();
}

// ------------------------------------------------------------- connecting

function haConnectPage(why = "") {
  haLeave();
  ha.page = "connect";
  ha.ask++;
  ha.cards.clear();
  haSide();
  const s = ha.status || {}, page = el("div", { class: "mu-page" }, el("header", { class: "mu-head" }, el("h1", {}, "Home Assistant"))), form = el("form", { class: "ml-form" });
  $("ha-main").replaceChildren(page);
  page.append(form);
  if (s.connected && !why) {
    const off = el("button", { type: "button", class: "mu-button secondary" }, "Disconnect"), back = el("button", { type: "button", class: "mu-button primary" }, "Back to your home");
    off.addEventListener("click", async () => { try { await haApi("connect", { token: "" }); Object.assign(ha, { devices: [], rooms: [], status: null }); haLoad(); } catch (e) { toast(`${e.message}.`); } });
    back.addEventListener("click", haLoad);
    return form.append(el("p", {}, "Connected. Your devices, rooms and automations are kept in Home Assistant, so its own page and its phone app have the same."), el("div", { class: "mu-head-actions" }, back, off));
  }
  const url = el("input", { class: "field-input", type: "url", placeholder: "http://homeassistant.example:8123", "aria-label": "Home Assistant's address", autocomplete: "off", spellcheck: "false" });
  const token = el("input", { class: "field-input", type: "password", placeholder: "Long-lived access token", "aria-label": "Long-lived access token", autocomplete: "off" }), said = el("p", { class: "ml-problem", role: "alert" }), go = el("button", { type: "submit", class: "mu-button primary" }, "Connect");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled) return;
    if (!token.value.trim()) return token.focus();
    go.disabled = true;
    const got = await haApi("connect", { token: token.value.trim(), url: url.value.trim() }).catch((x) => ({ error: `${x.message}.` }));
    go.disabled = false;
    if (!got.ok) { said.textContent = got.error; return; }
    toast(`Connected to ${got.name}.`);
    haLoad();
  });
  form.append(el("p", {}, why || `Home shows your rooms and devices, from Home Assistant, which runs on your own machine and talks to them.${s.found ? "" : " It isn't among your apps here: install it from the App Store, or give the address of one you have."}`),
    el("p", {}, "In Home Assistant, open your profile (your name, at the bottom left), Security, and make a long-lived access token. An administrator's shows your rooms too."),
    ...(s.fixed ? [] : [el("label", { class: "ml-field" }, s.found ? "Address (only if it isn't the one among your apps)" : "Address", url)]), el("label", { class: "ml-field" }, "Token", token), said, go);
}
