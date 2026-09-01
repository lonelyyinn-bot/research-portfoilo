import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto("http://localhost:4500", { waitUntil: "load" });
await p.waitForTimeout(600);
const seen = [];
let bad = [];
for (let i = 0; i < 42; i++) {
  await p.keyboard.press("Tab");
  await p.waitForTimeout(420);
  const r = await p.evaluate(() => {
    const e = document.activeElement;
    if (!e || e === document.body) return null;
    let node = e, op = 1;
    while (node && node !== document.body) { op *= parseFloat(getComputedStyle(node).opacity || 1); node = node.parentElement; }
    const rc = e.getBoundingClientRect();
    return {
      label: (e.getAttribute('aria-label') || e.textContent || e.className || e.tagName).trim().slice(0, 40),
      op: +op.toFixed(2),
      top: Math.round(rc.top), h: Math.round(rc.height),
      onScreen: rc.top < innerHeight - 4 && rc.bottom > 4,
      act: e.closest('[data-sc-act]')?.id || 'chrome'
    };
  });
  if (!r) break;
  if (seen.length >= 2 && JSON.stringify(seen.slice(-2)) === JSON.stringify([r, r])) break;
  if (seen.length && seen[seen.length-1].last) break;
  seen.push(r);
  if (r.op < 0.85 || !r.onScreen) bad.push(r);
}
console.log("tab stops:", seen.length);
console.log(seen.map((s, i) => `${String(i).padStart(2)} [${s.act}] ${s.label}  op=${s.op} top=${s.top} onScreen=${s.onScreen}`).join("\n"));
console.log("\nFAILURES (faded or off screen when focused):", bad.length ? JSON.stringify(bad, null, 1) : "none");
await b.close();
