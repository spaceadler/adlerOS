// Who's on the live map: you pick them, what shows of each, and for somebody
// else the day they said yes. The page says in plain words what sharing means
// and how to stop it, to read together with them.
// Uses el, api, toast, openModal, closeModal, confirmDialog, lkGet, tdLine,
// wrHead, wrButton, wl, wlPost, wlTo.
"use strict";

const WL_SHOWS = [["exact", "The exact place, on the map", "the exact place"], ["battery", "The battery", "the battery"], ["ring", "It can be rung from here", "ringing it"]];
const WL_MEANS = [
  ["Who sees it", "Everybody who can log in to this adlerOS. adlerOS gives it to no company and no AI, and it's in no link that can be shared. Only when somebody here presses Directions does that one place go to Google Maps, to find the way."],
  ["What they see", "The last place the phone told Home Assistant, how long ago that was, and what's ticked for you above. Without the exact place, only the name of a place Home Assistant knows, like Home or Work."],
  ["When the phone is asked", "Home Assistant's app sends the place now and then by itself. While somebody presses Follow live, the phone is asked every 15 seconds, for a quarter of an hour at most. The phone doesn't show a message when that happens."],
  ["What's kept", "adlerOS writes no place down. Home Assistant keeps its own history, ten days unless it was set otherwise."],
  ["How you stop", "On your phone, in Home Assistant's app, at any time and without asking. On Android: Settings, Companion app, Manage sensors, Background location, and turn it off or set Location sent to Disabled. On an iPhone: Settings, your server, Privacy, and set Location sent to Never. There you can also send only the name of a zone. The last place stays here, grey and with its age, until you're taken off the map."],
];

async function wlShare() {
  const main = $("wr-main"), head = () => wrHead("Who's on the map", "Live", wrButton("Back to the map", () => wlTo("live")));
  main.replaceChildren(head(), el("p", { class: "td-none" }, "Looking…"));
  let list, all = { choices: [], phones: [] }, wrong = "";
  try { list = await lkGet("/api/live/list"); } catch (e) { return main.replaceChildren(head(), el("p", { class: "td-none" }, e.message)); }
  if (list.connected) try { all = await lkGet("/api/live/choices"); } catch (e) { wrong = e.message; }
  if (wl.page !== "share" || !main.isConnected) return;
  const known = new Map(all.choices.map((c) => [c.id, c])), name = (id) => known.get(id)?.name || id.split(".")[1].replaceAll("_", " ");
  const left = all.choices.filter((c) => !list.devices.some((d) => d.id === c.id));
  const row = (d) => el("div", { class: "wl-one" }, tdLine({ title: name(d.id), sub: [d.mine ? "Yours" : `Said yes on ${wlDay(d.agreed)}`, `shows ${["the place's name", ...WL_SHOWS.filter(([id]) => d.show.includes(id)).map(([, , short]) => short)].join(", ")}`, !d.notify && "its phone can't be asked or rung"].filter(Boolean).join(" · "), run: () => wlPick({ ...known.get(d.id), ...d, name: name(d.id) }, all.phones) }),
    el("div", { class: "wl-more" }, wrButton("Change", () => wlPick({ ...known.get(d.id), ...d, name: name(d.id) }, all.phones)), wrButton("Take off the map", () => wlOff(d, name(d.id)), "chip-button destructive")));
  const choice = (c) => tdLine({ title: c.name, sub: c.kind === "person" ? "A person" : "A device", side: "Add", run: () => wlPick({ ...c, mine: false, show: ["exact", "battery", "ring"], isNew: true }, all.phones) });
  main.replaceChildren(head(), el("div", { class: "wr-two" },
    el("div", { class: "wr-lists" },
      el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "On the map"), ...(list.devices.length ? list.devices.map(row) : [el("p", { class: "td-none" }, "Nobody yet.")])),
      ...(wrong ? [el("p", { class: "td-none" }, wrong)] : []),
      ...(!list.connected ? [el("p", { class: "td-none" }, "Home Assistant isn't connected, so there's nobody to pick from.")] : []),
      ...(left.length ? [el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "In Home Assistant, and not on the map"), ...left.map(choice))] : [])),
    el("section", { class: "td-part wl-means" }, el("h2", { class: "lb-title" }, "What sharing means"), el("p", {}, "Read this together with everybody before you put them on the map."), ...WL_MEANS.flatMap(([title, text]) => [el("h3", {}, title), el("p", {}, text)]))));
}
const wlDay = (day) => { const d = new Date(`${day}T00:00`); return Number.isNaN(+d) ? "a day nobody noted" : d.toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" }); };

// One of them, in a dialog: whose it is, their yes, what shows, and its phone.
function wlPick(d, phones) {
  const tick = (label, on) => { const box = el("input", { type: "checkbox" }); box.checked = on; return [box, el("label", { class: "wl-tick" }, box, el("span", {}, label))]; };
  const [mine, mineRow] = tick("This is mine", d.mine === true), [yes, yesRow] = tick(`${d.name} knows what this means and said yes`, Boolean(d.agreed));
  const shows = WL_SHOWS.map(([id, label]) => [id, ...tick(label, (d.show || []).includes(id))]);
  const phone = el("select", { class: "field-input", "aria-label": "Its phone" }, el("option", { value: "" }, "No phone with Home Assistant's app"), ...phones.map((p) => el("option", { value: p, ...(p === d.notify ? { selected: "" } : {}) }, p.replace("mobile_app_", "").replaceAll("_", " "))));
  const error = el("p", { class: "error", role: "alert" }), go = el("button", { type: "submit", class: "button-primary wide" }, d.isNew ? "Put on the map" : "Save"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const same = () => { yesRow.hidden = mine.checked; };
  mine.addEventListener("change", same);
  same();
  cancel.addEventListener("click", closeModal);
  const form = el("form", {}, mineRow, yesRow, el("h3", {}, "What shows"), ...shows.map(([, , r]) => r), el("h3", {}, "Its phone, to ask and to ring"), phone, error, el("div", { class: "dialog-actions" }, cancel, go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!mine.checked && !yes.checked) { error.textContent = "Somebody else goes on the map only when they said yes."; return; }
    if (go.disabled) return;
    go.disabled = true;
    try {
      await wlPost("list", { put: { id: d.id, mine: mine.checked, agreed: yes.checked, show: shows.filter(([, box]) => box.checked).map(([id]) => id), notify: phone.value, battery: d.battery || "" } });
      closeModal();
      wlShare();
    } catch (e2) { error.textContent = e2.message; go.disabled = false; }
  });
  openModal(el("div", { class: "dialog material wl-dialog", role: "dialog", "aria-modal": "true", "aria-label": d.name }, el("h2", { dir: "auto" }, d.name), form));
}

async function wlOff(d, name) {
  if (!(await confirmDialog({ title: `Take ${name} off the map?`, body: "adlerOS then doesn't ask about it any more. Home Assistant isn't changed.", button: "Take off" }))) return;
  try { await wlPost("list", { remove: d.id }); toast(`${name} is off the map.`); } catch (e) { toast(e.message); }
  if (wl.page === "share") wlShare();
}
