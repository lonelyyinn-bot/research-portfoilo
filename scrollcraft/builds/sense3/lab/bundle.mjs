/* Bundle the multi-file build into one self-contained page.
   The multi-file version under this folder stays canonical; this exists so the
   page can be published somewhere a browser can actually reach. */
import fs from "node:fs";
import path from "node:path";

const read = f => fs.readFileSync(f, "utf8");
const b64 = f => fs.readFileSync(f).toString("base64");

let fontCss = read("fonts.css");
for (const f of ["archivo", "geist-mono"]) {
  fontCss = fontCss.replace(
    `url("fonts/${f}.woff2") format("woff2")`,
    `url("data:font/woff2;base64,${b64(`fonts/${f}.woff2`)}") format("woff2")`
  );
}

let html = read("index.html");
// Take the body only: the artifact host supplies doctype, head and body. The
// two <script src> tags go with it, or the page 404s on them and then runs the
// inlined copies underneath, which passes every check while still being wrong.
const body = html
  .slice(html.indexOf("<body>") + 6, html.lastIndexOf("</body>"))
  .replace(/<script src="[^"]+"><\/script>\s*/g, "");

const page = `<title>Sense³ Cube</title>
<style>
${fontCss}
</style>
<style>
${read("scrollcraft.css")}
</style>
<style>
${read("site.css")}
</style>
${body.trim()}
<script>
${read("scrollcraft.js")}
</script>
<script>
${read("site.js")}
</script>
`;

fs.mkdirSync("preview", { recursive: true });
fs.writeFileSync("preview/sense3.html", page);

// Wrap a copy in the host's own skeleton so the bundle is verified in the same
// shape it will actually render in, cascade collisions included.
fs.writeFileSync("preview/index.html", `<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<style>
:root { color-scheme: light; }
body { margin: 0; font: 14px system-ui, sans-serif; background: #fafaf9; }
img { max-width: 100%; }
[hidden] { display: none !important; }
</style>
</head><body>
${page}
</body></html>
`);

console.log("preview/sense3.html", (fs.statSync("preview/sense3.html").size / 1024).toFixed(0) + " KB");
