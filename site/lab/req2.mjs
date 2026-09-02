import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on("response", r => { if (r.status() >= 400) console.log("HTTP", r.status(), r.url()); });
await p.goto("http://localhost:4601", { waitUntil: "load" });
await p.waitForTimeout(1000);
console.log("fonts:", await p.evaluate(() => document.fonts.size), "| cube faces:", await p.evaluate(() => document.querySelectorAll(".cube__face").length));
await b.close();
