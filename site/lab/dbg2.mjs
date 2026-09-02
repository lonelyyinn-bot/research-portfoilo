import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on("pageerror", e => console.log("[pageerror]", e.message));
await p.goto("http://localhost:4600", { waitUntil: "load" });
await p.waitForTimeout(500);
await p.evaluate(() => document.querySelector("#sides").scrollIntoView());
await p.waitForTimeout(3000);
console.log(await p.evaluate(() => ({
  cardCount: document.querySelectorAll(".side").length,
  names: [...document.querySelectorAll(".side__n")].map(n => n.textContent),
  opacities: [...document.querySelectorAll(".side")].map(n => +getComputedStyle(n).opacity),
  parentIn: document.querySelector(".sides").classList.contains("in"),
  parentOpacity: +getComputedStyle(document.querySelector(".sides")).opacity,
  delays: [...document.querySelectorAll(".side")].map(n => n.style.animationDelay),
  gridCols: getComputedStyle(document.querySelector(".sides")).gridTemplateColumns,
})));
await b.close();
