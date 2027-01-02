// The pages of apps (a titled page per collection), turned with a swipe,
// the wheel or the page pills.
"use strict";

// ------------------------------------------------------------ collections

// Each collection is its own page (or pages, past 12 apps), titled; apps in
// none are under Extras, last. Within one, apps go in the order you dragged
// them into, then alphabetically.
const PAGE_TITLE_H = 18;

// The home screen's first pages: adlerOS's own apps, a page per kind, each
// in this order until you drag them about (the Terminal only in admin mode).
// No title is a collection's (Media…): moving an app finds its page by name.
// None has more than a page with widgets holds (12), so a kind is one page.
const OWN_PAGES = [
  { id: "adleros-day", name: "Your Day" },
  { id: "adleros-watch", name: "Listen & Watch" },
  { id: "adleros-notes", name: "Notes & Work" },
  { id: "adleros-life", name: "Home & Away" },
  { id: "adleros", name: "adlerOS" },
].map((p) => ({ ...p, apps: ownPageApps((a) => a.page === p.id) }));
// The pages there were before, until 2.25: Your Day had 22 of the 37. Still
// there on a home screen somebody arranged by hand, until they ask for the
// pages by kind (home/arrange.js).
const OLD_PAGES = [
  { id: "adleros", name: "adlerOS" },
  { id: "adleros-watch", name: "Listen & Watch" },
  { id: "adleros-day", name: "Your Day" },
  { id: "adleros-notes", name: "Notes & Documents" },
].map((p) => ({ ...p, apps: BUILT_IN.filter((a) => oldPage(a) === p.id).map((a) => `adleros:${a.id}`) }));
const isOwnPage = (id) => OWN_PAGES.some((p) => p.id === id);
const ownPages = () => (state.homePages === "before" ? OLD_PAGES : OWN_PAGES);

// What left Your Day for another page that was there already.
function leftYourDay(a) { return ["torrents", "sync", "automations", "web", "code", "ai", "calculator", "voice-memos"].includes(a.id); }
function oldPage(a) { return leftYourDay(a) || a.page === "adleros-life" ? "adleros-day" : a.page; }
// A page's apps: what it's most about first, what came to it after.
function ownPageApps(on) {
  const apps = BUILT_IN.filter(on);
  return [...apps.filter((a) => !leftYourDay(a)), ...apps.filter(leftYourDay)].map((a) => `adleros:${a.id}`);
}

// One topic's apps (all of adlerOS's own, without one), in the order you
// dragged them into there, else as they were on the old single page.
function ownApps(page = null) {
  const pages = page ? [page] : ownPages();
  return pages.flatMap((p) => {
    const saved = state.order[p.id] || state.order.adleros || [];
    const rank = (id) => (saved.includes(id) ? saved.indexOf(id) : saved.length + p.apps.indexOf(id));
    return p.apps.filter((id) => !ownApp(id.replace("adleros:", "")).admin || state.admin)
      .sort((a, b) => rank(a) - rank(b))
      .map((id) => {
        const b = BUILTIN_PINS[id];
        const { about } = ownApp(id.replace("adleros:", ""));
        return { id, name: b.name, icon: b.icon, about, builtin: b, up: true, genre: "adleros" };
      });
  });
}

// The home screen's pages: adlerOS's own first, by kind, then the
// collections, with Core (DNS, the proxy: what your network needs) only in
// admin mode. The App Store and search have them all, always.
function homeGroups() {
  const own = ownPages().map((p) => {
    const apps = ownApps(p);
    return { id: p.id, name: p.name, apps, items: apps.map((app) => ({ key: app.id, app })) };
  }).filter((p) => p.apps.length);
  return [...own, ...groupApps().filter((c) => c.id !== "core" || state.admin)];
}

