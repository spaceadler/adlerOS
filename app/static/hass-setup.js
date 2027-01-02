// Home's own pages for setting it up, so you rarely need Home Assistant's:
// - Add a device: what it found on your network, or any of the brands it
//   knows. Its steps (a form, a choice, a code on the device) come from Home
//   Assistant with its own words (features/hass_setup.py) and are drawn here.
// - Rooms and settings: rooms, what each device is called and where it is,
//   what's been added, and where the house is (for sunset and the weather).
// - Automations: when something happens, do this. Ones made here open again
//   here; any other can be switched, run and removed.
// Uses ha…, haApi, haCap and HA_ICONS (hass.js), jlForm (journal-lock.js:
// a dialog with fields), $, el, svg, toast, confirmDialog, nameDialog,
// lkItems, LK_MAKE.
"use strict";

const HA_DAYS = [["mon", "Mon"], ["tue", "Tue"], ["wed", "Wed"], ["thu", "Thu"], ["fri", "Fri"], ["sat", "Sat"], ["sun", "Sun"]];
const hs = { brands: null, flow: null, timer: 0, data: null };

const haButton = (label, run, cls = "secondary") => { const b = el("button", { type: "button", class: `mu-button ${cls}` }, label); b.addEventListener("click", async () => { if (b.disabled) return; b.disabled = true; try { await run(b); } finally { b.disabled = false; } }); return b; };
const haInput = (label, attrs = {}) => el("input", { class: "field-input", type: "text", "aria-label": label, autocomplete: "off", spellcheck: "false", ...attrs });
const haLabel = (label, ...inside) => el("label", { class: "ml-field" }, el("span", {}, label), ...inside);
const haPick = (label, options, value) => { const s = el("select", { class: "ha-select", "aria-label": label }, ...options.map(([v, l]) => el("option", { value: v }, l))); if (options.some(([v]) => String(v) === String(value))) s.value = value; return s; };

// A page of its own beside the rooms; whatever step was open is let go.
function haPage(name, title, sub = "") {
  haLeave();
  Object.assign(ha, { page: name });
  ha.ask++;
  haSide();
  const body = el("div", { class: "ha-setup" });
  $("ha-main").replaceChildren(el("div", { class: "mu-page" }, el("header", { class: "mu-head" }, el("div", {}, el("h1", { dir: "auto" }, title), sub ? el("p", { class: "mu-head-sub" }, sub) : "")), body));
  $("ha-main").scrollTop = 0;
  return body;
}
function haLeave() {
  clearTimeout(hs.timer);
  if (hs.flow?.mine) haApi("add", { flow: hs.flow.id, cancel: true }).catch(() => {});
  hs.flow = null;
}
async function haTry(run) {
  try { return await run(); } catch (e) {
    if (e.refused) haConnectPage("Home Assistant no longer takes the token you gave. Paste a new one."); else toast(`${e.message.replace(/\.$/, "")}.`);
    return null;
  }
}
const haChange = (what, more = {}) => haTry(() => haApi("change", { do: what, ...more }));
const haOwnPage = () => el("a", { class: "mu-link", href: ha.status?.url || "#", target: "_blank", rel: "noopener noreferrer" }, "Home Assistant's own page");

// ------------------------------------------------------------- add a device

async function haAddPage() {
  const box = haPage("add", "Add a device", "Lamps, plugs, heating, speakers, TVs, cameras: pick its brand and follow the steps.");
  const found = el("div", {}, el("p", { class: "ml-note" }, "Looking at what's on your network…")), list = el("div", { class: "ha-brands" }), search = haInput("Search brands", { type: "search", placeholder: "Search brands: Hue, Shelly, IKEA, Sonos…" });
  box.append(found, el("h2", {}, "By brand"), search, list);
  const draw = () => {
    const q = search.value.trim().toLowerCase();
    if (!hs.brands) return;
    const hits = q ? hs.brands.filter((b) => `${b.name} ${b.brand || ""} ${b.id}`.toLowerCase().includes(q)).sort((a, b) => b.name.toLowerCase().startsWith(q) - a.name.toLowerCase().startsWith(q)) : [];
    list.replaceChildren(...hits.slice(0, 40).map((b) => { const row = el("button", { type: "button", class: "ha-brand" }, el("b", { dir: "auto" }, b.name), b.brand ? el("small", {}, b.brand) : ""); row.addEventListener("click", () => haStart(b.id, b.name)); return row; }),
      el("p", { class: "ml-note" }, !q ? `Home Assistant knows ${hs.brands.length} brands and services.` : !hits.length ? "None by that name. Try the maker's name, or the name of its app." : hits.length > 40 ? "And more: type a little more of its name." : ""));
  };
  search.addEventListener("input", draw);
  search.focus();
  haApi("setup").then((s) => {
    if (!box.isConnected) return;
    found.replaceChildren(el("h2", {}, "Found on your network"), ...(s.found.length ? [el("div", { class: "ha-brands" }, ...s.found.map((f) => { const row = el("button", { type: "button", class: "ha-brand found" }, el("b", { dir: "auto" }, f.title || f.name), el("small", {}, f.title ? f.name : "Ready to add")); row.addEventListener("click", () => haStep(() => haApi("add", { flow: f.flow }), false, f.name)); return row; }))] : [el("p", { class: "ml-note" }, "Nothing new right now. Home Assistant keeps looking, and what it finds shows up here.")]),
      ...(s.zigbee ? [haButton("Let a Zigbee device join (1 minute)", async () => { if (await haChange("pair")) toast("Listening for a minute. Put the device in pairing mode now."); })] : []));
  }, (e) => { if (box.isConnected) found.replaceChildren(el("p", { class: "ml-note" }, `${e.message}.`)); });
  if (!hs.brands) {
    list.replaceChildren(el("p", { class: "ml-note" }, "Loading the brands…"));
    const got = await haTry(() => haApi("brands"));
    if (got) hs.brands = got.brands;
  }
  if (box.isConnected) draw();
}
const haStart = (id, name) => haStep(() => haApi("add", { start: id }), true, name);

