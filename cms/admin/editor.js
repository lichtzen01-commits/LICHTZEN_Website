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
  var drawerTarget = null;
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
      $('who-img').src = user.avatar_url || avatar(user.name || user.login);
      $('who-name').textContent = (user.name || user.login) + ' 님';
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
    closeDrawer();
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
      notice('외국어 페이지는 직접 고치지 않습니다. 한국어 페이지에서 문구를 누르면 아래에 외국어 번역 칸이 함께 나옵니다. ' +
        '<button type="button" class="link-btn" id="to-ko">한국어 페이지로 가기</button>');
      $('to-ko').onclick = function () { goTo(path.slice(3) || '/'); };
      return;
    }
    if (!page) { notice('이 화면은 편집할 수 없습니다. 위쪽에서 페이지를 골라 주세요.'); return; }
    notice('');
    injectFrameStyle(doc);
    hookFrame(doc);
    setStatus('불러오는 중…', 'busy');
    Promise.all([loadFile(page.name), loadFile(COMMON)]).then(function () {
      if (cur.doc !== doc) return;
      scan(doc);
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
    renderList();
  }

  // ------------------------------------------------------------------ side list: every editable thing on the page
  var listFilter = 'page';
  function shown(el) {
    if (!el || !el.isConnected) return false;
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height) return false;
    var cs = el.ownerDocument.defaultView.getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none';
  }
  function visibleEl(k) {
    var list = (reg && reg.elByKey.get(k)) || [];
    for (var i = 0; i < list.length; i++) if (shown(list[i])) return list[i];
    return null;
  }
  function itemText(file, it) {
    var c = current(file, it);
    return it.type === 'text' ? (c.ko || '(비어 있음)') : it.type === 'icon' ? '🎨 아이콘' : '📷 ' + (c.ko || '').split('/').pop();
  }
  function renderList() {
    var box = $('side-list');
    if (!box) return;
    if (!reg || !cur.name) { box.innerHTML = '<p class="muted pad">한국어 페이지를 열면 고칠 수 있는 문구가 여기에 나옵니다.</p>'; return; }
    var q = norm($('side-q').value).toLowerCase();
    var rows = [];
    if (listFilter === 'changed') {
      changes.forEach(function (c, k) { rows.push({ k: k, file: c.file, item: reg.items.has(k) ? reg.items.get(k).item : c, changed: true }); });
    } else {
      reg.items.forEach(function (v, k) {
        if (listFilter === 'page' && v.file !== cur.name) return;
        if (listFilter === 'common' && v.file !== COMMON) return;
        if (listFilter === 'hidden' && visibleEl(k)) return;
        rows.push({ k: k, file: v.file, item: v.item, changed: changes.has(k) });
      });
    }
    if (q) {
      rows = rows.filter(function (r) {
        var c = current(r.file, r.item);
        return [c.ko, r.item.base, r.item.where].concat(Object.values(c.tr || {})).join(' ').toLowerCase().indexOf(q) >= 0;
      });
    }
    var help = {
      page: '이 페이지에만 있는 글·사진입니다. 누르면 그 자리로 가서 고치는 창이 열립니다.',
      common: '메뉴·바닥글·상담 채팅처럼 모든 페이지에 똑같이 나오는 문구입니다. 한 번 고치면 모든 페이지에 바뀝니다.',
      hidden: '지금 화면에 안 보이는 문구입니다: 검색 결과 제목·설명, 채팅 대화 중에 나오는 말, 접힌 메뉴, 휴대폰에서만 보이는 글 등.',
      changed: '아직 게시하지 않은 수정입니다. "취소"를 누르면 그 수정만 없앱니다.'
    }[listFilter];
    $('side-help').textContent = help + ' (' + rows.length + '개)';
    var top = box.scrollTop;
    var MAX = 400;
    box.innerHTML = rows.slice(0, MAX).map(function (r) {
      var on = reg.elByKey.has(r.k) ? '' : ' <span class="tag">화면 밖</span>';
      return '<div class="li' + (r.changed ? ' is-changed' : '') + '" role="listitem"><button type="button" class="li-btn" data-k="' + esc(r.k) + '">' +
        '<span class="li-where">' + esc(r.item.where || '') + (r.file === COMMON && listFilter !== 'common' ? ' · 공통' : '') + on + '</span>' +
        '<span class="li-text">' + esc(itemText(r.file, r.item)).slice(0, 160) + '</span></button>' +
        (r.changed ? '<button type="button" class="li-undo" data-undo="' + esc(r.k) + '" title="이 수정 취소">취소</button>' : '') + '</div>';
    }).join('') + (rows.length > MAX ? '<p class="muted pad">' + (rows.length - MAX) + '개 더 있습니다. 위 검색칸에 찾을 문구를 넣어 주세요.</p>' : '') +
      (!rows.length ? '<p class="muted pad">' + (q ? '찾는 문구가 없습니다.' : listFilter === 'changed' ? '아직 고친 것이 없습니다.' : '없습니다.') + '</p>' : '');
    box.scrollTop = top;
  }
  function flash(el) {
    el.classList.add('ltz-flash');
    setTimeout(function () { el.classList.remove('ltz-flash'); }, 1600);
  }
  function openItem(k) {
    var v = reg && reg.items.get(k);
    if (!v) { var c = changes.get(k); if (c) v = { file: c.file, item: c }; else return; }
    if (mode !== 'edit') { mode = 'edit'; applyMode(); }
    var el = visibleEl(k);
    if (el) {
      el.scrollIntoView({ block: 'center', behavior: 'smooth' });
      flash(el);
      return openDrawer({ kind: reg.imgs.has(el) ? 'image' : 'text', el: el });
    }
    if (v.item.type === 'text') {
      openDrawer({ kind: 'text', el: null, entries: [{ file: v.file, item: v.item, key: k }], offscreen: true });
    } else {
      openDrawer({ kind: 'image', el: null, info: { file: v.file, item: v.item, alt: null, icon: v.item.type === 'icon' }, offscreen: true });
    }
  }
  function discard(k) {
    var c = changes.get(k);
    if (!c) return;
    changes.delete(k);
    saveDraft();
    updateCount();
    var v = reg && reg.items.get(k);
    if (c.type === 'text' && v) {
      (reg.nodesByKey.get(k) || []).forEach(function (n) { var m = /^(\s*)[\s\S]*?(\s*)$/.exec(n.data); n.data = v.item.ko ? m[1] + v.item.ko + m[2] : ''; });
      ((reg.wholeByKey && reg.wholeByKey.get(k)) || []).forEach(function (w) { w.textContent = v.item.ko; });
      reg.texts.forEach(function (list, el) { list.forEach(function (e) { if (e.key === k && e.attr) el.setAttribute(e.attr, v.item.ko); }); });
      markChanged();
      renderList();
    } else {
      reloadFrame();
    }
    toast('그 수정을 취소했습니다.');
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
    'html.ltz-editing [data-ltz-e], html.ltz-editing [data-ltz-img], html.ltz-editing [data-ltz-ph] { cursor: pointer !important; }',
    'html.ltz-editing a, html.ltz-editing button { cursor: pointer; }',
    'html.ltz-editing .ltz-hover { outline: 2px dashed #2563eb !important; outline-offset: 3px !important; background-color: rgba(37,99,235,.07) !important; }',
    'html.ltz-editing .ltz-hover-skip { outline: 2px dashed #8b5cf6 !important; outline-offset: 3px !important; }',
    'html.ltz-editing.ltz-show-all [data-ltz-e], html.ltz-editing.ltz-show-all [data-ltz-img], html.ltz-editing.ltz-show-all [data-ltz-ph] { outline: 1px dashed rgba(37,99,235,.55) !important; outline-offset: 2px; }',
    '[data-ltz-changed] { outline: 2px solid #f59e0b !important; outline-offset: 3px !important; }',
    'text[data-ltz-changed] { fill: #b45309 !important; }',
    'html.ltz-editing text.ltz-hover { fill: #2563eb !important; }',
    '.ltz-flash { animation: ltzflash 1.5s ease-out; }',
    '@keyframes ltzflash { 0%, 40% { box-shadow: 0 0 0 6px rgba(245,158,11,.75); background-color: rgba(245,158,11,.18); } 100% { box-shadow: 0 0 0 0 rgba(245,158,11,0); } }',
    '#ltz-tip { position: fixed; z-index: 2147483647; pointer-events: none; background: #1d232b; color: #fff; font: 600 12px/1 system-ui, sans-serif;',
    '  padding: 6px 8px; border-radius: 6px; white-space: nowrap; box-shadow: 0 4px 12px rgba(0,0,0,.25); }'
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
  function hookFrame(doc) {
    if (doc.__ltzHooked) return;
    doc.__ltzHooked = true;
    var hovered = null;
    var tip = function () { return doc.getElementById('ltz-tip'); };
    doc.addEventListener('mousemove', function (e) {
      if (mode !== 'edit' || !reg) return;
      var p = pick(doc, e);
      var el = p ? p.el : null;
      if (hovered && hovered !== el) hovered.classList.remove('ltz-hover', 'ltz-hover-skip');
      hovered = el;
      var tp = tip();
      if (!el) { if (tp) tp.hidden = true; return; }
      el.classList.add(p.kind === 'skip' ? 'ltz-hover-skip' : 'ltz-hover');
      if (tp) {
        tp.textContent = p.kind === 'skip' ? '🗂 소식·전시회 편집 화면에서 고칩니다 (클릭)' : p.kind === 'image' ? (p.el.hasAttribute('data-cms-icon') ? '🎨 눌러서 아이콘 바꾸기' : '📷 눌러서 사진 바꾸기') : '✏️ 눌러서 고치기';
        tp.hidden = false;
        var r = el.getBoundingClientRect();
        tp.style.left = Math.max(4, Math.min(r.left, doc.documentElement.clientWidth - 260)) + 'px';
        tp.style.top = (r.top > 30 ? r.top - 28 : r.bottom + 6) + 'px';
      }
    }, true);
    doc.addEventListener('mouseleave', function () { var tp = tip(); if (tp) tp.hidden = true; });
    var block = function (e) {
      if (mode !== 'edit') return;
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
    };
    doc.addEventListener('click', function (e) {
      if (mode !== 'edit') return;
      block(e);
      if (!reg) return;
      var p = pick(doc, e);
      if (!p) {
        if (e.target.closest && e.target.closest('a[href]')) toast('다른 페이지로 가려면 위쪽 "👆 둘러보기"를 누르거나 페이지를 고르세요.');
        return;
      }
      if (hovered) hovered.classList.remove('ltz-hover', 'ltz-hover-skip');
      if (tip()) tip().hidden = true;
      if (p.kind === 'skip') return openSkip(p.el);
      openDrawer(p);
    }, true);
    ['submit', 'auxclick', 'dblclick'].forEach(function (t) { doc.addEventListener(t, block, true); });
    // Text the page's own scripts add later (menus, sliders) is picked up on the next scan.
    var timer = null;
    new MutationObserver(function () {
      clearTimeout(timer);
      timer = setTimeout(function () { if (cur.doc === doc && reg && !$('drawer').classList.contains('open')) scan(doc); }, 600);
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

  // ------------------------------------------------------------------ drawer
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function textField(entry, i, label) {
    var c = current(entry.file, entry.item);
    var tr = c.tr || entry.item.tr || {};
    var h = '<div class="field" data-i="' + i + '">' +
      '<p class="where">' + esc(label || entry.item.where) + (entry.file === COMMON ? ' · <b>모든 페이지에 함께 바뀝니다</b>' : '') + '</p>' +
      '<label class="lbl" for="ko-' + i + '">한국어 <small data-len="' + i + '">' + (c.ko || '').length + '자 (원래 ' + entry.item.base.length + '자)</small></label>' +
      '<textarea class="ko" id="ko-' + i + '" rows="' + Math.min(8, Math.max(2, Math.ceil((c.ko || '').length / 34))) + '">' + esc(c.ko) + '</textarea>' +
      (c.ko !== entry.item.base ? '<p class="orig">처음 문구: ' + esc(entry.item.base) + '</p>' : '') +
      '<div class="row">' + (c.ko !== entry.item.base ? '<button type="button" class="link-btn" data-reset="' + i + '">처음 문구로 되돌리기</button>' : '') +
      '<span class="muted">비우면 화면에서 이 문구가 사라집니다.</span></div>' +
      '<details class="tr-box"' + (c.ko !== entry.item.base ? ' open' : '') + '><summary>외국어 번역 (영어·중국어·일본어·힌디어·스페인어)</summary>' +
      '<p class="tr-note" data-note="' + i + '" hidden>한국어를 고쳤습니다. 번역도 고쳐 주세요. 그대로 두면 외국어 페이지에는 고친 한국어가 보입니다.</p>';
    LANGS.forEach(function (l) {
      h += '<label class="lbl" for="tr-' + i + '-' + l[0] + '">' + l[1] + '</label>' +
        '<textarea class="tr" id="tr-' + i + '-' + l[0] + '" data-lang="' + l[0] + '" rows="1">' + esc(tr[l[0]] || '') + '</textarea>';
    });
    return h + '</details></div>';
  }
  function openDrawer(p) {
    var body = $('drawer-body');
    var entries = [];
    var off = p.offscreen ? '<p class="warn small">이 문구는 지금 화면에 보이지 않는 곳에 있습니다 (채팅 대화, 검색 결과, 접힌 메뉴, 휴대폰 화면 등). 고치면 그 자리에 바뀝니다.</p>' : '';
    if (p.kind === 'image') {
      var info = p.info || reg.imgs.get(p.el);
      drawerTarget = { kind: 'image', el: p.el, info: info, upload: null };
      var h = '';
      var isIcon = !!info.icon;
      var word = isIcon ? '아이콘' : '사진';
      if (info.item) {
        var c = current(info.file, info.item);
        var shown = c.upload ? c.upload.url : !p.el ? (isIcon ? '' : BASE + c.ko) : p.el.tagName.toLowerCase() === 'svg'
          ? 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(p.el))
          : p.el.currentSrc || p.el.src;
        h += '<div class="field"><p class="where">' + esc(info.item.where) + (info.file === COMMON ? ' · <b>모든 페이지에 함께 바뀝니다</b>' : '') + '</p>' +
          '<img class="img-prev' + (isIcon ? ' icon-prev' : '') + '" id="img-prev" alt="" src="' + esc(shown) + '">' +
          '<div class="row"><label class="btn"><input type="file" id="img-file" accept="image/jpeg,image/png,image/webp' + (isIcon ? ',image/svg+xml' : '') + '" hidden>' +
          (isIcon ? '🎨 새 아이콘 고르기' : '📷 새 사진 고르기') + '</label>' +
          (c.ko !== info.item.base ? '<button type="button" class="link-btn" id="img-reset">처음 ' + word + '으로 되돌리기</button>' : '') + '</div>' +
          (isIcon
            ? '<p class="muted">SVG·PNG·WebP (배경이 투명한 것). 같은 아이콘이 이 페이지의 다른 곳에도 있으면 함께 바뀝니다. 지금 아이콘의 색은 홈페이지 디자인이 정한 색이고, 올린 그림은 그 색 그대로 보입니다.</p></div>'
            : '<p class="muted">JPG·PNG·WebP. 큰 사진은 가로 1600px로 줄여서 올립니다. 회사가 찍었거나 사용 허락을 받은 사진만 올려 주세요.</p></div>');
      } else {
        h += '<p class="muted">이 사진은 바꿀 수 없고, 설명만 고칠 수 있습니다.</p>';
      }
      if (info.alt) {
        entries.push({ file: info.file, item: info.alt, key: key(info.file, 'text', info.alt.base) });
        h += textField(entries[0], 0, '사진 설명 (사진을 볼 수 없는 사람과 검색엔진이 읽는 글)');
      }
      body.innerHTML = off + h;
      $('drawer-title').textContent = word + ' 바꾸기';
      var f = $('img-file');
      if (f) f.onchange = function () { if (f.files[0]) prepareImage(f.files[0]); };
      var rs = $('img-reset');
      if (rs) rs.onclick = function () {
        drawerTarget.upload = 'reset';
        if (!isIcon) $('img-prev').src = BASE + info.item.base;
        else toast('게시하면 처음 아이콘으로 돌아갑니다.');
      };
    } else {
      var seen = {};
      (p.entries || reg.texts.get(p.el) || []).forEach(function (e) { if (!seen[e.key]) { seen[e.key] = 1; entries.push(e); } });
      drawerTarget = { kind: 'text', el: p.el };
      body.innerHTML = off + entries.map(function (e, i) { return textField(e, i, entries.length > 1 ? e.item.where.split(' · ')[0] + ' · ' + (i + 1) + '번째 부분' : null); }).join('');
      $('drawer-title').textContent = entries.length > 1 ? '문구 고치기 (' + entries.length + '개)' : '문구 고치기';
    }
    drawerTarget.entries = entries;
    wireTextFields(entries);
    $('drawer').classList.add('open');
    $('drawer').setAttribute('aria-hidden', 'false');
    var first = body.querySelector('textarea.ko');
    if (first && p.kind !== 'image') { first.focus(); first.setSelectionRange(first.value.length, first.value.length); }
  }
  function wireTextFields(entries) {
    entries.forEach(function (e, i) {
      var ko = $('ko-' + i);
      if (!ko) return;
      var touched = {};
      var trs = document.querySelectorAll('#drawer-body [data-i="' + i + '"] textarea.tr');
      trs.forEach(function (t) { t.addEventListener('input', function () { touched[t.dataset.lang] = 1; t.classList.remove('stale'); }); });
      ko.addEventListener('input', function () {
        var len = document.querySelector('[data-len="' + i + '"]');
        if (len) len.textContent = ko.value.trim().length + '자 (원래 ' + e.item.base.length + '자)';
        var changed = ko.value.trim() !== current(e.file, e.item).ko.trim();
        var note = document.querySelector('[data-note="' + i + '"]');
        if (note) note.hidden = !changed;
        if (changed) ko.closest('.field').querySelector('details').open = true;
        trs.forEach(function (t) { t.classList.toggle('stale', changed && !touched[t.dataset.lang]); });
      });
      var rb = document.querySelector('[data-reset="' + i + '"]');
      if (rb) rb.onclick = function () { ko.value = e.item.base; ko.dispatchEvent(new Event('input')); };
    });
  }
  function closeDrawer() {
    $('drawer-apply').hidden = false;
    $('drawer').classList.remove('open');
    $('drawer').setAttribute('aria-hidden', 'true');
    drawerTarget = null;
  }
  function stampName(prefix, ext) {
    var d = new Date(), pad = function (n) { return String(n).padStart(2, '0'); };
    var stamp = d.getFullYear() + pad(d.getMonth() + 1) + pad(d.getDate()) + '-' + pad(d.getHours()) + pad(d.getMinutes()) + pad(d.getSeconds());
    return prefix + '-' + stamp + '-' + Math.random().toString(36).slice(2, 6) + '.' + ext;
  }
  function prepareImage(file) {
    var isIcon = drawerTarget && drawerTarget.info && drawerTarget.info.icon;
    if (isIcon && file.type === 'image/svg+xml') {
      file.text().then(function (txt) {
        if (!/<svg[\s>]/i.test(txt) || /<script|on\w+\s*=|javascript:/i.test(txt)) { toast('이 SVG 파일은 쓸 수 없습니다. 다른 파일로 해 주세요.'); return; }
        var blob = new Blob([txt], { type: 'image/svg+xml' });
        var name = stampName('icon', 'svg');
        drawerTarget.upload = { blob: blob, url: URL.createObjectURL(blob), path: 'deploy/site/assets/media/cms/' + name, src: '/assets/media/cms/' + name };
        $('img-prev').src = drawerTarget.upload.url;
      });
      return;
    }
    if (!/^image\/(jpeg|png|webp)$/.test(file.type)) { toast(isIcon ? 'SVG, PNG, WebP 파일만 올릴 수 있습니다.' : 'JPG, PNG, WebP 사진만 올릴 수 있습니다.'); return; }
    var max = isIcon ? 512 : 1600;
    setStatus('사진 준비 중…', 'busy');
    createImageBitmap(file).then(function (bmp) {
      var w = bmp.width, h = bmp.height;
      if (w > max) { h = Math.round(h * max / w); w = max; }
      var c = document.createElement('canvas');
      c.width = w; c.height = h;
      c.getContext('2d').drawImage(bmp, 0, 0, w, h);
      return new Promise(function (res) { c.toBlob(function (b) { res(b); }, 'image/webp', 0.85); });
    }).then(function (blob) {
      var ext = blob.type === 'image/webp' ? 'webp' : 'png';
      var name = stampName(isIcon ? 'icon' : 'photo', ext);
      drawerTarget.upload = { blob: blob, url: URL.createObjectURL(blob), path: 'deploy/site/assets/media/cms/' + name, src: '/assets/media/cms/' + name };
      $('img-prev').src = drawerTarget.upload.url;
      setStatus('');
    }).catch(function () { setStatus(''); toast('사진을 읽지 못했습니다. 다른 사진으로 해 보세요.'); });
  }

  function setChange(file, item, ko, tr, upload) {
    var k = key(file, item.type, item.base);
    var sameKo = ko === item.ko;
    var sameTr = !tr || LANGS.every(function (l) { return (tr[l[0]] || '') === ((item.tr || {})[l[0]] || ''); });
    if (sameKo && sameTr && !upload) { changes.delete(k); return; }
    changes.set(k, { file: file, type: item.type, base: item.base, where: item.where, ko: ko, tr: tr, upload: upload || null,
      oldKo: item.ko, trTouched: !sameTr });
  }
  function applyDrawer() {
    var t = drawerTarget;
    if (!t) return;
    t.entries.forEach(function (e, i) {
      var koEl = $('ko-' + i);
      if (!koEl) return;
      var tr = {};
      document.querySelectorAll('#drawer-body [data-i="' + i + '"] textarea.tr').forEach(function (x) { tr[x.dataset.lang] = x.value.trim(); });
      var ko = koEl.value.trim();
      var before = current(e.file, e.item).ko;
      setChange(e.file, e.item, ko, tr);
      // Show it on the page right away.
      (reg.nodesByKey.get(e.key) || []).forEach(function (n) {
        var m = /^(\s*)[\s\S]*?(\s*)$/.exec(n.data);
        n.data = ko ? m[1] + ko + m[2] : '';
      });
      if (e.attr) e.el.setAttribute(e.attr, ko);
      ((reg.wholeByKey && reg.wholeByKey.get(e.key)) || []).forEach(function (w) { w.textContent = ko; });
      if (t.kind === 'image' && t.el && e.item === (t.info && t.info.alt)) t.el.setAttribute('alt', ko);
      reg.texts.forEach(function (list, el) { list.forEach(function (x) { if (x.key === e.key && x.attr) el.setAttribute(x.attr, ko); }); });
      if (before !== ko) reindexText(e, before, ko);
    });
    if (t.kind === 'image' && t.info.item && t.upload) {
      var it = t.info.item;
      if (t.upload === 'reset') {
        setChange(t.info.file, it, it.base, null);
        swapImage(t.info, BASE + it.base);
      } else {
        setChange(t.info.file, it, t.upload.src, null, t.upload);
        swapImage(t.info, t.upload.url);
      }
    }
    closeDrawer();
    markChanged();
    updateCount();
    saveDraft();
    renderList();
  }
  function reindexText(e, before, ko) {
    var idx = reg.idx[e.file];
    if (ko) idx.text.set(ko, e.item);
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
    changes.forEach(function (c, k) {
      if (c.type !== 'text' || c.upload) return;
      (reg.nodesByKey.get(k) || []).forEach(function (n) {
        var m = /^(\s*)[\s\S]*?(\s*)$/.exec(n.data);
        if (n.data.trim() !== c.ko) n.data = c.ko ? m[1] + c.ko + m[2] : '';
      });
    });
  }
  function updateCount() {
    var n = changes.size;
    if ($('chg-n')) $('chg-n').textContent = n;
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
    var list = $('publish-list');
    var stale = 0;
    list.innerHTML = '';
    changes.forEach(function (c) {
      var d = document.createElement('div');
      var what = c.type === 'image' ? '📷 사진 바꿈' : c.type === 'icon' ? '🎨 아이콘 바꿈' : '<del>' + esc(c.oldKo) + '</del> → <ins>' + esc(c.ko || '(지움)') + '</ins>';
      d.innerHTML = '<div class="pg">' + esc(titleOf(c.file)) + ' · ' + esc(c.where) + '</div>' + what;
      list.appendChild(d);
      if (c.type === 'text' && c.ko && c.ko !== c.oldKo && !c.trTouched) stale++;
    });
    $('publish-warn').hidden = !stale;
    $('publish-warn').textContent = '외국어 번역을 고치지 않은 문구가 ' + stale + '개 있습니다. 그 문구는 외국어 페이지에 한국어로 보입니다. 지금 게시하고 번역은 나중에 고쳐도 됩니다.';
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
    var upload = uploads.reduce(function (p, c) {
      return p.then(function () { return b64(c.upload.blob); }).then(function (data) {
        return api('/repos/' + REPO + '/git/blobs', { method: 'POST', body: { content: data, encoding: 'base64' } });
      }).then(function (r) { blobs[c.upload.path] = r.sha; });
    }, Promise.resolve());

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
        var msg = '홈페이지 편집: ' + names.slice(0, 3).join(', ') + (names.length > 3 ? ' 외 ' + (names.length - 3) + '곳' : '') + ' (' + todo.length + '건)';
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
      watchDeploy(sha);
      if (cur.doc && reg) { reg.idx[cur.name] = index(cur.name); reg.idx[COMMON] = index(COMMON); markChanged(); }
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
  function when(iso) {
    var d = new Date(iso), pad = function (x) { return String(x).padStart(2, '0'); };
    return d.getFullYear() + '.' + pad(d.getMonth() + 1) + '.' + pad(d.getDate()) + ' ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }
  function openHistory() {
    closeDrawer();
    drawerTarget = { kind: 'history', entries: [] };
    $('drawer-title').textContent = '고친 기록 · 되돌리기';
    $('drawer-body').innerHTML = '<p class="muted">불러오는 중…</p>';
    $('drawer-apply').hidden = true;
    $('drawer').classList.add('open');
    $('drawer').setAttribute('aria-hidden', 'false');
    api('/repos/' + REPO + '/commits?sha=' + BRANCH + '&path=content&per_page=30').then(function (list) {
      if (!list.length) { $('drawer-body').innerHTML = '<p class="muted">아직 고친 기록이 없습니다.</p>'; return; }
      $('drawer-body').innerHTML = '<p class="muted">게시할 때마다 기록이 남습니다. "되돌리기"를 누르면 그 게시에서 바꾼 글·사진이 바로 전 모습으로 돌아갑니다. 되돌린 것도 기록에 남아서 다시 되돌릴 수 있습니다.</p>' +
        list.map(function (c, i) {
          var msg = c.commit.message.split('\n')[0];
          var who = (c.author && c.author.login) || c.commit.author.name;
          return '<div class="hist"><div class="hist-msg">' + esc(msg) + '</div><div class="hist-meta">' + esc(when(c.commit.author.date)) + ' · ' + esc(who) +
            '</div><button type="button" class="btn btn-ghost hist-undo" data-sha="' + esc(c.sha) + '" data-msg="' + esc(msg) + '">↩ 되돌리기</button></div>';
        }).join('');
      $('drawer-body').querySelectorAll('.hist-undo').forEach(function (b) {
        b.onclick = function () { undo(b.dataset.sha, b.dataset.msg, b); };
      });
    }).catch(function (e) { $('drawer-body').innerHTML = '<p class="warn">기록을 불러오지 못했습니다: ' + esc(e.message) + '</p>'; });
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
              restored++;
              touched = true;
            });
            var name = path.replace(/^content\/pages\/|\.json$/g, '');
            files[name] = now;
            return touched ? { path: path, mode: '100644', type: 'blob', content: JSON.stringify(now, null, 2) + '\n' } : null;
          });
        })).then(function (entries) { return entries.filter(Boolean); });
      }, '되돌리기: ' + msg);
    }).then(function (newSha) {
      if (!newSha) { setStatus(''); toast(skipped ? '그 뒤에 다시 고친 문구라서 되돌리지 않았습니다.' : '이미 되돌려져 있습니다.'); btn.disabled = false; return; }
      toast(restored + '건을 되돌렸습니다.' + (skipped ? ' (' + skipped + '건은 그 뒤에 다시 고쳐서 그대로 두었습니다)' : ''));
      closeDrawer();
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
  $('mode-browse').onclick = function () { mode = 'browse'; closeDrawer(); applyMode(); };
  $('side-q').addEventListener('input', renderList);
  document.querySelectorAll('.chip').forEach(function (b) {
    b.onclick = function () {
      listFilter = b.dataset.f;
      document.querySelectorAll('.chip').forEach(function (x) { x.classList.toggle('on', x === b); });
      renderList();
    };
  });
  $('side-list').addEventListener('click', function (e) {
    var u = e.target.closest('[data-undo]');
    if (u) { discard(u.dataset.undo); return; }
    var b = e.target.closest('[data-k]');
    if (b) openItem(b.dataset.k);
  });
  $('side-x').onclick = function () { $('side').hidden = true; $('side-open').hidden = false; };
  $('side-open').onclick = function () { $('side').hidden = false; $('side-open').hidden = true; };
  function setView(v) {
    $('frame-wrap').classList.toggle('mobile', v === 'mobile');
    $('view-pc').classList.toggle('on', v !== 'mobile'); $('view-pc').setAttribute('aria-pressed', String(v !== 'mobile'));
    $('view-mobile').classList.toggle('on', v === 'mobile'); $('view-mobile').setAttribute('aria-pressed', String(v === 'mobile'));
    setTimeout(renderList, 400);
  }
  $('view-pc').onclick = function () { setView('pc'); };
  $('view-mobile').onclick = function () { setView('mobile'); };
  $('welcome').addEventListener('close', function () { try { localStorage.setItem('ltz-editor-welcome', '1'); } catch (e) { /* ignore */ } });
  $('help-btn').onclick = function () { $('welcome').showModal(); };
  $('drawer-x').onclick = closeDrawer;
  $('drawer-cancel').onclick = closeDrawer;
  $('drawer-apply').onclick = applyDrawer;
  $('publish-btn').onclick = openPublish;
  $('history-btn').onclick = openHistory;
  $('publish-dlg').addEventListener('close', function () { if ($('publish-dlg').returnValue === 'ok') publish(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && $('drawer').classList.contains('open')) closeDrawer();
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && $('drawer').classList.contains('open')) applyDrawer();
  });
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
