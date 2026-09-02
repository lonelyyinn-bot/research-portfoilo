/* Bundle the site into one self-contained page so it can be published
   somewhere a browser outside this container can reach it. The multi-file
   version stays canonical. */
import fs from "node:fs";
const read = f => fs.readFileSync(f, "utf8");
const b64 = f => fs.readFileSync(f).toString("base64");

let fontCss = read("fonts.css");
for (const f of ["bricolage-grotesque", "figtree"]) {
  fontCss = fontCss.replace(`url("fonts/${f}.woff2") format("woff2")`,
    `url("data:font/woff2;base64,${b64(`fonts/${f}.woff2`)}") format("woff2")`);
}
const html = read("index.html");
const body = html.slice(html.indexOf("<body>") + 6, html.lastIndexOf("</body>"))
  .replace(/<script src="[^"]+"><\/script>\s*/g, "");

fs.mkdirSync("preview", { recursive: true });
const page = `<title>Sense³ Cube Shop</title>
<style>\n${fontCss}\n</style>
<style>\n${read("styles.css")}\n</style>
${body.trim()}
<script>\n${read("app.js")}\n</script>
`;
fs.writeFileSync("preview/sense3-shop.html", page);
fs.writeFileSync("preview/index.html", `<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<style>:root{color-scheme:light}body{margin:0;font:14px system-ui,sans-serif;background:#fafaf9}
img{max-width:100%}[hidden]{display:none!important}</style></head><body>\n${page}\n</body></html>`);
console.log("preview/sense3-shop.html", (fs.statSync("preview/sense3-shop.html").size / 1024).toFixed(0) + " KB");
