// India landing pages (/in/): process finder and the quote form. Sends through window.LTZSendInquiry (inquiry.js).
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const form = $('[data-in-quote]');
  const msg = $('#in-message');
  const params = new URLSearchParams(location.search);
  // These pages are the picker's India item: show its flag and name as the current language.
  const inFlag = $('[data-language-code="in"] img');
  document.querySelectorAll('[data-language-name]').forEach(el => { el.textContent = 'English (India)'; });
  if (inFlag) document.querySelectorAll('[data-language-flag]').forEach(el => { el.src = inFlag.src; });

  // ?product=key or ?need=sample (links from cards and the label printing page) prefill the form.
  if (form) {
    const prod = params.get('product');
    if (prod && $('#in-product option[value="' + CSS.escape(prod) + '"]')) $('#in-product').value = prod;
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
    const bad = [];
    if (!email.value.trim() || !email.checkValidity()) bad.push(email);
    if (!msg.value.trim()) bad.push(msg);
    if (!consent.checked) bad.push(consent);
    if (bad.length) { bad.forEach(el => el.classList.add('is-invalid')); status.textContent = 'Please check the fields marked in red.'; bad[0].focus(); return; }
    const files = [...($('#in-files').files || [])];
    if (files.length && window.LTZCheckFiles && !window.LTZCheckFiles(files)) { status.textContent = 'Up to 5 files, 10 MB each; programs cannot be attached.'; return; }
    const v = id => ($('#' + id) || {}).value || '';
    const prodSel = $('#in-product');
    const lines = [v('in-message'), '', 'Industry: ' + (v('in-industry') || '-'), 'Width / line speed: ' + (v('in-size') || '-'),
      'Site power supply: ' + v('in-power'), 'City, State: ' + (v('in-city') || '-')];
    const btn = $('button[type=submit]', form);
    btn.disabled = true; status.textContent = 'Sending…';
    (window.LTZSendInquiry || (async () => ({ok: false, test: true})))({
      source: 'India page (/in/)', category: 'system', topic: prodSel.value ? prodSel.options[prodSel.selectedIndex].text : 'India enquiry',
      message: lines.join('\n'), email: v('in-email'), company: v('in-company'), phone: v('in-phone'),
      product: prodSel.value, files, captcha, lang: 'en', bot: form.botcheck.checked,
    }).then(r => {
      btn.disabled = false;
      if (!r.ok && !r.test) { status.textContent = 'Could not send. Please email itl@lichtzen.com or call +82-70-4088-6117.' + (r.error ? ' (code: ' + r.error + ')' : ''); return; }
      status.textContent = '';
      [...form.children].forEach(el => { if (!el.classList.contains('in-done')) el.style.display = 'none'; });
      const done = $('.in-done', form); done.hidden = false; done.setAttribute('tabindex', '-1'); done.focus();
    });
  });
})();
