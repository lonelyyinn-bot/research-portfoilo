import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
await p.goto("http://localhost:4500", { waitUntil: "load" });
await p.waitForTimeout(500);
await p.evaluate(() => { const r = document.querySelector('input[value="stimulate"]'); r.checked = true; r.dispatchEvent(new Event('change', {bubbles:true})); });
await p.waitForTimeout(400);
console.log(await p.evaluate(() => ({
  values: [...document.querySelectorAll('.wrow__v')].map(e => e.textContent + '|' + Math.round(e.getBoundingClientRect().width)),
  panelBottom: Math.round(document.querySelector('.weights').getBoundingClientRect().bottom),
  intentsBottom: Math.round(document.querySelector('.intents').getBoundingClientRect().bottom),
  lead: document.querySelector('[data-leadface]').textContent,
  fitted: [...document.querySelectorAll('[data-fitted]')].map(e => e.textContent)
})));
await b.close();