function groupApps() {
  const known = new Set(state.collections.map((c) => c.id));
  return state.collections.map((c) => {
    const saved = state.order[c.id] || [];
    const rank = (a) => {
      const i = saved.indexOf(a.id);
      return i < 0 ? Infinity : i;
    };
    const apps = state.apps.filter((a) => a.genre === c.id || (c.id === "extras" && !known.has(a.genre) && a.genre !== "background"))
      .sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
    // What the page shows: its folders (of its own apps), and the apps in none.
    const here = new Set(apps.map((a) => a.id));
    const folders = Object.entries(state.folders || {})
      .filter(([, f]) => f.collection === c.id)
      .map(([id, f]) => ({ id, name: f.name, apps: f.apps.filter((a) => here.has(a)).map(appById) }))
      .filter((f) => f.apps.length);
    const inFolders = new Set(folders.flatMap((f) => f.apps.map((a) => a.id)));
    const where = (key) => {
      const i = saved.indexOf(key);
      return i < 0 ? Infinity : i;
    };
    const items = [...apps.filter((a) => !inFolders.has(a.id)).map((app) => ({ key: app.id, app })),
      ...folders.map((folder) => ({ key: `folder:${folder.id}`, folder }))]
      .sort((x, y) => where(x.key) - where(y.key) || (x.app || x.folder).name.localeCompare((y.app || y.folder).name));
    return { ...c, apps, items };
  }).filter((c) => c.apps.length);
}

// How many of a kind's apps go on each of its pages. One that needs several
// is shared out over them, in whole rows where that works, rather than a full
// page and one with the app that was left over.
function pageSize(count, perRow, perPage) {
  const pages = Math.ceil(count / perPage);
  if (pages < 2 || state.homePages === "before") return perPage;
  const size = Math.ceil(count / pages), rows = Math.min(perPage, Math.ceil(size / perRow) * perRow);
  return count - rows * (pages - 1) >= perRow ? rows : size;
}

function draw(groups, perRow, perPage) {
  const pages = $("pages");
  state.tiles = new Map();
  pages.replaceChildren();
  if (!groups.length) {
    pages.append(el("div", { class: "page" }, el("div", { class: "page-inner" },
      el("p", { class: "empty" }, "No apps yet. Run ", el("code", {}, "./install.sh"), " to add some."))));
    setPageCount([""]);
    return;
  }
  let index = 0;
  const titles = [];
  for (const c of groups) {
    const size = pageSize(c.items.length, perRow, perPage);
    for (let start = 0; start < c.items.length; start += size) {
      const slice = c.items.slice(start, start + size);
      const grid = el("div", { class: "app-grid", "data-collection": c.id, "data-start": String(start) },
        ...slice.map((item) => (item.app ? tile(item.app, index++) : folderTile(item.folder, index++))));
      // A short collection sits centred, like a folder; a full one fills the row.
      grid.style.gridTemplateColumns = `repeat(${Math.min(perRow, slice.length)}, var(--app-w))`;
      pages.append(el("div", { class: "page" }, el("div", { class: "page-inner" },
        el("h2", { class: "page-title" }, c.name), grid)));
      titles.push(c.name);
    }
  }
  setPageCount(titles);
  goToPage(Math.min(state.page, state.pageCount - 1), false);
}

// One pill per page, named after its collection.
function setPageCount(titles) {
  state.pageTitles = titles;
  const count = titles.length;
  state.pageCount = count;
  const pills = $("pills");
  pills.replaceChildren();
  for (let i = 0; i < count; i++) {
    const name = titles[i] || `Page ${i + 1}`;
    const pill = el("button", { class: "pill", type: "button", role: "tab", "aria-label": name, title: name }, el("span"));
    pill.addEventListener("click", () => goToPage(i));
    pills.append(pill);
  }
  pills.classList.toggle("single", count <= 1);
  $("grid-area").classList.toggle("arrows", count > 1 && window.innerWidth >= 1024);
  updatePager();
}

function goToPage(index, smooth = true) {
  const pages = $("pages");
  if (pageGlideStop()) { pages.style.transform = ""; pages.style.scrollSnapType = ""; }
  state.page = Math.max(0, Math.min(index, state.pageCount - 1));
  pages.scrollTo({ left: state.page * pages.clientWidth, behavior: smooth ? "smooth" : "instant" });
  updatePager();
}

function updatePager() {
  [...$("pills").children].forEach((pill, i) => pill.setAttribute("aria-selected", String(i === state.page)));
  $("prev").disabled = state.page <= 0;
  $("next").disabled = state.page >= state.pageCount - 1;
}

let scrollIdle = null;
function onPagesScroll() {
  const pages = $("pages");
  pages.classList.add("scrolling");
  clearTimeout(scrollIdle);
  scrollIdle = setTimeout(() => pages.classList.remove("scrolling"), 160);
  const index = Math.round(pages.scrollLeft / Math.max(1, pages.clientWidth));
  if (index !== state.page) {
    state.page = index;
    updatePager();
  }
}

