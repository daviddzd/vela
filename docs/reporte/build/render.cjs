// Print docs/reporte/out/reporte.html to a letter PDF with Chromium + Paged.js (vela-biblia image).
//   - fonts (Atkinson Hyperlegible, Plus Jakarta Sans) copied next to the HTML
//   - Mermaid diagrams drawn as SVG in the Enlaza palette
//   - Paged.js: pages, running header, page numbers, index with real page numbers
//   - checks: no element outside the page content area; writes out/paginas.json (sections and their pages)
// Output path: PDF_OUT (default docs/reporte/out/reporte_enlaza.pdf), relative to the repository.
const fs = require("fs");
const path = require("path");
const http = require("http");
const { chromium } = require("playwright");

const REPO = path.resolve(__dirname, "..", "..", "..");
const OUT = path.join(REPO, "docs", "reporte", "out");
const MODULES = process.env.NODE_PATH || "/opt/biblia/node_modules";

function copyFonts() {
  const dir = path.join(OUT, "assets", "fonts");
  fs.mkdirSync(dir, { recursive: true });
  const faces = [
    ["Atkinson Hyperlegible", "atkinson-hyperlegible", [[400, "normal"], [400, "italic"], [700, "normal"], [700, "italic"]]],
    ["Plus Jakarta Sans", "plus-jakarta-sans", [[400, "normal"], [600, "normal"], [700, "normal"], [800, "normal"]]],
  ];
  let css = "";
  for (const [family, pkg, variants] of faces) {
    for (const [weight, style] of variants) {
      for (const subset of ["latin", "latin-ext"]) {
        const file = `${pkg}-${subset}-${weight}-${style}.woff2`;
        const src = path.join(MODULES, "@fontsource", pkg, "files", file);
        if (!fs.existsSync(src)) continue;
        fs.copyFileSync(src, path.join(dir, file));
        css += `@font-face{font-family:"${family}";font-style:${style};font-weight:${weight};font-display:block;src:url(fonts/${file}) format("woff2");}\n`;
      }
    }
  }
  // "Enlaza Digits": the digits of Plus Jakarta Sans inside the body text, as in the app (docs/brand.md)
  for (const weight of [400, 700]) {
    const file = `plus-jakarta-sans-latin-${weight}-normal.woff2`;
    css += `@font-face{font-family:"Enlaza Digits";font-weight:${weight};font-style:normal;font-display:block;unicode-range:U+0030-0039;src:url(fonts/${file}) format("woff2");}\n`;
  }
  fs.writeFileSync(path.join(OUT, "assets", "fonts.css"), css);
}

