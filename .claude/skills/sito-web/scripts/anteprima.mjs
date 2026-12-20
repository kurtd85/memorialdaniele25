#!/usr/bin/env node
// Anteprima di una pagina come la vede chi la apre: desktop e telefono.
//
// Uso:
//   node .claude/skills/sito-web/scripts/anteprima.mjs index.html
//   node .claude/skills/sito-web/scripts/anteprima.mjs index.html --pdf      (anche PDF A4)
//   node .claude/skills/sito-web/scripts/anteprima.mjs https://... --solo mobile --scala 2
//
// Opzioni: --out <cartella> (default output/anteprime), --solo desktop|mobile,
//          --scala 1|2 (2 = nitida, per mostrarla all'utente), --pdf
// Segnala anche errori JavaScript e risorse che non si caricano.
import { createRequire } from "module";
import { mkdirSync, existsSync } from "fs";
import { resolve, basename, extname } from "path";
import { pathToFileURL } from "url";

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  console.error("Playwright non trovato. Sul tuo computer: npm i -D playwright && npx playwright install chromium");
  process.exit(1);
}

const args = process.argv.slice(2);
const opz = (nome, def) => {
  const i = args.indexOf(nome);
  return i >= 0 && args[i + 1] && !args[i + 1].startsWith("--") ? args[i + 1] : def;
};
const CON_VALORE = new Set(["--out", "--scala", "--solo"]);
const bersaglio = args.find((a, i) => !a.startsWith("--") && !CON_VALORE.has(args[i - 1]));
if (!bersaglio) {
  console.error("Indica un file HTML o un URL.");
  process.exit(1);
}
const url = /^https?:\/\//.test(bersaglio) ? bersaglio : pathToFileURL(resolve(bersaglio)).href;
if (!url.startsWith("http") && !existsSync(resolve(bersaglio))) {
  console.error(`File non trovato: ${bersaglio}`);
  process.exit(1);
}
const out = resolve(opz("--out", "output/anteprime"));
const scala = Number(opz("--scala", "1"));
const solo = opz("--solo", "");
const base = basename(bersaglio, extname(bersaglio)).replace(/[^\w.-]+/g, "_") || "pagina";
mkdirSync(out, { recursive: true });

const formati = [
  { nome: "desktop", viewport: { width: 1366, height: 900 }, isMobile: false },
  { nome: "mobile", viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
].filter((f) => !solo || f.nome === solo);

const browser = await chromium.launch();
const problemi = [];
for (const f of formati) {
  const ctx = await browser.newContext({
    viewport: f.viewport, deviceScaleFactor: scala, isMobile: f.isMobile, hasTouch: !!f.hasTouch, locale: "it-IT",
  });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => problemi.push(`[${f.nome}] errore JavaScript: ${e.message}`));
  page.on("requestfailed", (r) => problemi.push(`[${f.nome}] risorsa non caricata: ${r.url()} (${r.failure()?.errorText})`));
  await page.goto(url, { waitUntil: "networkidle", timeout: 30000 }).catch((e) => problemi.push(`[${f.nome}] caricamento: ${e.message}`));
  const larghezza = await page.evaluate(() => document.documentElement.scrollWidth);
  if (larghezza > f.viewport.width + 1) {
    problemi.push(`[${f.nome}] la pagina sborda in orizzontale (${larghezza}px su ${f.viewport.width}px): scorrimento laterale sul telefono`);
  }
  const file = `${out}/${base}-${f.nome}.png`;
  await page.screenshot({ path: file, fullPage: true });
  console.log(`📸 ${file}`);
  await ctx.close();
}
if (args.includes("--pdf")) {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: "networkidle", timeout: 30000 }).catch(() => {});
  const file = `${out}/${base}.pdf`;
  await page.pdf({ path: file, format: "A4", printBackground: true, preferCSSPageSize: true });
  console.log(`🖨️  ${file}`);
  await ctx.close();
}
await browser.close();
if (problemi.length) {
  console.log(`\n⚠️  ${problemi.length} problemi:`);
  for (const p of problemi) console.log("  - " + p);
} else {
  console.log("✅ Nessun errore di caricamento.");
}
