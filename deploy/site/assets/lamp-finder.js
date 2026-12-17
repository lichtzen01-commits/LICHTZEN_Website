/* UV Lamp Finder (2026-12-10). One search box for a lamp code, an equipment model, an OEM part number or another
   supplier's code, plus a size-and-power search. Data: /assets/lamp-finder.json, built by scripts/lamp_finder.py
   from approved records only. Nothing here calls outside sites while a buyer types. */
(function (root) {
  'use strict';
  const DASH = /[‐-―−－ー_\s]+/g;
  const key1 = s => String(s).normalize('NFKC').toUpperCase().trim().replace(DASH, '-').replace(/-{2,}/g, '-').replace(/^-|-$/g, '');
  const key2 = s => key1(s).replace(/[^0-9A-Z]/g, '');

  function lev(a, b) {           // edit distance, for "similar codes" only
    if (Math.abs(a.length - b.length) > 2) return 9;
    const d = Array.from({length: a.length + 1}, (_, i) => [i]);
    for (let j = 1; j <= b.length; j++) d[0][j] = j;
    for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++)
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[a.length][b.length];
  }

  /* Ranking: original code -> registered alias or normalised key -> key without punctuation -> prefix -> part -> similar.
     Records are never merged: each keeps its own ID, issuer and code. */
  function search(db, q) {
    const raw = String(q || '').trim();
    if (raw.length < 2) return [];
    const k1 = key1(raw), k2 = key2(raw), out = [];
    const rank = (rec, codes, keys1, keys2) => {
      if (codes.includes(raw)) return [100, 'Original part number matches'];
      if (keys1.includes(k1)) return [90, codes.length > 1 ? 'Registered alias matches' : 'Part number matches (spacing or case differs)'];
      if (k2 && keys2.includes(k2)) return [80, 'Part number matches without punctuation'];
      if (k2.length >= 3 && keys2.some(k => k.startsWith(k2))) return [60, 'Part number starts with your search'];
      if (k2.length >= 3 && keys2.some(k => k.includes(k2))) return [40, 'Part number contains your search'];
      if (k2.length >= 4 && keys2.some(k => lev(k, k2) <= 1)) return [20, 'Similar part number: check it carefully'];
      return null;
    };
    for (const e of db.equipment || []) {
      const r = rank(e, [e.code], e.k1, e.k2);
      if (r) out.push({kind: 'equipment', rec: e, score: r[0] + 1, reason: r[1].replace('Part number', 'Equipment model')});
    }
    for (const l of db.lamps || []) {
      const r = rank(l, [l.code, ...(l.aliases || [])], l.k1, l.k2);
      if (r) out.push({kind: 'lamp', rec: l, score: r[0], reason: r[1]});
    }
    // A stated relation (e.g. a supplier's replacement code) is shown from either side, one step only: A->B and B->C never make A->C.
    const RT = {'supplier-alt': 'A supplier lists it as a replacement for', 'oem-part': 'OEM part number of', 'ltz-equivalent': 'LICHTZEN equivalent of'};
    const hit = new Set(out.filter(x => x.score >= 80 && x.kind === 'lamp').map(x => x.rec.id));
    for (const r of db.relations || []) {
      const from = hit.has(r.a) ? r.a : hit.has(r.b) ? r.b : null;
      if (!from) continue;
      const other = from === r.a ? r.b : r.a, rec = (db.lamps || []).find(l => l.id === other);
      if (!rec || out.some(x => x.rec === rec)) continue;
      const src = (db.lamps || []).find(l => l.id === from);
      out.push({kind: 'lamp', rec, score: 70, reason: (RT[r.type] || 'Related to') + ' ' + src.code + ' (relation as stated by its source)', rel: r});
    }
    return out.sort((a, b) => b.score - a.score || a.rec.code.localeCompare(b.rec.code));
  }

  const spec = (l, f) => { const s = (l.specs || []).find(x => x.f === f); return s ? Number(String(s.v).replace(/[^\d.]/g, '')) : null; };

  /* Size and power: only the length field the buyer chose is compared. Results are candidates, not compatibility. */
  function specSearch(db, o) {
    const w = v => v === '' || v == null ? null : Number(v) * (o.unit === 'kW' ? 1000 : 1);
    const pMin = w(o.pmin), pMax = w(o.pmax), lMin = o.lmin === '' ? null : Number(o.lmin), lMax = o.lmax === '' ? null : Number(o.lmax);
    return (db.lamps || []).filter(l => {
      if (o.family && !(o.family === 'Ga' ? l.dopant === 'Ga' : l.family === o.family)) return false;   // gallium only where the source says gallium
      if (o.maker && l.issuer !== o.maker) return false;
      if (pMin != null || pMax != null) { const p = spec(l, 'power_w'); if (p == null || (pMin != null && p < pMin) || (pMax != null && p > pMax)) return false; }
      if (lMin != null || lMax != null) { const v = spec(l, o.basis); if (v == null || (lMin != null && v < lMin) || (lMax != null && v > lMax)) return false; }
      return true;
    });
  }

  const api = {key1, key2, search, specSearch};
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }
  root.LTZLampFinder = api;

  // ---------------------------------------------------------------- page
  const box = document.querySelector('[data-lamp-finder]');
  if (!box) return;
  const $ = s => box.querySelector(s);
  // Links stored in the data file start at the site root; on a sub-path host (the GitHub preview) they need its prefix.
  const me = document.querySelector('script[src*="/assets/lamp-finder.js"]');
  const BASE = me ? new URL(me.src, location.href).pathname.replace(/\/assets\/lamp-finder\.js$/, '') : '';
  const href = u => /^\//.test(u || '') ? BASE + u : u;
  const esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const FAM = {Hg: 'Mercury (Hg)', MH: 'Metal halide', unknown: 'Not confirmed'};
  const famLabel = l => l.dopant ? (l.dopant === 'Ga' ? 'Gallium-doped (Ga)' : l.dopant === 'Fe' ? 'Iron-doped (Fe)' : 'Doped: ' + l.dopant) : FAM[l.family] || 'Not confirmed';
  const FIELD = {power_w: 'Rated lamp power', arc_mm: 'Arc length', emit_mm: 'Emitting length', overall_mm: 'Overall length', shoulder_mm: 'Length between shoulders',
    length_mm: 'Length (basis not stated)', dia_mm: 'Tube diameter', voltage_v: 'Lamp voltage', current_a: 'Lamp current', wpcm_maker: 'W/cm as stated by the maker',
    wpcm_calc: 'W/cm calculated from arc length', power_density_range: 'Power density, family range', peak_nm: 'Peak wavelength'};
  const LTZ = {'made-to-order': 'LICHTZEN model, made to order', 'review': 'Ask us to review production', 'prototype': 'Prototype made', 'approved': 'Approved for named equipment'};
  let db = null;
  const srcOf = id => (db.sources || []).find(s => s.id === id);
  const srcLink = id => { const s = srcOf(id); return s ? `<a href="${esc(href(s.url))}" rel="noopener" target="_blank">${esc(s.title || s.org)}</a>` : (id ? esc(id) : 'Source not linked'); };

  function lampCard(l, reason, q) {
    const specs = (l.specs || []).map(s => `<tr><th scope="row">${esc(FIELD[s.f] || s.f)}</th><td>${esc(s.v)} ${esc(s.u)}<small>${esc(s.basis)}</small></td><td>${srcLink(s.src)}</td></tr>`).join('');
    const unk = (l.unconfirmed || []).map(f => `<tr><th scope="row">${esc(FIELD[f] || f)}</th><td class="lf-unk">Not confirmed</td><td>—</td></tr>`).join('');
    const eqs = (db.equipment || []).filter(e => e.lamps.some(x => x.id === l.id));
    const head = [spec(l, 'power_w') && spec(l, 'power_w') + ' W', spec(l, 'arc_mm') && 'arc ' + spec(l, 'arc_mm') + ' mm', spec(l, 'overall_mm') && 'overall ' + spec(l, 'overall_mm') + ' mm'].filter(Boolean).join(' · ');
    return `<li class="lf-card" data-id="${esc(l.id)}"><div class="lf-top"><div><strong class="lf-code">${esc(l.code)}</strong>
<span class="lf-brand">${esc(l.issuer || 'Brand not confirmed')}</span></div><span class="lf-fam">${esc(famLabel(l))}</span></div>
<p class="lf-why">${esc(reason)}</p>${head ? `<p class="lf-head">${esc(head)}</p>` : ''}${priceTag(l)}
<details><summary>Specifications and sources</summary><table class="lf-specs"><thead><tr><th>Field</th><th>Value</th><th>Source</th></tr></thead><tbody>${specs}${unk}</tbody></table>
${eqs.length ? `<p><strong>Listed for:</strong> ${eqs.map(e => esc((e.maker ? e.maker + ' ' : '') + e.code)).join(', ')}</p>` : ''}
${l.ltz ? `<p class="lf-ltz">${esc(LTZ[l.ltz] || l.ltz)}${l.url ? ` · <a href="${esc(href(l.url))}">Product page</a>` : ''}</p>` : '<p class="lf-ltz">LICHTZEN equivalent: not registered. We can still review your lamp from photos.</p>'}
</details><div class="lf-act"><label>Qty <input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>
<button class="button dark" data-lf-add="" type="button">Check price</button><a class="lf-wa" href="https://wa.me/821042719995?text=${encodeURIComponent('Hi LICHTZEN, I need a price for lamp ' + (l.code || '') + ' (' + famLabel(l) + '). Qty: ___ . Delivery city: ___')}" rel="noopener" target="_blank">WhatsApp</a></div></li>`;
  }

  // Indicative price (DAP India, per lamp) from the build; another maker's lamp shows what we would quote instead.
  function priceTag(l) {
    const p = db.prices || {}, hg = p.hg_from || '₹9,900', mh = p.mh_from || '₹12,900', from = fromPrice(l);
    if (from) return `<p class="lf-price"><span class="in-price-tag">From ${esc(from)} + GST</span><small>Online price · door to door (DAP) · lamps to India in ${esc(p.delivery||'1–2 weeks')}</small></p>`;
    return '<p class="lf-price"><small>LICHTZEN equivalent: quoted in ₹ (mercury lamps from ' + esc(hg) + ', metal halide and gallium from ' + esc(mh) + ')</small></p>';
  }
  function fromPrice(l) {
    const p = db.prices || {};
    return l.ltz ? (l.family === 'Hg' ? p.hg_from || '₹9,900' : l.family === 'MH' ? p.mh_from || '₹12,900' : null) : null;
  }

  const BR = () => db.brands || [];
  const flagImg = b => (b.country || []).slice(0, 1).map(c => `<img alt="${esc(c.toUpperCase())}" class="lf-flag" height="15" src="${esc(href('/assets/flags/' + c + '.svg'))}" width="20"/>`).join('');
  const normName = t => String(t || '').toLowerCase().replace(/[^a-z0-9]/g, '');

  function brandCounts() {
    // brands that only arrive with the lamp DB go into their letter
    const have = new Set([...box.querySelectorAll('[data-lf-brand]')].map(a => a.dataset.lfBrand));
    BR().filter(b => !have.has(b.id)).forEach(b => {
      const c = /^[a-z]/i.test(b.name) ? b.name[0].toUpperCase() : '#';
      let g = box.querySelector(`[data-lf-group="${c}"]`);
      if (!g) {
        const groups = $('[data-lf-groups]'), next = [...groups.children].find(x => x.dataset.lfGroup > c);
        g = document.createElement('div');
        g.className = 'lf-az-group'; g.id = 'lf-az-' + c; g.dataset.lfGroup = c;
        g.innerHTML = `<h3>${esc(c)}</h3><ul class="lf-dir"></ul>`;
        groups.insertBefore(g, next || null);
        const z = box.querySelector(`.lf-az [data-lf-az="${c}"]`);
        if (z && z.tagName === 'SPAN') z.outerHTML = `<a href="#lf-az-${c}" data-lf-az="${c}">${c}</a>`;
      }
      const ul = g.querySelector('ul'), li = document.createElement('li');
      li.innerHTML = `<a class="lf-dir-item" data-lf-brand="${esc(b.id)}" href="#brand=${esc(b.id)}">${flagImg(b)}<span class="lf-dir-name">${esc(b.name)}</span><span class="lf-brand-n" data-lf-n=""></span></a>`;
      ul.insertBefore(li, [...ul.children].find(x => x.textContent.toLowerCase() > b.name.toLowerCase()) || null);
    });
    box.querySelectorAll('[data-lf-brand]').forEach(a => {
      const b = BR().find(x => x.id === a.dataset.lfBrand), n = b ? b.lamps + b.equipment : 0;
      a.querySelector('[data-lf-n]').textContent = n ? String(n) : '';
      a.classList.toggle('lf-brand-empty', !n);
    });
  }

  // A manufacturer's lamps as a part-number table, like a replacement-lamp catalogue.
  function lampRow(l) {
    const hg = fromPrice(l);
    const s = (l.specs || []).map(x => `${x.v} ${x.u}`).join(', ') || '—';
    return `<tr data-id="${esc(l.id)}"><th scope="row" data-l="Part number"><button class="lf-code-btn" data-lf-open="${esc(l.id)}" type="button">${esc(l.code)}</button></th>
<td data-l="Lamp type">${esc(famLabel(l))}</td><td data-l="Specification">${esc(s)}</td>
<td data-l="Price">${hg ? `<span class="lf-tprice">from ${esc(hg)}</span>` : 'On request'}</td>
<td data-l="Qty"><input aria-label="Quantity for ${esc(l.code)}" inputmode="numeric" min="1" name="qty" type="number" value="1"/></td>
<td><button class="button dark lf-tbtn" data-lf-add="" type="button">Check price</button></td></tr>`;
  }

  function showBrand(id) {
    const b = BR().find(x => x.id === id), res = $('[data-lf-results]');
    if (!b) return;
    box.querySelectorAll('[data-lf-brand]').forEach(a => a.setAttribute('aria-current', a.dataset.lfBrand === id ? 'true' : 'false'));
    lastQ = b.name;
    const lamps = db.lamps.filter(l => b.names.includes(normName(l.issuer)));
    const eqs = (db.equipment || []).filter(e => b.names.includes(normName(e.maker)));
    const ask = '/en/?need=lamp&model=' + encodeURIComponent(b.name + ': ') + '#quote';
    const where = (b.country || []).slice(0, 1).map(c => ({kr: 'Korea', de: 'Germany', gb: 'United Kingdom', us: 'USA', jp: 'Japan'}[c] || c.toUpperCase()));
    let h = `<nav aria-label="Breadcrumb" class="lf-bc"><a href="#brands">All manufacturers</a><span>${esc(b.name)}</span></nav>
<div class="lf-brand-head"><h2>${flagImg(b)}${esc(b.name)} ${b.id === 'lichtzen' ? 'UV lamps' : 'replacement lamps'}</h2><p>${esc(b.kind)}${where.length ? ' · ' + esc(where[0]) : ''}${b.src.filter(srcOf).length ? ' · Seen in: ' + b.src.filter(srcOf).map(srcLink).join(', ') : ''}</p></div>`;
    if (lamps.length) {
      h += `<div class="lf-tfilter"><label for="lf-tf">Filter ${lamps.length} part numbers</label><input data-lf-tf="" id="lf-tf" placeholder="e.g. 250, H08" type="search"/></div>
<div class="lf-twrap"><table class="lf-table"><thead><tr><th scope="col">Part number</th><th scope="col">Lamp type</th><th scope="col">Specification</th><th scope="col">India price, door to door (per lamp)</th><th scope="col">Qty</th><th scope="col"><span class="sr-only">Quote</span></th></tr></thead>
<tbody>${lamps.map(lampRow).join('')}</tbody></table></div>
<p class="lf-note">Prices are online prices, per lamp, door to door to your factory in India (DAP), for delivery addresses in India only; other countries please ask for a quote. Import duty and IGST (GST) are paid on arrival. Lamps are priced by arc (lighted) length; the exact price depends on power and quantity. Click a part number for its specifications and sources.</p>`;
    }
    if (eqs.length) h += `<h3 class="lf-sub">${esc(b.name)} machines</h3><ul class="lf-list">` + eqs.map(e => equipmentCard(e, 'Machine by ' + b.name)).join('') + '</ul>';
    if (!lamps.length && !eqs.length) {
      h += `<div class="lf-none"><strong>Have a ${esc(b.name)} lamp? Send us its code.</strong>
<p>We are still adding ${esc(b.name)} part numbers. Type the code from the lamp label in the search box, or send photos of the label, both ends and the machine nameplate. An engineer replies within 1 business day with a LICHTZEN replacement and its price.</p>
<div class="lf-act"><a class="button dark" href="${esc(href(ask))}">Send the ${esc(b.name)} code</a><button class="button" data-lf-spec="" type="button">Search by size and power</button></div>
${priceTag({})}</div>`;
    }
    res.innerHTML = h;
    res.scrollIntoView({behavior: 'smooth', block: 'start'});
  }

  function route() {
    const m = /^#brand=([\w-]+)$/.exec(location.hash);
    if (m && db) showBrand(m[1]);
    else if (location.hash === '#brands') { $('[data-lf-results]').innerHTML = ''; box.querySelectorAll('[data-lf-brand]').forEach(a => a.setAttribute('aria-current', 'false')); $('[data-lf-brands]').scrollIntoView({behavior: 'smooth', block: 'start'}); }
  }
  root.addEventListener('hashchange', route);
  box.addEventListener('input', e => {
    if (!e.target.matches('[data-lf-tf]')) return;
    const k = key2(e.target.value);
    box.querySelectorAll('.lf-table tbody tr').forEach(tr => { tr.hidden = !!k && !key2(tr.textContent).includes(k); });
  });
  box.addEventListener('click', e => {
    const z = e.target.closest('a[data-lf-az]');
    if (!z) return;
    e.preventDefault();
    box.querySelector('#lf-az-' + z.dataset.lfAz).scrollIntoView({behavior: 'smooth', block: 'start'});
  });

  function equipmentCard(e, reason) {
    const lamps = e.lamps.map(x => ({x, l: db.lamps.find(l => l.id === x.id)})).filter(o => o.l);
    return `<li class="lf-card lf-eq"><div class="lf-top"><div><strong class="lf-code">${esc(e.code)}</strong><span class="lf-brand">${esc(e.maker || '')}</span></div><span class="lf-fam">Equipment</span></div>
<p class="lf-why">${esc(reason)}. Lamps listed for this equipment, each with its own source:</p>
<ul class="lf-eq-lamps">${lamps.map(o => `<li><button data-lf-open="${esc(o.l.id)}" type="button">${esc(o.l.code)}</button> ${esc(famLabel(o.l))} · ${srcLink(o.x.src)}</li>`).join('')}</ul></li>`;
  }

  function noMatch(q) {
    const u = '/en/?need=lamp&model=' + encodeURIComponent(q) + '#quote';
    return `<div class="lf-none"><strong>No registered exact match for “${esc(q)}”.</strong>
<p>Send photos of the label, the whole lamp, both ends and the machine nameplate. An engineer checks them and replies within 1 business day.</p>
<div class="lf-act"><a class="button dark" href="${esc(u)}">Send photos with this code</a><button class="button" data-lf-spec="" type="button">Search by size and power</button></div></div>`;
  }

  function show(q) {
    const res = $('[data-lf-results]'), r = search(db, q);
    lastQ = q;
    if (!q || q.trim().length < 2) { res.innerHTML = ''; return; }
    const exact = r.filter(x => x.score >= 70), more = r.filter(x => x.score < 70).slice(0, 6);
    const many = exact.filter(x => x.kind === 'lamp' && x.score >= 80).length > 1;
    let h = exact.some(x => x.score >= 80) ? '' : noMatch(q);
    if (exact.length) h += `<p class="lf-count">${exact.length} result${exact.length > 1 ? 's' : ''}${many ? ' — the same code is used for more than one lamp; check the brand and type' : ''}</p>`;
    h += '<ul class="lf-list">' + exact.map(x => x.kind === 'equipment' ? equipmentCard(x.rec, x.reason) : lampCard(x.rec, x.reason, q)).join('') + '</ul>';
    if (more.length) h += `<h3 class="lf-sub">Similar codes (not the same part)</h3><ul class="lf-list">` + more.map(x => x.kind === 'equipment' ? equipmentCard(x.rec, x.reason) : lampCard(x.rec, x.reason, q)).join('') + '</ul>';
    res.innerHTML = h;
  }

  function showSpec() {
    const f = $('[data-lf-specform]'), o = Object.fromEntries(new FormData(f));
    const r = specSearch(db, o), res = $('[data-lf-results]');
    lastQ = 'size/power search';
    res.innerHTML = `<p class="lf-count">${r.length} candidate${r.length === 1 ? '' : 's'} match your conditions. A close size or a similar number does not mean the lamps are interchangeable.</p>`
      + (r.length ? '<ul class="lf-list">' + r.slice(0, 60).map(l => lampCard(l, 'Matches your conditions (candidate)')).join('') + '</ul>' : noMatch('your size and power'));
  }

  let lastQ = '';
  box.addEventListener('submit', e => {
    e.preventDefault();
    if (e.target.matches('[data-lf-specform]')) showSpec(); else show($('[data-lf-q]').value);
  });
  let t = 0;
  box.addEventListener('input', e => { if (e.target.matches('[data-lf-q]')) { clearTimeout(t); t = setTimeout(() => show(e.target.value), 200); } });
  box.addEventListener('click', e => {
    const add = e.target.closest('[data-lf-add]');
    if (add) {
      const card = add.closest('[data-id]'), l = db.lamps.find(x => x.id === card.dataset.id);
      const qty = Math.max(1, parseInt((card.querySelector('input[name=qty]') || {}).value, 10) || 1);
      if (root.LTZQuote) root.LTZQuote.add({key: 'lamp-finder:' + l.id, name: (l.issuer ? l.issuer + ' ' : '') + famLabel(l) + ' lamp', need: 'lamp', model: l.code, qty, q: lastQ, fam: l.family === 'Hg' ? 'hg' : l.family === 'MH' ? 'mh' : '', arc: parseInt(spec(l, 'arc_mm'), 10) || ''}, add);
      return;
    }
    const open = e.target.closest('[data-lf-open]');
    if (open) { $('[data-lf-q]').value = db.lamps.find(x => x.id === open.dataset.lfOpen).code; show($('[data-lf-q]').value); $('[data-lf-results]').scrollIntoView({behavior: 'smooth', block: 'start'}); return; }
    const br = e.target.closest('[data-lf-brand]');
    if (br && location.hash === '#brand=' + br.dataset.lfBrand) { e.preventDefault(); showBrand(br.dataset.lfBrand); return; }
    if (e.target.closest('[data-lf-spec]')) { const d = $('[data-lf-specbox]'); d.open = true; d.scrollIntoView({behavior: 'smooth', block: 'start'}); }
  });

  fetch('/assets/lamp-finder.json').then(r => r.json()).then(d => {
    db = d;
    const makers = [...new Set(d.lamps.map(l => l.issuer).filter(Boolean))].sort();
    $('[name=maker]').insertAdjacentHTML('beforeend', makers.map(m => `<option>${esc(m)}</option>`).join(''));
    $('[data-lf-status]').textContent = `${d.counts.lamps} lamp records and ${d.counts.equipment} equipment records, from ${d.counts.sources} listed sources.`;
    brandCounts();
    const q = new URLSearchParams(location.search).get('q');
    if (q) { $('[data-lf-q]').value = q; show(q); } else route();
  }).catch(() => { $('[data-lf-status]').textContent = 'The lamp list did not load. Send photos instead and we will identify the lamp.'; });
})(typeof window !== 'undefined' ? window : globalThis);
