// Links: every kind of thing the server knows has a name, a picture and a way to open it.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { Page, STATIC } from "./page.mjs";

const page = new Page();
page.load();
const source = fs.readFileSync(path.join(STATIC, "../features/links.py"), "utf8");
const from = source.indexOf("\nKINDS = (");
const kinds = [...source.slice(from, source.indexOf(")\n", from)).matchAll(/"(\w+)"/g)].map((m) => m[1]);

test("the page knows every kind, each with a picture that's there", () => {
  const known = page.get("LK_KINDS");
  assert.deepEqual(Object.keys(known).sort(), [...kinds].sort());
  for (const [kind, { icon }] of Object.entries(known)) assert.ok(fs.existsSync(path.join(STATIC, `dock/${icon}.svg`)) || icon === "files", `${kind}: ${icon}`);
});

test("each new kind opens in its app", async () => {
  const opened = [];
  page.get(`(seen) => {
    openPhone = (t) => seen("phone " + t); openClock = (t) => seen("clock " + t); openHass = () => seen("hass"); openJournalAt = (p) => seen("journal " + p); openIptv = () => seen("iptv"); openNews = () => seen("news");
    openMusic = async () => seen("music"); musicShow = (v) => seen(v.kind + " " + v.key); music.songs.set("s", { album: "A", albumArtist: "B", artists: [] });
    openPodcasts = async () => seen("podcasts"); pcShow = (v) => seen(v.kind + " " + v.id); pc.byId.set("p", {}); openBooks = async () => seen("books"); bk.books = [{ id: "b" }]; bkOpenBook = async (id) => seen("book " + id);
    openVideos = async () => seen("videos"); vdShow = (v) => seen(v.kind + " " + v.id); openEntry = (e, p) => seen(e.kind + " " + p); openWeb = (o) => seen("web " + o.page.url); openRecipes = (o) => seen("recipes " + (o.slug || o.view)); openMood = () => seen("mood"); chGoTo = (r) => seen("chat " + r);
    openSync = (o) => seen("sync " + (o.folder || o.view)); toast = (t) => seen("toast " + t);
  }`)((x) => opened.push(x));
  const go = async (kind, key = "k", at = {}) => { opened.length = 0; await page.get("lkOpen")({ kind, key, title: "T", at }); return opened.join(", "); };
  const album = page.get(`musicAlbumKey(music.songs.get("s"))`);
  for (const [says, ...t] of [["phone recents", "call"], ["clock alarms", "alarm"], ["hass", "device"], ["journal /user/a.md", "entry", "/user/a.md"], [`music, album ${album}`, "song", "s"], ["music, toast That song isn't in your library any more.", "song", "gone"], ["music, album k", "album"], ["music, playlist k", "playlist"],
    ["podcasts, item p", "episode", "p|1", { show: "p" }], ["podcasts, item p", "audiobook", "p"], ["books, book b", "book", "b"], ["books, toast That book isn't there any more.", "book", "gone"], ["videos, item k", "film"], ["video /user/a.mkv", "film", "l:/user/a.mkv"], ["videos, item k", "series"], ["iptv", "recording"],
    ["web https://a.example/", "article", "1", { url: "https://a.example/" }], ["news", "article", "1", { url: "javascript:alert(1)" }], ["news", "feed"], ["audio /user/a.m4a", "memo", "/user/a.m4a"], ["recipes soup", "recipe", "soup"], ["recipes week", "meal"], ["mood", "mood"], ["sync f", "syncfolder", "f"], ["sync devices", "syncdevice"], ["chat !a:test", "chat", "!a:test"]]) assert.equal(await go(...t), says);
});