// The next step, whatever it is. mine: started here, so leaving cancels it
// (what was found on the network stays found).
async function haStep(next, mine, name) {
  const was = hs.flow;
  hs.flow = null; // it's being answered: not one to cancel
  const box = haPage("add", name, "");
  box.append(el("p", { class: "ml-note" }, "One moment, this can take a while…"));
  const s = await haTry(next);
  if (!box.isConnected) { if (s && mine && !["abort", "create_entry"].includes(s.type)) haApi("add", { flow: s.flow, cancel: true }).catch(() => {}); return; }
  if (!s) { hs.flow = was; box.replaceChildren(el("p", {}, "That didn't work."), el("div", { class: "mu-head-actions" }, haButton("Back to the brands", haAddPage))); return; }
  haDrawStep(s, mine, name);
}
function haDrawStep(s, mine, name) {
  const box = haPage("add", s.type === "create_entry" ? "Added" : s.title || name, s.title && s.title !== s.name ? s.name : "");
  if (!["abort", "create_entry"].includes(s.type)) hs.flow = { id: s.flow, mine };
  const go = (answer) => haAnswer(s, answer, mine, name, box), cancel = haButton("Cancel", haAddPage);
  const words = s.text ? s.text.split(/\n{2,}/).map((p) => el("p", { dir: "auto" }, p)) : [];
  if (s.type === "abort") return box.append(...words, el("div", { class: "mu-head-actions" }, haButton("Back to the brands", haAddPage, "primary"), ...(s.reason === "missing_credentials" ? [haOwnPage()] : [])));
  if (s.type === "create_entry") return haAdded(box, s);
  if (s.type === "menu") return box.append(...words, el("div", { class: "ha-brands" }, ...s.menu.map(([id, label]) => { const b = el("button", { type: "button", class: "ha-brand" }, el("b", {}, label)); b.addEventListener("click", () => go({ next_step_id: id })); return b; })), el("div", { class: "mu-head-actions" }, cancel));
  if (s.type === "external" || s.type === "progress") {
    const look = async () => {
      const now = await haApi("add", { flow: s.flow }).catch((e) => ({ type: "gone", text: e.message }));
      if (!box.isConnected) return;
      if (now.type === "gone") return box.replaceChildren(el("p", {}, `${now.text}.`), cancel);
      if (now.type !== s.type || now.text !== s.text) { hs.flow = null; return haDrawStep(now, mine, name); } // the same one goes on: not one to cancel
      hs.timer = setTimeout(look, 2500);
    };
    hs.timer = setTimeout(look, 2500);
    const open = /^https?:/.test(s.url || "") ? [el("a", { class: "mu-button primary", href: s.url, target: "_blank", rel: "noopener noreferrer" }, "Open its page")] : [];
    return box.append(...words, el("p", { class: "ml-note" }, s.type === "external" ? "Log in on its page, then come back. This goes on by itself." : "Working on it. This goes on by itself."), el("div", { class: "mu-head-actions" }, ...open, cancel));
  }
  // a form
  const said = el("p", { class: "ml-problem", role: "alert" }, s.errors?.base || ""), fields = (s.fields || []).map(haField), ok = el("button", { type: "submit", class: "mu-button primary" }, (s.fields || []).length ? "Next" : "Add it"), form = el("form", { class: "ml-form" }, ...words);
  let section = null, into = form;
  for (const f of fields) {
    if (f.section !== section) { section = f.section; into = section ? el("details", { class: "ha-section" }, el("summary", {}, f.sectionName)) : form; if (section) form.append(into); }
    if (f.node) into.append(f.node);
    if (s.errors?.[f.name]) { into.append(el("p", { class: "ml-problem", role: "alert" }, s.errors[f.name])); if (section) into.open = true; }
  }
  const stuck = (s.fields || []).some((f) => f.kind === "other" && f.required);
  if (stuck) form.append(el("p", {}, "This step asks for something only Home Assistant's own page can show."), haOwnPage());
  form.append(said, el("div", { class: "mu-head-actions" }, ...(stuck ? [] : [ok]), cancel));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (ok.disabled) return;
    const answer = {};
    for (const f of fields) {
      const v = f.get?.();
      if (v === undefined) { if (f.required && f.kind !== "other") { said.textContent = `${f.label}: this one is needed.`; f.node.closest("details")?.setAttribute("open", ""); f.node.querySelector("input, select, textarea")?.focus(); return; } continue; }
      if (f.section) (answer[f.section] ||= {})[f.name] = v; else answer[f.name] = v;
    }
    for (const f of fields) if (f.section) answer[f.section] ||= {};
    ok.disabled = true;
    said.textContent = "";
    ok.textContent = "One moment…";
    const got = await go(answer);
    if (got) { said.textContent = got; ok.disabled = false; ok.textContent = "Next"; }
  });
  box.append(form);
  form.querySelector("input:not([type=checkbox]), select")?.focus();
}
// Sends a step's answer and draws the next; an answer it didn't take comes
// back as words, and the form stays as you filled it in.
async function haAnswer(s, answer, mine, name, box) {
  let next;
  try { next = await haApi("add", { flow: s.flow, answer }); } catch (e) {
    if (e.refused) { haConnectPage("Home Assistant no longer takes the token you gave. Paste a new one."); return ""; }
    if (s.type !== "form") toast(`${e.message}.`);
    return `${e.message.replace(/\.$/, "")}.`;
  }
  if (!box.isConnected) return "";
  if (["abort", "create_entry"].includes(next.type)) hs.flow = null;
  else if (hs.flow) hs.flow = { ...hs.flow, mine: false }; // the same one goes on: drawing it mustn't cancel it
  haDrawStep(next, mine, name);
  return "";
}

