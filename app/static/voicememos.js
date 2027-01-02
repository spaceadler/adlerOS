// Voice Memos: record in the browser, and what you record is an ordinary
// sound file in User's "Voice Memos" folder. The list is that folder, so a
// file put there some other way shows up too, and renaming or deleting (to
// the Trash) is done to the file itself, over the files API (/api/files).
// - Record, pause, go on; the levels move as you speak. The screen stays on.
//   Closing the window keeps what's recorded so far.
// - A recording that couldn't be saved stays here, to save again or download.
// - Tap one to play it: its waveform to jump about, 15 seconds back or on,
//   and the speed.
// Browsers give the microphone only to an https page.
// Uses $, el, svg, api, toast, openMenu, openWindow, closeWindow, isOpen,
// registerWindow, toggleWindow, winLoad, winSave, nameDialog, openFiles,
// showLock, and pauses music and pc (podcasts), lkItems, LK_MAKE.
"use strict";

const VM_PLACE = "/user", VM_FOLDER = "Voice Memos", VM_DIR = `${VM_PLACE}/${VM_FOLDER}`;
const VM_KEY = "adleros.voiceMemos"; // lengths and the speed, on this device
const VM_SOUND = /\.(m4a|ogg|opus|oga|webm|mp3|wav|flac|aac)$/i;
// What to record as, best first: m4a (AAC) plays everywhere, iPhones too.
const VM_TYPES = [["audio/mp4;codecs=mp4a.40.2", "m4a"], ["audio/ogg;codecs=opus", "ogg"], ["audio/mp4", "m4a"], ["audio/webm;codecs=opus", "webm"], ["audio/webm", "webm"]];
const VM_SPEEDS = [0.75, 1, 1.25, 1.5, 2];
const VM_WAVE_MAX = 25 * 1024 * 1024; // a bigger file gets a plain bar: its waveform means reading all of it
const VM_ICONS = {
  play: ["M7 4l13 8-13 8z"], pause: ["M7 4h3v16H7z", "M14 4h3v16h-3z"], back: ["M3 12a9 9 0 1 0 3-6.7L3 8", "M3 3v5h5"], on: ["M21 12a9 9 0 1 1-3-6.7L21 8", "M21 3v5h-5"],
  more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"], close: ["M18 6 6 18", "M6 6l12 12"],
};
const vm = { built: false, list: null, problem: "", open: null, audio: null, wave: null, rec: null, unsaved: [], kept: { lengths: {}, speed: 1 }, asking: false };

// ------------------------------------------------------------- the window

function openVoiceMemos() {
  vmBuild();
  openWindow("voice-memos");
  vmLoad();
}
function toggleVoiceMemos() { toggleWindow("voice-memos", openVoiceMemos); }
function closeVoiceMemos() {
  if (vm.rec) vmStop();
  vm.audio.pause();
  closeWindow("voice-memos");
}

