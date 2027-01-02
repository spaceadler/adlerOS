// What an open mail offers: its booking for the trip on those days, its
// addresses on the map, and who wrote it for Contacts. On a trip's page, the
// bookings in your mail for it. All of it is only offered: a click does it, and
// says before what it does.
// Uses keep.js, mail.js (mlRef, mlAbout, mlGoTo), lkMail, lkSend, lkTrip,
// openContacts, ctShow, ctDav, openModal, closeModal, wrMap, el, toast.
"use strict";

const MB_KINDS = { flight: "Flight", train: "Train", bus: "Bus", hotel: "Hotel" };
const mbSays = (b) => `${b.title || MB_KINDS[b.kind] || "Booking"}, ${keepDays(b.from, b.to)}${b.number ? `, number ${b.number}` : ""}`;

// Under the mail's header. Asked for once, when it's opened.
function mbOffers(o) {
  const box = el("div", { class: "keep-offers" });
  if (o.keep) mbDraw(box, o);
  else if (!o.body.encrypted) {
    o.keep = false;
    const { account, folder, validity, uid } = mlRef(o.row, o);
    keepGet("mail", { account, folder, validity, uid }).then((got) => { o.keep = got; mbDraw(box, o); }, () => {}); // only offers: nothing said without
  }
  return box;
}

function mbDraw(box, o) {
  const ref = mlRef(o.row, o), lines = [];
  for (const b of o.keep.bookings) for (const t of b.trips) lines.push(mbBooking(b, t, () => lkMail(ref)));
  const maps = o.keep.addresses.map((a) => { const b = el("button", { type: "button", class: "chip-button", title: "Show it on the map", dir: "auto" }, `Map: ${a}`); b.addEventListener("click", () => mbMap(a, o.keep.server)); return b; });
  box.replaceChildren(...lines, ...(maps.length ? [el("div", { class: "keep-chips" }, ...maps)] : []));
}

// One booking and one trip on its days. of: finds out the mail, as a thing to link.
function mbBooking(b, t, of) {
  const go = el("button", { type: "button", class: "mu-button secondary" }, t.linked ? "Linked" : "Link to the trip");
  go.disabled = t.linked;
  go.addEventListener("click", async () => {
    if (go.disabled) return;
    go.disabled = true;
    const me = await of(), made = me && await lkSend({ do: "add", a: me, b: lkTrip(t) });
    if (!made) { go.disabled = false; return; }
    t.linked = true;
    go.textContent = "Linked";
    toast(`The mail is linked to ${t.title}.`, made.new ? { label: "Undo", run: async () => { if (await lkSend({ do: "remove", id: made.id })) { t.linked = go.disabled = false; go.textContent = "Link to the trip"; } } } : null);
  });
  return el("div", { class: "ml-blocked" }, el("span", { dir: "auto" }, b.sure ? `${mbSays(b)}. That's during ${t.title}.` : `This may be a booking: the mail says “${b.words}”. ${t.title} is on that day.`), go);
}

// ------------------------------------------------------------- an address

// Looking it up asks a server on the internet, so what's sent and where is
// said first, and can be changed.
function mbMap(text, server) {
  const input = el("input", { class: "field-input wide-input", type: "text", maxlength: "200", value: text, dir: "auto", "aria-label": "Address" }), map = el("div", { class: "keep-map" });
  const go = el("button", { type: "submit", class: "button-primary wide" }, "Look it up"), cancel = el("button", { type: "button", class: "button-secondary" }, "Close");
  const form = el("form", {}, input, el("p", { class: "vd-dim" }, `This address is sent to ${server || "the address server"} to find out where it is, and nothing else of the mail.`), map, el("div", { class: "dialog-actions" }, cancel, go));
  cancel.addEventListener("click", closeModal);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled || !input.value.trim()) return;
    go.disabled = true;
    try {
      const got = await keepPost("address", { text: input.value });
      map.replaceChildren(got.lat === null ? el("p", { class: "lk-none" }, "It isn't found. Try it with fewer words: a street and a town.") : wrMap({ dots: [{ lat: got.lat, lon: got.lon, label: got.address, size: 22, cls: "other", run: () => {} }] }));
    } catch (err) { map.replaceChildren(el("p", { class: "lk-none" }, err.message)); }
    go.disabled = false;
  });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "On the map" }, el("h2", {}, "On the map"), form));
}

// ------------------------------------------------------------- who wrote it

// In the mail's "make" menu. Nothing for your own mail.
function mbItems(o) {
  const who = o.keep?.sender;
  if (!who) return [];
  if (who.person) return [{ label: `Open ${who.known || "them"} in Contacts`, run: () => mbOpen(who.person) }];
  return [{ label: "Add who wrote it to Contacts…", run: () => mbAdd(who) }];
}
const mbId = (id) => (/^\d{1,12}$/.test(id) ? Number(id) : id);
const mbOpen = (id) => openContacts().then(() => ctShow({ kind: "person", id: mbId(id) }));
// fill: what the form begins with. It's saved when you say so there.
const mbForm = (id, fill) => openContacts().then(() => ctShow({ kind: "edit", id: id === null ? null : mbId(id), fill }));

function mbAdd(who) {
  const fill = { first: who.first, last: who.last, email: who.email };
  if (!who.maybe.length) return mbForm(null, fill);
  const row = (name, side, run) => { const b = el("button", { type: "button", class: "lk-thing" }, el("img", { src: "/api/dock-icon/contacts", alt: "" }), el("span", { class: "lk-words" }, el("b", { dir: "auto" }, name), el("small", { dir: "auto" }, side))); b.addEventListener("click", () => { closeModal(); run(); }); return b; };
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Who wrote it" }, el("h2", { dir: "auto" }, `Is ${who.name || who.email} one of these?`), el("p", { dir: "auto" }, `You see the form first, with ${who.email} filled in.`),
    ...who.maybe.map((m) => row(m.name, m.why, () => mbForm(m.id, { email: who.email }))), row("Somebody new", "A new contact", () => mbForm(null, fill)), el("div", { class: "dialog-actions" }, cancel)));
}

// ------------------------------------------------------------- on a trip

// The bookings for a trip's days, looked for when you ask: it reads some of
// the mails that have one.
function mbTrip(t) {
  const list = el("div", {}), go = el("button", { type: "button", class: "chip-button" }, "Look for bookings in your mail");
  go.addEventListener("click", async () => {
    if (go.disabled) return;
    go.disabled = true;
    list.replaceChildren(el("p", { class: "vd-dim" }, "Looking through your mail…"));
    try {
      const got = await keepPost("trip-bookings", { id: t.id });
      const notes = [!got.mails.length && "No mail has a booking for these days that it says for certain.", got.away.length && `${got.away.join(" and ")} didn't answer.`, !got.all && "There wasn't time for all of them."].filter(Boolean).join(" ");
      list.replaceChildren(...got.mails.flatMap((m) => m.bookings.map((b) => mbFound(m, b, t))), notes ? el("p", { class: "vd-dim" }, notes) : "");
    } catch (e) { list.replaceChildren(el("p", { class: "vd-dim" }, e.message)); }
    go.disabled = false;
  });
  return el("div", { class: "td-parts keep-trip" }, el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Bookings"), list, go));
}

function mbFound(m, b, t) {
  const line = mbBooking({ ...b, sure: true }, { ...t, linked: m.linked }, () => lkMail(m)), open = el("button", { type: "button", class: "chip-button" }, "Open the mail");
  open.addEventListener("click", () => mlGoTo(m));
  line.insertBefore(open, line.lastChild);
  return line;
}
