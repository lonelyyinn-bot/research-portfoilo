import { chromium } from "playwright-core";
const EXE = process.env.SCROLLCRAFT_CHROME;
const URL = "http://localhost:4500";

async function run(label, opts, fn) {
  const b = await chromium.launch({ executablePath: EXE });
  const c = await b.newContext(opts);
  const p = await c.newPage();
  const logs = [];
  p.on("console", m => logs.push(m.text()));
  await p.goto(URL, { waitUntil: "load" });
  await p.waitForTimeout(700);
  console.log("\n=== " + label + " ===");
  await fn(p, logs);
  await b.close();
}

await run("desktop 1440x900", { viewport: { width: 1440, height: 900 } }, async (p, logs) => {
  console.log("rail:", logs.filter(l => l.includes("parts rail")).join(" | ") || "(no rail log)");

  // Tab order: walk the page and report reading order plus any focused element
  // that is invisible where it lands.
  const order = await p.evaluate(async () => {
    const out = [];
    const sel = 'a[href], button, input, [tabindex]:not([tabindex="-1"])';
    const all = [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null || e.getClientRects().length);
    for (const e of all) {
      e.focus();
      await new Promise(r => requestAnimationFrame(r));
      const cs = getComputedStyle(e);
      let node = e, op = 1;
      while (node && node !== document.body) { op *= parseFloat(getComputedStyle(node).opacity || 1); node = node.parentElement; }
      const r = e.getBoundingClientRect();
      out.push({
        tag: e.tagName.toLowerCase(),
        label: (e.getAttribute('aria-label') || e.textContent || e.type || '').trim().slice(0, 46),
        opacity: +op.toFixed(2),
        onScreen: r.bottom > 0 && r.top < innerHeight && r.width > 0,
        h: Math.round(r.height), w: Math.round(r.width),
        visibility: cs.visibility
      });
    }
    return out;
  });
  const bad = order.filter(o => o.opacity < 0.85 || !o.onScreen || o.visibility === 'hidden');
  console.log("focusables:", order.length);
  console.log("small tap targets (<24px tall):", order.filter(o => o.h < 24).map(o => o.label + " " + o.h + "px").join(", ") || "none");
  console.log("focused but faded / off screen:", bad.length ? JSON.stringify(bad, null, 1) : "none");

  // The engine cannot centre focus inside a pinned act. Prove the page's own
  // handler parks the act where the control's cue is open.
  const cta = await p.evaluate(async () => {
    window.scrollTo(0, 0);
    await new Promise(r => setTimeout(r, 200));
    const b = document.querySelector('.build .action--primary');
    b.focus();
    await new Promise(r => setTimeout(r, 400));
    const form = document.querySelector('.close__form');
    return { formOpacity: +getComputedStyle(form).opacity, rect: Math.round(b.getBoundingClientRect().top), vh: innerHeight };
  });
  console.log("close CTA focused from top of page:", JSON.stringify(cta));
});

await run("reduced motion", { viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" }, async (p) => {
  const r = await p.evaluate(() => {
    const stage = document.querySelector('[data-sc-act="pan"] .sc-stage, [data-sc-act="pan"] [data-sc-stage]');
    const rail = document.querySelector('[data-rail]');
    const tiles = [...document.querySelectorAll('.tile')];
    return {
      stageOverflowX: getComputedStyle(stage).overflowX,
      stageScrollWidth: stage.scrollWidth, stageClientWidth: stage.clientWidth,
      reachableByScroll: stage.scrollWidth > stage.clientWidth,
      tiles: tiles.length,
      ringDisplay: getComputedStyle(document.querySelector('.cursorlayer')).display
    };
  });
  console.log(JSON.stringify(r));
});

await run("mobile 390x844", { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true }, async (p, logs) => {
  console.log("rail:", logs.filter(l => l.includes("parts rail")).join(" | ") || "(no rail log)");
  const r = await p.evaluate(() => {
    const idx = document.querySelector('.index');
    const items = [...document.querySelectorAll('.index__item')];
    return {
      indexVisible: getComputedStyle(idx).display !== 'none',
      indexItemHeights: items.map(i => Math.round(i.getBoundingClientRect().height)),
      docScrollWidth: document.documentElement.scrollWidth, vw: innerWidth,
      horizontalOverflow: document.documentElement.scrollWidth > innerWidth + 1
    };
  });
  console.log(JSON.stringify(r));
});
