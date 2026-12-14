// The pieces Music's pages are built from (headings, cards, art, buttons).
"use strict";

// --------------------------------------------------------- the pieces

function musicArt(id, { round = false } = {}) {
  const s = id ? muSong(id) : null;
  if (s?.station) return musicStationArt(s.title, s.logo);
  const box = el("span", { class: `mu-art${round ? " round" : ""}` });
  if (s?.cover) {
    const img = el("img", { src: muCover(id), alt: "", loading: "lazy", decoding: "async", draggable: "false" });
    img.addEventListener("error", () => img.remove());
    box.append(img);
  } else box.append(svg(MU_ICONS.songs));
  return box;
}

function musicButton(label, icon, run, kind = "secondary") {
  const b = el("button", { type: "button", class: `mu-button ${kind}${icon === "play" ? " fill" : ""}` }, ...(icon ? [svg(MU_ICONS[icon])] : []), el("span", {}, label));
  b.addEventListener("click", run);
  return b;
}

function musicIconButton(label, icon, run, extra = "") {
  const b = el("button", { type: "button", class: `mu-icon ${extra}`, title: label, "aria-label": label }, svg(MU_ICONS[icon]));
  b.addEventListener("click", run);
  return b;
}

function musicHead(title, sub, ...buttons) {
  return el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, title), sub ? el("p", { class: "mu-head-sub" }, sub) : ""),
    el("div", { class: "mu-head-actions" }, ...buttons));
}

function musicPlayButtons(ids, from, radio) {
  return [
    musicButton("Play", "play", () => musicPlayList(ids, 0, { from, shuffle: false }), "primary"),
    musicButton("Shuffle", "shuffle", () => musicPlayList(ids, -1, { from, shuffle: true })),
    ...(radio ? [musicButton("Radio", "radio", () => musicRadio(radio))] : []),
  ];
}

// A card: an album, an artist, a playlist, a station.
function musicCard({ art, title, sub, open, play, menu, round = false, label }) {
  const playButton = play ? el("button", { type: "button", class: "mu-card-play", "aria-label": `Play ${title}` }, svg(MU_ICONS.play)) : null;
  playButton?.addEventListener("click", (e) => { e.stopPropagation(); play(); });
  const card = el("div", { class: `mu-card${round ? " round" : ""}`, role: "link", tabindex: "0", title: label || title },
    el("div", { class: "mu-card-art" }, art, ...(playButton ? [playButton] : [])),
    el("div", { class: "mu-card-title" }, title), sub ? el("div", { class: "mu-card-sub" }, sub) : "");
  card.addEventListener("click", open);
  card.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); open(); } });
  if (menu) card.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, menu()); });
  return card;
}

function musicAlbumCard(album) {
  return musicCard({
    art: musicArt(album.cover), title: album.title, sub: album.artist || "Unknown artist",
    open: () => musicGo("album", album.key), play: () => musicPlayList(album.ids, 0, { from: album.title, shuffle: false }),
    menu: () => musicIdsMenu(album.ids, { from: album.title, album }),
  });
}

function musicArtistCard(a) {
  const cover = a.ids.find((id) => muSong(id)?.cover);
  return musicCard({
    art: musicArt(cover, { round: true }), title: a.name, sub: muCount(a.ids.length, "song"), round: true,
    open: () => musicGo("artist", a.key), play: () => musicPlayList(a.ids, -1, { from: a.name, shuffle: true }),
    menu: () => musicIdsMenu(a.ids, { from: a.name, artist: a }),
  });
}

function musicListArt(p) {
  const covers = [...new Set(p.items.filter((id) => muSong(id)?.cover).map((id) => musicAlbumKey(muSong(id)) || id))]
    .slice(0, 4).map((key) => (music.albums.get(key)?.cover || key));
  if (covers.length < 4) return musicArt(covers[0]);
  return el("span", { class: "mu-art mu-collage" }, ...covers.map((id) => musicArt(id)));
}

function musicListCard(p) {
  return musicCard({
    art: musicListArt(p), title: p.name, sub: muCount(p.items.length, "song"),
    open: () => musicGo("playlist", p.id), play: () => musicPlayList(p.items, 0, { from: p.name, shuffle: false }), menu: () => musicListMenu(p),
  });
}

function musicShelf(title, cards, more = null) {
  if (!cards.length) return "";
  const head = el("div", { class: "mu-shelf-head" }, el("h2", {}, title));
  if (more) {
    const b = el("button", { type: "button", class: "mu-link" }, "See all");
    b.addEventListener("click", more);
    head.append(b);
  }
  return el("section", { class: "mu-shelf" }, head, el("div", { class: "mu-shelf-row" }, ...cards));
}

// A list of songs that only draws the rows in view: thousands of them stay quick.
function musicVirtual(box, { count, height, render }) {
  const main = $("mu-main");
  box.style.height = `${count * height}px`;
  const rows = new Map();
  const draw = (fresh = false) => {
    if (!box.isConnected) return;
    if (fresh) { for (const n of rows.values()) n.remove(); rows.clear(); }
    const top = main.scrollTop - ((box.getBoundingClientRect().top - main.getBoundingClientRect().top) / drawnScale(main) + main.scrollTop);
    const first = Math.max(0, Math.floor(top / height) - 8);
    const last = Math.min(count - 1, Math.ceil((top + main.clientHeight) / height) + 8);
    for (const [i, n] of rows) if (i < first || i > last) { n.remove(); rows.delete(i); }
    for (let i = first; i <= last; i++) {
      if (rows.has(i)) continue;
      const n = render(i);
      n.style.top = `${i * height}px`;
      box.append(n);
      rows.set(i, n);
    }
    musicMarkPlaying(box);
  };
  return draw;
}
