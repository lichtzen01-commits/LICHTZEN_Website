// Login relay for the LICHTZEN homepage editor (/admin and /admin/cms) — a Cloudflare Worker.
//
// Two ways to log in:
//
// 1. GitHub account (staff who have one). GitHub Pages has no server, so this Worker does the one step that
//    needs a secret: it trades the GitHub login code for a token and hands the token back to the editor window.
//    Routes: GET /auth -> GitHub login page, GET /callback -> token to the opener window.
//
// 2. Company e-mail (no GitHub account needed). The same code runs as a SECOND Worker that Cloudflare Access
//    protects (Access sends a one-time code to the staff member's e-mail). That Worker's GET /email-login hands
//    the editor the login pass Access issued. The editor then calls this Worker's /gh/... with that pass, and
//    this Worker checks it and does the GitHub call with the company token — only for this one repository,
//    never rewriting history, and writing the staff member's e-mail into every saved change.
//
// Settings (Cloudflare dashboard > Workers > this worker > Settings > Variables and Secrets):
//   ALLOWED_ORIGIN        https://lichtzen01-commits.github.io   which site may receive a login (comma-separated)
//   GITHUB_CLIENT_ID      GitHub OAuth App Client ID              (plain text)       — login 1
//   GITHUB_CLIENT_SECRET  GitHub OAuth App Client secret          (Secret)           — login 1
//   ACCESS_TEAM           Zero Trust team name, e.g. "lichtzen"   (plain text)       — login 2
//   ACCESS_AUD            Access application "Application Audience (AUD) Tag"  (plain text) — login 2
//   ALLOWED_EMAILS        who may edit: "@company.com" for a whole domain and/or full addresses, comma-separated — login 2
//   GITHUB_TOKEN          company GitHub token for this repository (Secret, only on the main Worker) — login 2
//   REPO                  owner/name (optional; default below)
//
// Automatic translation (POST /translate): when staff change a Korean sentence, the editor asks this Worker for
// English, Chinese, Japanese, Hindi and Spanish. It needs a Workers AI binding named AI on the main Worker
// (Settings > Bindings > Add > Workers AI, variable name AI). Only logged-in editors may use it.

const SCOPE = 'public_repo';
const DEFAULT_REPO = 'lichtzen01-commits/LICHTZEN_Website';
const PROTECTED_BRANCH = 'main';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    try {
      if (url.pathname === '/auth') return auth(url, env);
      if (url.pathname === '/callback') return await callback(request, url, env);
      if (url.pathname === '/email-login') return await emailLogin(request, env);
      if (url.pathname.startsWith('/gh/')) return await relay(request, url, env);
      if (url.pathname === '/translate') return await translate(request, env);
    } catch (e) {
      return json(request, env, 500, { message: '로그인 서버 오류: ' + (e && e.message ? e.message : e) });
    }
    return new Response('LICHTZEN CMS login relay', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  },
};

// ------------------------------------------------------------------ 1. GitHub account
function auth(url, env) {
  if (url.searchParams.get('provider') && url.searchParams.get('provider') !== 'github') {
    return new Response('Unsupported provider', { status: 400 });
  }
  const state = crypto.randomUUID();
  const gh = new URL('https://github.com/login/oauth/authorize');
  gh.searchParams.set('client_id', env.GITHUB_CLIENT_ID);
  gh.searchParams.set('redirect_uri', `${url.origin}/callback`);
  gh.searchParams.set('scope', SCOPE);
  gh.searchParams.set('state', state);
  return new Response(null, {
    status: 302,
    headers: {
      location: gh.toString(),
      // The state cookie ties the GitHub answer to this login attempt (protects against forged callbacks).
      'set-cookie': `ltz_cms_state=${state}; Path=/callback; HttpOnly; Secure; SameSite=Lax; Max-Age=600`,
    },
  });
}

