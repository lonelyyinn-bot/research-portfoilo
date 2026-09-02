/* Walk the page in viewport steps, tile a contact sheet, and audit what a
   static read cannot see: real contrast on the composited page, console
   errors, failed requests, horizontal overflow and tap-target size. */
import { chromium } from "playwright-core";
import fs from "node:fs";
import path from "node:path";

const argv = process.argv.slice(2);
const arg = (n, d) => { const i = argv.indexOf(n); return i > -1 && argv[i + 1] ? argv[i + 1] : d; };
const has = n => argv.includes(n);

const URL = arg("--url", "http://localhost:4600");
const OUT = path.resolve(arg("--out", "lab/shots"));
const W = +arg("--width", 1440), H = +arg("--height", 900);
const REDUCED = has("--reduced-motion");

fs.mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ executablePath: process.env.SCROLLCRAFT_CHROME });
const ctx = await browser.newContext({
  viewport: { width: W, height: H },
  reducedMotion: REDUCED ? "reduce" : "no-preference",
  deviceScaleFactor: 1,
});
const page = await ctx.newPage();
const errors = [], failed = [];
page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
// An uncaught exception surfaces as pageerror, NOT as a console error. Without
// this the harness reported "console errors: none" on a page whose script had
// died halfway through.
page.on("pageerror", e => errors.push("UNCAUGHT: " + e.message));
page.on("requestfailed", r => failed.push(r.url()));
page.on("response", r => { if (r.status() >= 400) failed.push(r.status() + " " + r.url()); });

await page.goto(URL, { waitUntil: "load" });
await page.evaluate(() => document.fonts.ready);
// The page sets scroll-behavior: smooth, so every scrollTo animates and each
// frame lands mid-glide: content reads half-faded and the sticky header sits
// over the wrong thing. Walk the page with smooth scrolling off.
await page.addStyleTag({ content: "html{scroll-behavior:auto !important}" });
await page.waitForTimeout(400);

// Trip every reveal, so the sheet shows the page as a reader sees it.
await page.evaluate(async () => {
  const step = innerHeight * 0.8;
  for (let y = 0; y < document.body.scrollHeight; y += step) {
    window.scrollTo(0, y);
    await new Promise(r => setTimeout(r, 60));
  }
  window.scrollTo(0, 0);
});
// Wait for every reveal to have fired AND finished, or the sheet photographs
// headings at 0.35 opacity and reads as a contrast bug that is not there.
await page.waitForFunction(() => {
  const all = document.querySelectorAll("[data-reveal]");
  return all.length > 0 && document.querySelectorAll("[data-reveal].in").length === all.length;
}, null, { timeout: 15000 }).catch(() => {});
await page.waitForTimeout(900);

const docH = await page.evaluate(() => document.documentElement.scrollHeight);
const steps = Math.ceil(docH / H);
const files = [];
for (let i = 0; i < steps; i++) {
  await page.evaluate(y => window.scrollTo(0, y), i * H);
  await page.waitForTimeout(REDUCED ? 150 : 400);
  const f = path.join(OUT, String(i).padStart(2, "0") + ".png");
  await page.screenshot({ path: f });
  files.push(f);
}