// The pages turn one at a time: a wheel (up, down or sideways), a sideways
// swipe on a trackpad (its momentum doesn't turn another), or a drag across
// them: a finger anywhere (held still, it's a right click instead: apps are
// picked up that way), a mouse anywhere but an app (it drags apps to
// rearrange them). The drag is an iPhone's: the pages stay under your
// finger, stretch like rubber before the first and after the last, and when
// you let go, the way your finger was still moving decides: on to that
// side's page, however little you'd moved; stopped, the nearer page. A
// spring then carries on at your finger's speed, and a touch catches it.
// On a phone, going on past the last page opens the App Library. adlerOS
// does it rather than the browser (touch-action: pan-y), so an iPhone and an
// Android swipe alike.
const pageTurn = { acc: 0, last: 0, held: false, drag: null, suppress: false, glide: 0, pos: 0 };
// From UIScrollView (its rubber band, as measured) and Flutter's iOS paging
// (PageScrollPhysics, BouncingScrollPhysics, VelocityTracker).
const PAGE_RUBBER = 0.55;
const PAGE_FLING = 0.1; // px/ms: slower than this when you let go is still
const PAGE_STOPPED = 40; // ms without moving before letting go: still
const PAGE_SPRING = { mass: 0.5, stiffness: 100, ratio: 1.1 };
const PAGE_SLOP = 8;
function pageRubber(x, d) { return (x * d * PAGE_RUBBER) / (d + PAGE_RUBBER * x); }
function pageUnrubber(y, d) { return (y * d) / (PAGE_RUBBER * Math.max(1, d - y)); }
// Where the pages are, in px from the first, drawn: past either end, the
// scroll stays put and the stretch is a transform.
function pageShow(pos) {
  const pages = $("pages");
  const end = pages.scrollWidth - pages.clientWidth;
  const at = Math.min(Math.max(pos, 0), end);
  pageTurn.pos = pos;
  pages.scrollLeft = at;
  pages.style.transform = Math.abs(pos - at) > 0.01 ? `translateX(${at - pos}px)` : "";
}
function pageGlideStop() {
  if (!pageTurn.glide) return false;
  cancelAnimationFrame(pageTurn.glide);
  pageTurn.glide = 0;
  return true;
}
// The spring to a page, starting at the finger's speed (px/ms, the pages').
function pageGlide(page, speed) {
  pageGlideStop();
  const pages = $("pages");
  const target = page * pages.clientWidth;
  const { mass, stiffness, ratio } = PAGE_SPRING;
  const damping = ratio * 2 * Math.sqrt(stiffness * mass);
  let x = pageTurn.pos - target;
  let v = speed * 1000; // px/s
  let then = performance.now();
  pages.style.scrollSnapType = "none";
  const step = (now) => {
    let dt = Math.min(0.05, (now - then) / 1000);
    then = now;
    for (; dt > 0; dt -= 0.004) {
      const h = Math.min(0.004, dt);
      v += ((-stiffness * x - damping * v) / mass) * h;
      x += v * h;
    }
    if (Math.abs(x) < 0.5 && Math.abs(v) < 20) {
      pageTurn.glide = 0;
      pageShow(target);
      pages.style.scrollSnapType = "";
      goToPage(page, false);
      return;
    }
    pageShow(target + x);
    pageTurn.glide = requestAnimationFrame(step);
  };
  pageTurn.glide = requestAnimationFrame(step);
}
function onPagesWheel(e) {
  if (state.pageCount < 2 || e.ctrlKey || arranging()) return;
  e.preventDefault();
  const now = performance.now();
  const gap = now - pageTurn.last;
  pageTurn.last = now;
  if (pageTurn.held && gap < 180) return; // the rest of the swipe that turned it
  pageTurn.held = false;
  if (gap > 300) pageTurn.acc = 0;
  const d = Math.abs(e.deltaX) > Math.abs(e.deltaY) ? e.deltaX : e.deltaY;
  pageTurn.acc += e.deltaMode === 1 ? d * 30 : d;
  if (Math.abs(pageTurn.acc) < 40) return;
  const next = state.page + Math.sign(pageTurn.acc);
  pageTurn.acc = 0;
  pageTurn.held = true;
  if (next >= 0 && next < state.pageCount) goToPage(next);
}

