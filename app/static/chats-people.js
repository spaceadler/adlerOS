// Chats and your contacts: who a chat is with (in its header and on their page
// in Contacts), how much you wrote with whom (Overview), and who's waiting for
// an answer (Your Day). What's certain and what's only a guess is the server's
// to say (features/chats_people.py). A guess is always shown as one, until you
// say so yourself, and that can be undone.
// Without Chats none of it is there: each part asks by itself and draws
// nothing when there's no answer.
// Uses chats.js, chats-room.js, $, el, svg, api, toast, openMenu, menuOn, cfPicker,
// cfContacts, ct, ctAvatar, ctGoTo, ctShow, CT_ICONS, tdLine, tdAgo, tdGet, tdShow, TD_PARTS.
"use strict";

const CW_SHOWN = 6; // of somebody's chats, before Show all
const cwAsk = async (path) => { const { status, body } = await api(`/api/chats/${path}`).catch(() => ({ status: 0 })); return status === 200 ? body : null; };
// A contact's id as Contacts has it: Monica's are numbers.
const cwId = (id) => (/^\d{1,12}$/.test(id) ? Number(id) : id);

// One chat, from anywhere. message: opened at that one.
async function chGoTo(room, message = "") {
  await openChats();
  if (ch.page !== "chats" || !$("ch-split")) return; // it says itself what's wrong
  if (!ch.ready) return toast("Your chats are still loading. Try again in a moment.");
  chOpen(room, message);
}

// ------------------------------------------------------------- saying who it is

// person: a contact's id, "" for none of them, null for what it was without you
// saying anything. then: after it, and after its Undo.
async function cwSay(room, person, said, then) {
  let got;
  try { got = await chPost("who", { room, person }); } catch (e) { return toast(chDot(e.message)); }
  toast(said, { label: "Undo", run: async () => { try { await chPost("who", { room, person: got.was }); then(); } catch (e) { toast(chDot(e.message)); } } });
  then();
}

async function cwPick(room, name, then) {
  await cfContacts();
  const all = ct.all?.length ? ct.all : ct.list || [];
  if (!all.length) return toast("There's nobody in Contacts yet.");
  cfPicker({ title: `Who is ${name}?`, say: "Your contacts.", people: all.map((c) => ({ ...c, face: el("span", { class: "ga-face cf-none" }, ctAvatar(c, "big")) })), run: (c) => cwSay(room, String(c.id), `It's ${c.name}.`, then) });
}

// In a chat's header: whose it is, or a way to say so. Empty until it's known,
// and for a group or a bridge.
function cwHead(c) {
  const slot = el("div", { class: "ch-who" });
  if (!c.direct || c.bot) return slot;
  const draw = async () => {
    const got = await cwAsk(`who?${new URLSearchParams({ room: c.id })}`);
    slot.replaceChildren();
    if (!got?.ask) return;
    const b = el("button", { type: "button", class: "chip-button", "aria-haspopup": "menu", title: { said: "You said so", number: "By their phone number" }[got.how] || "" }, got.person ? el("span", { dir: "auto" }, got.name || "Contact") : got.no ? "Nobody in Contacts" : "Who is this?");
    b.addEventListener("click", () => { const r = b.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, cwMenu(c, got, draw)); });
    slot.append(b);
  };
  draw();
  return slot;
}
function cwMenu(c, got, then) {
  return [
    got.person && { label: "Open their contact", run: () => ctGoTo(cwId(got.person)) },
    ...got.maybe.map((m) => ({ label: `It's ${m.name} (${m.why})`, run: () => cwSay(c.id, m.id, `It's ${m.name}.`, then) })),
    { label: got.person ? "Somebody else…" : "Pick a contact…", run: () => cwPick(c.id, c.name, then) },
    !got.no && { label: "None of my contacts", run: () => cwSay(c.id, "", "It's none of your contacts.", then) },
    got.how === "said" && { label: "Forget what I said", run: () => cwSay(c.id, null, "Forgotten.", then) },
  ].filter(Boolean);
}

// --------------------------------------------------------- on a contact's page

const cwPerson = (id) => cwAsk(`person?${new URLSearchParams({ id: String(id) })}`);

