// What a message in Chats can become: a task or an event, filled in with its
// words for you to look over, and linked back to that message. Its photo or
// file goes to Gallery, to a folder you pick, or to Documents. And on a trip's
// page, who you wrote with on its days.
// Uses keep.js, chats.js, chGoTo, chMedia, mkTask, calNew, calCheck, calBuild,
// calCanEdit, calFromYmd, docSendable, lkSend, lkEnd, lkChat, cwLine, el, toast.
"use strict";

// The message itself, as the end of a link: a click opens the chat there.
const ckHere = (m, c) => ({ ...lkChat(c), at: { message: m.id } });
LK_OPEN.chat = (t) => chGoTo(t.key, t.at?.message || "");

const ckFirst = (text) => (text.split("\n").find((line) => line.trim()) || "").trim().slice(0, 200);
const ckWords = (m, c) => `${m.mine ? "You" : m.name || m.sender} in ${c.name}, ${new Date(m.time).toLocaleString([], { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" })}:\n\n${m.text}`;
const ckWhen = async (m) => (await keepPost("when", { text: m.text.slice(0, 5000), at: m.time, tz: lkZone() }).catch(() => null))?.when; // without it, he fills the day in

async function ckTask(m, c) {
  const when = await ckWhen(m);
  mkTask({ heading: "New task from this message", title: ckFirst(m.text), due: when ? when.start.slice(0, 10) : "", words: when ? `The message says: “${when.words}”` : "", description: ckWords(m, c).slice(0, 4000), other: ckHere(m, c) });
}

async function ckEvent(m, c) {
  const w = await ckWhen(m);
  calBuild();
  if (!cal.status?.ok) await calCheck();
  if (!calCanEdit()) return toast("Connect your calendar first: open Calendar, it says how.");
  const fill = { title: ckFirst(m.text), notes: ckWords(m, c).slice(0, 4000) };
  const made = (uid, title) => { if (uid) lkSend({ do: "add", a: ckHere(m, c), b: { kind: "event", key: uid, title: title || "(No title)", at: {} } }); toast("It's in your calendar, linked to the message."); };
  if (!w) calNew({ fill, made });
  else if (w.allDay) calNew({ allDay: true, day: calFromYmd(w.start), end: calFromYmd(w.end), fill, made });
  else calNew({ start: new Date(w.start), end: new Date(w.end), fill, made });
}

// ------------------------------------------------------------- its file

const ck = { busy: new Set() };
async function ckSave(m, c, where) {
  const folder = where === "files" ? await keepFolder(`Save ${m.file.name || "it"} in`) : "";
  if (folder === null || ck.busy.has(`${m.id} ${where}`)) return;
  ck.busy.add(`${m.id} ${where}`);
  let got;
  if (m.file.size > 5e6) toast("Saving it…");
  try { got = await keepPost("chat-file", { media: m.file.media, name: m.file.name || "", where, folder, at: m.time }); } catch (e) {
    return toast(where === "gallery" && e.code === 403 ? "Immich's key may not add photos. Give it asset.upload in Immich, under API keys." : e.message);
  } finally { ck.busy.delete(`${m.id} ${where}`); }
  if (where === "documents") return keepPaper(ckHere(m, c), got, `the chat with ${c.name}`);
  if (got.photo && !got.new) return toast("Your Gallery had it already.");
  const gone = async () => {
    const { status, body } = await (got.photo ? api("/api/gallery/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "trash", ids: [got.photo] }) })
      : api("/api/files/delete", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ paths: [got.path] }) })).catch(() => ({ status: 0 }));
    toast(status === 200 ? "It's in the Trash." : body?.error || "That didn't work.");
  };
  toast(got.photo ? "It's in your Gallery." : where === "gallery" ? `${got.name} is in your Gallery's folder.` : `${got.name} is in ${folder.split("/").pop() === "user" ? "User" : folder.split("/").pop() === "desktop" ? "Desktop" : folder.split("/").pop()}.`, { label: "Undo", run: gone });
}

// What a message's menu has for it. c: its chat.
function ckItems(m, c) {
  const words = (m.text || "").trim(), file = m.file && chMedia(m.file.media), shows = ["image", "video"].includes(m.kind);
  return [words && { label: "Make a task…", run: () => ckTask(m, c) }, words && { label: "Make an event…", run: () => ckEvent(m, c) },
    file && shows && { label: "Save to Gallery", run: () => ckSave(m, c, "gallery") }, file && { label: "Save to Files…", run: () => ckSave(m, c, "files") },
    file && docSendable([m.file.name || ""]) && { label: "Save to Documents", run: () => ckSave(m, c, "documents") }].filter(Boolean);
}

// ------------------------------------------------------------- on a trip

// Who you wrote with on a trip's days; nothing without Chats.
async function ckTrip(t) {
  const got = await keepGet("trip-chats", { id: t.id }).catch(() => null);
  return got?.items.length ? el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Who you wrote with"), ...got.items.map(cwLine)) : null;
}
