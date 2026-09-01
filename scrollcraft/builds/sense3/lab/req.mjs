import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
p.on("response", r => { if (r.status() >= 400) console.log("HTTP", r.status(), r.url()); });
await p.goto("http://localhost:4501", { waitUntil: "load" });
await p.waitForTimeout(1200);
console.log("fonts loaded:", await p.evaluate(() => document.fonts.size));
console.log("cube faces:", await p.evaluate(() => document.querySelectorAll('.face').length));
await b.close();