// One field of a step: its node, and get() for its value (undefined: nothing given).
function haField(f) {
  const base = { name: f.name, label: f.label, section: f.section, sectionName: f.sectionName, required: f.required, kind: f.kind };
  const help = f.help ? [el("small", { dir: "auto" }, f.help)] : [];
  if (f.kind === "fixed") return { ...base, get: () => f.value };
  if (f.kind === "other") return base;
  if (f.kind === "switch") {
    const box = el("input", { type: "checkbox" });
    box.checked = Boolean(f.value);
    return { ...base, node: el("label", { class: "ha-tick" }, box, el("span", {}, f.label, ...help)), get: () => box.checked };
  }
  if (f.kind === "place") {
    const [lat, lon] = ["latitude", "longitude"].map((k) => haInput(k, { type: "number", step: "any", placeholder: haCap(k) }));
    lat.value = f.value?.latitude ?? ha.place?.latitude ?? "";
    lon.value = f.value?.longitude ?? ha.place?.longitude ?? "";
    return { ...base, node: el("div", { class: "ml-field" }, el("span", {}, f.label), el("div", { class: "ha-pair" }, lat, lon), ...help), get: () => (lat.value === "" || lon.value === "" ? undefined : { latitude: Number(lat.value), longitude: Number(lon.value), ...(f.radius ? { radius: f.value?.radius ?? 100 } : {}) }) };
  }
  if (f.kind === "choice") {
    const called = f.names ? new Intl.DisplayNames([navigator.language || "en", "en"], { type: f.names }) : null;
    const options = f.options.map(([v, l]) => { let label = l; try { if (called) label = called.of(l) || l; } catch { /* its code, then */ } return [v, label]; });
    if (called) options.sort((a, b) => a[1].localeCompare(b[1]));
    if (f.many) {
      const on = new Set((Array.isArray(f.value) ? f.value : f.value && typeof f.value === "object" ? Object.keys(f.value) : []).map(String));
      const ticks = options.map(([v, l]) => { const t = el("input", { type: "checkbox" }); t.checked = on.has(String(v)); return { v, t, node: el("label", { class: "ha-tick" }, t, el("span", { dir: "auto" }, l)) }; });
      return { ...base, node: el("fieldset", { class: "ha-many" }, el("legend", {}, f.label), ...help, ...ticks.map((t) => t.node)), get: () => { const v = ticks.filter((t) => t.t.checked).map((t) => t.v); return v.length || f.required ? v : undefined; } };
    }
    if (f.free) { // any of these, or your own
      const id = `ha-list-${f.name}`, input = haInput(f.label, { list: id });
      input.value = f.value ?? "";
      return { ...base, node: haLabel(f.label, input, el("datalist", { id }, ...options.map(([v, l]) => el("option", { value: v }, l))), ...help), get: () => input.value.trim() || undefined };
    }
    const s = haPick(f.label, [...(f.required && f.value !== undefined && f.value !== null ? [] : [["", "Choose…"]]), ...options.map(([, l], i) => [i, l])], options.findIndex(([v]) => String(v) === String(f.value)));
    return { ...base, node: haLabel(f.label, s, ...help), get: () => (s.value === "" ? undefined : options[Number(s.value)][0]) };
  }
  if (f.kind === "number") {
    const n = haInput(f.label, { type: "number", step: f.step ?? "any", ...(f.min !== null && f.min !== undefined ? { min: f.min } : {}), ...(f.max !== null && f.max !== undefined ? { max: f.max } : {}) });
    n.value = f.value ?? "";
    return { ...base, node: haLabel(`${f.label}${f.unit ? ` (${f.unit})` : ""}`, n, ...help), get: () => (n.value === "" ? undefined : f.whole ? Math.round(Number(n.value)) : Number(n.value)) };
  }
  const t = f.long || f.many ? el("textarea", { class: "field-input ha-long", rows: "3", "aria-label": f.label, spellcheck: "false" }) : haInput(f.label, { type: f.secret ? "password" : "text", autocapitalize: "off" });
  t.value = Array.isArray(f.value) ? f.value.join("\n") : f.value ?? "";
  return { ...base, node: haLabel(`${f.label}${f.many ? " (one per line)" : ""}`, t, ...help), get: () => { const v = f.secret ? t.value : t.value.trim(); return !v ? undefined : f.many ? v.split("\n").map((x) => x.trim()).filter(Boolean) : v; } };
}

