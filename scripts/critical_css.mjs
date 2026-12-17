// Inline the CSS rules each page uses into its <head> and load the full site.css at the end of <body>,
// so the first screen is drawn without waiting for the stylesheet (faster on slow mobile networks).
// Usage (on the built copy, before the links are rebased): node scripts/critical_css.mjs _site [part parts]
// e.g. run parts 0..3 of 4 at the same time to use all CPU cores.
import fs from 'node:fs';
import path from 'node:path';
import Beasties from 'beasties';

const root = path.resolve(process.argv[2] || '_site');

class Inliner extends Beasties {
  // Links carry a cache-busting query (?v=...); read the file without it.
  async getCssAsset(href) {
    const file = path.join(root, href.replace(/^\//, ''));
    try { return fs.readFileSync(file, 'utf8'); } catch { return undefined; }
  }
}
const beasties = new Inliner({
  path: root, preload: 'body', pruneSource: false, inlineFonts: false,
  compress: true, logLevel: 'silent', reduceInlineStyles: false,
});

const pages = [];
const walk = d => { for (const e of fs.readdirSync(d, {withFileTypes: true})) {
  const p = path.join(d, e.name);
  if (e.isDirectory()) { if (!['admin', 'test', 'assets'].includes(e.name)) walk(p); }
  else if (e.name.endsWith('.html')) pages.push(p);
} };
walk(root);
const part = +(process.argv[3] || 0), parts = +(process.argv[4] || 1);
pages.sort();
const mine = pages.filter((_, i) => i % parts === part);

let done = 0, before = 0, after = 0;
for (const p of mine) {
  const html = fs.readFileSync(p, 'utf8');
  if (!/<link[^>]+rel="stylesheet"[^>]+site\.css/.test(html) && !/<link[^>]+site\.css[^>]+rel="stylesheet"/.test(html)) continue;
  // beasties only handles hrefs ending in .css: drop the ?v= query of each stylesheet (site.css, india.css, ...) while processing, then put it back.
  const qs = [...new Set(html.match(/\/assets\/[\w-]+\.css\?v=[\w.-]+/g) || [])];
  let src = html;
  for (const q of qs) src = src.split(q).join(q.split('?')[0]);
  let out = await beasties.process(src);
  for (const q of qs) out = out.split(q.split('?')[0] + '"').join(q + '"');
  fs.writeFileSync(p, out); done++; before += html.length; after += out.length;
}
console.log(`critical css: ${done} pages, html ${Math.round(before / 1024)}KB -> ${Math.round(after / 1024)}KB`);