// Paged.js reads stylesheets with XHR (blocked on file://): serve the repository over http (read only, local).
function serve() {
  const types = { ".html": "text/html", ".css": "text/css", ".svg": "image/svg+xml", ".png": "image/png",
    ".jpg": "image/jpeg", ".woff2": "font/woff2", ".js": "text/javascript" };
  const server = http.createServer((req, res) => {
    const file = path.join(REPO, decodeURIComponent(new URL(req.url, "http://x").pathname));
    if (!file.startsWith(REPO) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { "Content-Type": types[path.extname(file)] || "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((ok) => server.listen(0, "127.0.0.1", () => ok(server)));
}

(async () => {
  copyFonts();
  const server = await serve();
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const errors = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("requestfailed", (r) => errors.push("no se pudo cargar " + r.url()));
  page.on("response", (r) => { if (r.status() >= 400) errors.push(`${r.status()} ${r.url()}`); });
  await page.goto(`http://127.0.0.1:${server.address().port}/docs/reporte/out/reporte.html`, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);

  await page.addScriptTag({ path: path.join(MODULES, "mermaid", "dist", "mermaid.min.js") });
  await page.evaluate(async () => {
    window.mermaid.initialize({
      startOnLoad: false, theme: "base", securityLevel: "loose",
      flowchart: { htmlLabels: true, curve: "basis", padding: 10, useMaxWidth: true },
      themeVariables: {
        fontFamily: "Atkinson Hyperlegible, sans-serif", fontSize: "15px",
        primaryColor: "#E3F5F5", primaryBorderColor: "#137273", primaryTextColor: "#1B2B38",
        secondaryColor: "#EAF4F8", tertiaryColor: "#F4F9FB", lineColor: "#3A5B76",
        clusterBkg: "#F4F9FB", clusterBorder: "#3A5B76",
      },
    });
    await window.mermaid.run({ nodes: [...document.querySelectorAll("pre.mermaid")] });
  });

  await page.addScriptTag({ content: "window.PagedConfig = { auto: false };" });
  await page.addScriptTag({ path: path.join(MODULES, "pagedjs", "dist", "paged.polyfill.js") });
  const total = await page.evaluate(async () => (await window.PagedPolyfill.preview()).total);

  // Checks after layout: elements that leave the content box, images that did not load, section pages.
  const report = await page.evaluate(() => {
    const out = { overflow: [], broken: [], sections: [] };
    for (const pg of document.querySelectorAll(".pagedjs_page")) {
      const n = Number(pg.dataset.pageNumber);
      const area = pg.querySelector(".pagedjs_page_content");
      const a = area.getBoundingClientRect();
      if (pg.querySelector(".cover")) continue;
      for (const e of area.querySelectorAll("p,li,td,th,figure,img,svg,table,h1,h2,h3,pre,span.num")) {
        const r = e.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right > a.right + 1.5 || r.left < a.left - 1.5 || r.bottom > a.bottom + 1.5) {
          out.overflow.push(`p. ${n}: <${e.tagName.toLowerCase()}> «${(e.textContent || e.getAttribute("alt") || "").trim().slice(0, 60)}» (${Math.round(r.right - a.right)} px a la derecha, ${Math.round(r.bottom - a.bottom)} px abajo)`);
        }
      }
      for (const img of area.querySelectorAll("img")) if (!img.complete || img.naturalWidth === 0) out.broken.push(`p. ${n}: ${img.getAttribute("src")}`);
    }
    for (const s of document.querySelectorAll("[id]")) {
      if (!/^(H1|H2|SECTION)$/.test(s.tagName)) continue;
      const pg = s.closest(".pagedjs_page");
      if (pg) out.sections.push({ id: s.id, page: Number(pg.dataset.pageNumber), title: (s.querySelector?.("h1")?.textContent || s.textContent).trim().slice(0, 60) });
    }
    // fill of the last page of each section (to balance the 25 pages)
    out.fill = [...document.querySelectorAll(".pagedjs_page")].map((pg) => {
      const area = pg.querySelector(".pagedjs_page_content"); const a = area.getBoundingClientRect();
      let b = a.top;
      for (const e of area.querySelectorAll("p,li,figure,table,h1,h2,h3,div.refs")) { const r = e.getBoundingClientRect(); if (r.height && r.bottom > b) b = r.bottom; }
      return Math.round(100 * (b - a.top) / a.height);
    });
    return out;
  });
  fs.writeFileSync(path.join(OUT, "paginas.json"), JSON.stringify({ total, ...report }, null, 2));
  const pdf = path.join(REPO, process.env.PDF_OUT || "docs/reporte/out/reporte_enlaza.pdf");
  fs.mkdirSync(path.dirname(pdf), { recursive: true });
  await page.pdf({ path: pdf, preferCSSPageSize: true, printBackground: true, outline: true, tagged: true });
  await browser.close();
  server.close();
  console.log(`PDF: ${path.relative(REPO, pdf)} · ${total} páginas`);
  console.log("Llenado por página (%): " + report.fill.map((f, i) => `${i + 1}:${f}`).join(" "));
  let bad = false;
  if (errors.length) { console.error("Errores del navegador:\n  " + errors.join("\n  ")); bad = true; }
  if (report.overflow.length) { console.error("Texto o figuras fuera de margen:\n  " + report.overflow.join("\n  ")); bad = true; }
  if (report.broken.length) { console.error("Imágenes que no cargaron:\n  " + report.broken.join("\n  ")); bad = true; }
  process.exit(bad ? 1 : 0);
})();
