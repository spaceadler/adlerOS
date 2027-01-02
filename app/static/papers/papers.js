// The page that lists the papers on this device, with or without a network.
"use strict";

function ppNode(tag, text = "", cls = "") {
  const n = document.createElement(tag);
  n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
async function ppDraw() {
  const box = document.getElementById("list"), all = await ppList(), today = new Date().toLocaleDateString("sv-SE");
  if (!all.length) return box.replaceChildren(ppNode("p", ppCan() ? "There are none. Pick them on a trip's page in adlerOS." : "This browser can't keep any here. It takes https."));
  const rows = all.map((p) => {
    const row = ppNode("div", "", "paper"), open = ppNode("a", p.title), words = ppNode("span"), off = ppNode("button", "Delete");
    open.href = p.url;
    open.dir = "auto";
    off.type = "button";
    off.setAttribute("aria-label", `Delete ${p.title} from this device`);
    off.addEventListener("click", async () => { if (off.dataset.sure) { await ppDelete(p.url); return ppDraw(); } off.dataset.sure = "1"; off.textContent = "Really delete?"; });
    words.append(open, ppNode("small", [p.trip, p.until && p.until < today ? "the trip is over" : ""].filter(Boolean).join(", ")));
    row.append(words, off);
    return row;
  });
  const clear = ppNode("button", "Delete all of them from this device");
  clear.type = "button";
  clear.addEventListener("click", async () => { if (clear.dataset.sure) { await ppClear(); return ppDraw(); } clear.dataset.sure = "1"; clear.textContent = "Really delete all of them?"; });
  box.replaceChildren(...rows, clear);
}
ppDraw();
