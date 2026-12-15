// India-targeted English pages (/en/, /en/label-printing/): process finder and the quote form (system or replacement lamp, 2026-12-09). Sends through window.LTZSendInquiry (inquiry.js).
(() => {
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
          '<li><span>' + esc(itemName(i)) + '</span><span class="in-step"><button aria-label="Fewer" data-qd="' + k + '" type="button">−</button><b>' + esc(i.qty) + '</b>'
          + '<button aria-label="More" data-qu="' + k + '" type="button">+</button></span><button aria-label="Remove ' + esc(itemName(i)) + '" class="in-cart-x" data-qx="' + k + '" type="button">×</button></li>').join('')
        + '</ul><a class="in-btn in-btn-block in-cart-go" href="' + sendHref() + '">Request quote (' + l.length + (l.length === 1 ? ' item' : ' items') + ')</a>'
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
      '<li><span>' + esc(itemName(i)) + '</span><label>Qty <input data-qi="' + n + '" inputmode="numeric" min="1" type="number" value="' + esc(i.qty) + '"/></label>'
      + '<button aria-label="Remove ' + esc(itemName(i)) + '" data-qx="' + n + '" type="button">Remove</button></li>').join('')
      + '</ul><p>Add more from any product page. Delivery city and dates are asked once, below.</p>';
  }
  document.addEventListener('submit', e => {
    const f = e.target.closest && e.target.closest('.in-modelq-form');
    if (f) { e.preventDefault(); addFrom(f.querySelector('[data-add-quote]')); }
  });
  document.addEventListener('click', e => {
    const add = e.target.closest && e.target.closest('[data-add-quote]');
    if (add && add.type === 'submit') return;
    if (add) { e.preventDefault(); addFrom(add); return; }
  });
  function addItem(it, el) {
    const l = readList();
    const same = l.find(i => i.key === it.key && i.model === it.model);
    if (same) same.qty = (parseInt(same.qty, 10) || 0) + it.qty;
    else l.push(it);
    saveList(l);
    const label = itemName(it) + ' × ' + it.qty;
    if (el) {
      const t = el.dataset.label || (el.dataset.label = el.textContent); el.textContent = 'Added ✓'; setTimeout(() => { el.textContent = t; }, 1600);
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
    const qin = host.querySelector('input[name=qty]');
    const qty = Math.max(1, parseInt(qin && qin.value, 10) || 1);
    const label = addItem({key: meta.dataset.qkey, name: meta.dataset.qname, need: meta.dataset.qneed, model, qty}, add);
    const msgEl = (add.closest('form') || meta).querySelector('.in-added');
    if (msgEl) msgEl.textContent = 'Added: ' + label + '. Open the cart icon at the top to send your request.';
  }
  document.addEventListener('click', e => {
    const rm = e.target.closest && e.target.closest('[data-qx]');
    if (rm) { const l = readList(); l.splice(+rm.dataset.qx, 1); saveList(l); }
    const st = e.target.closest && e.target.closest('[data-qu],[data-qd]');
    if (st) { const l = readList(), k = +(st.dataset.qu || st.dataset.qd), it = l[k];
      if (it) { it.qty = Math.max(1, (parseInt(it.qty, 10) || 1) + (st.dataset.qu ? 1 : -1)); saveList(l); } }
    if (e.target.closest && e.target.closest('.in-cart-go') && panel) openCart(false);
  });
  document.addEventListener('change', e => {
    const q = e.target.closest && e.target.closest('[data-qi]');
    if (q) { const l = readList(); if (l[+q.dataset.qi]) { l[+q.dataset.qi].qty = Math.max(1, parseInt(q.value, 10) || 1); saveList(l); } }
  });
  renderBar(); renderList();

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
