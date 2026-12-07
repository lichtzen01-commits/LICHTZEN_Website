// 리트젠 홈페이지 편집 (/admin): the real homepage in a frame; click a text or photo to change it.
//
// Edits are saved in the same files as the Decap screen (content/pages/<page>.json, matched by the
// original Korean text "base"), committed straight to main with the editor's GitHub login, and the
// deploy workflow rebuilds the site (scripts/build_deploy.sh). Login goes through the same
// Cloudflare Worker as Decap (cms/oauth-worker). News posts and the exhibition list open in Decap.
(function () {
  'use strict';

  var REPO = 'lichtzen01-commits/LICHTZEN_Website';
  var BRANCH = 'main';
  var AUTH = 'https://ltz-cms-auth.lichtzen01.workers.dev';         // GitHub login + GitHub calls for e-mail logins
  var EMAIL_LOGIN = 'https://ltz-cms-login.lichtzen01.workers.dev';  // the same Worker behind Cloudflare Access (e-mail code)
  var API = 'https://api.github.com';
  var DEPLOY_WORKFLOW = 'deploy-pages.yml';
  var LANGS = [['en', 'English'], ['zh', '中文'], ['ja', '日本語'], ['hi', 'हिन्दी'], ['es', 'Español']];
  var BASE = location.pathname.replace(/\/admin(\/.*)?$/, '');   // "/LICHTZEN_Website" on GitHub Pages
  var COMMON = '_common';
  var TOKEN_KEY = 'ltz-editor-token';
  var MODE_KEY = 'ltz-login-mode';   // 'email' or 'github' (shared with /admin/cms)
  var SKIP_SEL = 'script,style,svg,noscript,template,code,pre,title,[data-cms-skip],[data-cms-news]';

  var $ = function (id) { return document.getElementById(id); };
  var token = null;
  var loginMode = 'github';
  var pages = [];            // [{name, url, title}]
  var files = {};            // name -> parsed content/pages/<name>.json (as on main)
  var changes = new Map();   // "file|type|base" -> {file, type, base, where, ko, tr, upload}
  var mode = 'edit';
  var cur = { name: null, doc: null };
  var reg = null;            // per loaded page: what is editable where
  var me = '';                // who is logged in (e-mail, or GitHub name)
  var publishing = false;

  // ------------------------------------------------------------------ GitHub
  function api(path, opt) {
    opt = opt || {};
    var headers = Object.assign({ Accept: 'application/vnd.github+json', Authorization: (loginMode === 'email' ? 'Bearer ' : 'token ') + token }, opt.headers || {});
    return fetch((loginMode === 'email' ? AUTH + '/gh' : API) + path, { method: opt.method || 'GET', headers: headers, cache: 'no-store',
      body: opt.body ? JSON.stringify(opt.body) : undefined }).then(function (r) {
      if (r.status === 401) { logout(); throw new Error('로그인이 끝났습니다. 다시 로그인해 주세요.'); }
      if (!r.ok) return r.text().then(function (t) { var e = new Error('GitHub ' + r.status + ': ' + t.slice(0, 200)); e.status = r.status; throw e; });
      return opt.raw ? r.text() : r.json();
    });
  }
  function readFile(path, ref) {
    var p = path.split('/').map(encodeURIComponent).join('/');
    return api('/repos/' + REPO + '/contents/' + p + '?ref=' + encodeURIComponent(ref || BRANCH),
      { raw: true, headers: { Accept: 'application/vnd.github.raw+json' } });
  }
  function loadFile(name) {
    if (files[name]) return Promise.resolve(files[name]);
    return readFile('content/pages/' + name + '.json').then(function (t) { files[name] = JSON.parse(t); return files[name]; });
  }

  // ------------------------------------------------------------------ login
  function login(kind) {
    var origin = kind === 'email' ? EMAIL_LOGIN : AUTH;
    return new Promise(function (resolve, reject) {
      var w = window.open(kind === 'email' ? EMAIL_LOGIN + '/email-login'
        : AUTH + '/auth?provider=github&site_id=' + encodeURIComponent(location.host) + '&scope=public_repo',
        'ltz-login', 'width=520,height=720');
      if (!w) { reject(new Error('팝업이 막혔습니다. 브라우저 주소창 오른쪽에서 팝업을 허용해 주세요.')); return; }
      function onMsg(e) {
        if (e.origin !== origin || typeof e.data !== 'string') return;
        if (e.data === 'authorizing:github') { w.postMessage('authorizing:github', e.origin); return; }
        var m = /^authorization:github:(success|error):([\s\S]*)$/.exec(e.data);
        if (!m) return;
        window.removeEventListener('message', onMsg);
        var c = {};
        try { c = JSON.parse(m[2]); } catch (err) { /* keep empty */ }
        if (m[1] === 'success' && c.token) resolve({ token: c.token, mode: kind === 'email' ? 'email' : 'github' }); else reject(new Error(c.message || '로그인에 실패했습니다.'));
      }
      window.addEventListener('message', onMsg);
    });
  }
  function savedLogin() {
    var mode = 'github';
    try { mode = localStorage.getItem(MODE_KEY) === 'email' ? 'email' : 'github'; } catch (e) { /* ignore */ }
    try { var t = sessionStorage.getItem(TOKEN_KEY); if (t) return { token: t, mode: mode }; } catch (e) { /* storage blocked */ }
    try { var d = JSON.parse(localStorage.getItem('decap-cms-user') || 'null'); if (d && d.token) return { token: d.token, mode: mode }; } catch (e) { /* ignore */ }
    return null;
  }
  function logout() {
    try { sessionStorage.removeItem(TOKEN_KEY); localStorage.removeItem('decap-cms-user'); localStorage.removeItem(MODE_KEY); } catch (e) { /* ignore */ }
    token = null;
    $('app').hidden = true;
    $('login').hidden = false;
  }
  function avatar(name) {
    var ch = (String(name || '?').trim()[0] || '?').toUpperCase();
    return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 28 28"><circle cx="14" cy="14" r="14" fill="#5f9e2f"/><text x="14" y="19" text-anchor="middle" font-family="sans-serif" font-size="14" font-weight="700" fill="#fff">' + ch.replace(/[<&]/g, '') + '</text></svg>');
  }
  function start(t) {
    token = t.token;
    loginMode = t.mode || 'github';
    return Promise.all([api('/user'), api('/repos/' + REPO)]).then(function (r) {
      var user = r[0], repo = r[1];
      if (!repo.permissions || !repo.permissions.push) {
        throw new Error(user.login + ' 계정에는 편집 권한이 없습니다. 관리자에게 저장소 초대(Write 권한)를 요청해 주세요.');
      }
      try {
        sessionStorage.setItem(TOKEN_KEY, token);
        localStorage.setItem(MODE_KEY, loginMode);
        // The news editor (/admin/cms) reuses this login, so staff log in only once.
        localStorage.setItem('decap-cms-user', JSON.stringify({ backendName: 'github', token: token, login: user.login, name: user.name || user.login, avatar_url: user.avatar_url || '' }));
      } catch (e) { /* ignore */ }
      me = loginMode === 'email' ? (user.email || user.login) : (user.email || user.login);
      $('who-img').src = user.avatar_url || avatar(me);
      $('who-name').textContent = (user.name && user.name !== me ? user.name + ' · ' : '') + me;
      $('who-badge-name').textContent = me;
      $('who-badge').title = me + ' 계정으로 로그인 중 · 고친 내용에 이 이메일과 시간이 기록됩니다';
      return fetch('pages.json', { cache: 'no-store' }).then(function (r2) { return r2.json(); });
    }).then(function (list) {
      pages = list.filter(function (p) { return p.name !== COMMON; })
        .sort(function (a, b) { return a.url === '/' ? -1 : b.url === '/' ? 1 : a.url.localeCompare(b.url); });
      fillPageSelect();
      $('login').hidden = true;
      $('app').hidden = false;
      restoreDraft();
      updateCount();
      try { if (!localStorage.getItem('ltz-editor-welcome')) $('welcome').showModal(); } catch (e) { /* ignore */ }
      var want = new URLSearchParams(location.search).get('page') || '/';
      goTo(want);
    });
  }

  // ------------------------------------------------------------------ page frame
  function cleanTitle(p) { return (p.title || '').replace(/\s*\([^)]*\)\s*$/, '').trim() || p.url; }
  var GROUPS = [['', '첫 화면'], ['products', '제품'], ['solutions', '적용 분야'], ['uvc-disinfection', 'UV-C 살균'],
    ['engineering', '엔지니어링'], ['projects', '프로젝트'], ['company', '회사소개'], ['news', '소식'], ['exhibitions', '소식'],
    ['technology', '기술·자료'], ['resources', '기술·자료'], ['selection-guide', '기술·자료'], ['tools', '기술·자료'],
    ['support', '고객지원'], ['contact', '고객지원'], ['privacy', '고객지원']];
  function groupOf(p) {
    var top = p.url.replace(/^\//, '').split('/')[0];
    var g = GROUPS.filter(function (x) { return x[0] === top; })[0];
    return g ? g[1] : '기타';
  }
  function fillPageSelect() {
    var sel = $('page-select');
    sel.innerHTML = '';
    var order = [], byGroup = {};
    pages.forEach(function (p) {
      var g = groupOf(p);
      if (!byGroup[g]) { byGroup[g] = []; order.push(g); }
      byGroup[g].push(p);
    });
    order.sort(function (a, b) {
      var ia = GROUPS.map(function (x) { return x[1]; }).indexOf(a), ib = GROUPS.map(function (x) { return x[1]; }).indexOf(b);
      return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    });
    order.forEach(function (g) {
      var og = document.createElement('optgroup');
      og.label = g;
      byGroup[g].forEach(function (p) {
        var o = document.createElement('option');
        o.value = p.url;
        o.textContent = p.url === '/' ? '첫 화면' : cleanTitle(p);
        og.appendChild(o);
      });
      sel.appendChild(og);
    });
  }
  function goTo(url) {
    $('frame').src = BASE + url;
  }
  function relPath(win) {
    var p = win.location.pathname;
    if (p.indexOf(BASE + '/') === 0) p = p.slice(BASE.length);
    return p.replace(/index\.html$/, '');
  }
  function notice(html) {
    var n = $('notice');
    if (!html) { n.hidden = true; n.innerHTML = ''; return; }
    n.innerHTML = html;
    n.hidden = false;
  }

  function onFrameLoad() {
    editing = null;
    var win = $('frame').contentWindow, doc, path;
    try { doc = win.document; path = relPath(win); } catch (e) {
      cur = { name: null, doc: null }; reg = null;
      notice('홈페이지 밖의 화면입니다. 위쪽에서 페이지를 골라 주세요.');
      return;
    }
    var lang = /^\/(en|zh|ja|hi|es)\//.exec(path);
    var page = pages.filter(function (p) { return p.url === path; })[0];
    cur = { name: page ? page.name : null, doc: doc };
    reg = null;
    if (page) $('page-select').value = page.url;
    if (lang) {
      notice('외국어 페이지는 직접 고치지 않습니다. 한국어 페이지에서 고치면 영어·중국어·일본어·힌디어·스페인어가 자동으로 함께 바뀝니다. ' +
        '<button type="button" class="link-btn" id="to-ko">한국어 페이지로 가기</button>');
      $('to-ko').onclick = function () { goTo(path.slice(3) || '/'); };
      return;
    }
    $('page-last').hidden = true;
    if (!page) { notice('이 화면은 편집할 수 없습니다. 위쪽에서 페이지를 골라 주세요.'); return; }
    notice('');
    injectFrameStyle(doc);
    hookFrame(doc);
    setStatus('불러오는 중…', 'busy');
    Promise.all([loadFile(page.name), loadFile(COMMON)]).then(function () {
      if (cur.doc !== doc) return;
      scan(doc);
      showPageLast();
      setStatus('');
      updateCount();
    }).catch(function (e) { setStatus('불러오기 실패', 'bad'); toast(e.message); });
  }

  // ------------------------------------------------------------------ what is editable on the page
  function key(file, type, base) { return file + '|' + type + '|' + base; }
  function current(file, item) {
    var c = changes.get(key(file, item.type, item.base));
    return c ? c : item;
  }
  function srcKey(src) {
    src = (src || '').split('?')[0].split('#')[0];
    try { src = new URL(src, location.href).pathname; } catch (e) { /* keep */ }
    if (src.indexOf(BASE + '/') === 0) src = src.slice(BASE.length);
    return src;
  }
  function norm(t) { return String(t || '').replace(/\s+/g, ' ').trim(); }
  // Typed wording: spaces tidied, but line breaks kept (Shift+Enter makes one, as in two-line titles).
  function tidy(t) { return String(t || '').replace(/\r/g, '').replace(/[ \t\u00a0]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim(); }
  function index(file) {
    var text = new Map(), image = new Map(), icon = new Map(), seo = [];
    var items = (files[file] && files[file].items) || [];
    items.forEach(function (it) {
      if (it.seo) seo.push(it);
      if (it.seo && it.seo !== 'description') return;   // a page's intro sentence often doubles as its search description
      var c = current(file, it);
      if (it.type === 'icon') { icon.set(it.base, it); return; }
      if (it.type === 'image') {
        [it.base, it.ko, c.ko].forEach(function (s) {
          if (!s) return;
          image.set(s, it);
          image.set(s.replace(/\.(jpe?g|png)$/i, '.webp'), it);
        });
      } else {
        [it.base, it.ko, c.ko].forEach(function (s) { if (s && !text.has(norm(s))) text.set(norm(s), it); });
      }
    });
    return { text: text, image: image, icon: icon, seo: seo };
  }
  function regionFile(doc, el) {
    var n = el;
    while (n && n.parentElement && n.parentElement !== doc.body) n = n.parentElement;
    if (!n || n === doc.body || n === doc.documentElement) return cur.name;
    var tag = n.tagName.toLowerCase();
    return (tag === 'header' || tag === 'footer' || n.classList.contains('ltz-chat') || n.classList.contains('skip')) ? COMMON : cur.name;
  }
  // Text as written in the page: count-up numbers (<span data-to="31">0</span>) read as their final value.
  function finalText(el) {
    var out = '';
    el.childNodes.forEach(function (n) {
      if (n.nodeType === 3) out += n.data;
      else if (n.nodeType === 1) out += (n.dataset && n.dataset.to != null) ? n.dataset.to : finalText(n);
    });
    return out;
  }
  // Labels drawn inside illustrations (<svg><text>) are editable; the rest of an svg is not.
  function skippedEl(el) {
    if (el.closest('svg') && el.closest('text')) return !!el.closest('[data-cms-skip],[data-cms-news],script,style');
    return !!el.closest(SKIP_SEL);
  }
  function scan(doc) {
    var idx = {};
    idx[cur.name] = index(cur.name);
    idx[COMMON] = index(COMMON);
    reg = { idx: idx, texts: new Map(), nodesByKey: new Map(), imgs: new Map() };
    doc.querySelectorAll('[data-ltz-e],[data-ltz-img],[data-ltz-ph]').forEach(function (el) {
      el.removeAttribute('data-ltz-e'); el.removeAttribute('data-ltz-img'); el.removeAttribute('data-ltz-ph');
    });
    var walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
    var node;
    while ((node = walker.nextNode())) {
      var t = norm(node.data);
      var el = node.parentElement;
      if (!t || !el || skippedEl(el) || el.closest('#ltz-tip')) continue;
      if (el.classList.contains('why-num')) continue;   // a count-up number inside a sentence belongs to that sentence
      var file = regionFile(doc, el);
      var it = idx[file].text.get(t);
      if (!it) continue;
      var k = key(file, it.type, it.base);
      el.setAttribute('data-ltz-e', '');
      if (!reg.texts.has(el)) reg.texts.set(el, []);
      reg.texts.get(el).push({ node: node, file: file, item: it, key: k });
      if (!reg.nodesByKey.has(k)) reg.nodesByKey.set(k, []);
      reg.nodesByKey.get(k).push(node);
    }
    // Text the page's own scripts split into pieces after loading (e.g. count-up numbers in
    // "31년의 광기술…"): match the whole element's text instead.
    doc.body.querySelectorAll('h1,h2,h3,h4,h5,h6,p,li,a,button,strong,em,b,span,td,th,dt,dd,figcaption,label,small,summary,blockquote').forEach(function (el) {
      if (el.hasAttribute('data-ltz-e') || el.classList.contains('why-num') || el.closest(SKIP_SEL) || el.querySelector('[data-ltz-e],img,svg,br')) return;
      var t = norm(finalText(el));
      if (!t || t.length > 600) return;
      var file = regionFile(doc, el);
      var it = idx[file].text.get(t);
      if (!it) return;
      var k = key(file, it.type, it.base);
      el.setAttribute('data-ltz-e', '');
      reg.texts.set(el, [{ node: null, whole: el, file: file, item: it, key: k }]);
      if (!reg.wholeByKey) reg.wholeByKey = new Map();
      if (!reg.wholeByKey.has(k)) reg.wholeByKey.set(k, []);
      reg.wholeByKey.get(k).push(el);
    });
    doc.querySelectorAll('svg[data-cms-icon],img[data-cms-icon]').forEach(function (ic) {
      if (ic.closest(SKIP_SEL.replace('svg,', ''))) return;
      var file = regionFile(doc, ic);
      var it = idx[file].icon.get(ic.getAttribute('data-cms-icon'));
      if (!it) return;
      ic.setAttribute('data-ltz-img', '');
      reg.imgs.set(ic, { file: file, item: it, alt: null, icon: true });
    });
    doc.querySelectorAll('img').forEach(function (img) {
      if (img.closest(SKIP_SEL) || img.hasAttribute('data-cms-icon')) return;
      var file = regionFile(doc, img);
      var it = idx[file].image.get(srcKey(img.getAttribute('src')));
      var alt = (img.getAttribute('alt') || '').trim();
      var altItem = alt ? idx[file].text.get(alt) : null;
      if (!it && !altItem) return;
      img.setAttribute('data-ltz-img', '');
      reg.imgs.set(img, { file: file, item: it, alt: altItem });
    });
    doc.querySelectorAll('input[placeholder],textarea[placeholder]').forEach(function (inp) {
      if (inp.closest(SKIP_SEL)) return;
      var file = regionFile(doc, inp);
      var it = idx[file].text.get(inp.getAttribute('placeholder').trim());
      if (!it) return;
      inp.setAttribute('data-ltz-ph', '');
      reg.texts.set(inp, [{ node: null, attr: 'placeholder', el: inp, file: file, item: it, key: key(file, it.type, it.base) }]);
    });
    // Everything the page's files hold, whether or not it shows on screen right now.
    reg.items = new Map();
    reg.elByKey = new Map();
    [cur.name, COMMON].forEach(function (f) {
      ((files[f] && files[f].items) || []).forEach(function (it) { reg.items.set(key(f, it.type, it.base), { file: f, item: it }); });
    });
    var addEl = function (k, el) { if (!reg.elByKey.has(k)) reg.elByKey.set(k, []); reg.elByKey.get(k).push(el); };
    reg.texts.forEach(function (list, el) { list.forEach(function (e) { addEl(e.key, el); }); });
    reg.imgs.forEach(function (v, img) {
      if (v.item) addEl(key(v.file, v.item.type, v.item.base), img);
      if (v.alt) addEl(key(v.file, 'text', v.alt.base), img);
    });
    markChanged();
  }

  // ------------------------------------------------------------------ show a wording everywhere it appears on the page
  function setNodeText(n, ko) { var m = /^(\s*)[\s\S]*?(\s*)$/.exec(n.data); n.data = ko ? m[1] + ko + m[2] : ''; }
  function showText(k, ko) {
    if (!reg) return;
    ko = ko || '';
    (reg.nodesByKey.get(k) || []).forEach(function (n) { if (tidy(n.data) !== tidy(ko)) setNodeText(n, ko); });
    ((reg.wholeByKey && reg.wholeByKey.get(k)) || []).forEach(function (w) { if (!w.hasAttribute('data-ltz-editing') && norm(finalText(w)) !== ko) w.textContent = ko; });
    reg.texts.forEach(function (list, el) { list.forEach(function (x) { if (x.key === k && x.attr && el !== (editing && editing.host)) el.setAttribute(x.attr, ko); }); });
    reg.imgs.forEach(function (v, img) { if (v.alt && key(v.file, 'text', v.alt.base) === k) img.setAttribute('alt', ko); });
  }
  // Undo one unpublished change (from the publish list).
  function discard(k) {
    var c = changes.get(k);
    if (!c) return;
    changes.delete(k);
    saveDraft();
    updateCount();
    var v = reg && reg.items.get(k);
    if (c.type === 'text' && v) {
      showText(k, v.item.ko);
      if (v.item.ko) reg.idx[v.file].text.set(norm(v.item.ko), v.item);
      markChanged();
    } else if (c.type !== 'text') {
      reloadFrame();
    }
  }

  // ------------------------------------------------------------------ who changed what, and when
  function when(iso) {
    if (!iso) return '';
    var d = new Date(iso);
    if (isNaN(d)) return '';
    try {
      var parts = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(d);
      var g = function (t) { return (parts.filter(function (x) { return x.type === t; })[0] || {}).value || ''; };
      return g('year') + '.' + g('month') + '.' + g('day') + ' ' + g('hour') + ':' + g('minute');
    } catch (e) {
      var pad = function (x) { return String(x).padStart(2, '0'); };
      return d.getFullYear() + '.' + pad(d.getMonth() + 1) + '.' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
    }
  }
  function lastEdit(file, item) {
    if (!item) return '';
    var c = changes.get(key(file, item.type, item.base));
    if (c) return '게시 전 수정 · ' + (c.by || me) + ' · ' + when(c.at);
    if (item.by) return '마지막 수정: ' + item.by + ' · ' + when(item.at);
    return '';
  }
  function showPageLast() {
    var best = null;
    [cur.name, COMMON].forEach(function (f) {
      ((files[f] && files[f].items) || []).forEach(function (it) { if (it.at && (!best || it.at > best.at)) best = it; });
    });
    var el = $('page-last');
    el.textContent = best ? '이 페이지 마지막 수정: ' + best.by + ' · ' + when(best.at) : '';
    el.hidden = !best;
  }

  // ------------------------------------------------------------------ unpublished edits survive closing the window
  var DRAFT_KEY = 'ltz-editor-draft';
  function saveDraft() {
    try {
      var keep = [];
      changes.forEach(function (c, k) { if (!c.upload) keep.push([k, c]); });
      if (keep.length) localStorage.setItem(DRAFT_KEY, JSON.stringify(keep)); else localStorage.removeItem(DRAFT_KEY);
    } catch (e) { /* storage full or blocked: edits stay in this window only */ }
  }
  function restoreDraft() {
    try {
      var d = JSON.parse(localStorage.getItem(DRAFT_KEY) || '[]');
      d.forEach(function (x) { if (!changes.has(x[0])) changes.set(x[0], x[1]); });
      if (d.length) toast('지난번에 게시하지 않은 수정 ' + d.length + '건을 불러왔습니다. 이어서 고치거나 게시하세요.');
    } catch (e) { /* ignore */ }
  }

  // ------------------------------------------------------------------ frame interaction
  var FRAME_CSS = [
    'html.ltz-editing [data-ltz-e], html.ltz-editing [data-ltz-ph] { cursor: text !important; }',
    'html.ltz-editing [data-ltz-img] { cursor: pointer !important; }',
    'html.ltz-editing .ltz-hover { outline: 2px dashed #2563eb !important; outline-offset: 3px !important; background-color: rgba(37,99,235,.07) !important; }',
    'html.ltz-editing .ltz-hover-skip { outline: 2px dashed #8b5cf6 !important; outline-offset: 3px !important; }',
    '[data-ltz-changed] { outline: 2px solid #f59e0b !important; outline-offset: 3px !important; }',
    '[data-ltz-editing] { outline: 2px solid #2563eb !important; outline-offset: 3px !important; background-color: rgba(37,99,235,.08) !important;',
    '  cursor: text !important; caret-color: #2563eb; -webkit-user-select: text !important; user-select: text !important; -webkit-user-modify: read-write-plaintext-only; }',
    '.ltz-inline[data-ltz-editing] { outline-offset: 1px !important; min-width: 1ch; display: inline-block; }',
    'text[data-ltz-changed] { fill: #b45309 !important; }',
    'html.ltz-editing text.ltz-hover { fill: #2563eb !important; }',
    '#ltz-tip { position: fixed; z-index: 2147483647; pointer-events: none; background: #1d232b; color: #fff; font: 600 12px/1.45 system-ui, sans-serif;',
    '  padding: 6px 9px; border-radius: 6px; white-space: pre; box-shadow: 0 4px 12px rgba(0,0,0,.25); max-width: calc(100vw - 16px); overflow: hidden; text-overflow: ellipsis; }',
    '#ltz-tip .sub { font-weight: 400; opacity: .8; }',
    '#ltz-float, #ltz-menu { position: fixed; z-index: 2147483646; background: #fff; border: 1px solid #cfd5df; border-radius: 10px;',
    '  box-shadow: 0 10px 30px rgba(0,0,0,.22); font: 14px/1.4 system-ui, sans-serif; color: #1d232b; text-align: left; }',
    '#ltz-float { padding: 10px; display: grid; gap: 6px; }',
    '#ltz-float span { font-size: 12px; color: #667085; font-weight: 600; }',
    '#ltz-float small { font-size: 11.5px; color: #667085; }',
    '#ltz-float input { font: 15px/1.4 system-ui, sans-serif; padding: 8px 10px; border: 2px solid #2563eb; border-radius: 7px; width: 100%; box-sizing: border-box; color: #1d232b; background: #fff; }',
    '#ltz-menu { padding: 6px; display: grid; min-width: 190px; }',
    '#ltz-menu button { font: 600 14px/1.3 system-ui, sans-serif; text-align: left; border: 0; background: none; color: #1d232b; padding: 10px 12px; border-radius: 7px; cursor: pointer; }',
    '#ltz-menu button:hover { background: #eaf1ff; }'
  ].join('\n');
  function injectFrameStyle(doc) {
    if (doc.getElementById('ltz-edit-style')) return;
    var s = doc.createElement('style');
    s.id = 'ltz-edit-style';
    s.textContent = FRAME_CSS;
    doc.head.appendChild(s);
    var tip = doc.createElement('div');
    tip.id = 'ltz-tip';
    tip.hidden = true;
    doc.body.appendChild(tip);
    applyMode();
  }
  function infoOf(p) {
    if (!p || !reg) return null;
    if (p.kind === 'image') { var v = reg.imgs.get(p.el); return v ? { file: v.file, item: v.item || v.alt } : null; }
    var list = reg.texts.get(p.el);
    return list && list[0] ? { file: list[0].file, item: list[0].item } : null;
  }
  function showTip(el, line1, line2) {
    var tp = el.ownerDocument.getElementById('ltz-tip');
    if (!tp) return;
    tp.textContent = line1;
    if (line2) { var s = el.ownerDocument.createElement('div'); s.className = 'sub'; s.textContent = line2; tp.appendChild(s); }
    tp.hidden = false;
    var r = el.getBoundingClientRect(), h = line2 ? 46 : 28;
    tp.style.left = Math.max(4, Math.min(r.left, el.ownerDocument.documentElement.clientWidth - 280)) + 'px';
    tp.style.top = (r.top > h + 4 ? r.top - h - 2 : r.bottom + 6) + 'px';
  }
  function hideTip() {
    var tp = cur.doc && cur.doc.getElementById('ltz-tip');
    if (tp) tp.hidden = true;
  }
  function editHint(el, entry) {
    showTip(el, '✏️ 입력 중 · Enter 저장 · Shift+Enter 줄바꿈 · Esc 취소' + (entry.file === COMMON ? ' · 모든 페이지에 함께 바뀜' : ''), lastEdit(entry.file, entry.item));
  }
  function pick(doc, e) {
    var list = doc.elementsFromPoint ? doc.elementsFromPoint(e.clientX, e.clientY) : [e.target];
    for (var i = 0; i < list.length; i++) {
      var el = list[i];
      if (el.id === 'ltz-tip') continue;
      var skip = el.closest && el.closest('[data-cms-skip],[data-cms-news]');
      if (skip) return { kind: 'skip', el: skip };
      if (el.hasAttribute('data-ltz-img')) return { kind: 'image', el: el };
      if (el.hasAttribute('data-ltz-ph')) return { kind: 'text', el: el };
      if (el.hasAttribute('data-ltz-e')) return { kind: 'text', el: el };
      // An icon-only button whose label is hidden (e.g. the WhatsApp button's tooltip): edit that label.
      if (/^(a|button)$/i.test(el.tagName)) {
        var inner = el.querySelectorAll('[data-ltz-e]');
        if (inner.length === 1) return { kind: 'text', el: inner[0] };
      }
    }
    var t = e.target && e.target.closest ? e.target.closest('[data-ltz-e]') : null;
    return t ? { kind: 'text', el: t } : null;
  }
  function inEditor(t) {
    return !!(t && t.closest && (t.closest('#ltz-float') || t.closest('#ltz-menu') || (editing && editing.kind === 'text' && editing.host.contains(t))));
  }
  function hookFrame(doc) {
    if (doc.__ltzHooked) return;
    doc.__ltzHooked = true;
    var hovered = null;
    doc.addEventListener('mousemove', function (e) {
      if (mode !== 'edit' || !reg) return;
      if (editing || doc.getElementById('ltz-menu')) { if (hovered) hovered.classList.remove('ltz-hover', 'ltz-hover-skip'); hovered = null; return; }
      var p = pick(doc, e);
      var el = p ? p.el : null;
      if (hovered && hovered !== el) hovered.classList.remove('ltz-hover', 'ltz-hover-skip');
      hovered = el;
      if (!el) { hideTip(); return; }
      el.classList.add(p.kind === 'skip' ? 'ltz-hover-skip' : 'ltz-hover');
      var info = infoOf(p);
      var line = p.kind === 'skip' ? '🗂 소식·전시회 편집 화면에서 고칩니다 (클릭)'
        : p.kind === 'image' ? (p.el.hasAttribute('data-cms-icon') ? '🎨 눌러서 아이콘 바꾸기' : '📷 눌러서 사진 바꾸기')
        : '✏️ 눌러서 바로 고치기' + (info && info.file === COMMON ? ' · 모든 페이지 공통' : '');
      showTip(el, line, info ? lastEdit(info.file, info.item) : '');
    }, true);
    doc.addEventListener('mouseleave', hideTip);
    var block = function (e) {
      if (mode !== 'edit') return;
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
    };
    doc.addEventListener('click', function (e) {
      if (mode !== 'edit') return;
      var mb = e.target.closest && e.target.closest('#ltz-menu button');
      if (mb) { block(e); closeMenu(doc); mb.__run(); return; }
      if (inEditor(e.target)) { e.stopPropagation(); e.stopImmediatePropagation(); if (e.target.closest('a,button,summary,label')) e.preventDefault(); return; }
      block(e);
      closeMenu(doc);
      if (editing) finishEdit(true);
      if (!reg) return;
      var p = pick(doc, e);
      if (!p) {
        if (e.target.closest && e.target.closest('a[href]')) toast('다른 페이지로 가려면 위쪽 "👆 둘러보기"를 누르거나 페이지를 고르세요.');
        return;
      }
      if (hovered) { hovered.classList.remove('ltz-hover', 'ltz-hover-skip'); hovered = null; }
      hideTip();
      if (p.kind === 'skip') return openSkip(p.el);
      if (p.kind === 'image') return startImage(p.el);
      startText(p.el, e);
    }, true);
    // While typing: Enter saves, Esc puts the old wording back; the page's own keyboard handlers stay out of it.
    doc.addEventListener('keydown', function (e) {
      if (!editing) { if (e.key === 'Escape') closeMenu(doc); return; }
      if (e.isComposing || e.keyCode === 229) { e.stopPropagation(); return; }
      if (e.key === 'Enter' && e.shiftKey && editing.kind === 'text') { e.stopPropagation(); return; }
      if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); finishEdit(true); }
      else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); finishEdit(false); }
      else e.stopPropagation();
    }, true);
    ['keyup', 'keypress'].forEach(function (t) { doc.addEventListener(t, function (e) { if (editing) e.stopPropagation(); }, true); });
    doc.addEventListener('paste', function (e) {
      if (!editing || editing.kind !== 'text') return;
      e.preventDefault();
      var t = norm((e.clipboardData || window.clipboardData).getData('text'));
      doc.execCommand('insertText', false, t);
    }, true);
    doc.addEventListener('drop', function (e) { if (editing) e.preventDefault(); }, true);
    ['submit', 'auxclick', 'dblclick'].forEach(function (t) { doc.addEventListener(t, function (e) { if (!inEditor(e.target)) block(e); }, true); });
    // Text the page's own scripts add later (menus, sliders) is picked up on the next scan.
    var timer = null;
    var rescan = function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        if (cur.doc !== doc || !reg) return;
        if (editing || doc.getElementById('ltz-menu')) { rescan(); return; }
        scan(doc);
      }, 600);
    };
    new MutationObserver(function (list) {
      if (list.every(function (m) { var t = m.target; return t.id === 'ltz-tip' || (t.closest && t.closest('#ltz-tip,#ltz-float,#ltz-menu')); })) return;
      rescan();
    }).observe(doc.body, { childList: true, subtree: true });
  }
  function applyMode() {
    var doc = cur.doc;
    $('mode-edit').classList.toggle('on', mode === 'edit');
    $('mode-browse').classList.toggle('on', mode === 'browse');
    $('mode-edit').setAttribute('aria-pressed', String(mode === 'edit'));
    $('mode-browse').setAttribute('aria-pressed', String(mode === 'browse'));
    if (!doc || !doc.documentElement) return;
    doc.documentElement.classList.toggle('ltz-editing', mode === 'edit');
    if (mode !== 'edit') {
      doc.querySelectorAll('.ltz-hover,.ltz-hover-skip').forEach(function (el) { el.classList.remove('ltz-hover', 'ltz-hover-skip'); });
      var tp = doc.getElementById('ltz-tip');
      if (tp) tp.hidden = true;
    }
  }
  function openSkip(el) {
    var news = el.matches('[data-cms-news]') || el.closest('[data-cms-news]') || /news/.test(el.getAttribute('data-cms-skip') || '');
    var url = news ? 'cms/#/collections/news' : 'cms/#/collections/exhibitions/entries/exhibitions';
    toast(news ? '소식 글은 "소식" 편집 화면에서 고칩니다. 새 탭에서 엽니다.' : '전시회 목록은 "전시회 목록" 편집 화면에서 고칩니다. 새 탭에서 엽니다.');
    window.open(url, '_blank', 'noopener');
  }

  // ------------------------------------------------------------------ editing right on the page
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var editing = null;   // the text being typed in: {kind: 'text'|'field'|'float', host, entry, before, ...}
  function caretNode(doc, x, y) {
    try {
      if (doc.caretRangeFromPoint) { var r = doc.caretRangeFromPoint(x, y); return r && r.startContainer; }
      if (doc.caretPositionFromPoint) { var p = doc.caretPositionFromPoint(x, y); return p && p.offsetNode; }
    } catch (e) { /* ignore */ }
    return null;
  }
  function entryAt(el, e) {
    var list = reg.texts.get(el) || [];
    if (list.length < 2 || !e) return list[0];
    var n = caretNode(el.ownerDocument, e.clientX, e.clientY);
    for (var i = 0; i < list.length; i++) if (list[i].node && list[i].node === n) return list[i];
    return list[0];
  }
  function startText(el, e) {
    var entry = entryAt(el, e);
    if (!entry) return;
    var doc = el.ownerDocument;
    var before = current(entry.file, entry.item).ko || '';
    if (entry.attr) return editField(el, entry, before);
    if (el.namespaceURI === 'http://www.w3.org/2000/svg' || el.closest('svg')) {
      return floatEdit(el, before, '그림 속 글자', function (v) { if (v != null) commitText(entry, v); });
    }
    var host, keep = null;
    if (entry.whole) {
      host = el;
      keep = el.innerHTML;
      el.textContent = before;   // count-up numbers and the like become plain text while typing
    } else {
      var node = entry.node;
      if (!node || !node.isConnected) return;
      var m = /^(\s*)[\s\S]*?(\s*)$/.exec(node.data);
      host = doc.createElement('span');
      host.className = 'ltz-inline';
      host.textContent = node.data.trim();
      var par = node.parentNode;
      if (m[1]) par.insertBefore(doc.createTextNode(m[1]), node);
      par.insertBefore(host, node);
      if (m[2]) par.insertBefore(doc.createTextNode(m[2]), node);
      par.removeChild(node);
    }
    host.setAttribute('contenteditable', 'plaintext-only');
    if (host.contentEditable !== 'plaintext-only') host.setAttribute('contenteditable', 'true');
    host.setAttribute('data-ltz-editing', '');
    host.spellcheck = false;
    editing = { kind: 'text', host: host, entry: entry, before: before, keep: keep };
    host.addEventListener('blur', onEditBlur);
    host.focus();
    // Put the cursor where the person clicked.
    var sel = doc.getSelection(), r = null;
    try {
      if (e && doc.caretRangeFromPoint) r = doc.caretRangeFromPoint(e.clientX, e.clientY);
      else if (e && doc.caretPositionFromPoint) { var cp = doc.caretPositionFromPoint(e.clientX, e.clientY); if (cp) { r = doc.createRange(); r.setStart(cp.offsetNode, cp.offset); } }
    } catch (x) { r = null; }
    if (!r || !host.contains(r.startContainer)) { r = doc.createRange(); r.selectNodeContents(host); r.collapse(false); }
    sel.removeAllRanges();
    sel.addRange(r);
    editHint(host, entry);
  }
  // Input boxes: their grey hint text (placeholder) is typed into the box itself.
  function editField(el, entry, before) {
    el.value = before;
    el.setAttribute('placeholder', '');
    el.setAttribute('data-ltz-editing', '');
    editing = { kind: 'field', host: el, entry: entry, before: before };
    el.addEventListener('blur', onEditBlur);
    el.focus();
    el.select();
    editHint(el, entry);
  }
  // Text that cannot be typed into where it is (letters inside a drawing, a photo's description): a small box right there.
  function floatEdit(el, before, label, done) {
    var doc = el.ownerDocument, r = el.getBoundingClientRect();
    var box = doc.createElement('div');
    box.id = 'ltz-float';
    box.innerHTML = '<span></span><input type="text" spellcheck="false"><small>Enter 저장 · Esc 취소</small>';
    box.firstChild.textContent = label;
    doc.body.appendChild(box);
    var w = Math.min(doc.documentElement.clientWidth - 16, Math.max(260, r.width + 40));
    box.style.width = w + 'px';
    box.style.left = Math.max(8, Math.min(r.left, doc.documentElement.clientWidth - w - 8)) + 'px';
    box.style.top = (r.bottom + 90 < doc.documentElement.clientHeight ? r.bottom + 8 : Math.max(8, r.top - 86)) + 'px';
    var inp = box.querySelector('input');
    inp.value = before;
    editing = { kind: 'float', host: inp, box: box, before: before, done: done };
    inp.addEventListener('blur', onEditBlur);
    inp.focus();
    inp.select();
  }
  function onEditBlur() { finishEdit(true); }
  function finishEdit(save) {
    var ed = editing;
    if (!ed) return;
    editing = null;
    var host = ed.host;
    host.removeEventListener('blur', onEditBlur);
    host.removeAttribute('data-ltz-editing');
    hideTip();
    if (ed.kind === 'float') {
      var v = host.value;
      ed.box.remove();
      ed.done(save ? v : null);
      return;
    }
    if (ed.kind === 'field') {
      var typedF = tidy(host.value);
      host.value = '';
      host.setAttribute('placeholder', save ? typedF : ed.before);
      if (save) commitText(ed.entry, typedF);
      return;
    }
    host.removeAttribute('contenteditable');
    var typed = tidy(host.innerText != null ? host.innerText : host.textContent);
    if (ed.entry.whole) {
      if (!save || typed === tidy(ed.before)) host.innerHTML = ed.keep;
    } else {
      var n = host.ownerDocument.createTextNode(save ? typed : ed.before);
      host.replaceWith(n);
      var list = reg.nodesByKey.get(ed.entry.key) || [];
      var i = list.indexOf(ed.entry.node);
      if (i >= 0) list[i] = n; else list.push(n);
      ed.entry.node = n;
    }
    if (save) commitText(ed.entry, typed);
  }
  function commitText(entry, ko) {
    ko = tidy(ko);
    var k = entry.key, before = current(entry.file, entry.item).ko || '';
    if (ko === tidy(before)) { showText(k, before); return; }
    if (!ko && !confirm('이 문구를 지울까요?\n외국어 페이지에서도 함께 사라집니다.')) { showText(k, before); return; }
    var c = setChange(entry.file, entry.item, ko, null);
    showText(k, ko);
    if (ko) reg.idx[entry.file].text.set(norm(ko), entry.item);
    markChanged();
    updateCount();
    saveDraft();
    if (c) autoTranslate(c); else setStatus('게시된 문구로 되돌렸습니다', 'ok');
  }

  // ------------------------------------------------------------------ automatic translation
  // A Korean change is sent to the login Worker (/translate, Workers AI) for the five other languages.
  // Going back to the original wording takes the original translations again.
  var baseSnap = {};
  function snapTr(file, base) {
    var p = baseSnap[file] || (baseSnap[file] = readFile('content/_base/' + file + '.json').then(JSON.parse).catch(function () { return {}; }));
    return p.then(function (s) { return (s.tr || {})[base] || null; });
  }
  var trSeq = 0;
  function autoTranslate(c) {
    if (c.type !== 'text') return Promise.resolve();
    var mine = c.trJob = ++trSeq;
    var live = function () { return c.trJob === mine && changes.get(key(c.file, c.type, c.base)) === c; };
    var done = function (tr) {
      if (!live()) return;
      c.tr = tr; c.trState = 'ok'; c.trError = '';
      saveDraft();
      setStatus('✓ 외국어 5개 자동 번역 완료', 'ok');
    };
    if (!c.ko) { done({ en: '', zh: '', ja: '', hi: '', es: '' }); return Promise.resolve(); }
    c.trState = 'busy';
    setStatus('외국어 5개로 자동 번역하는 중…', 'busy');
    var job = c.ko === c.base ? snapTr(c.file, c.base) : Promise.resolve(null);
    return job.then(function (orig) {
      if (orig) return { tr: orig };
      return fetch(AUTH + '/translate', {
        method: 'POST', cache: 'no-store',
        headers: { 'content-type': 'application/json', Authorization: (loginMode === 'email' ? 'Bearer ' : 'token ') + token },
        body: JSON.stringify({ text: c.ko, langs: LANGS.map(function (l) { return l[0]; }) })
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          if (!r.ok || !d.tr) throw new Error(d.message || ('번역 서버 ' + r.status));
          return d;
        });
      });
    }).then(function (d) { done(d.tr); }).catch(function (e) {
      if (!live()) return;
      c.trState = 'fail';
      c.trError = e.message === 'Failed to fetch' ? '번역 서버에 연결하지 못했습니다' : e.message;
      saveDraft();
      setStatus('자동 번역을 못 했습니다', 'bad');
      toast('자동 번역을 못 했습니다: ' + c.trError + ' — 게시할 때 한 번 더 시도합니다.');
    });
  }

  // ------------------------------------------------------------------ photos and icons
  function startImage(el) {
    var info = reg.imgs.get(el);
    if (!info) return;
    var word = info.icon ? '아이콘' : '사진';
    var opts = [];
    if (info.item) opts.push([info.icon ? '🎨 새 아이콘 고르기' : '📷 새 사진 고르기', function () { chooseImage(info); }]);
    if (info.item && current(info.file, info.item).ko !== info.item.base) {
      opts.push(['↩ 처음 ' + word + '으로', function () {
        setChange(info.file, info.item, info.item.base, null);
        if (!info.icon) swapImage(info, BASE + info.item.base); else toast('게시하면 처음 아이콘으로 돌아갑니다.');
        afterImage();
      }]);
    }
    if (info.alt) {
      opts.push(['📝 사진 설명 고치기', function () {
        var entry = { file: info.file, item: info.alt, key: key(info.file, 'text', info.alt.base) };
        floatEdit(el, current(info.file, info.alt).ko || '', '사진 설명 (검색엔진과 눈이 불편한 분이 읽는 글)', function (v) { if (v != null) commitText(entry, v); });
      }]);
    }
    if (!opts.length) return;
    if (opts.length === 1) { opts[0][1](); return; }
    openMenu(el, opts);
  }
  function openMenu(el, opts) {
    var doc = el.ownerDocument;
    closeMenu(doc);
    var m = doc.createElement('div');
    m.id = 'ltz-menu';
    opts.forEach(function (o) {
      var b = doc.createElement('button');
      b.type = 'button';
      b.textContent = o[0];
      b.__run = o[1];
      m.appendChild(b);
    });
    doc.body.appendChild(m);
    var r = el.getBoundingClientRect();
    m.style.left = Math.max(8, Math.min(r.left + 8, doc.documentElement.clientWidth - m.offsetWidth - 8)) + 'px';
    m.style.top = Math.max(8, Math.min(r.top + 8, doc.documentElement.clientHeight - m.offsetHeight - 8)) + 'px';
  }
  function closeMenu(doc) {
    var m = (doc || cur.doc) && (doc || cur.doc).getElementById('ltz-menu');
    if (m) m.remove();
  }
  var imgTarget = null;
  function chooseImage(info) {
    imgTarget = info;
    var f = $('img-file');
    f.value = '';
    f.accept = 'image/jpeg,image/png,image/webp' + (info.icon ? ',image/svg+xml' : '');
    f.click();
  }
  function stampName(prefix, ext) {
    var d = new Date(), pad = function (n) { return String(n).padStart(2, '0'); };
    var stamp = d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds());
    return prefix + '-' + stamp + '-' + Math.random().toString(36).slice(2, 6) + '.' + ext;
  }
  function useUpload(info, blob, ext) {
    var name = stampName(info.icon ? 'icon' : 'photo', ext);
    var up = { blob: blob, url: URL.createObjectURL(blob), path: 'deploy/site/assets/media/cms/' + name, src: '/assets/media/cms/' + name };
    setChange(info.file, info.item, up.src, null, up);
    swapImage(info, up.url);
    afterImage();
    toast((info.icon ? '아이콘' : '사진') + '을 바꿨습니다. 오른쪽 위 "게시하기"를 누르면 홈페이지에 올라갑니다.');
  }
  function afterImage() {
    markChanged();
    updateCount();
    saveDraft();
    setStatus('');
  }
  function prepareImage(file, info) {
    if (!info || !info.item) return;
    if (info.icon && file.type === 'image/svg+xml') {
      file.text().then(function (txt) {
        if (!/<svg[\s>]/i.test(txt) || /<script|on\w+\s*=|javascript:/i.test(txt)) { toast('이 SVG 파일은 쓸 수 없습니다. 다른 파일로 해 주세요.'); return; }
        useUpload(info, new Blob([txt], { type: 'image/svg+xml' }), 'svg');
      });
      return;
    }
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) { toast(info.icon ? 'SVG, PNG, WebP 파일만 올릴 수 있습니다.' : 'JPG, PNG, WebP 사진만 올릴 수 있습니다.'); return; }
    var max = info.icon ? 512 : 1600;
    setStatus('사진 준비 중…', 'busy');
    createImageBitmap(file).then(function (bmp) {
      var w = bmp.width, h = bmp.height;
      if (w > max) { h = Math.round(h * max / w); w = max; }
      var c = document.createElement('canvas');
      c.width = w; c.height = h;
      c.getContext('2d').drawImage(bmp, 0, 0, w, h);
      return new Promise(function (res) { c.toBlob(function (b) { res(b); }, 'image/webp', 0.85); });
    }).then(function (blob) {
      useUpload(info, blob, blob.type === 'image/webp' ? 'webp' : 'png');
    }).catch(function () { setStatus(''); toast('사진을 읽지 못했습니다. 다른 사진으로 해 보세요.'); });
  }

  function setChange(file, item, ko, tr, upload) {
    var k = key(file, item.type, item.base);
    if (ko === item.ko && !upload) { changes.delete(k); return null; }
    var c = { file: file, type: item.type, base: item.base, where: item.where, ko: ko, tr: tr || null, upload: upload || null,
      oldKo: item.ko, by: me, at: new Date().toISOString(), trState: item.type === 'text' ? 'wait' : '' };
    changes.set(k, c);
    return c;
  }
  function swapImage(info, url) {
    var k = key(info.file, info.item.type, info.item.base);
    var swaps = [];
    reg.imgs.forEach(function (v, img) {
      if (!v.item || key(v.file, v.item.type, v.item.base) !== k) return;
      if (img.tagName.toLowerCase() === 'svg') {
        var r = img.getBoundingClientRect();
        var n = img.ownerDocument.createElement('img');
        n.src = url;
        n.alt = '';
        n.setAttribute('data-cms-icon', img.getAttribute('data-cms-icon'));
        n.setAttribute('data-ltz-img', '');
        n.style.cssText = 'width:' + (r.width || 32) + 'px;height:' + (r.height || 32) + 'px;object-fit:contain';
        swaps.push([img, n, v]);
      } else {
        img.removeAttribute('srcset');
        img.removeAttribute('sizes');
        img.src = url;
      }
    });
    swaps.forEach(function (x) { x[0].replaceWith(x[1]); reg.imgs.delete(x[0]); reg.imgs.set(x[1], x[2]); });
  }
  function markChanged() {
    if (!reg || !cur.doc) return;
    cur.doc.querySelectorAll('[data-ltz-changed]').forEach(function (el) { el.removeAttribute('data-ltz-changed'); });
    reg.texts.forEach(function (list, el) {
      if (list.some(function (e) { return changes.has(e.key); })) el.setAttribute('data-ltz-changed', '');
    });
    reg.imgs.forEach(function (v, img) {
      if ((v.item && changes.has(key(v.file, v.item.type, v.item.base))) || (v.alt && changes.has(key(v.file, 'text', v.alt.base)))) {
        img.setAttribute('data-ltz-changed', '');
      }
      if (v.item) {
        var c = changes.get(key(v.file, v.item.type, v.item.base));
        if (c && c.upload && img.tagName.toLowerCase() === 'img' && img.src !== c.upload.url) { img.removeAttribute('srcset'); img.src = c.upload.url; }
      }
    });
    // Text changed earlier in this session but not yet published: keep showing the new wording.
    changes.forEach(function (c, k) { if (c.type === 'text' && !(editing && editing.entry && editing.entry.key === k)) showText(k, c.ko); });
  }
  function updateCount() {
    var n = changes.size;
    $('publish-btn').disabled = !n || publishing;
    $('publish-btn').textContent = n ? '게시하기 (' + n + '건)' : '게시하기';
  }

  // ------------------------------------------------------------------ publish
  function titleOf(file) {
    if (file === COMMON) return '모든 페이지 공통 (메뉴·바닥글)';
    var p = pages.filter(function (x) { return x.name === file; })[0];
    return p ? (p.url === '/' ? '첫 화면' : cleanTitle(p)) : file;
  }
  function openPublish() {
    if (editing) finishEdit(true);
    var list = $('publish-list');
    list.innerHTML = '';
    var noTr = 0;
    changes.forEach(function (c, k) {
      var d = document.createElement('div');
      d.className = 'pub-row';
      var what = c.type === 'image' ? '📷 사진 바꿈' : c.type === 'icon' ? '🎨 아이콘 바꿈' : '<del>' + esc(c.oldKo) + '</del> → <ins>' + esc(c.ko || '(지움)') + '</ins>';
      var tr = '';
      if (c.type === 'text' && c.ko) {
        if (c.trState === 'ok' && c.tr) tr = '<div class="pub-tr">🌐 ' + LANGS.map(function (l) { return '<span><b>' + l[0].toUpperCase() + '</b> ' + esc(c.tr[l[0]] || '—') + '</span>'; }).join('') + '</div>';
        else { noTr++; tr = '<div class="pub-tr wait">🌐 ' + (c.trState === 'busy' ? '번역하는 중…' : '게시할 때 자동 번역합니다') + '</div>'; }
      }
      d.innerHTML = '<div class="pg">' + esc(titleOf(c.file)) + ' · ' + esc(c.where) + '</div>' + what + tr +
        '<div class="pub-meta">' + esc((c.by || me) + ' · ' + when(c.at)) + '</div>';
      var x = document.createElement('button');
      x.type = 'button';
      x.className = 'link-btn pub-undo';
      x.textContent = '이 수정 취소';
      x.onclick = function () { discard(k); d.remove(); if (!changes.size) $('publish-dlg').close('cancel'); };
      d.appendChild(x);
      list.appendChild(d);
    });
    $('publish-warn').hidden = !noTr;
    $('publish-warn').textContent = '아직 번역되지 않은 문구 ' + noTr + '개는 게시할 때 자동으로 번역합니다.';
    $('publish-dlg').showModal();
  }
  function b64(blob) {
    return new Promise(function (res, rej) {
      var r = new FileReader();
      r.onload = function () { res(String(r.result).split(',')[1]); };
      r.onerror = rej;
      r.readAsDataURL(blob);
    });
  }
  function publish() {
    if (!changes.size || publishing) return;
    publishing = true;
    updateCount();
    setStatus('게시하는 중…', 'busy');
    var todo = Array.from(changes.values());
    var byFile = {};
    todo.forEach(function (c) { (byFile[c.file] = byFile[c.file] || []).push(c); });
    var blobs = {};
    var uploads = todo.filter(function (c) { return c.upload; });
    var missing = [];
    var stamp = new Date().toISOString();
    var need = todo.filter(function (c) { return c.type === 'text' && c.ko && c.trState !== 'ok'; });
    var translated = Promise.all(need.map(autoTranslate)).then(function () { setStatus('게시하는 중…', 'busy'); });
    var upload = uploads.reduce(function (p, c) {
      return p.then(function () { return b64(c.upload.blob); }).then(function (data) {
        return api('/repos/' + REPO + '/git/blobs', { method: 'POST', body: { content: data, encoding: 'base64' } });
      }).then(function (r) { blobs[c.upload.path] = r.sha; });
    }, translated);

    function attempt(n) {
      var head, baseTree;
      return api('/repos/' + REPO + '/git/ref/heads/' + BRANCH).then(function (r) {
        head = r.object.sha;
        return api('/repos/' + REPO + '/git/commits/' + head);
      }).then(function (c) {
        baseTree = c.tree.sha;
        missing = [];
        return Promise.all(Object.keys(byFile).map(function (file) {
          var path = 'content/pages/' + file + '.json';
          return readFile(path, head).then(function (text) {
            var data = JSON.parse(text);
            byFile[file].forEach(function (ch) {
              var it = (data.items || []).concat(data.orphans || []).filter(function (x) { return x.type === ch.type && x.base === ch.base; })[0];
              if (!it) { missing.push(ch); return; }
              it.ko = ch.ko;
              if (ch.tr) it.tr = Object.assign({}, it.tr || {}, ch.tr);
              it.by = ch.by || me;      // who changed it (e-mail) and when: shown in the editor
              it.at = ch.at || stamp;
            });
            files[file] = data;
            return { path: path, mode: '100644', type: 'blob', content: JSON.stringify(data, null, 2) + '\n' };
          });
        }));
      }).then(function (tree) {
        Object.keys(blobs).forEach(function (p) { tree.push({ path: p, mode: '100644', type: 'blob', sha: blobs[p] }); });
        return api('/repos/' + REPO + '/git/trees', { method: 'POST', body: { base_tree: baseTree, tree: tree } });
      }).then(function (t) {
        var names = Object.keys(byFile).map(titleOf);
        var msg = '홈페이지 편집: ' + names.slice(0, 3).join(', ') + (names.length > 3 ? ' 외 ' + (names.length - 3) + '곳' : '') + ' (' + todo.length + '건)' +
          (loginMode === 'email' ? '' : '\n\n편집: ' + me);   // e-mail logins: the login Worker adds the e-mail
        return api('/repos/' + REPO + '/git/commits', { method: 'POST', body: { message: msg, tree: t.sha, parents: [head] } });
      }).then(function (c) {
        return api('/repos/' + REPO + '/git/refs/heads/' + BRANCH, { method: 'PATCH', body: { sha: c.sha, force: false } })
          .then(function () { return c.sha; });
      }).catch(function (e) {
        // Someone else published at the same moment: start again from the newest version.
        if (n < 3 && (e.status === 422 || e.status === 409)) return attempt(n + 1);
        throw e;
      });
    }

    upload.then(function () { return attempt(1); }).then(function (sha) {
      todo.forEach(function (c) { changes.delete(key(c.file, c.type, c.base)); });
      saveDraft();
      publishing = false;
      updateCount();
      if (missing.length) toast(missing.length + '건은 페이지가 바뀌어 저장하지 못했습니다. 다시 고쳐 주세요.');
      var noTr = todo.filter(function (c) { return c.type === 'text' && c.ko && c.trState !== 'ok'; }).length;
      if (noTr) toast('게시했습니다. 다만 ' + noTr + '개 문구는 자동 번역을 못 해서 외국어 페이지에는 아직 반영되지 않습니다. 관리자에게 알려 주세요.');
      watchDeploy(sha);
      if (cur.doc && reg) { reg.idx[cur.name] = index(cur.name); reg.idx[COMMON] = index(COMMON); markChanged(); showPageLast(); }
    }).catch(function (e) {
      publishing = false;
      updateCount();
      setStatus('게시하지 못했습니다', 'bad');
      toast('게시하지 못했습니다: ' + e.message);
    });
  }
  // ------------------------------------------------------------------ history and undo
  // Every publish is a commit on main. "되돌리기" puts back, item by item, the wording and photos a
  // publish replaced; items changed again later are left alone and listed.
  function commitFiles(build, message, n) {
    n = n || 1;
    var head;
    return api('/repos/' + REPO + '/git/ref/heads/' + BRANCH).then(function (r) {
      head = r.object.sha;
      return Promise.all([api('/repos/' + REPO + '/git/commits/' + head), build(head)]);
    }).then(function (r) {
      if (!r[1].length) return null;
      return api('/repos/' + REPO + '/git/trees', { method: 'POST', body: { base_tree: r[0].tree.sha, tree: r[1] } }).then(function (t) {
        return api('/repos/' + REPO + '/git/commits', { method: 'POST', body: { message: message, tree: t.sha, parents: [head] } });
      }).then(function (c) {
        return api('/repos/' + REPO + '/git/refs/heads/' + BRANCH, { method: 'PATCH', body: { sha: c.sha, force: false } })
          .then(function () { return c.sha; });
      });
    }).catch(function (e) {
      if (n < 3 && (e.status === 422 || e.status === 409)) return commitFiles(build, message, n + 1);
      throw e;
    });
  }
  function whoOf(c) {
    var m = /^편집:\s*(\S+)/m.exec(c.commit.message || '');
    if (m) return m[1];
    var e = c.commit.author && c.commit.author.email;
    if (e && !/noreply|users\.noreply/.test(e)) return e;
    return (c.author && c.author.login) || (c.commit.author && c.commit.author.name) || '';
  }
  function openHistory() {
    if (editing) finishEdit(true);
    var body = $('history-body');
    body.innerHTML = '<p class="muted">불러오는 중…</p>';
    $('history-dlg').showModal();
    api('/repos/' + REPO + '/commits?sha=' + BRANCH + '&path=content&per_page=30').then(function (list) {
      if (!list.length) { body.innerHTML = '<p class="muted">아직 고친 기록이 없습니다.</p>'; return; }
      body.innerHTML = '<p class="muted">게시할 때마다 누가(이메일)·언제(한국 시간) 고쳤는지 기록이 남습니다. "되돌리기"를 누르면 그 게시에서 바꾼 글·사진이 바로 전 모습으로 돌아갑니다.</p>' +
        list.map(function (c) {
          var msg = c.commit.message.split('\n')[0];
          return '<div class="hist"><div class="hist-msg">' + esc(msg) + '</div><div class="hist-meta"><span>👤 ' + esc(whoOf(c)) + '</span><span>🕒 ' +
            esc(when(c.commit.author.date)) + '</span></div><button type="button" class="btn btn-ghost hist-undo" data-sha="' + esc(c.sha) + '" data-msg="' + esc(msg) + '">↩ 되돌리기</button></div>';
        }).join('');
      body.querySelectorAll('.hist-undo').forEach(function (b) {
        b.onclick = function () { undo(b.dataset.sha, b.dataset.msg, b); };
      });
    }).catch(function (e) { body.innerHTML = '<p class="warn">기록을 불러오지 못했습니다: ' + esc(e.message) + '</p>'; });
  }
  function undo(sha, msg, btn) {
    if (changes.size) { toast('게시하지 않은 수정이 있습니다. 먼저 게시하거나 취소한 뒤 되돌려 주세요.'); return; }
    if (!confirm('"' + msg + '" 게시를 되돌릴까요?\n그 게시에서 바꾼 글·사진이 바로 전 모습으로 돌아갑니다.')) return;
    btn.disabled = true;
    setStatus('되돌리는 중…', 'busy');
    var skipped = 0, restored = 0;
    api('/repos/' + REPO + '/commits/' + sha).then(function (c) {
      var parent = c.parents[0] && c.parents[0].sha;
      var paths = (c.files || []).map(function (f) { return f.filename; })
        .filter(function (f) { return /^content\/pages\/[^/]+\.json$/.test(f); });
      if (!parent || !paths.length) throw new Error('이 기록에는 되돌릴 페이지 문구가 없습니다. 소식·전시회는 전용 편집 화면에서 고쳐 주세요.');
      return commitFiles(function (head) {
        restored = 0; skipped = 0;
        return Promise.all(paths.map(function (path) {
          return Promise.all([readFile(path, parent), readFile(path, sha), readFile(path, head)]).then(function (t) {
            var before = JSON.parse(t[0]), after = JSON.parse(t[1]), now = JSON.parse(t[2]);
            var find = function (d, it) { return (d.items || []).concat(d.orphans || []).filter(function (x) { return x.type === it.type && x.base === it.base; })[0]; };
            var same = function (a, b) { return a.ko === b.ko && JSON.stringify(a.tr || {}) === JSON.stringify(b.tr || {}); };
            var touched = false;
            (after.items || []).concat(after.orphans || []).forEach(function (a) {
              var b = find(before, a), n = find(now, a);
              if (!b || !n || same(a, b)) return;            // not changed by that publish
              if (!same(n, a)) { skipped++; return; }          // changed again later: keep the newer wording
              n.ko = b.ko;
              if (b.tr) n.tr = b.tr;
              n.by = me;
              n.at = new Date().toISOString();
              restored++;
              touched = true;
            });
            var name = path.replace(/^content\/pages\/|\.json$/g, '');
            files[name] = now;
            return touched ? { path: path, mode: '100644', type: 'blob', content: JSON.stringify(now, null, 2) + '\n' } : null;
          });
        })).then(function (entries) { return entries.filter(Boolean); });
      }, '되돌리기: ' + msg + (loginMode === 'email' ? '' : '\n\n편집: ' + me));
    }).then(function (newSha) {
      if (!newSha) { setStatus(''); toast(skipped ? '그 뒤에 다시 고친 문구라서 되돌리지 않았습니다.' : '이미 되돌려져 있습니다.'); btn.disabled = false; return; }
      toast(restored + '건을 되돌렸습니다.' + (skipped ? ' (' + skipped + '건은 그 뒤에 다시 고쳐서 그대로 두었습니다)' : ''));
      $('history-dlg').close();
      if (cur.doc && reg) { reg.idx[cur.name] = index(cur.name); reg.idx[COMMON] = index(COMMON); }
      watchDeploy(newSha);
    }).catch(function (e) {
      btn.disabled = false;
      setStatus('되돌리지 못했습니다', 'bad');
      toast('되돌리지 못했습니다: ' + e.message);
    });
  }

  function watchDeploy(sha) {
    var started = Date.now();
    setStatus('게시됨 · 홈페이지에 반영하는 중 (3~5분)…', 'busy');
    (function poll() {
      api('/repos/' + REPO + '/actions/workflows/' + DEPLOY_WORKFLOW + '/runs?head_sha=' + sha + '&per_page=5').then(function (r) {
        var run = (r.workflow_runs || [])[0];
        if (run && run.status === 'completed') {
          if (run.conclusion === 'success') {
            setStatus('✓ 홈페이지에 반영되었습니다', 'ok');
            setTimeout(function () { if (!changes.size) reloadFrame(); }, 20000);
          } else if (run.conclusion !== 'cancelled') {
            setStatus('반영 중 문제가 생겼습니다', 'bad');
            notice('홈페이지 반영 중 문제가 생겼습니다. 고친 내용은 저장되어 있습니다. <a href="' + esc(run.html_url) + '" target="_blank" rel="noopener">자세히 보기</a> — 관리자에게 알려 주세요.');
          } else {
            setStatus('다음 게시와 함께 반영됩니다', 'ok');
          }
          return;
        }
        if (Date.now() - started > 15 * 60 * 1000) { setStatus('반영 확인이 늦어지고 있습니다', 'bad'); return; }
        setTimeout(poll, 15000);
      }).catch(function () { setTimeout(poll, 30000); });
    })();
  }
  function reloadFrame() {
    var f = $('frame');
    try { f.contentWindow.location.reload(); } catch (e) { f.src = f.src; }
  }

  // ------------------------------------------------------------------ small helpers
  var toastTimer = null;
  function toast(msg) {
    var t = $('toast');
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.hidden = true; }, 4500);
  }
  function setStatus(msg, kind) {
    var s = $('status');
    s.textContent = msg;
    s.className = 'status' + (kind ? ' ' + kind : '');
  }

  // ------------------------------------------------------------------ wiring
  function doLogin(kind) {
    $('login-msg').textContent = '';
    login(kind).then(start).catch(function (e) { logout(); $('login-msg').textContent = e.message; });
  }
  $('login-email').onclick = function () { doLogin('email'); };
  $('login-btn').onclick = function () { doLogin('github'); };
  $('logout-btn').onclick = function () {
    if (changes.size && !confirm('게시하지 않은 수정 ' + changes.size + '건이 사라집니다. 로그아웃할까요?')) return;
    changes.clear();
    saveDraft();
    logout();
  };
  $('frame').addEventListener('load', onFrameLoad);
  $('page-select').onchange = function () { goTo(this.value); };
  $('mode-edit').onclick = function () { mode = 'edit'; applyMode(); };
  $('mode-browse').onclick = function () { if (editing) finishEdit(true); closeMenu(); mode = 'browse'; applyMode(); };
  $('img-file').onchange = function () { var f = $('img-file').files[0]; if (f && imgTarget) prepareImage(f, imgTarget); };

  // Screen sizes: computer, phones, foldables (folded / unfolded / tri-fold) and tablets (iPad, Galaxy Tab).
  var VIEWS = [
    ['pc', '컴퓨터', '💻 컴퓨터 (창 전체)', 0, 0],
    ['phone', '휴대폰', '📱 휴대폰 (아이폰·갤럭시 S) 390×844', 390, 844],
    ['phone-s', '휴대폰', '📱 작은 휴대폰 (갤럭시 A·플립) 360×780', 360, 780],
    ['fold-c', '폴더블', '📱 갤럭시 폴드 접은 화면 344×882', 344, 882],
    ['fold-o', '폴더블', '📖 갤럭시 폴드 펼친 화면 720×830', 720, 830],
    ['tri', '폴더블', '📖 트라이폴드 펼친 화면 1080×790', 1080, 790],
    ['ipad-mini', '태블릿', '📲 아이패드 미니 세로 744×1133', 744, 1133],
    ['ipad-p', '태블릿', '📲 아이패드 세로 820×1180', 820, 1180],
    ['ipad-l', '태블릿', '📲 아이패드 가로 1180×820', 1180, 820],
    ['tab-p', '태블릿', '📲 갤럭시 탭 세로 800×1280', 800, 1280],
    ['tab-l', '태블릿', '📲 갤럭시 탭 가로 1280×800', 1280, 800],
    ['ipad-pro', '태블릿', '📲 아이패드 프로 13 가로 1376×1032', 1376, 1032]
  ];
  var view = VIEWS[0];
  (function fillViews() {
    var sel = $('view-size'), groups = {};
    VIEWS.forEach(function (v) {
      var g = groups[v[1]];
      if (!g) { g = groups[v[1]] = document.createElement('optgroup'); g.label = v[1]; sel.appendChild(g); }
      var o = document.createElement('option');
      o.value = v[0];
      o.textContent = v[2];
      g.appendChild(o);
    });
  })();
  function fitView() {
    var wrap = $('frame-wrap'), st = $('stage');
    if (!view[3]) { wrap.className = 'frame-wrap'; wrap.removeAttribute('style'); $('view-note').hidden = true; return; }
    var pad = 24, s = Math.min(1, (st.clientWidth - pad * 2) / view[3], (st.clientHeight - pad * 2) / view[4]);
    wrap.className = 'frame-wrap device' + (view[1] === '태블릿' ? ' tablet' : '');
    wrap.style.width = view[3] + 'px';
    wrap.style.height = view[4] + 'px';
    wrap.style.left = Math.max(pad, (st.clientWidth - view[3] * s) / 2) + 'px';
    wrap.style.top = pad + 'px';
    wrap.style.transform = 'scale(' + s + ')';
    $('view-note').hidden = false;
    $('view-note').textContent = view[3] + '×' + view[4] + (s < 0.995 ? ' · ' + Math.round(s * 100) + '% 크기로 보는 중' : '');
  }
  function setView(id) {
    view = VIEWS.filter(function (v) { return v[0] === id; })[0] || VIEWS[0];
    $('view-size').value = view[0];
    try { localStorage.setItem('ltz-editor-view', view[0]); } catch (e) { /* ignore */ }
    fitView();
  }
  $('view-size').onchange = function () { setView(this.value); };
  window.addEventListener('resize', fitView);
  try { setView(localStorage.getItem('ltz-editor-view') || 'pc'); } catch (e) { setView('pc'); }

  $('welcome').addEventListener('close', function () { try { localStorage.setItem('ltz-editor-welcome', '1'); } catch (e) { /* ignore */ } });
  $('help-btn').onclick = function () { $('welcome').showModal(); };
  $('publish-btn').onclick = openPublish;
  $('history-btn').onclick = openHistory;
  $('publish-dlg').addEventListener('close', function () { if ($('publish-dlg').returnValue === 'ok') publish(); });
  window.addEventListener('beforeunload', function (e) {
    if (changes.size) { e.preventDefault(); e.returnValue = ''; }
  });

  var t0 = savedLogin();
  if (t0) {
    start(t0).catch(function (e) { logout(); $('login-msg').textContent = e.message; });
  } else {
    $('login').hidden = false;
  }
})();