function cwSection(p, chats) {
  const box = el("section", { class: "ct-section cw-chats", hidden: "" });
  let all = false;
  const again = async () => draw(await cwPerson(p.id));
  const row = (c, button, sub) => el("div", { class: "cw-row" }, tdLine({ title: c.name, sub, side: c.time ? chWhen(c.time) : "", mark: chMark(c.app, c.app_name), run: () => chGoTo(c.room) }), button);
  const button = (label, run) => { const b = el("button", { type: "button", class: "chip-button" }, label); b.addEventListener("click", run); return b; };
  const draw = (got) => {
    if (!got?.ready) return;
    const mine = got.chats.slice(0, all ? got.chats.length : CW_SHOWN).map((c) => {
      const x = el("button", { type: "button", class: "ct-x", title: "Not theirs", "aria-label": `${c.name} in ${c.app_name || "Matrix"} isn't ${p.name}` }, svg(CT_ICONS.close));
      x.addEventListener("click", () => cwSay(c.room, "", `That chat isn't ${p.name}'s.`, again));
      return row(c, x, [c.app_name, c.old && "an old chat"].filter(Boolean).join(", "));
    });
    if (got.chats.length > mine.length) mine.push(button(`Show all ${got.chats.length}`, () => { all = true; draw(got); }));
    const last = [[got.mine, "you"], [got.theirs, "they"]].filter(([at]) => at).map(([at, who]) => `${who} ${chDays(at) > 0 ? "on" : "at"} ${new Date(at).toLocaleString([], chDays(at) > 0 ? { day: "numeric", month: "long", year: "numeric" } : { hour: "2-digit", minute: "2-digit" })}`);
    box.replaceChildren(el("h2", {}, "Chats"), ...(last.length ? [el("p", { class: "vd-dim ct-last" }, `Last written: ${last.join(", ")}.`)] : []), ...mine,
      ...(got.maybe.length ? [el("h3", { class: "lk-title" }, "Maybe theirs too"), ...got.maybe.map((c) => row(c, button("It's them", () => cwSay(c.room, String(p.id), `It's ${p.name}.`, again)), [c.app_name, c.why].filter(Boolean).join(", ")))] : []),
      el("div", { class: "ct-add-row" }, button("Link a chat…", () => cwLink(p, got, again))));
    box.hidden = false;
  };
  chats.then(draw);
  return box;
}

// A chat of theirs that isn't known as theirs yet.
async function cwLink(p, got, then) {
  const list = await cwAsk("list"), have = new Set(got.chats.map((c) => c.room));
  const some = [...(list?.chats || []), ...(list?.archive || [])].filter((c) => c.direct && !c.bot && !have.has(c.id));
  if (!some.length) return toast(list ? "There's no other chat with one person." : "Chats didn't answer. Try again.");
  cfPicker({ title: `Which chat is with ${p.name}?`, say: "Your chats with one person.", people: some.map((c) => ({ ...c, face: el("span", { class: "ga-face cf-none" }, chFace(c.name, c.picture, c.app ? chMark(c.app, c.app_name) : "")) })),
    run: (c) => cwSay(c.id, String(p.id), `That chat is ${p.name}'s.`, then) });
}

// ------------------------------------------------------------- in Overview

// A day's or a week's messages with somebody, or in a group you wrote in.
const cwLine = (x) => tdLine({ title: x.name, sub: [x.group ? "A group" : "", x.apps.join(", ")].filter(Boolean).join(", "), side: `${(x.mine + x.theirs).toLocaleString()}${x.mine && x.theirs ? `, ${x.mine.toLocaleString()} yours` : ""}`, run: () => chGoTo(x.room) });

// Who wrote last and has no answer: [its lines], null for nobody.
async function cwWaiting() {
  const got = await tdGet("/api/chats/waiting");
  if (!got?.items.length) return null;
  const again = () => { const part = TD_PARTS.find((x) => x.id === "waiting"); cwWaiting().then((nodes) => { if ($("td-parts")) tdShow(part, nodes); }, () => {}); };
  const say = (w, until) => chPost("waiting", { room: w.room, until }).then(again);
  return got.items.map((w) => {
    const no = el("button", { type: "button", class: "chip-button", "aria-label": `${w.name} isn't waiting` }, "Not waiting");
    no.addEventListener("click", () => say(w, w.time).then(() => toast(`${w.name} isn't waiting, until they write again.`, { label: "Undo", run: () => say(w, 0).catch((e) => toast(chDot(e.message))) }), (e) => toast(chDot(e.message))));
    return el("div", { class: "cw-row" }, tdLine({ title: w.name, sub: w.app_name, side: tdAgo(w.time), mark: w.app ? chMark(w.app, w.app_name) : "", run: () => chGoTo(w.room) }), no);
  });
}
