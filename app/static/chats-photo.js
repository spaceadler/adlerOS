// Chats: a photo without what's written inside it. A phone writes the place it
// was taken into it, which nobody in a chat was meant to get. The picture itself
// stays as it is, and so does which way up it goes.
"use strict";

const chHolds = (type) => /^(image|video)\//.test(type || "") && !/^image\/(jpeg|png|gif|svg\+xml|bmp)$/.test(type); // may hold a place, and it can't be taken out here

// JPEG or PNG bytes without it; others as they are. Throws when one is broken
// where it would be written, since then nobody knows what's in it.
function chNoPlace(b) {
  if (b[0] === 0xff && b[1] === 0xd8) return chCleanJpeg(b);
  return [0x89, 0x50, 0x4e, 0x47].every((n, i) => b[i] === n) ? chCleanPng(b) : b;
}
const chUnclear = () => new Error("It wasn't sent, since this photo is damaged and may hold the place it was taken");
function chJoined(parts) {
  const all = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of parts) { all.set(p, at); at += p.length; }
  return all;
}

function chCleanJpeg(b) {
  const parts = [], starts = (at, word) => [...word].every((c, i) => b[at + i] === c.charCodeAt(0));
  let i = 2, turn = 1;
  while (i < b.length) {
    if (b[i] !== 0xff) throw chUnclear();
    while (b[i + 1] === 0xff) i++;
    const kind = b[i + 1];
    if (kind === 0xd9) { parts.push(b.subarray(i, i + 2)); break; } // what comes after the end (a film, a second picture) stays here
    const end = i + 2 + (b[i + 2] << 8 | b[i + 3]);
    if (!(end >= i + 4 && end <= b.length)) throw chUnclear();
    if (kind === 0xe1 && starts(i + 4, "Exif")) turn = chTurn(b.subarray(i + 10, end));
    // Of the notes (APP0 to 15 and comments) only what the colours need is kept.
    const note = kind >= 0xe0 && kind <= 0xef || kind === 0xfe;
    if (!note || kind === 0xe0 && starts(i + 4, "JFIF") || kind === 0xe2 && starts(i + 4, "ICC_PROFILE") || kind === 0xee && starts(i + 4, "Adobe")) parts.push(b.subarray(i, end));
    i = end;
    if (kind !== 0xda) continue;
    const from = i; // the picture, up to the next mark
    while (i < b.length && !(b[i] === 0xff && b[i + 1] !== 0 && b[i + 1] !== 0xff && !(b[i + 1] >= 0xd0 && b[i + 1] <= 0xd7))) i++;
    parts.push(b.subarray(from, i));
  }
  const which = turn > 1 ? [0xff, 0xe1, 0, 34, 0x45, 0x78, 0x69, 0x66, 0, 0, 0x4d, 0x4d, 0, 42, 0, 0, 0, 8, 0, 1, 0x01, 0x12, 0, 3, 0, 0, 0, 1, 0, turn, 0, 0, 0, 0, 0, 0] : [];
  return chJoined([Uint8Array.of(0xff, 0xd8), Uint8Array.from(which), ...parts]);
}
// Which way up it goes (1 to 8), from its Exif.
function chTurn(x) {
  const little = x[0] === 0x49, n = (at, size) => { let v = 0; for (let i = 0; i < size; i++) v = v * 256 + (x[at + (little ? size - 1 - i : i)] || 0); return v; };
  const first = n(4, 4);
  for (let i = 0, many = n(first, 2); i < many && first + 2 + i * 12 < x.length; i++) {
    const at = first + 2 + i * 12;
    if (n(at, 2) === 0x0112) { const turn = n(at + 8, 2); return turn >= 1 && turn <= 8 ? turn : 1; }
  }
  return 1;
}

function chCleanPng(b) {
  const parts = [b.subarray(0, 8)];
  for (let i = 8; i < b.length;) {
    const end = i + 12 + ((b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3]) >>> 0), kind = String.fromCharCode(...b.subarray(i + 4, i + 8));
    if (end > b.length) throw chUnclear();
    if (!["eXIf", "tEXt", "zTXt", "iTXt"].includes(kind)) parts.push(b.subarray(i, end));
    i = end;
    if (kind === "IEND") break;
  }
  return chJoined(parts);
}