async function callback(request, url, env) {
  const code = url.searchParams.get('code');
  const state = url.searchParams.get('state');
  const cookie = (request.headers.get('cookie') || '').match(/(?:^|;\s*)ltz_cms_state=([^;]+)/);
  if (!code || !state || !cookie || cookie[1] !== state) {
    return page(env, 'error', { message: '로그인 확인에 실패했습니다. 관리 화면에서 다시 로그인해 주세요.' });
  }
  const res = await fetch('https://github.com/login/oauth/access_token', {
    method: 'POST',
    headers: { 'content-type': 'application/json', accept: 'application/json', 'user-agent': 'ltz-cms-auth' },
    body: JSON.stringify({
      client_id: env.GITHUB_CLIENT_ID,
      client_secret: env.GITHUB_CLIENT_SECRET,
      code,
      redirect_uri: `${url.origin}/callback`,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (!data.access_token) {
    return page(env, 'error', { message: data.error_description || 'GitHub 로그인에 실패했습니다.' });
  }
  return page(env, 'success', { token: data.access_token, provider: 'github' });
}

// ------------------------------------------------------------------ 2. company e-mail (Cloudflare Access)
async function emailLogin(request, env) {
  const pass = request.headers.get('cf-access-jwt-assertion');
  if (!pass) {
    return page(env, 'error', { message: '이메일 로그인이 아직 설정되지 않았습니다 (Cloudflare Access). 관리자에게 알려 주세요.' });
  }
  let who;
  try { who = await checkPass(pass, env); } catch (e) {
    return page(env, 'error', { message: e.message });
  }
  return page(env, 'success', { token: pass, provider: 'github', email: who });
}

function teamDomain(env) {
  const t = String(env.ACCESS_TEAM || '').trim().replace(/^https?:\/\//, '').replace(/\/.*$/, '');
  if (!t) throw new Error('이메일 로그인 설정(ACCESS_TEAM)이 비어 있습니다.');
  return t.includes('.') ? t : `${t}.cloudflareaccess.com`;
}

function allowedEmail(email, env) {
  const e = String(email || '').toLowerCase();
  const list = String(env.ALLOWED_EMAILS || '').split(',').map((s) => s.trim().toLowerCase()).filter(Boolean);
  return !!e && list.some((a) => (a.startsWith('@') ? e.endsWith(a) : e === a));
}

let certCache = { at: 0, keys: [] };
async function accessKeys(env, refresh) {
  if (!refresh && certCache.keys.length && Date.now() - certCache.at < 3600e3) return certCache.keys;
  const r = await fetch(`https://${teamDomain(env)}/cdn-cgi/access/certs`);
  if (!r.ok) throw new Error('Cloudflare Access 확인 정보를 받지 못했습니다.');
  certCache = { at: Date.now(), keys: (await r.json()).keys || [] };
  return certCache.keys;
}

function b64url(s) {
  s = s.replace(/-/g, '+').replace(/_/g, '/');
  const bin = atob(s + '='.repeat((4 - (s.length % 4)) % 4));
  return Uint8Array.from(bin, (c) => c.charCodeAt(0));
}

// Checks the login pass Cloudflare Access issued: its signature, that it is for our Access application,
// that it has not expired, and that the e-mail is on the list. Returns the e-mail.
async function checkPass(token, env) {
  const parts = String(token).split('.');
  if (parts.length !== 3) throw new Error('로그인 정보가 올바르지 않습니다. 다시 로그인해 주세요.');
  const head = JSON.parse(new TextDecoder().decode(b64url(parts[0])));
  const body = JSON.parse(new TextDecoder().decode(b64url(parts[1])));
  if (head.alg !== 'RS256') throw new Error('로그인 정보가 올바르지 않습니다.');
  let key = (await accessKeys(env)).find((k) => k.kid === head.kid);
  if (!key) key = (await accessKeys(env, true)).find((k) => k.kid === head.kid);
  if (!key) throw new Error('로그인 정보를 확인하지 못했습니다. 다시 로그인해 주세요.');
  const pub = await crypto.subtle.importKey('jwk', key, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
  const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', pub, b64url(parts[2]), new TextEncoder().encode(parts[0] + '.' + parts[1]));
  if (!ok) throw new Error('로그인 정보를 확인하지 못했습니다. 다시 로그인해 주세요.');
  const aud = [].concat(body.aud || []);
  if (!env.ACCESS_AUD || !aud.includes(env.ACCESS_AUD)) throw new Error('다른 화면의 로그인 정보입니다. 다시 로그인해 주세요.');
  if (body.iss !== `https://${teamDomain(env)}`) throw new Error('로그인 정보가 올바르지 않습니다.');
  if (!body.exp || body.exp * 1000 < Date.now()) throw new Error('로그인이 끝났습니다. 다시 로그인해 주세요.');
  if (!allowedEmail(body.email, env)) throw new Error(`${body.email || '이 계정'}은(는) 편집 권한이 없습니다. 관리자에게 요청해 주세요.`);
  return String(body.email).toLowerCase();
}

// What e-mail logins may do, inside /repos/<REPO>: read the repository, and save changes the way the editors
// do (new files and commits, review branches and pull requests for the news editor). Nothing that changes
// settings, people or secrets, and the main branch can only move forward (no force, no deleting it).
const RULES = {
  GET: /^(|\/(contents|git|commits|branches|pulls|issues|labels|compare|statuses|actions\/workflows|actions\/runs|readme)(\/.*)?)$/,
  POST: /^\/(git\/(blobs|trees|commits|refs)|pulls|issues\/\d+\/labels|labels|statuses\/[0-9a-f]+)$/,
  PATCH: /^\/(git\/refs\/heads\/.+|pulls\/\d+|issues\/\d+)$/,
  PUT: /^\/(pulls\/\d+\/merge|contents\/.+|issues\/\d+\/labels)$/,
  DELETE: /^\/(git\/refs\/heads\/.+|contents\/.+|issues\/\d+\/labels(\/.+)?)$/,
};

async function relay(request, url, env) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(request, env) });
  const m = (request.headers.get('authorization') || '').match(/^(?:bearer|token)\s+(.+)$/i);
  if (!m) return json(request, env, 401, { message: '로그인이 필요합니다.' });
  let email;
  try { email = await checkPass(m[1], env); } catch (e) { return json(request, env, 401, { message: e.message }); }
  if (!env.GITHUB_TOKEN) return json(request, env, 500, { message: '저장용 GitHub 토큰(GITHUB_TOKEN)이 설정되지 않았습니다. 관리자에게 알려 주세요.' });

  const path = url.pathname.slice(3);                   // "/repos/…" or "/user"
  if (path === '/user') return json(request, env, 200, { login: email, name: email, email, avatar_url: '' });
  const repo = `/repos/${env.REPO || DEFAULT_REPO}`;
  if (path !== repo && !path.startsWith(repo + '/')) return json(request, env, 403, { message: '이 저장소만 고칠 수 있습니다.' });
  const rest = path.slice(repo.length);
  const method = request.method.toUpperCase();
  if (!RULES[method] || !RULES[method].test(rest)) return json(request, env, 403, { message: '허용되지 않은 작업입니다.' });

  let body = null;
  if (method !== 'GET') {
    body = await request.text();
    let data = {};
    try { data = body ? JSON.parse(body) : {}; } catch (e) { return json(request, env, 400, { message: '요청 내용이 올바르지 않습니다.' }); }
    if (/^\/git\/refs\/heads\//.test(rest)) {
      const branch = decodeURIComponent(rest.replace(/^\/git\/refs\/heads\//, ''));
      if (data.force) return json(request, env, 403, { message: '기록을 덮어쓰는 저장은 할 수 없습니다.' });
      if (method === 'DELETE' && branch === PROTECTED_BRANCH) return json(request, env, 403, { message: '기본 브랜치는 지울 수 없습니다.' });
    }
    if (method === 'POST' && rest === '/git/commits') {
      // Who made the change: the staff member's e-mail goes into the saved change.
      const name = email.split('@')[0];
      const now = new Date().toISOString();
      data.author = { name, email, date: now };
      data.message = String(data.message || '홈페이지 편집') + `\n\n편집: ${email}`;
      body = JSON.stringify(data);
    }
  }

  const headers = {
    authorization: `Bearer ${env.GITHUB_TOKEN}`,
    accept: request.headers.get('accept') || 'application/vnd.github+json',
    'user-agent': 'ltz-cms-relay',
    'x-github-api-version': '2022-11-28',
  };
  if (body != null) headers['content-type'] = 'application/json';
  const gh = await fetch('https://api.github.com' + path + url.search, { method, headers, body });
  const out = new Headers(cors(request, env));
  ['content-type', 'link', 'etag', 'last-modified'].forEach((h) => { const v = gh.headers.get(h); if (v) out.set(h, v); });
  out.set('cache-control', 'no-store');
  return new Response(gh.body, { status: gh.status, headers: out });
}

// ------------------------------------------------------------------ automatic translation
const LANG_NAMES = { en: 'English', zh: 'Simplified Chinese', ja: 'Japanese', hi: 'Hindi', es: 'Spanish' };
const LLM = '@cf/meta/llama-3.3-70b-instruct-fp8-fast';
const MT = '@cf/meta/m2m100-1.2b';
const editorCache = new Map();   // GitHub token -> time it was checked

// Who may translate: an e-mail login pass, or a GitHub login that can edit this repository.
async function editorCheck(token, env) {
  if (String(token).split('.').length === 3) return checkPass(token, env);
  const seen = editorCache.get(token);
  if (seen && Date.now() - seen < 600e3) return 'github';
  const r = await fetch(`https://api.github.com/repos/${env.REPO || DEFAULT_REPO}`, {
    headers: { authorization: `token ${token}`, accept: 'application/vnd.github+json', 'user-agent': 'ltz-cms-relay' },
  });
  const d = r.ok ? await r.json() : null;
  if (!d || !d.permissions || !d.permissions.push) throw new Error('편집 권한이 없습니다. 다시 로그인해 주세요.');
  editorCache.set(token, Date.now());
  return 'github';
}

async function translate(request, env) {
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: cors(request, env) });
  if (request.method !== 'POST') return json(request, env, 405, { message: 'POST only' });
  const m = (request.headers.get('authorization') || '').match(/^(?:bearer|token)\s+(.+)$/i);
  if (!m) return json(request, env, 401, { message: '로그인이 필요합니다.' });
  try { await editorCheck(m[1], env); } catch (e) { return json(request, env, 401, { message: e.message }); }
  if (!env.AI) return json(request, env, 501, { message: '자동 번역이 아직 설정되지 않았습니다 (Workers AI 연결 이름 AI). 관리자에게 알려 주세요.' });
  let data;
  try { data = await request.json(); } catch (e) { return json(request, env, 400, { message: '요청 내용이 올바르지 않습니다.' }); }
  const text = String(data.text || '').trim();
  const langs = (Array.isArray(data.langs) ? data.langs : Object.keys(LANG_NAMES)).filter((l) => LANG_NAMES[l]);
  if (!text) return json(request, env, 200, { tr: Object.fromEntries(langs.map((l) => [l, ''])) });
  if (text.length > 3000) return json(request, env, 400, { message: '문구가 너무 깁니다 (3000자까지).' });

  const out = {};
  // 1) A language model translates all languages at once and keeps product names, model numbers and units.
  try {
    const r = await env.AI.run(LLM, {
      messages: [
        { role: 'system', content: 'You translate Korean website text for LICHTZEN, a Korean maker of industrial UV curing systems, UV LED lamps, IR heaters and UV-C disinfection equipment, for B2B buyers. ' +
          'Translate the user text into: ' + langs.map((l) => `${l} (${LANG_NAMES[l]})`).join(', ') + '. ' +
          'Keep brand names (LICHTZEN, 리트젠 -> LICHTZEN), model numbers, numbers, units, e-mail addresses and URLs unchanged. Natural, concise marketing tone. ' +
          'Keep the same length style: a short label stays a short label; do not add explanations. ' +
          'Reply with only a JSON object whose keys are the language codes and whose values are the translations.' },
        { role: 'user', content: text },
      ],
      max_tokens: Math.min(4000, 400 + text.length * 8),
      temperature: 0.2,
    });
    let reply = r && (r.response ?? r.result ?? r);
    if (typeof reply !== 'string') reply = JSON.stringify(reply);
    const j = JSON.parse(reply.slice(reply.indexOf('{'), reply.lastIndexOf('}') + 1));
    langs.forEach((l) => { if (typeof j[l] === 'string' && j[l].trim() && !/[가-힣]/.test(j[l])) out[l] = j[l].trim(); });
  } catch (e) { /* fall back below */ }
  // 2) Whatever is still missing: a translation model, one language at a time.
  for (const l of langs) {
    if (out[l]) continue;
    try {
      const r = await env.AI.run(MT, { text, source_lang: 'ko', target_lang: l });
      if (r && r.translated_text) out[l] = String(r.translated_text).trim();
    } catch (e) { /* leave it empty */ }
  }
  if (!Object.keys(out).length) return json(request, env, 502, { message: '자동 번역에 실패했습니다. 잠시 뒤 다시 해 주세요.' });
  return json(request, env, 200, { tr: out });
}

function origins(env) {
  return (env.ALLOWED_ORIGIN || '').split(',').map((s) => s.trim()).filter(Boolean);
}
function cors(request, env) {
  const o = request.headers.get('origin');
  const h = {
    'access-control-allow-methods': 'GET, POST, PATCH, PUT, DELETE, OPTIONS',
    'access-control-allow-headers': 'authorization, content-type, accept, cache-control, x-github-api-version',
    'access-control-expose-headers': 'link, etag',
    'access-control-max-age': '600',
    vary: 'origin',
  };
  if (o && origins(env).includes(o)) h['access-control-allow-origin'] = o;
  return h;
}
function json(request, env, status, data) {
  return new Response(JSON.stringify(data), { status, headers: Object.assign({ 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }, cors(request, env)) });
}

// The handshake Decap CMS expects: the popup says "authorizing:github", the editor window answers,
// and the popup sends the result only to that window, and only if it is on an allowed origin.
function page(env, status, content) {
  const allowed = origins(env);
  const msg = `authorization:github:${status}:${JSON.stringify(content)}`;
  const text = status === 'success' ? '로그인되었습니다. 이 창은 자동으로 닫힙니다.' : (content.message || '로그인하지 못했습니다.');
  const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>로그인</title>
<style>body{font:16px/1.6 system-ui,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0;color:#1d232b;padding:16px;text-align:center;word-break:keep-all}</style>
</head><body><p id="m"></p><script>
(function () {
  document.getElementById('m').textContent = ${JSON.stringify(text)};
  var allowed = ${JSON.stringify(allowed)};
  var msg = ${JSON.stringify(msg)};
  function receive(e) {
    if (allowed.indexOf(e.origin) === -1) return;
    window.opener.postMessage(msg, e.origin);
    window.removeEventListener('message', receive, false);
    setTimeout(function () { window.close(); }, ${status === 'success' ? 500 : 6000});
  }
  window.addEventListener('message', receive, false);
  if (window.opener) window.opener.postMessage('authorizing:github', '*');
})();
</script></body></html>`;
  return new Response(html, {
    status: status === 'success' ? 200 : 400,
    headers: {
      'content-type': 'text/html; charset=utf-8',
      'cache-control': 'no-store',
      'set-cookie': 'ltz_cms_state=; Path=/callback; HttpOnly; Secure; SameSite=Lax; Max-Age=0',
    },
  });
}