// It's in: which devices came with it, and the room each is in.
async function haAdded(box, s) {
  const list = el("div", {}, el("p", { class: "ml-note" }, "Looking at what came with it…"));
  box.append(el("p", {}, `${s.title} is part of your home now.`), list, el("div", { class: "mu-head-actions" }, haButton("Done", haLoad, "primary"), haButton("Add another", haAddPage)));
  for (let i = 0; i < 4 && box.isConnected; i++) { // some take a moment to say what they are
    const got = await haApi("setup").catch(() => null), mine = got?.devices.filter((d) => d.entries.includes(s.entry)) || [];
    if (!box.isConnected) return;
    if (mine.length) { ha.place = got.place; return list.replaceChildren(el("h2", {}, "Which room is it in?"), ...mine.map((d) => haDeviceRow(d, got.rooms))); }
    await new Promise((r) => setTimeout(r, 2000));
  }
  if (box.isConnected) list.replaceChildren(el("p", { class: "ml-note" }, "It has no devices of its own to put in a room, or they show up later under Rooms and settings."));
}

// ------------------------------------------------------------- rooms and settings

function haDeviceRow(d, rooms) {
  const name = el("button", { type: "button", class: "ha-name", title: "Rename" }, el("b", { dir: "auto" }, d.name), el("small", { dir: "auto" }, d.about));
  name.addEventListener("click", async () => {
    const to = await nameDialog({ title: "Rename device", value: d.name, button: "Rename" });
    if (to && await haChange("device", { id: d.id, name: to })) { d.name = to; name.querySelector("b").textContent = to; }
  });
  const room = haPick(`Room: ${d.name}`, [["", "No room"], ...rooms.map((r) => [r.id, r.name]), ["+", "New room…"]], d.room || "");
  room.addEventListener("change", async () => {
    if (room.value === "+") {
      const called = await nameDialog({ title: "New room", value: "", button: "Create" }), made = called && await haChange("room-add", { name: called });
      if (!made) { room.value = d.room || ""; return; }
      rooms.push({ id: made.id, name: called });
      room.insertBefore(el("option", { value: made.id }, called), room.lastChild);
      room.value = made.id;
    }
    if (await haChange("device", { id: d.id, room: room.value })) d.room = room.value; else room.value = d.room || "";
  });
  return el("div", { class: "ha-row" }, name, room);
}

