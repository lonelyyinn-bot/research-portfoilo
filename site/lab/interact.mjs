import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
const errs = []; p.on("pageerror", e => errs.push(e.message));
await p.goto("http://localhost:4600", { waitUntil: "load" });
await p.addStyleTag({ content: "html{scroll-behavior:auto !important}" });
await p.waitForTimeout(400);

const read = () => p.evaluate(() => ({
  summary: document.querySelector("[data-build-summary]").textContent.trim(),
  price: document.querySelector("[data-build-price]").textContent.trim(),
  label: document.querySelector("[data-picker-label]").textContent.trim(),
  slots: [...document.querySelectorAll(".slot__n")].map(n => n.textContent),
  cubeFaceColours: [...document.querySelectorAll('[data-cube="build"] .cube__face')]
    .map(f => getComputedStyle(f).getPropertyValue("--fc").trim()),
}));

await p.evaluate(() => document.querySelector("#customize").scrollIntoView());
await p.waitForTimeout(400);
console.log("initial   ", JSON.stringify(await read()));

// change the shell colour
await p.click('.sw[aria-label="Violet"]');
await p.waitForTimeout(250);
let s = await read();
console.log("shell=violet", s.summary, "| cube face colour:", s.cubeFaceColours[0]);

// put Texture on side 3
await p.click('.slot:nth-child(3)');
await p.waitForTimeout(150);
await p.click('.pick:has-text("Texture")');
await p.waitForTimeout(250);
s = await read();
console.log("after pick ", JSON.stringify({ slots: s.slots, label: s.label, price: s.price }));

// hotspots
await p.evaluate(() => document.querySelector("#the-cube").scrollIntoView());
await p.waitForTimeout(300);
await p.click(".hot--a");
await p.waitForTimeout(200);
console.log("hotspot    ", await p.evaluate(() => {
  const c = document.querySelector("[data-hotcard]");
  return { hidden: c.hidden, title: c.querySelector("[data-hotcard-t]").textContent };
}));
await p.keyboard.press("Escape");
await p.waitForTimeout(150);
console.log("after esc  ", await p.evaluate(() => document.querySelector("[data-hotcard]").hidden));

// keyboard: tab through and confirm nothing lands invisible
const stops = [];
for (let i = 0; i < 26; i++) {
  await p.keyboard.press("Tab"); await p.waitForTimeout(60);
  const r = await p.evaluate(() => {
    const e = document.activeElement; if (!e || e === document.body) return null;
    const rc = e.getBoundingClientRect();
    let n = e, op = 1;
    while (n && n !== document.body) { op *= parseFloat(getComputedStyle(n).opacity || 1); n = n.parentElement; }
    return { t: (e.getAttribute("aria-label") || e.textContent || e.tagName).trim().slice(0, 30), op: +op.toFixed(2), h: Math.round(rc.height) };
  });
  if (r) stops.push(r);
}
const invisible = stops.filter(s => s.op < 0.9);
console.log("tab stops  ", stops.length, "| invisible when focused:", invisible.length ? JSON.stringify(invisible) : "none");

// FAQ accordion
await p.evaluate(() => document.querySelector("#faq").scrollIntoView());
await p.waitForTimeout(250);
await p.click(".qa:first-child summary");
await p.waitForTimeout(200);
console.log("faq open   ", await p.evaluate(() => document.querySelector(".qa").open));

// mobile nav
await p.setViewportSize({ width: 390, height: 844 });
await p.waitForTimeout(300);
await p.click(".burger");
await p.waitForTimeout(400);
console.log("mobile nav ", await p.evaluate(() => ({
  open: document.querySelector("#nav").classList.contains("open"),
  visible: getComputedStyle(document.querySelector("#nav")).visibility,
  expanded: document.querySelector(".burger").getAttribute("aria-expanded"),
  overflow: document.documentElement.scrollWidth - innerWidth,
})));
console.log("page errors", errs.length ? errs : "none");
await b.close();
