// Home by your calendar: rules like "when an evening event with a place
// starts, all lights off" or "when my alarm rings, the Morning scene". Made
// here, carried out by adlerOS's server (features/house.py), with no page open.
// Uses hass.js (ha, haApi) and hass-setup.js (haPage, haTry, haButton), el, toast.
"use strict";

const HC_WHEN = { start: "An event starts", end: "An event is over", alarm: "My alarm rings" };
const HC_KINDS = ["light", "switch", "input_boolean", "fan", "media_player", "scene", "script"];
const HC_BEFORE = [0, 5, 10, 15, 30, 45, 60, 90, 120];

function hcSays(r) {
  const what = r.entity === "lights" ? "all lights off" : r.do === "press" ? r.name || r.entity : `${r.name || r.entity} ${r.do}`;
  if (r.when === "alarm") return `When my alarm rings: ${what}`;
  const event = [r.evening ? "an evening event" : "an event", r.words && `called “${r.words}”`, r.place && "with a place"].filter(Boolean).join(" ");
  return `${r.when === "end" ? `When ${event} is over` : r.before ? `${r.before} minutes before ${event}` : `When ${event} starts`}: ${what}`;
}

async function hcPage() {
  const box = haPage("calendar", "With your calendar", "What the house does by itself when your day does something. It works with every page closed.");
  const got = await haTry(() => haApi("rules"));
  if (!box.isConnected || !got) return;
  hcDraw(box, got.rules);
}

function hcDraw(box, rules) {
  const change = async (body) => { const got = await haTry(() => haApi("rules", body)); if (got) hcDraw(box, got.rules); };
  const rows = rules.map((r) => {
    const sw = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(r.on), "aria-label": hcSays(r) }, el("span"));
    sw.addEventListener("click", () => change({ id: r.id, on: !r.on }));
    return el("div", { class: "ha-row" }, el("span", { class: "ha-name" }, el("b", { dir: "auto" }, hcSays(r))), sw, haButton("Remove", () => change({ remove: r.id })));
  });
  const select = (label, options) => el("select", { class: "field-input", "aria-label": label }, ...options.map(([v, name]) => el("option", { value: String(v) }, name)));
  const check = (label) => { const c = el("input", { type: "checkbox" }); return [c, el("label", { class: "hc-check" }, c, label)]; };
  const when = select("When", Object.entries(HC_WHEN)), before = select("How long before", HC_BEFORE.map((m) => [m, m ? `${m} minutes before` : "Right then"]));
  const words = el("input", { class: "field-input", type: "text", maxlength: "100", placeholder: "Any event, or words in its name", "aria-label": "Words in its name" });
  const [place, placeRow] = check("Only with a place"), [evening, eveningRow] = check("Only in the evening (from 17:00)");
  const things = ha.devices.filter((d) => HC_KINDS.includes(d.kind)).flatMap((d) => (["scene", "script"].includes(d.kind) ? [[`${d.id}|press`, d.name]] : [[`${d.id}|on`, `${d.name} on`], [`${d.id}|off`, `${d.name} off`]]));
  const what = select("What happens", [["lights|off", "All lights off"], ...things]);
  const event = el("div", { class: "hc-event" }, before, words, placeRow, eveningRow);
  when.addEventListener("change", () => { event.hidden = when.value === "alarm"; before.hidden = when.value !== "start"; });
  const add = haButton("Add", () => {
    const [entity, how] = what.value.split("|"), d = ha.devices.find((x) => x.id === entity);
    change({ add: { when: when.value, before: when.value === "start" ? Number(before.value) : 0, words: words.value, place: place.checked, evening: evening.checked, entity, do: how, name: d?.name || "" } });
  });
  box.replaceChildren(...(rows.length ? rows : [el("p", { class: "ml-note" }, "Nothing yet. For example: when an evening event with a place starts, all lights off.")]),
    el("h2", {}, "New"), el("div", { class: "hc-new" }, when, event, what, add), tqHouse());
}