function vmBuild() {
  if (vm.built) return;
  vm.built = true;
  Object.assign(vm.kept, winLoad(VM_KEY, {}));
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Voice Memos" }, svg(VM_ICONS.close));
  close.addEventListener("click", closeVoiceMemos);
  document.body.insertBefore(el("section", { id: "voice-memos", class: "sheet voice-app", "aria-label": "Voice Memos", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("div", { class: "vm" }, el("h1", {}, "Voice Memos"), el("div", { class: "vm-list", id: "vm-list" }), el("div", { class: "vm-recorder", id: "vm-recorder" }))), $("modal"));
  registerWindow("voice-memos", { title: "Voice Memos", close: closeVoiceMemos, hide: () => closeWindow("voice-memos"), dock: "voice-memos", size: [440, 700] });
  const a = vm.audio = new Audio();
  a.preload = "metadata";
  a.addEventListener("timeupdate", vmTime);
  a.addEventListener("play", () => {
    if (typeof music !== "undefined" && !music.audio.paused) music.audio.pause();
    if (typeof pc !== "undefined" && !pc.audio.paused) pc.audio.pause();
    vmPlaying();
  });
  for (const t of ["pause", "ended"]) a.addEventListener(t, vmPlaying);
  a.addEventListener("error", () => { if (a.getAttribute("src")) toast("This browser can't play that file."); });
  // Chrome writes its own recordings without their length: it finds it by
  // going to the very end once.
  a.addEventListener("loadedmetadata", () => { if (a.duration === Infinity) { a.dataset.seeking = "1"; a.currentTime = 1e9; } else vmLength(a.duration); });
  a.addEventListener("durationchange", () => { if (a.dataset.seeking && Number.isFinite(a.duration)) { delete a.dataset.seeking; a.currentTime = 0; vmLength(a.duration); } });
  addEventListener("beforeunload", (e) => { if (vm.rec || vm.unsaved.length) e.preventDefault(); });
  vmRecorder();
}
const vmSave = () => winSave(VM_KEY, vm.kept);
const vmClock = (s) => { s = Math.max(0, Math.floor(s || 0)); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return `${h ? `${h}:${String(m).padStart(2, "0")}` : m}:${String(s % 60).padStart(2, "0")}`; };
const vmPath = (m) => `${VM_DIR}/${m.name}`;
const vmUrl = (m, inline = true) => `/api/files/raw?path=${encodeURIComponent(vmPath(m))}${inline ? "&inline=1" : ""}`;
const vmKeyOf = (m) => `${m.name}|${m.size}`;
const vmTitle = (m) => m.name.replace(/\.[^.]+$/, "");
const vmPost = (what, body) => api(`/api/files/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0, body: null }));
function vmFailed({ status, body }, what) {
  if (status === 401) return showLock();
  toast(status ? `${what}: ${body?.error || "it didn't work"}.` : `${what}: adlerOS can't be reached.`);
}

// ------------------------------------------------------------- the list

async function vmLoad() {
  const { status, body } = await api(`/api/files?path=${encodeURIComponent(VM_DIR)}`).catch(() => ({ status: 0, body: null }));
  if (status === 401) return showLock();
  if (status === 200) vm.list = body.entries.filter((e) => !e.dir && !e.outside && VM_SOUND.test(e.name)).sort((a, b) => b.mtime - a.mtime);
  else if (status === 404 && body?.error === "no such folder") vm.list = []; // made with the first recording
  vm.problem = status === 200 || vm.list?.length === 0 && status === 404 ? "" : status ? body?.error || "The recordings can't be read." : "adlerOS can't be reached.";
  if (status === 200) { // lengths of files that are gone
    const here = new Set(vm.list.map(vmKeyOf));
    vm.kept.lengths = Object.fromEntries(Object.entries(vm.kept.lengths).filter(([k]) => here.has(k)));
  }
  if (vm.open && !vm.list?.some((m) => m.name === vm.open.name)) vmShut();
  vmDraw();
}
function vmDraw() {
  const box = $("vm-list");
  if (!box) return;
  const rows = [...vm.unsaved.map(vmUnsavedRow), ...(vm.list || []).map(vmRow)];
  if (!rows.length || vm.problem) rows.push(el("p", { class: "vm-empty" }, vm.problem || (vm.list ? "No recordings yet. Press the red button to make one." : "Loading…")));
  box.replaceChildren(...rows);
  if (vm.open) { vmPlaying(); vmTime(); }
}
function vmRow(m) {
  const on = vm.open?.name === m.name;
  const head = el("button", { type: "button", class: "vm-head", "aria-expanded": String(on) }, el("b", {}, vmTitle(m)),
    el("span", {}, new Date(m.mtime * 1000).toLocaleString([], { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })), el("span", { class: "vm-length" }, vm.kept.lengths[vmKeyOf(m)] ? vmClock(vm.kept.lengths[vmKeyOf(m)]) : ""));
  head.addEventListener("click", () => (on ? vmShut(true) : vmOpen(m)));
  const row = el("div", { class: `vm-row${on ? " on" : ""}` }, head);
  row.addEventListener("contextmenu", (e) => { e.preventDefault(); vmMenu(m, e.clientX, e.clientY); });
  if (on) row.append(vmPlayer(m));
  return row;
}
function vmMenu(m, x, y) {
  openMenu(x, y, [{ label: "Rename", run: () => vmRename(m) }, { label: "Download", run: () => vmDownload(vmUrl(m, false), m.name) }, { label: "Show in Files", run: () => openFiles(VM_DIR) }, ...lkItems(LK_MAKE.memo(m)), { label: "Delete", destructive: true, run: () => vmDelete(m) }]);
}
function vmDownload(href, name) { const a = el("a", { href, download: name }); document.body.append(a); a.click(); a.remove(); }
async function vmRename(m) {
  const name = await nameDialog({ title: "Rename recording", value: vmTitle(m), button: "Rename" });
  if (!name || name === vmTitle(m)) return;
  const full = name.replaceAll("/", "-") + m.name.slice(vmTitle(m).length);
  const answer = await vmPost("rename", { path: vmPath(m), name: full });
  if (answer.status !== 200) return vmFailed(answer, "Rename");
  const length = vm.kept.lengths[vmKeyOf(m)];
  if (length) { vm.kept.lengths[`${full}|${m.size}`] = length; vmSave(); }
  if (vm.open?.name === m.name) vmShut();
  vmLoad();
}
async function vmDelete(m) {
  if (vm.open?.name === m.name) vmShut();
  const answer = await vmPost("delete", { paths: [vmPath(m)] });
  if (answer.status !== 200) vmFailed(answer, "Delete");
  else toast(`"${vmTitle(m)}" is in the Trash.`);
  vmLoad();
}

// ------------------------------------------------------------- playing

function vmOpen(m) {
  vm.audio.pause();
  vm.open = m;
  vm.wave = null;
  delete vm.audio.dataset.seeking;
  vm.audio.src = vmUrl(m);
  vm.audio.playbackRate = vm.audio.defaultPlaybackRate = vm.kept.speed;
  vmDraw();
  vmWave(m);
}
function vmShut(draw = false) {
  vm.audio.pause();
  vm.audio.removeAttribute("src");
  vm.open = null;
  if (draw) vmDraw();
}
const vmAll = () => (Number.isFinite(vm.audio.duration) && vm.audio.duration) || (vm.open && vm.kept.lengths[vmKeyOf(vm.open)]) || 0;
function vmLength(s) {
  if (!vm.open || !(s > 0) || !Number.isFinite(s)) return;
  vm.kept.lengths[vmKeyOf(vm.open)] = Math.round(s * 10) / 10;
  vmSave();
  const said = document.querySelector(".vm-row.on .vm-length");
  if (said) said.textContent = vmClock(s);
  vmTime();
}
function vmGo(to) {
  const all = vmAll();
  if (!all || vm.audio.dataset.seeking) return;
  vm.audio.currentTime = Math.max(0, Math.min(all, to));
  vmTime();
}
function vmPlayer(m) {
  const button = (icon, label, run, cls = "") => { const b = el("button", { type: "button", class: `vm-button ${cls}`, title: label, "aria-label": label }, svg(VM_ICONS[icon])); b.addEventListener("click", run); return b; };
  const wave = el("canvas", { class: "vm-wave", id: "vm-wave", tabindex: "0", role: "slider", "aria-label": "Where in the recording", "aria-valuemin": "0" });
  const jump = (e) => { const r = wave.getBoundingClientRect(); vmGo(((e.clientX - r.left) / r.width) * vmAll()); };
  wave.addEventListener("pointerdown", (e) => { wave.setPointerCapture(e.pointerId); jump(e); });
  wave.addEventListener("pointermove", (e) => { if (wave.hasPointerCapture(e.pointerId)) jump(e); });
  wave.addEventListener("keydown", (e) => {
    const by = { ArrowLeft: -5, ArrowRight: 5 }[e.key];
    if (!by) return;
    e.preventDefault();
    e.stopPropagation();
    vmGo(vm.audio.currentTime + by);
  });
  new ResizeObserver(vmWaveDraw).observe(wave);
  const speed = el("button", { type: "button", class: "vm-speed", title: "Speed" }, `${vm.kept.speed}×`);
  speed.addEventListener("click", () => {
    vm.kept.speed = VM_SPEEDS[(VM_SPEEDS.indexOf(vm.kept.speed) + 1) % VM_SPEEDS.length];
    vm.audio.playbackRate = vm.audio.defaultPlaybackRate = vm.kept.speed;
    speed.textContent = `${vm.kept.speed}×`;
    vmSave();
  });
  const more = button("more", "More", (e) => { const r = e.currentTarget.getBoundingClientRect(); vmMenu(m, r.left, r.bottom + 4); });
  return el("div", { class: "vm-player" }, wave, el("div", { class: "vm-times" }, el("span", { id: "vm-now" }, "0:00"), el("span", { id: "vm-left" })),
    el("div", { class: "vm-buttons" }, speed, button("back", "15 seconds back", () => vmGo(vm.audio.currentTime - 15)), button("play", "Play", vmPlay, "vm-play"), button("on", "15 seconds on", () => vmGo(vm.audio.currentTime + 15)), more),
    lbThatDay(tdYmd(new Date(m.mtime * 1000)), { skip: ["memos"], keep: "memos" }) || "");
}
function vmPlay() {
  if (vm.rec) return toast("Stop recording first.");
  if (vm.audio.paused) vm.audio.play().catch(() => {}); else vm.audio.pause();
}
function vmPlaying() {
  const b = document.querySelector(".vm-play");
  if (!b) return;
  const going = !vm.audio.paused;
  b.replaceChildren(svg(VM_ICONS[going ? "pause" : "play"]));
  b.setAttribute("aria-label", going ? "Pause" : "Play");
  b.title = going ? "Pause" : "Play";
}
function vmTime() {
  if (!$("vm-now") || vm.audio.dataset.seeking) return;
  const now = vm.audio.currentTime, all = vmAll();
  $("vm-now").textContent = vmClock(now);
  $("vm-left").textContent = all ? `−${vmClock(all - now)}` : "";
  $("vm-wave").setAttribute("aria-valuemax", String(Math.round(all)));
  $("vm-wave").setAttribute("aria-valuenow", String(Math.round(now)));
  $("vm-wave").setAttribute("aria-valuetext", vmClock(now));
  vmWaveDraw();
}
// The loudest of each slice, 0 to 1.
function vmPeaks(sound, n = 240) {
  const step = sound.length / n;
  const peaks = Array.from({ length: n }, (_, i) => { let top = 0; for (let k = Math.floor(i * step); k < (i + 1) * step && k < sound.length; k++) top = Math.max(top, Math.abs(sound[k])); return top; });
  const most = Math.max(...peaks, 0.02);
  return peaks.map((p) => p / most);
}
async function vmWave(m) {
  if (m.size > VM_WAVE_MAX) return;
  try {
    const answer = await fetch(vmUrl(m), { credentials: "same-origin" });
    if (!answer.ok) return;
    // At 8000 a second: enough to draw, a sixth of the memory.
    const sound = await new OfflineAudioContext(1, 1, 8000).decodeAudioData(await answer.arrayBuffer());
    if (vm.open !== m) return;
    vm.wave = vmPeaks(sound.getChannelData(0));
    if (!vm.kept.lengths[vmKeyOf(m)]) vmLength(sound.duration);
    vmWaveDraw();
  } catch { /* a kind it can't read: the plain bar */ }
}
function vmBars(canvas, bars, color) { // bars: 0 to 1, across the whole width
  const w = canvas.clientWidth, h = canvas.clientHeight, dpr = devicePixelRatio || 1, g = canvas.getContext("2d");
  if (!w || !g) return;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const step = 4, n = Math.floor(w / step);
  for (let i = 0; i < n; i++) {
    const tall = Math.max(2, bars(i, n) * (h - 4));
    g.fillStyle = color(i / n);
    g.fillRect(i * step, (h - tall) / 2, 2.4, tall);
  }
}
function vmWaveDraw() {
  const canvas = $("vm-wave"), all = vmAll();
  if (!canvas) return;
  const done = all ? vm.audio.currentTime / all : 0;
  vmBars(canvas, (i, n) => (vm.wave ? Math.max(...vm.wave.slice(Math.floor((i / n) * vm.wave.length), Math.max(Math.floor((i / n) * vm.wave.length) + 1, Math.floor(((i + 1) / n) * vm.wave.length)))) : 0), (at) => (at < done ? "#ff453a" : "rgb(255 255 255 / 0.4)"));
}

// ------------------------------------------------------------- recording

function vmRecorder() {
  const box = $("vm-recorder"), r = vm.rec;
  if (!r) {
    const go = el("button", { type: "button", class: "vm-record", "aria-label": "Record", title: "Record" }, el("i"));
    go.addEventListener("click", vmStart);
    return box.replaceChildren(go);
  }
  const pause = el("button", { type: "button", class: "vm-speed" }, "Pause");
  pause.addEventListener("click", () => {
    if (r.recorder.state === "recording") { r.recorder.pause(); r.before += performance.now() - r.since; r.since = null; }
    else if (r.recorder.state === "paused") { r.recorder.resume(); r.since = performance.now(); }
    pause.textContent = r.since === null ? "Resume" : "Pause";
  });
  const stop = el("button", { type: "button", class: "vm-record going", "aria-label": "Stop and save", title: "Stop and save" }, el("i"));
  stop.addEventListener("click", vmStop);
  const drop = el("button", { type: "button", class: "vm-speed" }, "Discard");
  drop.addEventListener("click", () => {
    if (drop.dataset.sure) { r.drop = true; return vmStop(); }
    drop.dataset.sure = "1"; // pressed again, it's gone
    drop.textContent = "Sure?";
    setTimeout(() => { delete drop.dataset.sure; drop.textContent = "Discard"; }, 3000);
  });
  box.replaceChildren(el("canvas", { class: "vm-levels", id: "vm-levels", "aria-hidden": "true" }), el("div", { class: "vm-elapsed", id: "vm-elapsed", role: "timer" }, "0:00"), el("div", { class: "vm-buttons" }, pause, stop, drop));
}
const vmElapsed = (r) => (r.before + (r.since === null ? 0 : performance.now() - r.since)) / 1000;
const vmName = (d = new Date()) => { const two = (n) => String(n).padStart(2, "0"); return `Recording ${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())} ${two(d.getHours())}.${two(d.getMinutes())}`; };

async function vmStart() {
  if (vm.rec || vm.asking) return;
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    return toast(window.isSecureContext ? "This browser can't record." : "Browsers only give the microphone to an https page. Open adlerOS at its https address.");
  }
  vm.audio.pause();
  if (typeof music !== "undefined" && !music.audio.paused) music.audio.pause();
  if (typeof pc !== "undefined" && !pc.audio.paused) pc.audio.pause();
  vm.asking = true;
  let stream, recorder;
  const kind = VM_TYPES.find(([t]) => MediaRecorder.isTypeSupported(t));
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: true } });
    recorder = new MediaRecorder(stream, { ...(kind ? { mimeType: kind[0] } : {}), audioBitsPerSecond: 96000 });
  } catch (e) {
    for (const t of stream?.getTracks() || []) t.stop();
    return toast({ NotAllowedError: "The microphone isn't allowed. Allow it for this page in the browser's settings.", NotFoundError: "There's no microphone here." }[e.name] || "The microphone can't be used. Another program may have it.");
  } finally { vm.asking = false; }
  const r = vm.rec = { recorder, stream, parts: [], before: 0, since: performance.now(), levels: [], name: vmName(), drop: false };
  recorder.addEventListener("dataavailable", (e) => { if (e.data.size) r.parts.push(e.data); });
  // Also when it stops by itself: the microphone unplugged, a phone call.
  recorder.addEventListener("stop", () => vmDone(r));
  recorder.start(1000);
  try {
    r.context = new AudioContext();
    r.meter = r.context.createAnalyser();
    r.meter.fftSize = 1024;
    r.context.createMediaStreamSource(stream).connect(r.meter);
  } catch { /* no levels, then */ }
  navigator.wakeLock?.request("screen").then((l) => { if (vm.rec === r) r.wake = l; else l.release(); }).catch(() => {});
  const heard = new Float32Array(1024);
  r.timer = setInterval(() => {
    if (r.meter && r.since !== null) {
      r.meter.getFloatTimeDomainData(heard);
      r.levels.push(Math.min(1, Math.max(...heard.map(Math.abs)) * 1.6));
      if (r.levels.length > 600) r.levels.splice(0, 300);
    }
    if (!isOpen("voice-memos") || !$("vm-levels")) return;
    $("vm-elapsed").textContent = vmClock(vmElapsed(r));
    vmBars($("vm-levels"), (i, n) => r.levels[r.levels.length - n + i] || 0, () => "#ff453a");
  }, 60);
  vmRecorder();
}
function vmStop() {
  const r = vm.rec;
  if (r && r.recorder.state !== "inactive") r.recorder.stop();
}
async function vmDone(r) {
  const length = vmElapsed(r);
  clearInterval(r.timer);
  for (const t of r.stream.getTracks()) t.stop();
  r.context?.close().catch(() => {});
  r.wake?.release().catch(() => {});
  if (vm.rec === r) vm.rec = null;
  vmRecorder();
  if (r.drop) return;
  if (!r.parts.length) return toast("Nothing was recorded.");
  const type = (r.recorder.mimeType || r.parts[0].type).split(";")[0];
  const memo = { name: `${r.name}.${{ "audio/mp4": "m4a", "audio/ogg": "ogg" }[type] || "webm"}`, blob: new Blob(r.parts, { type }), length, saving: false };
  vm.unsaved.unshift(memo); // until it's safely a file
  await vmKeep(memo);
}
async function vmKeep(memo) {
  if (memo.saving) return;
  memo.saving = true;
  vmDraw();
  let answer = await vmPost("mkdir", { path: VM_PLACE, name: VM_FOLDER }); // 409: it's there already
  if (answer.status === 200 || answer.status === 409) {
    answer = await api(`/api/files/upload?dir=${encodeURIComponent(VM_DIR)}&name=${encodeURIComponent(memo.name)}`, { method: "PUT", body: memo.blob }).catch(() => ({ status: 0, body: null }));
  }
  memo.saving = false;
  if (answer.status !== 200) { vmDraw(); return vmFailed(answer, "The recording isn't saved yet"); }
  vm.unsaved = vm.unsaved.filter((u) => u !== memo);
  vm.kept.lengths[`${answer.body.name}|${memo.blob.size}`] = Math.round(memo.length * 10) / 10;
  vmSave();
  vmLoad();
}
function vmUnsavedRow(memo) {
  const again = el("button", { type: "button", class: "vm-speed" }, "Save again"), get = el("button", { type: "button", class: "vm-speed" }, "Download");
  again.addEventListener("click", () => vmKeep(memo));
  get.addEventListener("click", () => { const url = URL.createObjectURL(memo.blob); vmDownload(url, memo.name); setTimeout(() => URL.revokeObjectURL(url), 60000); });
  return el("div", { class: "vm-row unsaved" }, el("div", { class: "vm-head" }, el("b", {}, vmTitle(memo)), el("span", {}, memo.saving ? "Saving…" : "Not saved yet: it's only in this page"), el("span", { class: "vm-length" }, vmClock(memo.length))), ...(memo.saving ? [] : [el("div", { class: "vm-buttons" }, again, get)]));
}