async function haSetupPage() {
  const box = haPage("setup", "Rooms and settings");
  box.append(el("p", { class: "ml-note" }, "Loading…"));
  const s = await haTry(() => haApi("setup"));
  if (!box.isConnected) return;
  if (!s) return box.replaceChildren(haButton("Try again", haSetupPage));
  ha.place = s.place;
  const again = async (what, more) => { if (await haChange(what, more)) haSetupPage(); };
  const rooms = s.rooms.map((r) => {
    const n = s.devices.filter((d) => d.room === r.id).length;
    return el("div", { class: "ha-row" }, el("span", { class: "ha-name" }, el("b", { dir: "auto" }, r.name), el("small", {}, n === 1 ? "1 device" : `${n} devices`)),
      haButton("Rename", async () => { const name = await nameDialog({ title: "Rename room", value: r.name, button: "Rename" }); if (name) await again("room-rename", { id: r.id, name }); }),
      haButton("Remove", async () => { if (await confirmDialog({ title: `Remove ${r.name}?`, body: "Its devices stay, without a room.", button: "Remove", destructive: true })) await again("room-remove", { id: r.id }); }));
  });
  box.replaceChildren(
    el("h2", {}, "Rooms"), ...(rooms.length ? rooms : [el("p", { class: "ml-note" }, "No rooms yet.")]), haButton("New room", async () => { const name = await nameDialog({ title: "New room", value: "", button: "Create" }); if (name) await again("room-add", { name }); }),
    el("h2", {}, "Devices"), ...(s.devices.length ? s.devices.map((d) => haDeviceRow(d, s.rooms)) : [el("p", { class: "ml-note" }, "None yet. Add a device is at the side.")]),
    el("h2", {}, "Where your home is"), haPlaceForm(s.place),
    el("h2", {}, "What's been added"), ...s.added.map((e) => el("div", { class: "ha-row" }, el("span", { class: "ha-name" }, el("b", { dir: "auto" }, e.name), el("small", { dir: "auto", ...(e.problem ? { class: "ml-problem" } : {}) }, e.off ? "Switched off" : e.problem ? haCap(e.problem) : e.title === e.name ? "" : e.title)),
      haButton("Reload", async () => { if (await haChange("entry-reload", { id: e.id })) toast(`${e.name} started again.`); }),
      haButton("Remove", async () => { if (await confirmDialog({ title: `Remove ${e.name}?`, body: "Its devices leave your home, and what you set for them goes too. You can add it again.", button: "Remove", destructive: true })) await again("entry-remove", { id: e.id }); }))),
    el("h2", {}, "Home Assistant"), el("p", { class: "ml-note" }, "Users, backups and its more technical settings are on ", haOwnPage(), "."),
    el("div", { class: "mu-head-actions" }, haButton("Restart Home Assistant", async () => {
      if (!(await confirmDialog({ title: "Restart Home Assistant?", body: "Your devices can't be switched from here for a minute or two.", button: "Restart" }))) return;
      if (await haChange("restart")) { toast("It's restarting. Home shows up again when it's back."); haSay("Home Assistant is restarting. Give it a minute.", haLoad); }
    }), haButton("Connection", () => haConnectPage())));
}
function haPlaceForm(p) {
  if (p.fixed) return el("p", { class: "ml-note" }, "This is written in Home Assistant's configuration.yaml, so it can only be changed there.");
  const name = haInput("Your home's name"), lat = haInput("Latitude", { type: "number", step: "any", min: -90, max: 90 }), lon = haInput("Longitude", { type: "number", step: "any", min: -180, max: 180 }), up = haInput("Metres above the sea", { type: "number", step: 1 });
  Object.assign(name, { value: p.name }); Object.assign(lat, { value: p.latitude ?? "" }); Object.assign(lon, { value: p.longitude ?? "" }); Object.assign(up, { value: p.elevation ?? "" });
  const mine = Intl.DateTimeFormat().resolvedOptions().timeZone, zones = [...new Set([p.timeZone, mine, ...(Intl.supportedValuesOf?.("timeZone") || [])])].filter(Boolean).sort();
  const zone = haPick("Time zone", zones.map((z) => [z, z.replaceAll("_", " ")]), p.timeZone), units = haPick("Units", [["metric", "Metric (°C, km)"], ["us_customary", "US (°F, miles)"]], p.units);
  const here = haButton("Use where I am now", () => new Promise((done) => {
    if (!navigator.geolocation || !window.isSecureContext) { toast("Browsers only give your location on an https address. Type it in instead."); return done(); }
    navigator.geolocation.getCurrentPosition((at) => { lat.value = at.coords.latitude.toFixed(5); lon.value = at.coords.longitude.toFixed(5); if (at.coords.altitude !== null) up.value = Math.round(at.coords.altitude); zone.value = mine; toast("Filled in. Press Save to keep it."); done(); }, () => { toast("The browser didn't give your location."); done(); }, { timeout: 15000 });
  }));
  const said = el("p", { class: "ml-problem", role: "alert" }), save = el("button", { type: "submit", class: "mu-button primary" }, "Save");
  const form = el("form", { class: "ml-form" }, el("p", {}, "For sunset, the weather and who's home. It stays in your Home Assistant."), haLabel("Name", name), el("div", { class: "ha-pair" }, haLabel("Latitude", lat), haLabel("Longitude", lon)), here, haLabel("Metres above the sea", up), haLabel("Time zone", zone), haLabel("Units", units), said, save);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (save.disabled) return;
    if (!name.value.trim() || lat.value === "" || lon.value === "") { said.textContent = "It needs a name, a latitude and a longitude."; return; }
    save.disabled = true;
    said.textContent = "";
    try { await haApi("change", { do: "place", name: name.value.trim(), latitude: Number(lat.value), longitude: Number(lon.value), elevation: up.value === "" ? null : Number(up.value), timeZone: zone.value, units: units.value }); toast("Saved."); } catch (x) { said.textContent = `${x.message.replace(/\.$/, "")}.`; }
    save.disabled = false;
  });
  return form;
}

// ------------------------------------------------------------- automations

