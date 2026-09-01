import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on("console", m => console.log("[console]", m.text()));
p.on("pageerror", e => console.log("[pageerror]", e.message));
await p.goto("http://localhost:4500", { waitUntil: "load" });
await p.waitForTimeout(600);
console.log(await p.evaluate(() => {
  const out = {};
  const inp = document.querySelector('input[name="finish"]');
  out.finishInputRect = JSON.stringify(inp.getBoundingClientRect());
  out.finishOffsetParent = inp.offsetParent ? inp.offsetParent.className : null;
  const intent = document.querySelector('input[name="intent"]');
  out.intentRect = JSON.stringify(intent.getBoundingClientRect());
  const act = document.querySelector('#configure');
  out.actId = act ? act.id : null;
  out.actMatches = !!act.matches('[data-sc-act="pin"]');
  const r = act.getBoundingClientRect();
  out.travel = r.height - innerHeight;
  return out;
}));
await p.evaluate(() => { window.__fired = []; document.addEventListener('focusin', e => window.__fired.push(e.target.className || e.target.tagName), true); });
await p.evaluate(() => document.querySelector('.build .action--primary').focus());
await p.waitForTimeout(500);
console.log(await p.evaluate(() => ({
  fired: window.__fired,
  scrollY: Math.round(scrollY),
  formOpacity: getComputedStyle(document.querySelector('.close__form')).opacity,
  btnTop: Math.round(document.querySelector('.build .action--primary').getBoundingClientRect().top)
})));
await b.close();
