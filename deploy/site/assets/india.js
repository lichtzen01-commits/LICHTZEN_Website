// India-targeted English pages (/en/, /en/label-printing/): process finder and the quote form (system or replacement lamp, 2026-12-09). Sends through window.LTZSendInquiry (inquiry.js).
// ₹ per lamp for an arc length from [[arc from mm, ₹], ...] bands; 0 = no price (tested in scripts/test_india_prices.js).
const bandPrice = (b, arc) => { const a = parseInt(arc, 10); if (!b || !b.length || !(a > 0)) return 0; let p = b[0][1]; b.forEach(([mm, v]) => { if (a >= mm) p = v; }); return p; };
// The public price covers small orders only (max lamps of one kind per line); larger orders get a volume quote by email.
const linePrice = (b, arc, qty, max) => (max && qty > max ? 0 : bandPrice(b, arc));
if (typeof module !== 'undefined') module.exports = {bandPrice, linePrice};
(() => {
  if (typeof document === 'undefined') return;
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
  const arcField = (i, k) => famOf(i) && PR ? '<label class="in-arc">Arc length <input data-qa="' + k + '" inputmode="numeric" max="3000" min="1" placeholder="mm" type="number" value="' + esc(i.arc || '') + '"/> mm</label>'
    + '<b class="in-lp">' + lp(i) + '</b>' : '';
  const totalBox = (l, inPI) => {
    const priced = l.filter(unit), sum = priced.reduce((t, i) => t + unit(i) * i.qty, 0);
    if (!l.some(famOf) || !PR) return '';
    return '<div class="in-qtotal">' + (sum ? '<span>Lamps total <b>' + rs(sum) + ' + GST</b></span>' : '<span>Enter each lamp\'s arc length to see the price.</span>')
      + (l.some(bulk) ? '<span>' + BULK() + '</span>' : '') + (inPI ? '' : '<button class="in-btn in-btn-sm" data-pi="" type="button">Get PI</button>')
      + '<small>India promotional price, door to door (DAP)' + (inPI ? '' : ', lamps to India in ' + esc(PR.delivery)) + '.</small></div>';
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
        + '<p>You get an exact price for each item. An engineer replies within 1 business day.</p>'
        + '<p class="in-cart-perk"><b>Orders over ₹1 lakh:</b> certificate of origin included, 0% import duty (India–Korea CEPA). <b>Over ₹5 lakh:</b> wooden crate packing free. <b>Over ₹10 lakh:</b> free on-site inspection in India and top-priority production. <b>Paid in advance:</b> 1% / 2% / 3% off over ₹1 / 5 / 10 lakh.</p>'
      : '<strong class="in-cart-title">Quote list</strong><p>Your list is empty. Press <b>Get Best Price</b> on any product to add it.</p>';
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
  document.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-pi]');
    if (b && b.textContent !== 'Added ✓') { e.preventDefault(); e.stopPropagation(); if (panel) openCart(false); openPI(); }
  }, true);
  document.addEventListener('submit', e => {
    const f = e.target.closest && e.target.closest('.in-modelq-form');
    if (f) { e.preventDefault(); const b = f.querySelector('[data-add-quote]'); if (b) addFrom(b); else openPI(); }
  });
  document.addEventListener('click', e => {
    const add = e.target.closest && e.target.closest('[data-add-quote]');
    if (add && add.type === 'submit') return;
    if (add) { e.preventDefault(); addFrom(add); return; }
  });
  const arcOf = m => { const x = /^[A-Z]{1,4}-(\d{2,4})\b/.exec(m || ''); return x ? +x[1] : ''; };   // LH-1000 = arc 1000 mm
  function showPrice(it, el) {   // after Get Best Price on a lamp: the price right away, and the button becomes Get PI
    const host = el.closest('form') || el.closest('.in-mcard') || el.closest('.in-card-body') || el.closest('[data-id]') || el.parentElement;
    let m = host.querySelector('.in-added');
    if (!m) { m = document.createElement('p'); m.className = 'in-added'; m.setAttribute('aria-live', 'polite'); const at = el.parentElement; if (at.tagName === 'TD') at.appendChild(m); else at.after(m); }
    const u = unit(it), from = PR[famOf(it)][0][1];
    m.innerHTML = bulk(it) ? '<b class="in-price-tag">Volume quote</b> ' + BULK() + ' Press <b>Get PI</b> for up to ' + PR.max_qty + ' lamps, or send the quote list.'
      : u ? '<b class="in-price-tag">' + rs(u) + ' + GST</b> per lamp × ' + esc(it.qty) + ' = <b>' + rs(u * it.qty) + '</b> · India promotional price, door to door. Press <b>Get PI</b> for your proforma invoice.'
      : '<b class="in-price-tag">From ' + rs(from) + ' + GST</b> per lamp, by arc length. Press <b>Get PI</b>, enter the arc length and get your proforma invoice.';
    el.removeAttribute('data-add-quote'); el.removeAttribute('data-lf-add'); el.setAttribute('data-pi', ''); el.type = 'button';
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
      const t = pi ? 'Get PI' : el.dataset.label || (el.dataset.label = el.textContent); el.textContent = 'Added ✓'; setTimeout(() => { el.textContent = t; }, 1200);
      if (pi) showPrice(it, el);
      fly(el, label);
    }
    return label;
  }
  window.LTZQuote = {add: addItem};   // used by the lamp finder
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
      const b = x.closest('label').nextElementSibling; if (b && b.classList.contains('in-lp')) b.innerHTML = lp(it);
    });
    document.querySelectorAll('.in-qtotal').forEach(t => { t.outerHTML = totalBox(l, !!t.closest('.in-pi')); });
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

  // Proforma invoice (2026-12-16): buyer details -> a copy goes to LICHTZEN (same channel and bot check as the quote form),
  // the reply carries the bank details (kept in the Apps Script settings, never in this public code) -> PI PDF made here (jsPDF, self-hosted).
  const DISPATCH_DAYS = 10;   // dispatch from Korea, counted from the moment the buyer gets the PI (set by sales 2026-12-16)
  let dlg = null, piCaptcha = null;
  const BUYER = 'ltzPIBuyer';
  const FIELDS = [['company', 'Company name', 'organization', 1], ['person', 'Contact person', 'name', 1], ['email', 'Email', 'email', 1],
    ['phone', 'Phone / WhatsApp', 'tel', 1], ['address', 'Delivery address (factory)', 'street-address', 1], ['city', 'City', 'address-level2', 1],
    ['state', 'State', 'address-level1', 1], ['pin', 'PIN code', 'postal-code', 1], ['gstin', 'GSTIN (optional)', 'off', 0]];
  const day = x => x.getDate() + ' ' + x.toLocaleString('en-GB', {month: 'short'}) + ' ' + x.getFullYear();
  function openPI() {
    if (!PR) return;
    if (!dlg) {
      dlg = document.createElement('dialog'); dlg.className = 'in-pi'; dlg.setAttribute('aria-labelledby', 'in-pi-h');
      document.body.appendChild(dlg);
      dlg.addEventListener('click', e => { if (e.target === dlg || e.target.closest('[data-pi-close]')) dlg.close(); });
      dlg.addEventListener('submit', e => { e.preventDefault(); makePI(); });
    }
    let saved = {}; try { saved = JSON.parse(localStorage.getItem(BUYER) || '{}'); } catch (_) {}
    const pre = k => saved[k] || ((document.getElementById('in-' + k) || {}).value || '');
    const l = readList(), lamps = l.map((i, k) => [i, k]).filter(([i]) => famOf(i)), other = l.length - lamps.length;
    const ship = new Date(Date.now() + DISPATCH_DAYS * 864e5);
    dlg.innerHTML = '<form novalidate=""><button aria-label="Close" class="in-pi-x" data-pi-close="" type="button">×</button>'
      + '<h2 id="in-pi-h">Get your proforma invoice (PI)</h2>'
      + '<p class="in-pi-lead">Get the PI today and your lamps are <b>dispatched from Korea on ' + day(ship) + '</b>, door to door to your factory in India (DAP). LICHTZEN bank details are on the PI.</p>'
      + (lamps.length ? '<ul class="in-pi-lines">' + lamps.map(([i, k]) => '<li><span>' + esc(itemName(i)) + ' × ' + esc(i.qty) + arcField(i, k) + '</span></li>').join('') + '</ul>' + totalBox(l, true)
        : '<p>Add a UV lamp first: press Get Best Price on a lamp.</p>')
      + (other ? '<p class="in-pi-note">' + other + ' other item(s) in your list (systems, parts) are quoted separately by an engineer.</p>' : '')
      + '<div class="in-pi-grid">' + FIELDS.map(([k, t, ac, req]) => '<label' + (k === 'address' ? ' class="in-pi-wide"' : '') + '><span>' + t + (req ? ' *' : '') + '</span><input autocomplete="' + ac + '" name="' + k + '"'
        + (k === 'email' ? ' type="email"' : k === 'phone' ? ' type="tel"' : k === 'pin' ? ' inputmode="numeric" maxlength="6"' : k === 'gstin' ? ' maxlength="15"' : ' type="text"') + (req ? ' required=""' : '') + ' value="' + esc(pre(k)) + '"/></label>').join('') + '</div>'
      + '<p class="in-pi-note">Valid for delivery addresses in India. Import duty and IGST (GST) are paid on arrival.</p>'
      + '<div class="in-pi-captcha" data-captcha=""></div><p aria-live="polite" class="in-pi-status"></p>'
      + '<div class="in-pi-act"><button class="in-btn" type="submit"' + (lamps.length ? '' : ' disabled=""') + '>Download PI (PDF)</button><button class="in-btn in-btn-line" data-pi-close="" type="button">Cancel</button></div></form>';
    piCaptcha = window.LTZCaptcha ? window.LTZCaptcha(dlg.querySelector('[data-captcha]')) : null;
    dlg.showModal();
    const first = dlg.querySelector('[data-qa]:placeholder-shown') || dlg.querySelector('input:invalid') || dlg.querySelector('input');
    if (first) first.focus();
  }
  // Instant price strip on the home page: type, arc length, quantity -> price and dispatch date; Get PI puts it in the list and opens the PI.
  const calc = document.querySelector('[data-in-calc]');
  if (calc) {
    const NAMES = {'mercury-uv-lamp': 'Mercury (Hg) UV lamp', 'metal-halide-uv-lamp': 'Metal halide (Fe) UV lamp', 'gallium-uv-lamp': 'Gallium (Ga) UV lamp'};
    const out = calc.querySelector('output'), val = () => ({key: calc.key.value, arc: Math.min(3000, parseInt(calc.arc.value, 10) || 0), qty: Math.max(1, parseInt(calc.qty.value, 10) || 1)});
    const show = () => {
      if (!PR) return;
      const v = val(), u = unit(v);
      calc.querySelector('button[type=submit]').textContent = bulk(v) ? 'Get volume quote' : 'Get PI';
      out.innerHTML = bulk(v) ? '<small>' + BULK() + '</small>' : u ? '<b>' + rs(u * v.qty) + '</b> <small>' + rs(u) + ' × ' + v.qty + ' + GST</small><span>Dispatch from Korea on <b>' + day(new Date(Date.now() + DISPATCH_DAYS * 864e5)) + '</b></span>'
        : '<small>Enter the arc (lighted) length in mm.</small>';
    };
    calc.addEventListener('input', show); prices.then(show);
    calc.addEventListener('submit', e => {
      e.preventDefault(); const v = val();
      if (bulk(v)) { location.href = '/en/?need=lamp&qty=' + v.qty + '#quote'; return; }
      if (!unit(v)) { calc.arc.focus(); return; }
      addItem({key: v.key, name: NAMES[v.key], need: 'lamp', model: '', qty: v.qty, arc: v.arc});
      openPI();
    });
  }
  const loadPdf = () => window.jspdf ? Promise.resolve(window.jspdf) : new Promise((ok, no) => {
    const sc = document.createElement('script'); sc.src = '/assets/vendor/jspdf-2.5.1.umd.min.js';
    sc.onload = () => ok(window.jspdf); sc.onerror = no; document.head.appendChild(sc);
  });
  const latin = t => String(t).replace(/[–—]/g, '-').replace(/₹/g, 'INR ').replace(/[^\x20-\x7e\n]/g, '');   // built-in PDF fonts are Latin-1
  const inr = n => 'INR ' + n.toLocaleString('en-IN');
  async function makePI() {
    const f = dlg.querySelector('form'), st = dlg.querySelector('.in-pi-status'), btn = f.querySelector('button[type=submit]');
    const b = {}; FIELDS.forEach(([k]) => { b[k] = f.elements[k].value.trim(); });
    const l = readList(), lamps = l.filter(famOf);
    f.querySelectorAll('.is-invalid').forEach(x => x.classList.remove('is-invalid'));
    const bad = FIELDS.filter(([k, , , req]) => req && !b[k]).map(([k]) => f.elements[k]);
    if (b.email && !f.elements.email.checkValidity()) bad.push(f.elements.email);
    if (b.pin && !/^\d{6}$/.test(b.pin)) bad.push(f.elements.pin);
    if (b.gstin && !/^\d{2}[A-Z0-9]{13}$/i.test(b.gstin)) bad.push(f.elements.gstin);
    dlg.querySelectorAll('[data-qa]').forEach(x => { if (!(parseInt(x.value, 10) > 0)) bad.unshift(x); });
    if (lamps.some(bulk)) { st.textContent = BULK() + ' Reduce the quantity to ' + PR.max_qty + ' per lamp for an instant PI, or send the quote request.'; return; }
    if (bad.length) { bad.forEach(x => x.classList.add('is-invalid')); st.textContent = 'Please check the fields marked in red (PIN code: 6 digits; arc length in mm).'; bad[0].focus(); return; }
    try { localStorage.setItem(BUYER, JSON.stringify(b)); } catch (_) {}
    btn.disabled = true; st.textContent = 'Preparing your PI…';
    const now = new Date(), p2 = n => String(n).padStart(2, '0');
    const no = 'LTZ-PI-' + String(now.getFullYear()).slice(2) + p2(now.getMonth() + 1) + p2(now.getDate()) + '-' + Math.random().toString(36).slice(2, 6).toUpperCase();
    const ship = new Date(now.getTime() + DISPATCH_DAYS * 864e5), until = new Date(now.getTime() + (PR.valid_days || 30) * 864e5);
    const sum = lamps.reduce((t, i) => t + unit(i) * i.qty, 0);
    const rows = lamps.map((i, n) => (n + 1) + '. ' + itemName(i) + ' | arc ' + i.arc + ' mm | qty ' + i.qty + ' | ' + inr(unit(i)) + ' | ' + inr(unit(i) * i.qty));
    const msgText = ['Proforma invoice issued online: ' + no, 'Dispatch from Korea: ' + day(ship) + ' (' + DISPATCH_DAYS + ' days from issue)', 'Valid until: ' + day(until), '',
      ...rows, 'Total (excl. GST): ' + inr(sum), '', 'Buyer: ' + b.company + ' / ' + b.person, 'Address: ' + [b.address, b.city, b.state, b.pin, 'India'].join(', '),
      'GSTIN: ' + (b.gstin || '-'), 'Phone / WhatsApp: ' + b.phone].join('\n');
    // A copy to LICHTZEN first: its reply carries the bank details. If it fails, the PI still downloads and says how to get them.
    let bank = '';
    try {
      const r = await Promise.race([new Promise(ok => setTimeout(() => ok(null), 20000)), (window.LTZSendInquiry || (async () => ({ok: false})))({source: 'PI download (/en/)', category: 'lamp', kind: 'pi', topic: '[' + no + '] PI ' + inr(sum) + ' · ' + b.company,
        message: msgText, email: b.email, company: b.company, person: b.person, phone: b.phone, product: lamps.map(itemName).join(', ').slice(0, 200), captcha: piCaptcha, lang: 'en'})]);
      bank = (r && r.ok && r.bank) || '';
    } catch (_) {}
    try {
      const lib = await loadPdf();
      const doc = new lib.jsPDF({unit: 'mm', format: 'a4'}), W = 210, M = 16;
      doc.setFont('helvetica', 'bold'); doc.setFontSize(17); doc.text('LICHTZEN Co., Ltd.', M, 20);
      doc.setFontSize(16); doc.text('PROFORMA INVOICE', W - M, 20, {align: 'right'});
      doc.setFont('helvetica', 'normal'); doc.setFontSize(8.5); doc.setTextColor(90);
      doc.text(['2 Gugunpo 3-gil, Gunpo-si, Gyeonggi-do 15842, Republic of Korea', 'www.lichtzen.com  |  WhatsApp +82 10-4271-9995'], M, 26);
      doc.setTextColor(0); doc.setFontSize(9);
      doc.text(['PI no.  ' + no, 'Date  ' + day(now), 'Valid until  ' + day(until)], W - M, 26, {align: 'right'});
      doc.setDrawColor(200); doc.line(M, 40, W - M, 40);
      doc.setFont('helvetica', 'bold'); doc.text('Buyer / consignee', M, 46); doc.text('Shipment', 118, 46); doc.setFont('helvetica', 'normal');
      const buyer = [b.company, 'Attn: ' + b.person, ...doc.splitTextToSize(latin(b.address), 92), [b.city, b.state, b.pin].join(', ') + ', India', b.gstin ? 'GSTIN: ' + b.gstin.toUpperCase() : '', b.email + '  |  ' + b.phone].filter(Boolean).map(latin);
      doc.text(buyer, M, 51);
      doc.text(['Dispatch from Korea: ' + day(ship), 'Incoterm: DAP, buyer\'s address above', 'Door to door to your factory in India', 'Currency: INR'], 118, 51);
      const cols = [M, M + 8, M + 96, M + 118, M + 132, W - M];
      let y = 56 + buyer.length * 4.2 + 6;
      doc.setFillColor(23, 32, 30); doc.rect(M, y - 5, W - 2 * M, 8, 'F'); doc.setTextColor(255); doc.setFont('helvetica', 'bold');
      doc.text('No', cols[0] + 1, y); doc.text('Description', cols[1], y); doc.text('Arc (mm)', cols[2], y); doc.text('Qty', cols[3], y);
      doc.text('Unit price', cols[4] + 22, y, {align: 'right'}); doc.text('Amount', cols[5] - 1, y, {align: 'right'});
      doc.setTextColor(0); doc.setFont('helvetica', 'normal'); y += 9;
      lamps.forEach((i, n) => {
        const u = unit(i), desc = doc.splitTextToSize(latin(itemName(i)), cols[2] - cols[1] - 3);
        doc.text(String(n + 1), cols[0] + 1, y); doc.text(desc, cols[1], y); doc.text(String(i.arc), cols[2], y); doc.text(String(i.qty), cols[3], y);
        doc.text(inr(u), cols[4] + 22, y, {align: 'right'}); doc.text(inr(u * i.qty), cols[5] - 1, y, {align: 'right'});
        y += desc.length * 4.2 + 3; doc.setDrawColor(225); doc.line(M, y - 4, W - M, y - 4);
        if (y > 230) { doc.addPage(); y = 24; }
      });
      doc.setFont('helvetica', 'bold'); doc.setFontSize(11);
      doc.text('Total payable to LICHTZEN (excl. GST)', cols[4] + 22 - 26, y + 2, {align: 'right'}); doc.text(inr(sum), cols[5] - 1, y + 2, {align: 'right'});
      doc.setFontSize(9); y += 12;
      doc.text('Bank details for payment (T/T)', M, y); doc.setFont('helvetica', 'normal');
      const bankLines = bank ? latin(bank).split('\n') : ['Sent to you by LICHTZEN on email or WhatsApp within 1 business day.', 'Please pay only to the bank account LICHTZEN confirms to you directly.'];
      doc.text(bankLines, M, y + 5); y += bankLines.length * 4.2 + 10;
      doc.setFont('helvetica', 'bold'); doc.text('Terms', M, y); doc.setFont('helvetica', 'normal');
      ['India promotional price, per lamp, priced by arc (lighted) length. Valid only for delivery addresses in India.',
        'Dispatch from Korea on ' + day(ship) + ', ' + DISPATCH_DAYS + ' days from the date of this PI, door to door to the address above (DAP).',
        'Import duty and IGST (GST) are not included and are paid by the buyer on arrival.',
        'Please put the PI number in your payment reference. LICHTZEN checks the lamp specification (power, tube diameter, end caps) with you before dispatch.'
      ].forEach(t => { const w = doc.splitTextToSize('- ' + t, W - 2 * M); doc.text(w, M, y + 5); y += w.length * 4.2 + 1; });
      doc.setTextColor(90); doc.setFontSize(8);
      doc.text('Issued online at www.lichtzen.com/en/. Questions: WhatsApp +82 10-4271-9995.', M, 287);
      doc.save('LICHTZEN-PI-' + no + '.pdf');
      st.innerHTML = 'PI <b>' + no + '</b> downloaded.' + (bank ? ' LICHTZEN has a copy and will contact you to confirm.' : ' Please send it to us on <a href="https://wa.me/821042719995?text=' + encodeURIComponent('Hi LICHTZEN, my PI is ' + no) + '" rel="noopener" target="_blank">WhatsApp</a> for the bank details.');
    } catch (_) { st.textContent = 'Could not make the PDF. Please send your request with the quote form or on WhatsApp.'; }
    btn.disabled = false;
  }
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

  // Finder: highlight the matching systems and carry the answers into the quote form.
  const finder = $('[data-in-finder]');
  if (finder) finder.addEventListener('submit', e => {
    e.preventDefault();
    const ind = finder.ind.value, size = finder.size.value.trim();
    document.querySelectorAll('.in-card[data-ind]').forEach(c => {
      const hit = c.dataset.ind.split(' ').includes(ind);
      c.classList.toggle('is-match', hit); c.classList.toggle('is-dim', !hit);
    });
    const names = {label: 'Label & package printing', film: 'Film & coating', pcb: 'PCB & electronics', bonding: 'Bonding & display', drying: 'IR heating & drying'};
    const sel = $('#in-industry');
    if (sel && names[ind]) sel.value = names[ind];
    if (size && $('#in-size')) $('#in-size').value = size;
    $('#systems').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start'});
  });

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
    if (items.length) lines.unshift('Quote list:', ...items.map((i, n) => (n + 1) + '. ' + itemName(i) + ' × ' + i.qty + (i.q ? ' (searched: ' + i.q + ')' : '')), '');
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
