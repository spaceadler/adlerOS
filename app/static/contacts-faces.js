// Contacts and the people Immich knows by their face: somebody with the same
// name is the same person, and you can pick another or say it's none of them
// (features/faces.py keeps that). A contact without a picture of its own has
// Immich's, and Gallery's page of a person leads to their contact.

const cfCalled = (name) => (name || "").normalize("NFC").replace(/\s+/g, " ").trim().toLowerCase();

async function cfLoad(again = false) {
  const { status, body } = await api(`/api/contacts/faces${again ? "?again=1" : ""}`).catch(() => ({ status: 0 }));
  ct.faces = status === 200 ? { ...body, byName: new Map(body.people.filter((p) => p.name).reverse().map((p) => [cfCalled(p.name), p])), byId: new Map(body.people.map((p) => [p.id, p])) } : null;
}

function cfShow() {
  if (!ct.faces) return;
  ctList();
  const head = $("ct-main")?.querySelector(".ct-head > .ct-avatar.big");
  if (head && ct.view.kind === "person" && ct.person?.id === ct.view.id) head.replaceWith(cfAvatar(ct.person));
}

// Who a contact is in Immich: {id, name}, or null.
function cfOf(c) {
  if (!ct.faces || !c) return null;
  const mine = ct.faces.picked[String(c.id)];
  return mine === "" ? null : (mine && ct.faces.byId.get(mine)) || ct.faces.byName.get(cfCalled(c.name)) || null;
}

async function cfPick(c, person, said) {
  const got = await ctPost("face", { key: String(c.id), person });
  if (!got?.ok) return toast(got?.error || "That didn't work.");
  toast(said);
  await cfLoad();
  ctList();
  if (isOpen("contacts") && ct.view.kind === "person" && ct.view.id === c.id) ctShow({ kind: "person", id: c.id }, true);
}

const cfFace = (p) => { const img = el("img", { src: `/api/gallery/face/${p.id}`, alt: "", loading: "lazy" }); img.addEventListener("error", () => img.remove()); return el("span", { class: "ga-face" }, img); };

// The faces to pick from, the named ones first.
function cfPicker({ title, people, say, run }) {
  const input = el("input", { class: "field-input wide-input", type: "search", placeholder: "A name", spellcheck: "false", autocomplete: "off", "aria-label": "Look for a name" });
  const grid = el("div", { class: "ga-people cf-people" }), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const draw = () => {
    const q = cfCalled(input.value), found = people.filter((p) => !q || cfCalled(p.name).includes(q)).slice(0, 300);
    grid.replaceChildren(...found.map((p) => {
      const b = el("button", { type: "button", class: "ga-person", "aria-label": p.name || "Somebody without a name" }, p.face, el("span", { class: "ga-card-title" }, p.name || "Unnamed"));
      b.addEventListener("click", () => { closeModal(); run(p); });
      return b;
    }), ...(found.length ? [] : [el("p", { class: "vd-dim" }, "Nobody by that name.")]));
  };
  input.addEventListener("input", draw);
  cancel.addEventListener("click", closeModal);
  draw();
  openModal(el("div", { class: "dialog material cf-pick", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", {}, title), el("p", {}, say), input, grid, el("div", { class: "dialog-actions" }, cancel)), input);
}

function cfChoose(c) {
  cfPicker({ title: `Who is ${c.name}?`, say: "The people in your photos, from Immich.", people: ct.faces.people.map((p) => ({ ...p, face: cfFace(p) })), run: (p) => cfPick(c, p.id, `${c.name} is linked to their photos.`) });
}

// What a contact's menu has about it.
function cfItems(c) {
  if (!ct.faces) return [];
  const them = cfOf(c), mine = ct.faces.picked[String(c.id)];
  return [
    them && { label: "All their photos", run: () => cfPhotos(them.id) },
    { label: them ? "Somebody else in the photos…" : "Find them in the photos…", run: () => cfChoose(c) },
    them && { label: "Not them in the photos", run: () => cfPick(c, "", `${c.name} isn't linked to any photos now.`) },
    mine === "" && ct.faces.byName.has(cfCalled(c.name)) && { label: "Link by their name again", run: () => cfPick(c, null, `${c.name} is linked by name again.`) },
  ].filter(Boolean);
}

async function cfPhotos(id) {
  await openGallery();
  gaShow({ kind: "person", key: id });
}

const cfAll = (id) => { const b = el("button", { type: "button", class: "ga-link cf-all" }, "All of them, in Gallery"); b.addEventListener("click", () => cfPhotos(id)); return b; };

// A picture of theirs that opens the same choices.
function cfAvatar(c) {
  const face = ctAvatar(c, "big");
  if (!ct.faces) return face;
  const b = el("button", { type: "button", class: "cf-avatar", "aria-label": `${c.name} in your photos`, "aria-haspopup": "menu" }, face);
  b.addEventListener("click", () => { const r = b.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, cfItems(c)); });
  return b;
}

// Gallery's page of a person: their contact, or a way to say who it is.
async function cfForGallery(person) {
  const slot = el("div", { class: "cf-contact" });
  await Promise.all([ct.all?.length || ct.list?.length ? null : cfContacts(), cfLoad()]);
  const all = ct.all?.length ? ct.all : ct.list || [];
  if (!ct.faces || !all.length) return slot;
  const theirs = all.filter((c) => { const them = cfOf(c); return them && (them.id === person.id || (person.name && ct.faces.picked[String(c.id)] === undefined && cfCalled(them.name) === cfCalled(person.name))); });
  const button = (label, run) => { const b = el("button", { type: "button", class: "button-secondary" }, label); b.addEventListener("click", run); return b; };
  slot.append(...(theirs.length ? theirs.slice(0, 3).map((c) => button(theirs.length > 1 ? `Open ${c.name}` : "Open their contact", () => ctGoTo(c.id)))
    : [button("Link a contact…", () => cfPicker({ title: person.name ? `Who is ${person.name}?` : "Who is this?", say: "Your contacts.", people: all.map((c) => ({ ...c, face: el("span", { class: "ga-face cf-none" }, ctAvatar(c, "big")) })),
      run: async (c) => { await cfPick(c, person.id, `Linked to ${c.name}.`); if (isOpen("gallery")) gaRender(); } }))]));
  return slot;
}

// The contacts, when the app itself hasn't been open yet.
async function cfContacts() {
  ct.dav = await ctGet("cards-status").catch(() => ({}));
  if (ctDav()) ct.all = (await ctGet("cards").catch(() => ({ contacts: [] }))).contacts;
  else {
    const got = await ctGet("list?page=1").catch(() => ({ contacts: [] }));
    ct.list = got.contacts;
    for (let page = 2; page <= Math.min(got.pages || 1, 50); page++) ct.list.push(...(await ctGet(`list?page=${page}`).catch(() => ({ contacts: [] }))).contacts);
  }
}
