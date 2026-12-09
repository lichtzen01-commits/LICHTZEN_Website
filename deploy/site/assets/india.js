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
  let bar = null;
  function renderBar() {
    const l = readList();
    if (!l.length || document.querySelector('[data-qlist]')) { if (bar) bar.hidden = true; return; }
    if (!bar) {
      bar = document.createElement('a'); bar.className = 'in-qbar'; bar.href = '/en/?list=1#quote';
      document.body.appendChild(bar);
    }
    const n = l.length;
    bar.hidden = false;
    bar.textContent = 'Quote list (' + n + ') · Send →';
  }
  function renderList() {
    const box = document.querySelector('[data-qlist]');
    if (!box) return;
    const l = readList();
    box.hidden = !l.length;
    if (!l.length) { box.innerHTML = ''; return; }
    box.innerHTML = '<strong>Your quote list</strong><ul>' + l.map((i, n) =>
      '<li><span>' + esc(itemName(i)) + '</span><label>Qty <input data-qi="' + n + '" inputmode="numeric" min="1" type="number" value="' + esc(i.qty) + '"/></label>'
      + '<button aria-label="Remove ' + esc(itemName(i)) + '" data-qx="' + n + '" type="button">Remove</button></li>').join('')
      + '</ul><p>Add more from any product page. Delivery city and dates are asked once, below.</p>';
  }
  document.addEventListener('click', e => {
    const add = e.target.closest && e.target.closest('[data-add-quote]');
    if (add) {
      const meta = add.closest('[data-qkey]'), host = add.closest('[data-qmodel]') || meta;
      if (!meta) return;
      const sel = host.querySelector('select[name=model]');
      const model = host.dataset.qmodel || (sel ? sel.value : '');
      const qin = host.querySelector('input[name=qty]');
      const qty = Math.max(1, parseInt(qin && qin.value, 10) || 1);
      const l = readList();
      const same = l.find(i => i.key === meta.dataset.qkey && i.model === model);
      if (same) same.qty = (parseInt(same.qty, 10) || 0) + qty;
      else l.push({key: meta.dataset.qkey, name: meta.dataset.qname, need: meta.dataset.qneed, model, qty});
      saveList(l);
      const msgEl = (add.closest('form') || meta).querySelector('.in-added') || document.querySelector('.in-modelq .in-added');
      if (msgEl) msgEl.textContent = 'Added: ' + itemName({name: meta.dataset.qname, model}) + ' × ' + qty + '. Open your quote list at the bottom of the screen.';
      add.textContent = 'Added ✓'; setTimeout(() => { add.textContent = 'Add to quote list'; }, 1600);
      return;
    }
    const rm = e.target.closest && e.target.closest('[data-qx]');
    if (rm) { const l = readList(); l.splice(+rm.dataset.qx, 1); saveList(l); }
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
    if (items.length) lines.unshift('Quote list:', ...items.map((i, n) => (n + 1) + '. ' + itemName(i) + ' × ' + i.qty), '');
    const topic = items.length ? 'Quote list: ' + items.length + ' item' + (items.length > 1 ? 's' : '') + ' (' + items.map(itemName).join(', ').slice(0, 80) + ')' : lamp ? 'Replacement lamp' + (v('in-model') ? ': ' + v('in-model') : (lampSel.value ? ': ' + text(lampSel) : ''))
      : (prodSel.value ? text(prodSel) : 'India enquiry') + (v('in-model') ? ' (' + v('in-model') + ')' : '');
    const btn = $('button[type=submit]', form);
    btn.disabled = true; status.textContent = 'Sending…';
    (window.LTZSendInquiry || (async () => ({ok: false, test: true})))({
      source: 'India page (/en/)', category: lamp ? 'lamp' : 'system', topic,
      message: lines.join('\n'), email: v('in-email'), company: v('in-company'), phone: v('in-phone'),
      product: lamp ? (lampSel.value || 'replacement-lamp') : prodSel.value, files, captcha, lang: 'en', bot: form.botcheck.checked,
    }).then(r => {
      btn.disabled = false;
      if (!r.ok && !r.test) { status.textContent = 'Could not send. Please email itl@lichtzen.com or call +82-70-4088-6117.' + (r.error ? ' (code: ' + r.error + ')' : ''); return; }
      status.textContent = '';
      if (items.length) saveList([]);
      [...form.children].forEach(el => { if (!el.classList.contains('in-done')) el.style.display = 'none'; });
      const done = $('.in-done', form); done.hidden = false; done.setAttribute('tabindex', '-1'); done.focus();
    });
  });
})();
