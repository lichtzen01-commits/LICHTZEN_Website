/* /en/search/ (2026-12-17): searches assets/search-en.json (built by scripts/india_nav.py). Lamp codes and lengths also get a lamp finder / price shortcut. */
(() => {
  const form = document.querySelector('[data-site-search]'), out = document.querySelector('[data-ss-results]');
  if (!form || !out) return;
  const input = form.q, esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  const norm = s => s.toLowerCase().normalize('NFKD').replace(/[^\w\s₹.-]/g, ' ');
  let rows = null;
  function score(r, words) {
    const t = norm(r.t + ' ' + r.k), d = norm(r.d);
    let s = 0;
    for (const w of words) { if (t.includes(w)) s += 3; else if (d.includes(w)) s += 1; else return 0; }
    return s;
  }
  function run() {
    const q = input.value.trim();
    history.replaceState(null, '', q ? '?q=' + encodeURIComponent(q) : location.pathname);
    if (!q) { out.innerHTML = ''; return; }
    if (!rows) { out.innerHTML = '<p>Loading…</p>'; return; }
    const words = norm(q).split(/\s+/).filter(w => w.length > 1 || /\d/.test(w));
    const hits = rows.map(r => [score(r, words), r]).filter(x => x[0]).sort((a, b) => b[0] - a[0]).slice(0, 20);
    let h = '';
    const code = /[a-z]{1,4}[- ]?\d{2,}/i.test(q), mm = /(\d{3,4})\s*mm\b/i.exec(q) || (!code && /^\s*(\d{3,4})\s*$/.exec(q));
    if (code || mm) h += `<p class="ss-quick">${code ? `<a class="in-btn in-btn-sm" href="/en/lamp-finder/?q=${encodeURIComponent(q)}">Search the lamp finder for “${esc(q)}”</a>` : ''}`
      + (mm ? `<a class="in-btn in-btn-sm in-btn-line" href="/en/#path-lamp">Price a ${esc(mm[1])} mm lamp</a>` : '') + '</p>';
    h += hits.length ? '<ol class="ss-list">' + hits.map(([, r]) => `<li><a href="${esc(r.u)}"><strong>${esc(r.t)}</strong></a><p>${esc(r.d)}</p><small>${esc(r.u)}</small></li>`).join('') + '</ol>'
      : `<p>No page matches “${esc(q)}”. Try fewer words, or <a href="/en/lamp-finder/?q=${encodeURIComponent(q)}">search the lamp finder</a>.</p>`;
    out.innerHTML = h;
  }
  form.addEventListener('submit', e => { e.preventDefault(); run(); });
  let t = 0; input.addEventListener('input', () => { clearTimeout(t); t = setTimeout(run, 150); });
  input.value = new URLSearchParams(location.search).get('q') || '';
  fetch('/assets/search-en.json').then(r => r.json()).then(d => { rows = d; run(); }).catch(() => { out.innerHTML = '<p>Search did not load. Use the menu or <a href="/en/lamp-finder/">the lamp finder</a>.</p>'; });
})();
