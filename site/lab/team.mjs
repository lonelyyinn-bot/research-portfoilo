import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
const errs = []; p.on("pageerror", e => errs.push(e.message));
await p.goto("http://localhost:4600", { waitUntil: "load" });
await p.addStyleTag({ content: "html{scroll-behavior:auto !important}" });
await p.evaluate(() => document.querySelector("#team").scrollIntoView());
await p.waitForTimeout(600);

const shape = await p.evaluate(() => ({
  groups: [...document.querySelectorAll(".tm-group__t")].map(n => n.textContent),
  cards: document.querySelectorAll(".tm").length,
  panelsOpenAtRest: [...document.querySelectorAll(".tm__panel")].filter(n => !n.hidden).length,
  buttons: document.querySelectorAll(".tm__more").length,
  // graceful degradation: a member with nothing optional must have no empty rows
  minimal: (() => {
    const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent === "Sam Okafor");
    return { affil: !!c.querySelector(".tm__affil"), email: !!c.querySelector(".tm__email"), more: !!c.querySelector(".tm__more"), children: c.children.length };
  })(),
  full: (() => {
    const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent.includes("Maya"));
    return { abbr: c.querySelector(".tm__abbr").textContent, org: c.querySelector(".tm__org").textContent,
             dept: c.querySelector(".tm__dept").textContent, email: c.querySelector(".tm__email").getAttribute("href"), more: !!c.querySelector(".tm__more") };
  })(),
}));
console.log("structure ", JSON.stringify(shape, null, 1));

// disclosure by click
await p.click('.tm:has-text("Dr Maya Lindqvist") .tm__more');
await p.waitForTimeout(200);
console.log("after click", await p.evaluate(() => {
  const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent.includes("Maya"));
  const btn = c.querySelector(".tm__more");
  return { expanded: btn.getAttribute("aria-expanded"), label: btn.querySelector(".tm__more-t").textContent,
           panelVisible: !c.querySelector(".tm__panel").hidden, controls: btn.getAttribute("aria-controls") === c.querySelector(".tm__panel").id };
}));

// disclosure by keyboard, and no hover needed
await p.evaluate(() => { const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent.includes("Nadia")); c.querySelector(".tm__more").focus(); });
await p.keyboard.press("Enter");
await p.waitForTimeout(200);
console.log("keyboard   ", await p.evaluate(() => {
  const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent.includes("Nadia"));
  return { expanded: c.querySelector(".tm__more").getAttribute("aria-expanded"), panelVisible: !c.querySelector(".tm__panel").hidden };
}));

// touch: no hover available
await p.setViewportSize({ width: 390, height: 844 });
const t = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
const tp = await t.newPage();
await tp.goto("http://localhost:4600", { waitUntil: "load" });
await tp.evaluate(() => document.querySelector("#team").scrollIntoView());
await tp.waitForTimeout(500);
await tp.tap('.tm:has-text("Jane Doe") .tm__more');
await tp.waitForTimeout(250);
console.log("touch tap  ", await tp.evaluate(() => {
  const c = [...document.querySelectorAll(".tm")].find(x => x.querySelector(".tm__name").textContent === "Jane Doe");
  return { expanded: c.querySelector(".tm__more").getAttribute("aria-expanded"), panelVisible: !c.querySelector(".tm__panel").hidden,
           bio: c.querySelector(".tm__bio").textContent.slice(0, 30) };
}));
console.log("page errors", errs.length ? errs : "none");
await b.close(); await t.close();