// What can be done to each kind: [what, its words, the value it wants].
const HA_ACTS = {
  light: [["on", "Turn on"], ["off", "Turn off"], ["brightness", "Brightness to", { min: 1, max: 100, value: 50, unit: "%" }]], switch: [["on", "Turn on"], ["off", "Turn off"]], input_boolean: [["on", "Turn on"], ["off", "Turn off"]], fan: [["on", "Turn on"], ["off", "Turn off"]], humidifier: [["on", "Turn on"], ["off", "Turn off"]], siren: [["on", "Turn on"], ["off", "Turn off"]],
  cover: [["open", "Open"], ["close", "Close"], ["position", "Open to", { min: 0, max: 100, value: 50, unit: "%" }]], valve: [["open", "Open"], ["close", "Close"]], lock: [["lock", "Lock"], ["unlock", "Unlock"]], climate: [["temperature", "Set to", { min: 5, max: 35, value: 20, unit: "°", step: 0.5 }]], media_player: [["on", "Turn on"], ["off", "Turn off"], ["play", "Play"], ["pause", "Pause"]],
  vacuum: [["start", "Start"], ["dock", "Send back to its dock"]], lawn_mower: [["start", "Start"], ["dock", "Send back to its dock"]], scene: [["press", "Set"]], script: [["press", "Run"]], button: [["press", "Press"]], input_button: [["press", "Press"]],
};
// What each kind can turn to: [the state, its words].
const HA_TURNS = {
  cover: [["open", "opens"], ["closed", "closes"]], valve: [["open", "opens"], ["closed", "closes"]], lock: [["unlocked", "is unlocked"], ["locked", "is locked"]], person: [["home", "comes home"], ["not_home", "leaves"]], media_player: [["playing", "starts playing"], ["paused", "is paused"], ["off", "turns off"]], vacuum: [["cleaning", "starts"], ["docked", "is back in its dock"]], alarm_control_panel: [["triggered", "goes off"], ["armed_away", "is armed (away)"], ["disarmed", "is disarmed"]],
};
const haTurns = (d) => HA_TURNS[d.kind] || (d.kind === "binary_sensor" ? [["on", `says: ${(HA_WORDS[d.device_class] || ["On"])[0]}`], ["off", `says: ${(HA_WORDS[d.device_class] || ["", "Off"])[1]}`]] : [["on", "turns on"], ["off", "turns off"]]);
const haWhere = (d) => { const r = ha.rooms.find((x) => x.id === d.room); return r ? `${d.name} (${r.name})` : d.name; };

