import { chromium } from "playwright-core";
const b = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
for (const [w,h] of [[1440,900],[390,844]]) {
  const p = await b.newPage({ viewport: { width: w, height: h } });
  await p.goto("http://localhost:4500", { waitUntil: "load" });
  await p.waitForTimeout(500);
  console.log(w+"x"+h, await p.evaluate(() => {
    const rail = document.querySelector('[data-rail]');
    return { over: rail.scrollWidth - innerWidth, vw: innerWidth,
             healthy: (rail.scrollWidth - innerWidth) > innerWidth * 0.4,
             hOverflow: document.documentElement.scrollWidth > innerWidth + 1 };
  }));
  await p.close();
}
await b.close();