function onPagesDown(e) {
  if (e.button !== 0 || (state.pageCount < 2 && !phoneLayout()) || arranging()) return;
  const mouse = e.pointerType === "mouse";
  if (e.target.closest(mouse ? ".app, button, a, input, [data-widget], [data-folder]" : "button, input")) return;
  const pages = $("pages");
  // Still gliding: the touch catches it where it is (and doesn't tap an app).
  const caught = pageGlideStop();
  const end = pages.scrollWidth - pages.clientWidth;
  const pos = caught ? pageTurn.pos : pages.scrollLeft;
  // Caught while stretched: from the finger's place that stretch stands for.
  const W = pages.clientWidth;
  const left = pos < 0 ? -pageUnrubber(-pos, W) : pos > end ? end + pageUnrubber(pos - end, W) : pos;
  pageTurn.drag = { x: e.clientX, y: e.clientY, left, page: state.page, id: e.pointerId, moved: false, caught, over: 0,
    trail: [[e.clientX, e.timeStamp]] };
  if (caught) { pageShow(pos); pages.style.scrollSnapType = "none"; }
}
function onPagesMove(e) {
  const d = pageTurn.drag;
  if (!d || e.pointerId !== d.id) return;
  let dx = e.clientX - d.x;
  const dy = e.clientY - d.y;
  const pages = $("pages");
  if (!d.moved) {
    if (Math.abs(dx) < PAGE_SLOP) {
      if (Math.abs(dy) > 12 && !d.caught) pageTurn.drag = null; // up or down: not a page turn (pulled down: search)
      return;
    }
    if (pressed || drag.item) { pageTurn.drag = null; return; } // held first: a right click, or an app picked up
    d.moved = true;
    d.x += Math.sign(dx) * PAGE_SLOP; // from here, without a jump
    dx = e.clientX - d.x;
    clearTimeout(pressTimer);
    pages.style.scrollSnapType = "none"; // follows you; snaps when you let go
    pages.setPointerCapture(e.pointerId);
  }
  const want = d.left - dx;
  const end = pages.scrollWidth - pages.clientWidth;
  const W = pages.clientWidth;
  d.over = want < 0 ? want : want > end ? want - end : 0;
  pageShow(d.over < 0 ? -pageRubber(-d.over, W) : d.over > 0 ? end + pageRubber(d.over, W) : want);
  // When it happened (a busy phone hands them over late).
  const now = e.timeStamp;
  d.trail.push([e.clientX, now]);
  while (d.trail.length > 2 && now - d.trail[0][1] > 100) d.trail.shift();
}
function onPagesUp(e) {
  const d = pageTurn.drag;
  if (!d || e.pointerId !== d.id) return;
  pageTurn.drag = null;
  const pages = $("pages");
  const W = Math.max(1, pages.clientWidth);
  if (!d.moved) {
    if (!d.caught) return;
    pageGlide(Math.round(pageTurn.pos / W), 0); // caught and let go: the nearer page
  } else if (e.type === "pointercancel") {
    // The browser took the swipe (Safari's own back swipe, say): back to
    // where it started. Its place (Safari's 0, 0) isn't the finger's.
    pageGlide(d.page, 0);
  } else {
    // How fast the finger was going, lately (still, if it had stopped).
    const now = e.timeStamp;
    const [x1, t1] = d.trail[d.trail.length - 1];
    const [x0, t0] = d.trail[0];
    let speed = now - t1 > PAGE_STOPPED || t1 === t0 ? 0 : -(x1 - x0) / (t1 - t0); // the pages' way
    if (Math.abs(speed) < PAGE_FLING) speed = 0;
    // Going on past the last page (a phone): the App Library.
    if (phoneLayout() && d.over > 0 && (speed > 0 || d.over > W / 2)) openDrawer();
    let page = pageTurn.pos / W;
    if (speed > 0) page += 0.5;
    else if (speed < 0) page -= 0.5;
    page = Math.max(0, Math.min(state.pageCount - 1, Math.round(page)));
    pageGlide(page, d.over ? 0 : speed);
  }
  // The click this lifting makes doesn't open the app it ended on.
  pageTurn.suppress = true;
  setTimeout(() => { pageTurn.suppress = false; }, 0);
}