// ---- contrast, measured on the composited page ---------------------------
const audit = await page.evaluate(() => {
  const lum = ([r, g, b]) => {
    const f = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const parse = s => {
    // color-mix() and oklab() compute to `color(srgb r g b)` with 0-1 floats.
    // Reading those as 0-255 scores every mixed colour as near-black, which
    // reports a clean pairing as 1.00:1.
    if (/^color\(/.test(s)) {
      const n = (s.match(/-?[\d.]+/g) || []).map(Number).slice(0, 3);
      return n.length === 3 ? n.map(v => Math.round(Math.max(0, Math.min(1, v)) * 255)) : [];
    }
    return (s.match(/[\d.]+/g) || []).slice(0, 3).map(Number);
  };
  const ratio = (a, b) => { const [l, d] = [lum(a), lum(b)].sort((x, y) => y - x); return (l + 0.05) / (d + 0.05); };
  // Composite up the ancestor chain. A panel at rgba(255,255,255,.05) over a
  // dark band is 5% white, not white; treating any non-zero alpha as opaque
  // reports light-on-dark text as 1.00:1.
  const alphaOf = s => { const m = s.match(/^rgba?\(([^)]+)\)/); if (!m) return 1;
    const p = m[1].split(/[,\s/]+/).filter(Boolean); return p.length > 3 ? parseFloat(p[3]) : 1; };
  const bgOf = el => {
    const stack = [];
    let n = el;
    while (n && n !== document.documentElement) {
      const bg = getComputedStyle(n).backgroundColor;
      const a = alphaOf(bg), c = parse(bg);
      if (c.length === 3 && a > 0) { stack.push([c, a]); if (a >= 0.999) break; }
      n = n.parentElement;
    }
    let out = [255, 255, 255];
    for (let i = stack.length - 1; i >= 0; i--) {
      const [c, a] = stack[i];
      out = out.map((v, k) => Math.round(c[k] * a + v * (1 - a)));
    }
    return out;
  };
  const out = { thin: [], fail: [], small: [], gradient: [], overflow: null, counts: {} };
  const seen = new Set();
  document.querySelectorAll("p,h1,h2,h3,h4,li,a,button,dt,dd,summary,figcaption,span,legend,blockquote").forEach(el => {
    if (!el.textContent.trim() || el.children.length > 0) return;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    const cs = getComputedStyle(el);
    if (cs.visibility === "hidden" || cs.opacity === "0") return;
    const fg = parse(cs.color); if (fg.length !== 3) return;
    // A gradient or image background cannot be sampled from computed style, and
    // pretending it is the ancestor's flat colour produces a confident wrong
    // number. Report those separately instead of scoring them.
    let gradAncestor = null, n2 = el;
    while (n2 && n2 !== document.documentElement) {
      if (getComputedStyle(n2).backgroundImage !== "none") { gradAncestor = n2; break; }
      if (alphaOf(getComputedStyle(n2).backgroundColor) >= 0.999) break;
      n2 = n2.parentElement;
    }
    const key0 = el.textContent.trim().slice(0, 32);
    if (gradAncestor) {
      if (!out.gradient.some(g => g.text === key0)) out.gradient.push({ text: key0, on: gradAncestor.className || gradAncestor.tagName });
      return;
    }
    const cr = ratio(fg, bgOf(el));
    const size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
    const large = size >= 24 || (size >= 18.66 && bold);
    const floor = large ? 3 : 4.5;
    const key = el.textContent.trim().slice(0, 32);
    if (seen.has(key)) return; seen.add(key);
    if (cr < floor) out.fail.push({ text: key, ratio: +cr.toFixed(2), floor });
    else if (cr < floor + 0.6) out.thin.push({ text: key, ratio: +cr.toFixed(2), floor });
  });
  document.querySelectorAll("a,button,summary,input").forEach(el => {
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) return;
    if (r.height < 24 || r.width < 24) out.small.push((el.textContent || el.getAttribute("aria-label") || el.tagName).trim().slice(0, 28) + " " + Math.round(r.width) + "x" + Math.round(r.height));
  });
  out.overflow = document.documentElement.scrollWidth > innerWidth + 1
    ? document.documentElement.scrollWidth - innerWidth : 0;
  out.counts = {
    sections: document.querySelectorAll("main > section").length,
    ctas: [...document.querySelectorAll("a.btn--primary, a.action")].length,
    reveals: document.querySelectorAll("[data-reveal]").length,
    revealed: document.querySelectorAll("[data-reveal].in").length,
  };
  return out;
});

// Freeze the page audit BEFORE building the sheet: the sheet step navigates
// away, and anything it logs would otherwise be reported as a page defect.
const pageErrors = errors.slice(), pageFailed = failed.slice();

// ---- contact sheet -------------------------------------------------------
// Frames are inlined as data URIs. Chromium refuses file:// subresources from
// a setContent document, which silently yields an empty sheet.
await page.setViewportSize({ width: 1400, height: 900 });
const cols = Math.min(5, files.length);
const cellW = 300, cellH = Math.round(cellW * (H / W));
await page.setContent(`<style>body{margin:0;background:#111;display:grid;
  grid-template-columns:repeat(${cols},${cellW}px);gap:6px;padding:6px}
  img{width:${cellW}px;height:${cellH}px;object-fit:cover;object-position:top;display:block}</style>` +
  files.map(f => `<img src="data:image/png;base64,${fs.readFileSync(f).toString("base64")}">`).join(""));
await page.waitForTimeout(500);
await page.screenshot({ path: path.join(OUT, "sheet.png"), fullPage: true });

console.log(`${W}x${H}${REDUCED ? " reduced-motion" : ""} · ${steps} screens · doc ${docH}px`);
console.log("  sections", audit.counts.sections, "· primary CTAs", audit.counts.ctas,
            "· reveals fired", audit.counts.revealed + "/" + audit.counts.reveals);
console.log("  horizontal overflow:", audit.overflow ? audit.overflow + "px  ** FAIL **" : "none");
console.log("  contrast failures:", audit.fail.length ? JSON.stringify(audit.fail, null, 1) : "none");
console.log("  contrast thin (within 0.6 of floor):", audit.thin.length ? audit.thin.map(t => `${t.text} ${t.ratio}`).join(" | ") : "none");
console.log("  not machine-gradable (gradient/image ground, check by eye):",
            audit.gradient.length ? audit.gradient.map(g => `${g.text} on .${g.on}`).join(" | ") : "none");
console.log("  tap targets under 24px:", audit.small.length ? audit.small.join(" | ") : "none");
console.log("  console errors:", pageErrors.length ? pageErrors : "none");
console.log("  failed requests:", pageFailed.length ? pageFailed : "none");
console.log("  sheet:", path.join(OUT, "sheet.png"));

await browser.close();