async function haAutomationPage(auto = null) {
  let was = null;
  if (auto) {
    const got = await haTry(() => haApi(`automation?id=${encodeURIComponent(auto.id)}`));
    if (!got) return;
    if (!got.automation) return toast("This one was made in Home Assistant, so it's changed there.");
    was = got.automation;
  }
  const box = haPage("automation", auto ? "Change automation" : "New automation"), w = was?.when || { kind: "sunset" };
  const numeric = ha.devices.filter((d) => d.kind === "sensor" && Number.isFinite(Number(d.state)) && d.state !== ""), able = ha.devices.filter((d) => !["sensor", "camera", "weather", "update", "automation", "scene", "script", "button", "input_button", "number", "input_number", "select", "input_select", "climate", "water_heater"].includes(d.kind));
  const name = haInput("Its name", { placeholder: "Evening light" });
  name.value = was?.name || "";
  const kinds = [["sunset", "At sunset"], ["sunrise", "At sunrise"], ["time", "At a time"], ...(able.length ? [["state", "When something changes"]] : []), ...(numeric.length ? [["above", "When a reading goes above"], ["below", "When a reading goes below"]] : [])];
  const kind = haPick("When", kinds, w.kind), detail = el("div", { class: "ha-detail" });
  let when = () => null;
  const drawWhen = () => {
    const k = kind.value, mine = w.kind === k ? w : {};
    if (k === "time") { const at = haInput("Time", { type: "time" }); at.value = mine.at || "07:00"; detail.replaceChildren(at); when = () => (at.value ? { kind: k, at: at.value.slice(0, 5) } : null); } else if (k === "sunset" || k === "sunrise") {
      const off = haPick("Exactly, or some time before or after", [-120, -60, -30, -15, 0, 15, 30, 60, 120].map((n) => [n, n ? `${Math.abs(n)} minutes ${n < 0 ? "before" : "after"}` : "Exactly then"]), mine.offset || 0);
      detail.replaceChildren(off);
      when = () => ({ kind: k, offset: Number(off.value) });
    } else if (k === "state") {
      const id = haPick("What", able.map((d) => [d.id, haWhere(d)]), mine.id), to = el("select", { class: "ha-select", "aria-label": "Turns to" }), stay = haPick("For how long", [[0, "Right away"], [1, "After 1 minute like that"], [5, "After 5 minutes like that"], [10, "After 10 minutes like that"], [30, "After 30 minutes like that"], [60, "After an hour like that"]], mine.for || 0);
      const turns = () => to.replaceChildren(...haTurns(able.find((d) => d.id === id.value) || able[0]).map(([v, l]) => el("option", { value: v }, l)));
      turns(); if (mine.to) to.value = mine.to;
      id.addEventListener("change", turns);
      detail.replaceChildren(id, to, stay);
      when = () => (to.value ? { kind: k, id: id.value, to: to.value, ...(Number(stay.value) ? { for: Number(stay.value) } : {}) } : null);
    } else {
      const id = haPick("Which reading", numeric.map((d) => [d.id, `${haWhere(d)}, now ${haSaid(d)}`]), mine.id), than = haInput("Than", { type: "number", step: "any" });
      than.value = mine.than ?? "";
      detail.replaceChildren(id, than);
      when = () => (than.value === "" ? null : { kind: k, id: id.value, than: Number(than.value) });
    }
  };
  kind.addEventListener("change", drawWhen);
  drawWhen();
  const days = HA_DAYS.map(([v, l]) => { const t = el("input", { type: "checkbox" }); t.checked = !was?.days?.length || was.days.includes(v); return { v, t, node: el("label", { class: "ha-day" }, t, el("span", {}, l)) }; });
  const after = haInput("Only after", { type: "time" }), before = haInput("Only before", { type: "time" });
  after.value = was?.after || ""; before.value = was?.before || "";
  const things = ha.devices.filter((d) => HA_ACTS[d.kind] && !haDead(d)), acts = [], actsBox = el("div", { class: "ha-acts" });
  const addAct = (a = null) => {
    const id = haPick("What", things.map((d) => [d.id, haWhere(d)]), a?.id), what = el("select", { class: "ha-select", "aria-label": "Do" }), value = el("span", { class: "ha-act-value" }), row = { gone: false };
    const of = () => HA_ACTS[things.find((d) => d.id === id.value)?.kind] || [];
    const drawValue = (v) => { const want = of().find(([x]) => x === what.value)?.[2]; value.replaceChildren(); row.input = null; if (want) { row.input = haInput("Value", { type: "number", min: want.min, max: want.max, step: want.step || 1 }); row.input.value = v ?? want.value; value.append(row.input, want.unit); } };
    const drawWhat = () => { what.replaceChildren(...of().map(([v, l]) => el("option", { value: v }, l))); };
    drawWhat(); if (a) what.value = a.do; drawValue(a?.value);
    id.addEventListener("change", () => { drawWhat(); drawValue(); }); what.addEventListener("change", () => drawValue());
    const off = el("button", { type: "button", class: "mu-icon", title: "Leave it out", "aria-label": "Leave it out" }, svg(HA_ICONS.close));
    row.node = el("div", { class: "ha-act" }, id, what, value, off);
    off.addEventListener("click", () => { row.gone = true; row.node.remove(); });
    row.get = () => ({ id: id.value, do: what.value, ...(row.input ? { value: Number(row.input.value) } : {}) });
    acts.push(row); actsBox.append(row.node);
  };
  if (things.length) for (const a of was?.then || [null]) addAct(a);
  const said = el("p", { class: "ml-problem", role: "alert" }), save = el("button", { type: "submit", class: "mu-button primary" }, "Save"), form = el("form", { class: "ml-form ha-auto" });
  const more = el("details", { class: "ha-section" }, el("summary", {}, "Only on some days or hours"), el("div", { class: "ha-days" }, ...days.map((d) => d.node)), el("div", { class: "ha-pair" }, haLabel("After", after), haLabel("Before", before)));
  if (was?.days?.length || was?.after || was?.before) more.open = true;
  form.append(haLabel("Name", name), el("h2", {}, "When"), kind, detail, more, el("h2", {}, "Do this"), ...(things.length ? [actsBox, haButton("And also…", () => addAct())] : [el("p", { class: "ml-note" }, "There's nothing to switch yet. Add a device first.")]), said, el("div", { class: "mu-head-actions" }, ...(things.length ? [save] : []), haButton("Cancel", () => haGo("auto"))));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (save.disabled) return;
    const w2 = when(), on = days.filter((d) => d.t.checked).map((d) => d.v), then = acts.filter((a) => !a.gone).map((a) => a.get());
    said.textContent = !name.value.trim() ? "Give it a name." : !w2 ? "Say when." : !on.length ? "Pick at least one day." : !then.length ? "Say what to do." : "";
    if (said.textContent) return;
    save.disabled = true;
    try { await haApi("change", { do: "automation-save", ...(auto ? { id: auto.id } : {}), name: name.value.trim(), when: w2, then, ...(on.length < 7 ? { days: on } : {}), ...(after.value ? { after: after.value.slice(0, 5) } : {}), ...(before.value ? { before: before.value.slice(0, 5) } : {}) }); } catch (x) { said.textContent = `${x.message.replace(/\.$/, "")}.`; save.disabled = false; return; }
    toast("Saved. It's on.");
    ha.view = "auto";
    setTimeout(haLoad, 700); // Home Assistant reads it in first
  });
  box.append(form);
  name.focus();
}

