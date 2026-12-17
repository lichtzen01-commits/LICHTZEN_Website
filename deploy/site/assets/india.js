// India-targeted English pages (/en/, /en/label-printing/): process finder and the quote form (system or replacement lamp, 2026-12-09). Sends through window.LTZSendInquiry (inquiry.js).
// ₹ per lamp for an arc length from [[mm, ₹], ...] price points set by sales (2026-12-16): the arc is rounded up to the next
// 100 mm and priced on the straight line between the two points around it, to the nearest ₹100. Shorter than the first point:
// first price; longer than the last: last price. 0 = no price (tested in scripts/test_india_prices.js).
const bandPrice = (b, arc) => {
  const a = Math.ceil(parseInt(arc, 10) / 100) * 100; if (!b || !b.length || !(a > 0)) return 0;
  const k = b.findIndex(([mm]) => mm >= a); if (k === 0) return b[0][1]; if (k < 0) return b[b.length - 1][1];
  const [m0, p0] = b[k - 1], [m1, p1] = b[k]; return Math.round((p0 + (p1 - p0) * (a - m0) / (m1 - m0)) / 100) * 100;
};
// The public price covers small orders only (max lamps of one kind per line); larger orders get a volume quote by email.
const linePrice = (b, arc, qty, max) => (max && qty > max ? 0 : bandPrice(b, arc));
// ₹ per operating hour of one lamp, one decimal (price / rated life).
const perHour = (price, hours) => (price > 0 && hours > 0 ? Math.round(price / hours * 10) / 10 : 0);
if (typeof module !== 'undefined') module.exports = {bandPrice, linePrice, perHour};
(() => {
  if (typeof document === 'undefined') return;
  const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s);
  const form = $('[data-in-quote]');
  const msg = $('#in-message');
  const params = new URLSearchParams(location.search);

  // Quote list (2026-12-09): products and models collected on product pages, sent together from the /en/ form.
  // Kept in this browser only (localStorage); everything still works without it.
  const QKEY = 'ltzQuoteList';
  const readList = () => { try { return JSON.parse(localStorage.getItem(QKEY) || '[]').filter(i => i && i.key); } catch (_) { return []; } };
  const saveList = l => { try { localStorage.setItem(QKEY, JSON.stringify(l)); } catch (_) {} renderBar(); renderList(); };
  const esc = t => String(t).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const itemName = i => i.name + (i.model ? ' — ' + i.model : '');
  // Instant prices (2026-12-16): lamp lines priced by arc length from /assets/india-prices.json (content/prices.json, set by sales).
  const FAM = {'mercury-uv-lamp': 'hg', 'metal-halide-uv-lamp': 'mh', 'gallium-uv-lamp': 'mh'};
  const famOf = i => i.fam || FAM[i.key] || '';
  let PR = null;
  const prices = fetch('/assets/india-prices.json').then(r => r.json()).then(j => { PR = j; renderBar(); renderList(); }).catch(() => {});
  const unit = i => linePrice(PR && PR[famOf(i)], i.arc, parseInt(i.qty, 10) || 1, PR && PR.max_qty);   // 0 = price on request
  const bulk = i => !!(PR && PR.max_qty && famOf(i) && (parseInt(i.qty, 10) || 1) > PR.max_qty);   // shortcut: limit is per line, so two lines of the same lamp each get the small-order price
  const BULK = () => 'More than ' + PR.max_qty + ' lamps of one kind: we send a volume quote by email.';
  const rs = n => '₹' + n.toLocaleString('en-IN');
  const lp = i => bulk(i) ? '<small>Volume quote by email</small>' : unit(i) ? rs(unit(i)) + ' × ' + esc(i.qty) + ' = ' + rs(unit(i) * i.qty) : '';
  // Indian buyers read lamp lengths in inches; shown for checking only, prices stay by mm. Tube diameter is for matching the lamp, not price.
  const inch = mm => mm > 0 ? '≈ ' + (mm / 25.4).toFixed(1) + ' in' : '';
  const arcField = (i, k) => famOf(i) && PR ? '<label class="in-arc">Arc length <input data-qa="' + k + '" inputmode="numeric" max="3000" min="100" step="50" placeholder="mm" type="number" value="' + esc(i.arc || '') + '"/> mm <small class="in-inch">' + inch(i.arc) + '</small></label>'
    + '<b class="in-lp">' + lp(i) + '</b>'
    + '<label class="in-arc">Tube Ø <input data-qdia="' + k + '" inputmode="decimal" max="60" min="5" placeholder="mm" step="0.5" type="number" value="' + esc(i.dia || '') + '"/> mm <small class="in-inch">optional</small></label>' : '';
  const totalBox = l => {
    const sum = l.filter(unit).reduce((t, i) => t + unit(i) * i.qty, 0);
    if (!l.some(famOf) || !PR) return '';
    return '<div class="in-qtotal">' + (sum ? '<b>' + rs(sum) + ' <small>+ GST</small></b>' : '<span>Enter the arc length.</span>')
      + '<small>' + (l.some(bulk) ? BULK() : 'Door to door · ' + esc(PR.delivery)) + '</small></div>';
  };
  // Header cart (2026-12-09): a quote-list icon at the top, like a shop's cart, with a mini list that opens under it.
  let bar = null, panel = null, closeT = 0;
  const ICON = '<svg aria-hidden="true" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4h2.2l2.3 11.2a1.5 1.5 0 0 0 1.5 1.2h8.6a1.5 1.5 0 0 0 1.5-1.1L21 8H6.2"/><circle cx="9.5" cy="20" r="1.3"/><circle cx="17" cy="20" r="1.3"/></svg>';
  const sendHref = () => document.querySelector('[data-qlist]') ? '#quote' : '/en/?list=1#quote';
  function cartButton() {
    if (bar) return bar;
    const head = document.querySelector('.site-header .header-inner');
    bar = document.createElement('button'); bar.type = 'button'; bar.className = 'in-cart';
    bar.setAttribute('aria-expanded', 'false'); bar.setAttribute('aria-controls', 'in-cart-panel');
    bar.innerHTML = ICON + '<b class="in-cart-n" hidden=""></b>';
    panel = document.createElement('div'); panel.className = 'in-cart-panel'; panel.id = 'in-cart-panel'; panel.hidden = true;
    const wrap = document.createElement('div'); wrap.className = 'in-cart-wrap'; wrap.append(bar, panel);
    const lang = head && head.querySelector('.language-picker');
    if (head) head.insertBefore(wrap, lang || null); else { wrap.classList.add('in-cart-float'); document.body.appendChild(wrap); }
    bar.addEventListener('click', e => { e.stopPropagation(); openCart(panel.hidden); });
    document.addEventListener('click', e => { if (!panel.hidden && e.target.isConnected && !wrap.contains(e.target)) openCart(false); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !panel.hidden) { openCart(false); bar.focus(); } });
    panel.addEventListener('mouseenter', () => clearTimeout(closeT));
    return bar;
  }
  function openCart(on, auto) {
    clearTimeout(closeT);
    panel.hidden = !on; bar.setAttribute('aria-expanded', on ? 'true' : 'false');
    if (on && auto) closeT = setTimeout(() => openCart(false), 3500);
  }
  function renderBar() {
    const l = readList(); cartButton();
    const n = bar.querySelector('.in-cart-n');
    n.hidden = !l.length; n.textContent = l.length;
    bar.setAttribute('aria-label', 'Quote list: ' + l.length + (l.length === 1 ? ' item' : ' items'));
    panel.innerHTML = l.length
      ? '<strong class="in-cart-title">Quote list</strong><ul>' + l.map((i, k) =>
          '<li><span>' + esc(itemName(i)) + arcField(i, k) + '</span><span class="in-step"><button aria-label="Fewer" data-qd="' + k + '" type="button">−</button><b>' + esc(i.qty) + '</b>'
          + '<button aria-label="More" data-qu="' + k + '" type="button">+</button></span><button aria-label="Remove ' + esc(itemName(i)) + '" class="in-cart-x" data-qx="' + k + '" type="button">×</button></li>').join('')
        + '</ul>' + totalBox(l) + '<a class="in-btn in-btn-block in-cart-go" href="' + sendHref() + '">Request quote (' + l.length + (l.length === 1 ? ' item' : ' items') + ')</a>'
        + '<a class="in-btn in-btn-block in-btn-wa in-cart-wa" href="https://wa.me/821042719995?text=' + encodeURIComponent('Hi LICHTZEN, please quote this list:\n' + l.map(i => '- ' + itemName(i) + (i.arc ? ', arc ' + i.arc + ' mm' : '') + ' × ' + i.qty).join('\n') + '\nDelivery city: ___') + '" rel="noopener" target="_blank">Send this list on WhatsApp</a>'
        + '<p>An engineer replies within 1 business day.</p>'
        + '<p class="in-cart-perk"><b>Orders over ₹1 lakh:</b> certificate of origin included, 0% import duty (India–Korea CEPA). <b>Larger and repeat orders:</b> ask for project pricing.</p>'
      : '<strong class="in-cart-title">Quote list</strong><p>Your list is empty. Press <b>Check price</b> on any product to add it.</p>';
  }
  function fly(from, label) {
    if (!bar || !from.getBoundingClientRect || matchMedia('(prefers-reduced-motion: reduce)').matches) { if (bar) { bar.classList.add('in-qbar-bump'); openCart(true, true); } return; }
    const a = from.getBoundingClientRect(), z = bar.getBoundingClientRect();
    const chip = document.createElement('div'); chip.className = 'in-qfly'; chip.textContent = label;
    document.body.appendChild(chip);
    const x0 = a.left + a.width / 2, y0 = a.top + a.height / 2, x1 = z.left + z.width / 2, y1 = z.top + z.height / 2;
    chip.style.left = x0 + 'px'; chip.style.top = y0 + 'px';
    const dx = x1 - x0, dy = y1 - y0;
    const anim = chip.animate([
      {transform: 'translate(-50%,-50%) scale(1)', opacity: 1},
      {transform: `translate(calc(-50% + ${dx * .5}px), calc(-50% + ${dy * .5 - 60}px)) scale(.75)`, opacity: 1, offset: .5},
      {transform: `translate(calc(-50% + ${dx}px), calc(-50% + ${dy}px)) scale(.25)`, opacity: .4}
    ], {duration: 700, easing: 'cubic-bezier(.5,0,.6,1)'});
    anim.onfinish = () => { chip.remove(); bar.classList.remove('in-qbar-bump'); void bar.offsetWidth; bar.classList.add('in-qbar-bump'); openCart(true, true); };
  }
  function renderList() {
    const box = document.querySelector('[data-qlist]');
    if (!box) return;
    const l = readList();
    box.hidden = !l.length;
    const qf = box.closest('form'); if (qf) qf.classList.toggle('in-has-list', !!l.length);
    if (!l.length) { box.innerHTML = ''; return; }
    box.innerHTML = '<strong>Your quote list</strong><ul>' + l.map((i, n) =>
      '<li><span>' + esc(itemName(i)) + arcField(i, n) + '</span><label>Qty <input data-qi="' + n + '" inputmode="numeric" min="1" type="number" value="' + esc(i.qty) + '"/></label>'
      + '<button aria-label="Remove ' + esc(itemName(i)) + '" data-qx="' + n + '" type="button">Remove</button></li>').join('')
      + '</ul>' + totalBox(l) + '<p>Add more from any product page. Delivery city and dates are asked once, below.</p>';
  }
  // Quote requests only (2026-12-16: no online PI). Request quote goes to the quote form, where the list is sent.
  function toQuote() {
    if (panel) openCart(false);
    const q = document.getElementById('quote');
    if (q && document.querySelector('[data-qlist]')) q.scrollIntoView({behavior: 'smooth'}); else location.assign('/en/?list=1#quote');
  }
  document.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-send]');
    if (b && b.textContent !== 'Added ✓') { e.preventDefault(); e.stopPropagation(); toQuote(); }
  }, true);
  document.addEventListener('submit', e => {
    const f = e.target.closest && e.target.closest('.in-modelq-form');
    if (f) { e.preventDefault(); const b = f.querySelector('[data-add-quote]'); if (b) addFrom(b); else toQuote(); }
  });
  document.addEventListener('click', e => {
    const add = e.target.closest && e.target.closest('[data-add-quote]');
    if (add && add.type === 'submit') return;
    if (add) { e.preventDefault(); addFrom(add); return; }
  });
  const arcOf = m => { const x = /^[A-Z]{1,4}-(\d{2,4})\b/.exec(m || ''); return x ? +x[1] : ''; };   // LH-1000 = arc 1000 mm
  function showPrice(it, el) {   // after Check price on a lamp: the price right away, and the button becomes Request quote
    const host = el.closest('form') || el.closest('.in-mcard') || el.closest('.in-card-body') || el.closest('[data-id]') || el.parentElement;
    let m = host.querySelector('.in-added');
    if (!m) { m = document.createElement('p'); m.className = 'in-added'; m.setAttribute('aria-live', 'polite'); const at = el.parentElement; if (at.tagName === 'TD') at.appendChild(m); else at.after(m); }
    const u = unit(it), from = PR[famOf(it)][0][1];
    m.innerHTML = bulk(it) ? '<b class="in-price-tag">Volume quote</b>'
      : '<b class="in-price-tag">' + (u ? rs(u) : 'From ' + rs(from)) + ' + GST</b> <small>per lamp · door to door</small>';
    el.removeAttribute('data-add-quote'); el.removeAttribute('data-lf-add'); el.setAttribute('data-send', ''); el.type = 'button';
  }
  function addItem(it, el) {
    const l = readList();
    if (famOf(it) && !it.arc) it.arc = arcOf(it.model);
    const same = l.find(i => i.key === it.key && i.model === it.model && (i.arc || '') === (it.arc || ''));
    if (same) same.qty = (parseInt(same.qty, 10) || 0) + it.qty;
    else l.push(it);
    saveList(l);
    const label = itemName(it) + ' × ' + it.qty;
    if (el) {
      const pi = famOf(it) && PR;
      const t = pi ? 'Request quote' : el.dataset.label || (el.dataset.label = el.textContent); el.textContent = 'Added ✓'; setTimeout(() => { el.textContent = t; }, 1200);
      if (pi) showPrice(it, el);
      fly(el, label);
    }
    return label;
  }
  window.LTZQuote = {add: addItem};   // used by the lamp finder
  // Lamp card type picker (2026-12-16): mercury, metal halide or gallium on one card.
  document.addEventListener('change', e => {
    const sel = e.target.closest && e.target.closest('[data-lamp-type]');
    if (!sel) return;
    const card = sel.closest('[data-qkey]'), o = sel.selectedOptions[0];
    card.dataset.qkey = o.value; card.dataset.qname = o.dataset.name;
    const from = card.querySelector('[data-card-from]'); if (from) from.textContent = o.dataset.from;
    const life = card.querySelector('[data-card-life]'); if (life) life.textContent = o.dataset.life;
    card.querySelectorAll('a[href*="/en/products/"]').forEach(l => { l.href = o.dataset.link; });
    const b = card.querySelector('[data-send]');   // the price shown was for the old type: back to Check price
    if (b) { b.removeAttribute('data-send'); b.setAttribute('data-add-quote', ''); b.textContent = 'Check price'; }
    const m = card.querySelector('.in-added'); if (m) m.remove();
  });
  function addFrom(add) {
    const meta = add.closest('[data-qkey]'), host = add.closest('[data-qmodel]') || meta;
    if (!meta) return;
    const sel = host.querySelector('select[name=model]');
    const model = host.dataset.qmodel || (sel ? sel.value : '');
    const qin = host.querySelector('input[name=qty]'), ain = host.querySelector('input[name=arc]');
    const qty = Math.max(1, parseInt(qin && qin.value, 10) || 1);
    const it = {key: meta.dataset.qkey, name: meta.dataset.qname, need: meta.dataset.qneed, model, qty, arc: parseInt(ain && ain.value, 10) || ''};
    const label = addItem(it, add);
    const msgEl = (add.closest('form') || meta).querySelector('.in-added');
    if (msgEl && !(famOf(it) && PR)) msgEl.textContent = 'Added: ' + label + '. Open the cart icon at the top to send your request.';
  }
  document.addEventListener('click', e => {
    const rm = e.target.closest && e.target.closest('[data-qx]');
    if (rm) { const l = readList(); l.splice(+rm.dataset.qx, 1); saveList(l); }
    const st = e.target.closest && e.target.closest('[data-qu],[data-qd]');
    if (st) { const l = readList(), k = +(st.dataset.qu || st.dataset.qd), it = l[k];
      if (it) { it.qty = Math.max(1, (parseInt(it.qty, 10) || 1) + (st.dataset.qu ? 1 : -1)); saveList(l); } }
    if (e.target.closest && e.target.closest('.in-cart-go') && panel) openCart(false);
  });
  // Arc length: update prices in place while typing (a full re-render would drop focus and the next click).
  document.addEventListener('input', e => {
    const ar = e.target.closest && e.target.closest('[data-qa]');
    if (!ar) return;
    const l = readList(), k = +ar.dataset.qa, it = l[k];
    if (!it) return;
    it.arc = Math.min(3000, Math.max(0, parseInt(ar.value, 10) || 0)) || '';
    try { localStorage.setItem(QKEY, JSON.stringify(l)); } catch (_) {}
    document.querySelectorAll('[data-qa="' + k + '"]').forEach(x => {
      if (x !== ar) x.value = it.arc;
      x.closest('label').querySelector('.in-inch').textContent = inch(it.arc);
      const b = x.closest('label').nextElementSibling; if (b && b.classList.contains('in-lp')) b.innerHTML = lp(it);
    });
    document.querySelectorAll('.in-qtotal').forEach(t => { t.outerHTML = totalBox(l); });
  });
  document.addEventListener('input', e => {
    const d = e.target.closest && e.target.closest('[data-qdia]');
    if (!d) return;
    const l = readList(), it = l[+d.dataset.qdia];
    if (!it) return;
    it.dia = d.value.slice(0, 5);
    try { localStorage.setItem(QKEY, JSON.stringify(l)); } catch (_) {}
    document.querySelectorAll('[data-qdia="' + d.dataset.qdia + '"]').forEach(x => { if (x !== d) x.value = it.dia; });
  });
  document.addEventListener('change', e => {
    const q = e.target.closest && e.target.closest('[data-qi]');
    if (q) { const l = readList(); if (l[+q.dataset.qi]) { l[+q.dataset.qi].qty = Math.max(1, parseInt(q.value, 10) || 1); saveList(l); } }
  });
  renderBar(); renderList();
  // Proof bar: the plane, ship and truck make their trip once, when the bar comes into view, and stay at the destination.
  const pbar = document.querySelector('.in-proofbar');
  if (pbar && 'IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const io = new IntersectionObserver(es => {
      if (!es.some(x => x.isIntersecting)) return;
      io.disconnect();
      pbar.querySelectorAll('[begin="indefinite"]').forEach(an => { try { an.beginElementAt(+an.dataset.delay || 0); } catch (_) {} });
    }, {threshold: .4});
    io.observe(pbar);
  }

  // Home motion: [data-io] gets .is-in once it is seen (CSS plays the one-off animation); [data-count] counts its headline numbers up.
  if (!REDUCED && 'IntersectionObserver' in window) {
    const countUp = el => el.querySelectorAll('strong').forEach(st => {
      const t = [...st.childNodes].find(n => n.nodeType === 3 && /\d/.test(n.nodeValue)); if (!t) return;
      const m = t.nodeValue.match(/\d[\d,]*/), end = parseInt(m[0].replace(/,/g, ''), 10), pre = t.nodeValue.slice(0, m.index), post = t.nodeValue.slice(m.index + m[0].length), t0 = performance.now();
      const step = now => { const k = Math.min(1, (now - t0) / 900); t.nodeValue = pre + Math.round(end * (1 - Math.pow(1 - k, 3))).toLocaleString('en-IN') + post; if (k < 1) requestAnimationFrame(step); else t.nodeValue = pre + m[0] + post; };
      requestAnimationFrame(step);
    });
    const io2 = new IntersectionObserver(es => es.forEach(x => {
      if (!x.isIntersecting) return;
      io2.unobserve(x.target); x.target.classList.add('is-in');
      if (x.target.hasAttribute('data-count')) countUp(x.target);
    }), {threshold: .35});
    document.querySelectorAll('[data-io]').forEach(el => io2.observe(el));
  }

  // Hero: a soft light follows the mouse (desktop only).
  const hero = $('.in-h12');
  if (hero && !REDUCED && matchMedia('(hover: hover) and (pointer: fine)').matches) {
    hero.addEventListener('pointermove', e => { const r = hero.getBoundingClientRect(); hero.style.setProperty('--mx', (e.clientX - r.left) + 'px'); hero.style.setProperty('--my', (e.clientY - r.top) + 'px'); hero.classList.add('is-lit'); });
    hero.addEventListener('pointerleave', () => hero.classList.remove('is-lit'));
  }
  // Cure it yourself: the pointer is a UV lamp or a UV LED head (spot, line or area). Dose builds up per cell while the light
  // dwells on it, so moving fast leaves tacky coating. Illustration only (labelled on the page), not a cure model.
  const cv = $('[data-try]');
  if (cv) {
    // shape: c = round beam (r), b = rectangular beam (w, h half sizes); sizes in canvas widths; rows/sec = the automatic pass
    const SRC = {
      lamp: {c: .17, k: 1.1, heat: .45, glow: '200,225,255', rows: 3, sec: 1.8, note: 'UV lamp: broad UV spectrum plus infrared. A wide, fast cure, but the substrate warms up.'},
      spot: {c: .055, k: 6, heat: .02, glow: '150,110,255', rows: 7, sec: 1.1, note: 'UV LED spot: a small, intense point for bonding, dispensing and repairs. Cool and precise.'},
      line: {w: .2, h: .07, k: 1.6, heat: .02, glow: '150,110,255', rows: 5, sec: 1.8, note: 'UV LED line: a narrow bar across the part, for coating and printing lines. Almost no infrared.'},
      area: {w: .16, h: .16, k: 1.1, heat: .02, glow: '150,110,255', rows: 2, sec: 2, note: 'UV LED area: an even field for panels and batch curing. Almost no infrared.'}};
    // Products: path = the coated area (vector, in canvas px); base/top draw the part around the coating.
    const PROD = {
      wafer: L => { const cx = L.x + L.w / 2, cy = L.y + L.h / 2, r = L.h * .47, path = new Path2D(); path.arc(cx, cy, r, Math.PI * .53, Math.PI * 2.47); path.closePath();
        return {path, base: c => { c.fillStyle = '#3d5673'; c.fill(path); c.save(); c.clip(path); c.strokeStyle = '#2b3e54'; c.lineWidth = 1.5;
          for (let x = cx - r; x < cx + r; x += r / 6) { c.beginPath(); c.moveTo(x, cy - r); c.lineTo(x, cy + r); c.stroke(); }
          for (let y = cy - r; y < cy + r; y += r / 7) { c.beginPath(); c.moveTo(cx - r, y); c.lineTo(cx + r, y); c.stroke(); } c.restore(); }, top: c => { c.strokeStyle = '#8fa3b8'; c.lineWidth = 2; c.stroke(path); }}; },
      display: L => { const x = L.x + L.w * .04, y = L.y + L.h * .06, w = L.w * .92, h = L.h * .88, path = new Path2D(); path.roundRect(x, y, w, h, 10);
        return {path, base: c => { c.fillStyle = '#14181d'; c.fill(path); const g = c.createLinearGradient(x, y, x + w, y + h); g.addColorStop(0, '#1d3a5c'); g.addColorStop(1, '#2d6194');
          c.fillStyle = g; c.fillRect(x + w * .035, y + h * .06, w * .93, h * .88); }, top: c => { c.strokeStyle = '#5b6874'; c.lineWidth = 2; c.stroke(path); }}; },
      car: L => { const P = (u, v) => [L.x + u * L.w, L.y + v * L.h], path = new Path2D(), glass = new Path2D();
        const pts = [['M', .03, .76], ['L', .03, .6], ['Q', .04, .5, .15, .48], ['L', .3, .46], ['Q', .38, .24, .5, .22], ['L', .63, .22], ['Q', .72, .24, .8, .45], ['L', .92, .48], ['Q', .98, .52, .97, .66], ['L', .97, .76]];
        pts.forEach(q => { const f = q[0] === 'M' ? 'moveTo' : q[0] === 'L' ? 'lineTo' : 'quadraticCurveTo'; path[f](...P(q[1], q[2]), ...(q[3] !== undefined ? P(q[3], q[4]) : [])); }); path.closePath();
        glass.moveTo(...P(.36, .45)); glass.quadraticCurveTo(...P(.42, .3), ...P(.5, .29)); glass.lineTo(...P(.62, .29)); glass.quadraticCurveTo(...P(.68, .31), ...P(.74, .45)); glass.closePath();
        const wheel = (u, c) => { const [x, y] = P(u, .78), r = L.h * .11; c.fillStyle = '#101418'; c.beginPath(); c.arc(x, y, r, 0, 7); c.fill(); c.fillStyle = '#8b96a3'; c.beginPath(); c.arc(x, y, r * .45, 0, 7); c.fill(); };
        return {path, base: c => { const g = c.createLinearGradient(0, L.y + L.h * .2, 0, L.y + L.h * .8); g.addColorStop(0, '#7cc242'); g.addColorStop(1, '#3f6e17'); c.fillStyle = g; c.fill(path); c.fillStyle = '#9fb8c9'; c.fill(glass);
          c.strokeStyle = 'rgba(0,0,0,.25)'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(...P(.55, .46)); c.lineTo(...P(.55, .74)); c.stroke(); }, top: c => { wheel(.22, c); wheel(.78, c); }}; }};
    const C = 64, R = 40, dose = new Float32Array(C * R), sec = $('#try'), oc = document.createElement('canvas'), mc = document.createElement('canvas').getContext('2d');
    oc.width = C; oc.height = R; const octx = oc.getContext('2d'), img = octx.createImageData(C, R);
    let swap = null, auto = false, done = 0, offX = 0, grip = null, vis = false, src = 'lamp', prod = 'wafer', part = null, mask = [], ctx, W = 0, H = 0, pos = null, heat = 0, last = 0, raf = 0, run = null;
    const size = () => { const d = Math.min(2, devicePixelRatio || 1); W = cv.clientWidth; H = cv.clientHeight; cv.width = W * d; cv.height = H * d; ctx = cv.getContext('2d'); ctx.setTransform(d, 0, 0, d, 0, 0); remask(); };
    const lab = () => ({x: W * .1, y: H * .12, w: W * .8, h: H * .76});
    const remask = () => { const L = lab(); part = PROD[prod](L); mask = []; for (let j = 0; j < R; j++) for (let i = 0; i < C; i++) mask.push(mc.isPointInPath(part.path, L.x + (i + .5) * L.w / C, L.y + (j + .5) * L.h / R)); };
    const cured = () => { let n = 0, m = 0; mask.forEach((f, k) => { if (f) { m++; if (dose[k] >= 1) n++; } }); return m ? Math.round(n / m * 100) : 0; };
    const beam = () => { const S = SRC[src]; return S.c ? {rx: S.c * W, ry: S.c * W} : {rx: S.w * W, ry: S.h * W}; };
    const draw = () => {
      const L = lab(), t = performance.now() / 1000;
      ctx.clearRect(0, 0, W, H); ctx.save(); ctx.translate(offX, 0); part.base(ctx);
      for (let j = 0; j < R; j++) for (let i = 0; i < C; i++) {   // wet coating: pale and glossy, a highlight runs over it
        const k = j * C + i, v = Math.min(1, dose[k]), sh = Math.pow(Math.max(0, Math.sin(t * 1.6 - (i + j) * .17)), 8);
        img.data.set([235, 242, 250, Math.round(255 * (1 - v) * (.55 + .35 * sh))], k * 4);
      }
      octx.putImageData(img, 0, 0); ctx.save(); ctx.clip(part.path); ctx.imageSmoothingEnabled = true; ctx.drawImage(oc, L.x, L.y, L.w, L.h); ctx.restore(); part.top(ctx); ctx.restore();
      const p = pos || {x: W / 2, y: H * .14}, S = SRC[src], b = beam(), cy = p.y + b.ry * .3, a = pos ? .6 : .28;
      if (S.c) { const g = ctx.createRadialGradient(p.x, cy, 0, p.x, cy, b.rx); g.addColorStop(0, 'rgba(' + S.glow + ',' + a + ')'); g.addColorStop(1, 'rgba(' + S.glow + ',0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, cy, b.rx, 0, 7); ctx.fill(); }
      else { const g = ctx.createLinearGradient(0, cy - b.ry, 0, cy + b.ry); g.addColorStop(0, 'rgba(' + S.glow + ',0)'); g.addColorStop(.5, 'rgba(' + S.glow + ',' + a + ')'); g.addColorStop(1, 'rgba(' + S.glow + ',0)'); ctx.fillStyle = g; ctx.fillRect(p.x - b.rx, cy - b.ry, b.rx * 2, b.ry * 2); }
      ctx.fillStyle = '#2a3440'; const led = 'rgba(' + S.glow + ',.95)';
      if (src === 'lamp') { ctx.fillRect(p.x - b.rx * .7, p.y - 9, b.rx * 1.4, 14); ctx.fillStyle = led; ctx.fillRect(p.x - b.rx * .55, p.y + 3, b.rx * 1.1, 3); }
      else if (src === 'spot') { ctx.fillRect(p.x - 6, p.y - 22, 12, 22); ctx.beginPath(); ctx.moveTo(p.x - 6, p.y); ctx.lineTo(p.x + 6, p.y); ctx.lineTo(p.x + 3, p.y + 6); ctx.lineTo(p.x - 3, p.y + 6); ctx.fill(); ctx.fillStyle = led; ctx.beginPath(); ctx.arc(p.x, p.y + 6, 2.5, 0, 7); ctx.fill(); }
      else { ctx.fillRect(p.x - b.rx, p.y - 9, b.rx * 2, 12); ctx.fillStyle = led; const n = src === 'line' ? 14 : 8, rows = src === 'line' ? 1 : 3;
        for (let r = 0; r < rows; r++) for (let k = 0; k < n; k++) ctx.fillRect(p.x - b.rx + (k + .5) * b.rx * 2 / n - 1.5, p.y - 7 + r * 3.5 + (rows === 1 ? 6 : 0), 3, 2); }
      arm(grip || park(), swap ? swap.closed : false);
      $('[data-try-cure]').textContent = cured() + '%';
      $('[data-try-heat]').textContent = heat > .66 ? 'High' : heat > .33 ? 'Medium' : 'Low';
    };
    // Robot arm (two links, simple IK) hangs from the top right; it unloads a cured part and loads the next one.
    const ORDER = ['wafer', 'display', 'car'], ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x), mix = (a, b, k) => ({x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k});
    const park = () => ({x: W * .8, y: H * .3}), base = () => ({x: W * .93, y: H * .04});
    const arm = (g, closed) => {
      const B = base(), l = W * .36, dx = g.x - B.x, dy = g.y - B.y, d = Math.min(Math.hypot(dx, dy), l * 1.98), a = Math.atan2(dy, dx), e = Math.acos(d / (2 * l));
      const E = {x: B.x + l * Math.cos(a - e), y: B.y + l * Math.sin(a - e)}, G = {x: B.x + d * Math.cos(a), y: B.y + d * Math.sin(a)};
      ctx.lineCap = 'round'; ctx.fillStyle = '#2a3440'; ctx.fillRect(B.x - 30, 0, 60, B.y + 6); ctx.fillStyle = '#3e4a56'; ctx.fillRect(B.x - 36, 0, 72, 5);
      [[B, E, 18], [E, G, 13]].forEach(([p, q, w]) => { ctx.strokeStyle = '#5b6874'; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke();
        ctx.strokeStyle = '#8796a4'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y); ctx.stroke(); });
      [[B, 13], [E, 10], [G, 8]].forEach(([p, r]) => { ctx.fillStyle = '#7cc242'; ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, 7); ctx.fill(); ctx.fillStyle = '#1d252e'; ctx.beginPath(); ctx.arc(p.x, p.y, r * .45, 0, 7); ctx.fill(); });
      const o = closed ? 7 : 15; ctx.strokeStyle = '#c4ced8'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(G.x - o, G.y + 4); ctx.lineTo(G.x - o, G.y + 22); ctx.moveTo(G.x + o, G.y + 4); ctx.lineTo(G.x + o, G.y + 22); ctx.stroke();
      ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(G.x - 16, G.y + 4); ctx.lineTo(G.x + 16, G.y + 4); ctx.stroke();
    };
    const stepSwap = dt => {   // 0-.7 reach, .7-.9 grip, .9-1.6 unload, 1.6-2.4 load the next part, 2.4-2.6 release, 2.6-3.2 back to park
      const L = lab(), at0 = {x: L.x + L.w / 2, y: L.y + L.h * .5 - 22}, out = {x: W + L.w * .55, y: at0.y}, t = swap.t += dt;
      swap.closed = t > .8 && t < 2.5; offX = 0;
      if (t < .7) grip = mix(park(), at0, ease(t / .7));
      else if (t < .9) grip = at0;
      else if (t < 1.6) { grip = mix(at0, out, ease((t - .9) / .7)); offX = grip.x - at0.x; }
      else if (t < 2.4) {
        if (!swap.next) { swap.next = true; prod = ORDER[(ORDER.indexOf(prod) + 1) % ORDER.length]; document.querySelectorAll('[data-try-prod]').forEach(x => x.setAttribute('aria-pressed', x.dataset.tryProd === prod)); remask(); dose.fill(0); }
        grip = mix(out, at0, ease((t - 1.6) / .8)); offX = grip.x - at0.x;
      } else if (t < 2.6) grip = at0;
      else if (t < 3.2) grip = mix(at0, park(), ease((t - 2.6) / .6));
      else { swap = null; grip = null; $('[data-try-note]').textContent = SRC[src].note; if (auto) run = {t: 0}; }
    };
    const tick = now => {
      const dt = Math.min(.05, (now - (last || now)) / 1000); last = now;
      if (swap) stepSwap(dt);
      if (run) {   // an automatic pass at the right speed for the chosen light
        const S = SRC[src], n = S.rows, L = lab(); run.t += dt; const k = run.t / (S.sec * n), row = Math.floor(k * n);
        if (row >= n) { run = auto && cured() < 98 ? {t: 0} : null; pos = null; } else { const f = k * n - row; pos = {x: W * (row % 2 ? .95 - f * .9 : .05 + f * .9), y: L.y + L.h * (row + .5) / n - beam().ry * .3}; }
      }
      if (pos) {
        const S = SRC[src], L = lab(), cw = L.w / C, ch = L.h / R, b = beam(), cy = pos.y + b.ry * .3;
        for (let j = 0; j < R; j++) for (let i = 0; i < C; i++) {
          const dx = (L.x + (i + .5) * cw - pos.x) / b.rx, dy = (L.y + (j + .5) * ch - cy) / b.ry;
          const f = S.c ? 1 - (dx * dx + dy * dy) : (Math.abs(dx) < 1 && Math.abs(dy) < 1 ? (1 - dy * dy) * (1 - Math.pow(dx, 4)) : 0);
          if (f > 0) dose[j * C + i] += S.k * f * dt * 3;
        }
        heat = Math.min(1, heat + S.heat * dt);
      } else heat = Math.max(0, heat - .25 * dt);
      draw();
      if (!swap && cured() >= 98) {   // cured: count it and let the robot change the part
        swap = {t: 0}; run = null; pos = null; done++; $('[data-try-count]').textContent = done;
        $('[data-try-note]').textContent = 'Cured. The robot unloads it and loads the next part. On a real line this takes seconds, and the cure a fraction of one: that is what we engineer.';
      }
      raf = (pos || run || swap || heat > 0 || (vis && !REDUCED)) ? requestAnimationFrame(tick) : 0;
    };
    const go = () => { if (!raf) { last = 0; raf = requestAnimationFrame(tick); } };
    const at = e => { if (swap) return; const r = cv.getBoundingClientRect(); pos = {x: e.clientX - r.left, y: e.clientY - r.top}; go(); };
    const reset = () => { dose.fill(0); heat = 0; run = null; pos = null; swap = null; grip = null; offX = 0; $('[data-try-note]').textContent = SRC[src].note; go(); };
    cv.addEventListener('pointermove', at); cv.addEventListener('pointerdown', at);
    cv.addEventListener('pointerleave', () => { pos = null; }); cv.addEventListener('pointerup', e => { if (e.pointerType !== 'mouse') pos = null; });
    const pick = (attr, set) => document.querySelectorAll('[' + attr + ']').forEach(b => b.addEventListener('click', () => {
      document.querySelectorAll('[' + attr + ']').forEach(x => x.setAttribute('aria-pressed', x === b)); set(b.getAttribute(attr)); reset();
    }));
    pick('data-try-src', v => { src = v; });
    pick('data-try-prod', v => { prod = v; remask(); });
    const runBtn = $('[data-try-run]');
    runBtn.addEventListener('click', () => { auto = !auto; runBtn.setAttribute('aria-pressed', auto); runBtn.textContent = auto ? 'Stop the line' : 'Run the line'; run = auto && !swap ? {t: 0} : null; go(); });
    $('[data-try-reset]').addEventListener('click', reset);
    const start = () => { size(); draw(); go(); };
    if ('IntersectionObserver' in window) new IntersectionObserver(es => { vis = es[0].isIntersecting; if (vis) { if (!ctx) start(); else go(); } }).observe(sec || cv); else { vis = true; start(); }
    addEventListener('resize', () => { if (ctx) { size(); draw(); } });
    document.addEventListener('visibilitychange', () => { if (document.hidden && raf) { cancelAnimationFrame(raf); raf = 0; } });
  }
  // What a stopped line costs vs a spare lamp (the visitor's own numbers only).
  const loss = $('[data-in-loss]');
  if (loss) {
    const out = $('[data-loss-out]', loss), share = $('[data-loss-share]', loss), num = v => parseInt(String(v).replace(/[^\d]/g, ''), 10) || 0;
    let shown = 0;
    loss.addEventListener('input', () => {
      const rate = num(loss.rate.value), hours = num(loss.hours.value), total = rate * hours;
      if (!total) { out.textContent = 'Enter your numbers to compare with a spare lamp.'; share.hidden = true; return; }
      const txt = n => '₹' + n.toLocaleString('en-IN'), from = shown, t0 = performance.now();
      const step = now => { const k = REDUCED ? 1 : Math.min(1, (now - t0) / 500); shown = Math.round(from + (total - from) * k);
        out.innerHTML = '<b>' + txt(shown) + '</b> lost if the line waits ' + hours + ' h. A spare lamp costs from ' + esc(loss.dataset.spare) + ' + GST.'; if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
      share.hidden = false;
      share.href = 'https://wa.me/?text=' + encodeURIComponent('If our UV press stops waiting for a lamp: ' + txt(total) + ' lost (' + txt(rate) + '/h × ' + hours + ' h). A spare lamp from LICHTZEN costs from ' + loss.dataset.spare + ' + GST: ' + location.origin + '/en/#path-lamp');
    });
  }
  // Instant price strip on the home page: type, arc length, quantity -> price; Request quote puts it in the list and opens the quote form.
  const calc = document.querySelector('[data-in-calc]');
  if (calc) {
    const NAMES = {'mercury-uv-lamp': 'Mercury (Hg) UV lamp', 'metal-halide-uv-lamp': 'Metal halide (Fe) UV lamp', 'gallium-uv-lamp': 'Gallium (Ga) UV lamp'};
    const out = calc.querySelector('output'), val = () => ({key: calc.key.value, arc: Math.min(3000, parseInt(calc.arc.value, 10) || 0), qty: Math.max(1, parseInt(calc.qty.value, 10) || 1)});
    const show = () => {
      if (!PR) return;
      const v = val(), u = unit(v);
      const life = PR.life && PR.life[famOf(v)];
      out.innerHTML = bulk(v) ? '<small>' + BULK() + '</small>' : u ? '<b>' + rs(u * v.qty) + '</b><small>+ GST · door to door · ' + esc(PR.delivery) + ' · ' + v.arc + ' mm ' + inch(v.arc) + '</small>'
        + (life ? '<span>≈ ₹' + perHour(u, life) + ' per hour · rated life ' + life.toLocaleString('en-IN') + ' h · 1-year warranty</span>' : '') : '<small>Enter the arc length.</small>';
      const wa = document.querySelector('[data-calc-wa]');   // WhatsApp with the same selection already written
      if (wa) wa.href = 'https://wa.me/821042719995?text=' + encodeURIComponent('Hi LICHTZEN, please confirm the price for ' + NAMES[v.key] + ', arc length ' + v.arc + ' mm × ' + v.qty + (u && !bulk(v) ? ' (website price ' + rs(u * v.qty) + ' + GST)' : '') + '. Delivery city: ___');
    };
    calc.addEventListener('input', () => { show(); if (!REDUCED) { out.classList.remove('is-pulse'); void out.offsetWidth; out.classList.add('is-pulse'); } }); prices.then(show);
    calc.addEventListener('submit', e => {
      e.preventDefault(); const v = val();
      if (!v.arc) { calc.arc.focus(); return; }
      addItem({key: v.key, name: NAMES[v.key], need: 'lamp', model: '', qty: v.qty, arc: v.arc});
      toQuote();
    });
  }
  // Call back and partner requests (2026-12-16): short forms on /en/ -> the same inbox as the quote form (LTZSendInquiry emails it).
  const CB = {
    callback: {need: ['person', 'phone', 'email'], bad: 'Please check your name, WhatsApp number (with country code) and email.',
      send: f => ({source: 'Call back (/en/)', category: 'callback', topic: 'Call back request', person: f.person.value.trim(), phone: f.phone.value.trim(),
        message: 'Please call or WhatsApp me back.\nWhatsApp: ' + f.phone.value.trim()}),
      ok: 'Thank you. We will call or WhatsApp you within 1 business day.'},
    partner: {need: ['company', 'city', 'email', 'about'], bad: 'Please fill in your company, city, email and what you do.',
      send: f => ({source: 'Partner (/en/)', category: 'partner', topic: 'Dealer / partner enquiry (India): ' + f.company.value.trim().slice(0, 60),
        company: f.company.value.trim(), message: 'Dealer / partner enquiry\nCompany: ' + f.company.value.trim() + '\nCity, State: ' + f.city.value.trim() + '\nWhat we do: ' + f.about.value.trim()}),
      ok: 'Thank you. We reply by email within 1 business day.'}
  };
  document.querySelectorAll('[data-in-callback]').forEach(cb => {
    const c = CB[cb.dataset.inCallback] || CB.callback;
    const cap = window.LTZCaptcha ? window.LTZCaptcha(cb.querySelector('[data-captcha]')) : null, st = cb.querySelector('.in-cb-status');
    cb.addEventListener('submit', async e => {
      e.preventDefault();
      const f = cb.elements, bad = c.need.map(k => f[k]).filter(x => !x.value.trim() || !x.checkValidity() || (x.name === 'phone' && x.value.replace(/\D/g, '').length < 10));
      cb.querySelectorAll('.is-invalid').forEach(x => x.classList.remove('is-invalid'));
      if (bad.length) { bad.forEach(x => x.classList.add('is-invalid')); st.textContent = c.bad; bad[0].focus(); return; }
      const btn = cb.querySelector('button'); btn.disabled = true; st.textContent = 'Sending…';
      const r = await (window.LTZSendInquiry || (async () => ({ok: false})))(Object.assign({lang: 'en', email: f.email.value.trim(), bot: f.botcheck.checked, captcha: cap}, c.send(f)));
      btn.disabled = false;
      st.innerHTML = r.ok ? c.ok : 'Could not send. Please message us on <a href="https://wa.me/821042719995">WhatsApp</a>.';
      if (r.ok) cb.reset();
    });
  });
  // Two ways in (2026-12-09): "Discuss a UV / IR system" or "Find a replacement lamp". Each shows its own fields.
  const LAMPS = ['mercury-uv-lamp', 'metal-halide-uv-lamp', 'gallium-uv-lamp', 'mir-lamps', 'nir-lamps'];
  const setNeed = need => {
    if (!form) return;
    const r = form.querySelector('input[name=need][value="' + need + '"]');
    if (r) r.checked = true;
    form.querySelectorAll('[data-need-group]').forEach(g => { g.hidden = g.dataset.needGroup !== need; });
    form.querySelectorAll('[data-label-' + need + ']').forEach(el => { el.textContent = el.getAttribute('data-label-' + need); });
  };
  const need = () => ((form && form.querySelector('input[name=need]:checked')) || {}).value || 'system';
  if (form) form.querySelectorAll('input[name=need]').forEach(r => r.addEventListener('change', () => setNeed(r.value)));

  // Links from cards and product pages: ?need=lamp|system|sample, ?product=key, ?name=Product name, ?model=Model.
  if (form) {
    const prod = params.get('product') || '', name = params.get('name') || '', model = params.get('model') || '';
    let n = params.get('need');
    if (prod === 'replacement-lamp') n = 'lamp';
    if (!n || n === 'sample') n = LAMPS.includes(prod) ? 'lamp' : 'system';
    const lst = readList();
    if (!params.get('need') && !prod && lst.length) n = lst.every(i => i.need === 'lamp') ? 'lamp' : 'system';
    setNeed(n);
    if (n === 'lamp') {
      const lamp = $('#in-lamp');
      if (prod) lamp.value = LAMPS.includes(prod) ? prod : 'other';
      if (prod && !LAMPS.includes(prod) && name && msg && !msg.value) msg.value = 'Product: ' + name + '\n';
    } else if (prod) {
      const sel = $('#in-product');
      if (!sel.querySelector('option[value="' + CSS.escape(prod) + '"]') && name) sel.add(new Option(name, prod));
      if (sel.querySelector('option[value="' + CSS.escape(prod) + '"]')) sel.value = prod;
    }
    if (model) $('#in-model').value = model;
    const qty = params.get('qty');
    if (qty && n === 'lamp' && $('#in-qty')) $('#in-qty').value = qty;
    else if (qty && +qty > 1 && msg && !msg.value) msg.value = 'Quantity: ' + qty + '\n';
    if (params.get('need') === 'sample' && msg && !msg.value) msg.value = 'Sample test request.\nMaterial / substrate:\nInk or coating:\n';
  }

  // Home "Which system fits your process?" (2026-12-17): fill the quote form and move to it.
  const f12 = $('[data-in-finder]');
  if (f12 && form) f12.addEventListener('submit', e => {
    e.preventDefault();
    const btn = f12.querySelector('button');
    if (btn.classList.contains('is-busy')) return;
    btn.classList.add('is-busy');   // short "reviewing" beat so the hand-off to the quote form is visible
    setTimeout(() => { btn.classList.remove('is-busy'); fill12(); }, REDUCED ? 0 : 650);
  });
  const pl = $('[data-photo-lamp]');
  if (pl && form) pl.addEventListener('click', e => { e.preventDefault(); setNeed('lamp'); $('#quote').scrollIntoView({behavior: REDUCED ? 'auto' : 'smooth'}); const fi = $('#in-files'); if (fi) setTimeout(() => fi.focus({preventScroll: true}), 450); });
  const fwa = $('[data-finder-wa]');
  if (f12 && fwa) { const upd = () => { const sz = f12.size.value.trim(); fwa.href = 'https://wa.me/821042719995?text=' + encodeURIComponent('Hi LICHTZEN, please suggest a system. Process: ' + f12.industry.value + '. Curing or drying: ' + f12.method.value + '.' + (sz ? ' Width and line speed: ' + sz + '.' : '')); }; f12.addEventListener('input', upd); f12.addEventListener('change', upd); upd(); }
  const fill12 = () => {
    setNeed('system');
    const ind = f12.industry.value, how = f12.method.value, size = f12.size.value.trim(), sel = $('#in-industry');
    if (sel) { sel.value = ind; const d = sel.closest('details'); if (d) d.open = true; }
    if (size && $('#in-size')) $('#in-size').value = size;
    const msg = $('#in-message');
    if (msg && !msg.value) msg.value = 'Process: ' + ind + '. Curing or drying: ' + how + '.' + (size ? ' Width and line speed: ' + size + '.' : '') + ' Please suggest a system.';
    $('#quote').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start'});
    const em = $('#in-email'); if (em) setTimeout(() => em.focus({preventScroll: true}), 400);
    if (!form.querySelector('.in-filled')) form.insertAdjacentHTML('afterbegin', '<p class="in-filled" role="status">✓ We added your process details. Add your email and send.</p>');
  };

  if (!form) return;
  const status = $('.in-status', form);
  const captcha = window.LTZCaptcha ? window.LTZCaptcha($('[data-captcha]', form)) : null;
  form.addEventListener('submit', e => {
    e.preventDefault();
    form.querySelectorAll('.is-invalid').forEach(el => el.classList.remove('is-invalid'));
    const email = $('#in-email'), consent = $('#in-consent');
    const v = id => (($('#' + id) || {}).value || '').trim();
    const lamp = need() === 'lamp';
    const files = [...($('#in-files').files || [])];
    const bad = [];
    if (!email.value.trim() || !email.checkValidity()) bad.push(email);
    // A system enquiry needs the process; a lamp enquiry needs at least one way to identify the lamp.
    const items = readList();
    if (!lamp && !msg.value.trim() && !items.length) bad.push(msg);
    if (lamp && !items.length && !v('in-model') && !v('in-lamp-len') && !files.length && !msg.value.trim()) bad.push($('#in-model'));
    if (!consent.checked) bad.push(consent);
    if (bad.length) {
      bad.forEach(el => el.classList.add('is-invalid'));
      status.textContent = lamp && bad.includes($('#in-model')) ? 'Give the lamp model, its lengths or a nameplate photo.' : 'Please check the fields marked in red.';
      bad[0].focus(); return;
    }
    if (files.length && window.LTZCheckFiles && !window.LTZCheckFiles(files)) { status.textContent = 'Up to 5 files, 10 MB each; programs cannot be attached.'; return; }
    const prodSel = $('#in-product'), lampSel = $('#in-lamp');
    const text = s => s.options[s.selectedIndex] ? s.options[s.selectedIndex].text : '';
    const pick = id => { const el = $('#' + id); return el && el.selectedIndex > 0 ? text(el) : (el && el.value && el.value !== 'Select' ? el.value : '-'); };
    const lines = lamp
      ? ['Enquiry: replacement lamp', 'Lamp type: ' + (lampSel.value ? text(lampSel) : '-'), 'Model / nameplate: ' + (v('in-model') || '-'),
        'Quantity: ' + (v('in-qty') || '-'), 'Needed by: ' + (v('in-needby') || '-'), 'Why: ' + pick('in-reason'),
        'Arc or heated length / overall length: ' + (v('in-lamp-len') || '-'), 'Power and voltage: ' + (v('in-lamp-power') || '-'),
        'Tube diameter: ' + (v('in-lamp-dia') || '-'), 'End cap or lead: ' + (v('in-lamp-cap') || '-'), 'Reflector: ' + pick('in-lamp-refl'),
        'Previous LICHTZEN order: ' + (v('in-prev') || '-'), 'City, State: ' + (v('in-city') || '-'), 'Found us via: ' + pick('in-source'), '', v('in-message')]
      : ['Enquiry: UV / IR system', 'Model: ' + (v('in-model') || '-'), 'Industry: ' + (v('in-industry') || '-'), 'Width / line speed: ' + (v('in-size') || '-'),
        'Site power supply: ' + v('in-power'), 'Press or machine: ' + (v('in-machine') || '-'), 'Project stage: ' + pick('in-stage'),
        'Target installation: ' + (v('in-when') || '-'), 'City, State: ' + (v('in-city') || '-'), 'Found us via: ' + pick('in-source'), '', v('in-message')];
    if (items.length) lines.unshift('Quote list:', ...items.map((i, n) => (n + 1) + '. ' + itemName(i) + (i.arc ? ', arc ' + i.arc + ' mm (' + inch(i.arc) + ')' : '') + (i.dia ? ', tube Ø ' + i.dia + ' mm' : '') + ' × ' + i.qty + (i.q ? ' (searched: ' + i.q + ')' : '')), '');
    const topic = items.length ? 'Quote list: ' + items.length + ' item' + (items.length > 1 ? 's' : '') + ' (' + items.map(itemName).join(', ').slice(0, 80) + ')' : lamp ? 'Replacement lamp' + (v('in-model') ? ': ' + v('in-model') : (lampSel.value ? ': ' + text(lampSel) : ''))
      : (prodSel.value ? text(prodSel) : 'India enquiry') + (v('in-model') ? ' (' + v('in-model') + ')' : '');
    // Receipt number: the same content sent again (a retry) keeps the same number, so staff can spot a duplicate.
    const fp = v('in-email') + '|' + lines.join('|');
    let ref = '';
    try { const o = JSON.parse(sessionStorage.getItem('ltzRef') || '{}'); if (o.fp === fp) ref = o.ref; } catch (_) {}
    if (!ref) {
      const d = new Date(), p2 = n => String(n).padStart(2, '0');
      ref = 'LTZ-' + String(d.getFullYear()).slice(2) + p2(d.getMonth() + 1) + p2(d.getDate()) + '-' + Math.random().toString(36).slice(2, 6).toUpperCase();
      try { sessionStorage.setItem('ltzRef', JSON.stringify({fp, ref})); } catch (_) {}
    }
    lines.unshift('Receipt no.: ' + ref);
    const btn = $('button[type=submit]', form);
    btn.disabled = true; status.textContent = 'Sending…';
    (window.LTZSendInquiry || (async () => ({ok: false, test: true})))({
      source: 'India page (/en/)', category: lamp ? 'lamp' : 'system', topic: '[' + ref + '] ' + topic,
      message: lines.join('\n'), email: v('in-email'), company: v('in-company'), phone: v('in-phone'),
      product: lamp ? (lampSel.value || 'replacement-lamp') : prodSel.value, files, captcha, lang: 'en', bot: form.botcheck.checked,
    }).then(r => {
      btn.disabled = false;
      if (!r.ok && !r.test) { status.textContent = 'Could not send. Please email itl@lichtzen.com or call +82-70-4088-6117.' + (r.error ? ' (code: ' + r.error + ')' : ''); return; }
      status.textContent = '';
      if (items.length) saveList([]);
      [...form.children].forEach(el => { if (!el.classList.contains('in-done')) el.style.display = 'none'; });
      const done = $('.in-done', form); done.hidden = false;
      const rn = $('[data-ref]', done); if (rn) rn.textContent = ref;
      try { sessionStorage.removeItem('ltzRef'); } catch (_) {} done.setAttribute('tabindex', '-1'); done.focus();
    });
  });
})();
