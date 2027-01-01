// Every script index.html names is there, can be read, and runs in the page's
// order without an error.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import vm from "node:vm";
import { Page, STATIC, scripts } from "./page.mjs";

test("every script is there once and parses", () => {
  assert.ok(scripts.length > 100, `only ${scripts.length} scripts in index.html`);
  assert.equal(new Set(scripts).size, scripts.length);
  const wrong = scripts.flatMap((s) => { try { new vm.Script(fs.readFileSync(path.join(STATIC, s), "utf8"), { filename: s }); return []; } catch (e) { return [`${s}: ${e.message}`]; } });
  assert.deepEqual(wrong, []);
});

test("they load in the page's order without an error", async () => {
  const late = [], caught = (e) => late.push(String(e?.stack || e));
  process.on("unhandledRejection", caught);
  const page = new Page();
  assert.deepEqual(page.load(), []);
  await page.settle();
  process.off("unhandledRejection", caught);
  assert.deepEqual(late, []);
  assert.deepEqual(page.errors, []);
});