// ------------------------------------------------------------- a card's own menu

function haCardMenu(d, x, y) {
  const fav = ha.favourites?.includes(d.id), remove = async (what, body) => { if (await confirmDialog({ title: `Remove ${d.name}?`, body, button: "Remove", destructive: true }) && await haChange(what, { id: ha.devices.find((o) => o.id === d.id)?.uid })) setTimeout(haRefresh, 600); };
  openMenu(x, y, [
    { label: fav ? "Remove from favourites" : "Add to favourites", run: async () => { if (await haChange("favourite", { id: d.id, on: !fav })) haRefresh(); } }, ...lkItems(LK_MAKE.device(d)),
    ...(d.kind === "sensor" || d.kind === "binary_sensor" || d.kind === "climate" ? [{ label: "Its last day", run: () => haHistory(d) }] : []),
    ...(d.kind === "automation" ? [{ label: "Run it now", run: () => haDo(d, "press") }, ...(d.uid ? [{ label: "Change…", run: () => haAutomationPage({ id: d.uid }) }, { label: "Remove", destructive: true, run: () => remove("automation-remove", "It stops happening. This can't be undone.") }] : [])] : []),
    ...(d.kind === "scene" && d.uid ? [{ label: "Remove", destructive: true, run: () => remove("scene-remove", "The lights and the rest stay as they are.") }] : []),
  ]);
}

// How it was over the last day: a line for numbers, the changes for the rest.
async function haHistory(d) {
  const got = await haTry(() => haApi(`history?id=${encodeURIComponent(d.id)}`));
  if (!got) return;
  const pts = got.points, time = (t) => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), nums = pts.filter(([, v]) => v !== "" && Number.isFinite(Number(v))).map(([t, v]) => [t, Number(v)]);
  const close = el("button", { type: "button", class: "mu-button primary" }, "Close"), body = [];
  close.addEventListener("click", closeModal);
  if (d.kind === "sensor" && nums.length > 1) {
    const end = Date.now() / 1000, from = end - 86400, lo = Math.min(...nums.map((p) => p[1])), hi = Math.max(...nums.map((p) => p[1])), flat = hi === lo;
    const X = (t) => (Math.max(0, t - from) / 86400 * 300).toFixed(1), Y = (v) => (flat ? 50 : 94 - (v - lo) / (hi - lo) * 88).toFixed(1);
    let path = `M${X(nums[0][0])} ${Y(nums[0][1])}`;
    for (const [t, v] of nums.slice(1)) path += `H${X(t)}V${Y(v)}`; // it stays as it was until it changes
    const chart = svg([`${path}H300`]);
    chart.setAttribute("viewBox", "0 0 300 100"); chart.setAttribute("preserveAspectRatio", "none"); chart.setAttribute("class", "ha-chart");
    chart.setAttribute("role", "img"); chart.setAttribute("aria-label", `From ${lo} to ${hi} over the last day`);
    const unit = d.unit_of_measurement ? ` ${d.unit_of_measurement}` : "";
    body.push(chart, el("p", { class: "ha-ends" }, el("span", {}, "A day ago"), el("span", {}, "Now")), el("p", {}, `Lowest ${haRound(lo)}${unit}, highest ${haRound(hi)}${unit}, now ${haSaid(d)}.`));
  } else body.push(el("ul", { class: "ha-changes" }, ...pts.slice(-30).reverse().map(([t, v]) => el("li", {}, el("time", {}, time(t)), haSaid({ ...d, state: v, current_temperature: undefined, hvac_action: undefined })))));
  if (!pts.length) body.push(el("p", {}, "Nothing was kept for it in the last day."));
  openModal(el("div", { class: "dialog material ha-history", role: "dialog", "aria-modal": "true", "aria-label": d.name }, el("h2", { dir: "auto" }, d.name), ...body, el("div", { class: "dialog-actions" }, close)));
  close.focus();
}

// What's on in this room, kept as a scene.
async function haSaveScene(list) {
  const ids = list.filter((d) => ["light", "switch", "input_boolean", "fan", "cover", "climate", "humidifier"].includes(d.kind) && !haDead(d)).map((d) => d.id);
  const name = await nameDialog({ title: "Keep how it is now as a scene", value: "", button: "Save" });
  if (name && await haChange("scene-save", { name, ids })) { toast(`${name} is saved, under Scenes and automations.`); setTimeout(haRefresh, 800); }
}
// An alarm's code, when it wants one. undefined: you changed your mind.
async function haCode(d, title) {
  if (!d.code_format) return null;
  const code = haInput("Code", { type: "password", inputmode: d.code_format === "number" ? "numeric" : "text", placeholder: "Code" });
  const got = await jlForm({ title, fields: [code], button: title.split(" ")[0], go: async () => (code.value.trim() ? { code: code.value.trim() } : "It needs its code.") });
  return got ? got.code : undefined;
}
