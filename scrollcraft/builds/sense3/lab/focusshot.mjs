import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto("http://localhost:4500", { waitUntil: "load" });
await p.waitForTimeout(600);
for (let i = 0; i < 22; i++) { await p.keyboard.press("Tab"); await p.waitForTimeout(120); }
await p.waitForTimeout(700);
await p.screenshot({ path: "lab/focus-intent.png" });
// select an intent, then jump to the close and grab the configured state
await p.keyboard.press("ArrowDown"); await p.waitForTimeout(400);
await p.keyboard.press("ArrowDown"); await p.waitForTimeout(600);
await p.screenshot({ path: "lab/focus-intent-chosen.png" });
await p.evaluate(() => document.querySelector('#cubename').focus());
await p.waitForTimeout(800);
await p.evaluate(() => { document.querySelector('#cubename').value = 'Desk one'; document.querySelector('[data-buildform]').requestSubmit(); });
await p.waitForTimeout(400);
await p.screenshot({ path: "lab/close-configured.png" });
console.log(await p.evaluate(() => ({
  code: document.querySelector('[data-read="code"]').textContent,
  intent: document.querySelector('[data-read="intent"]').textContent,
  said: document.querySelector('[data-buildsaid]').textContent
})));
await b.close();
