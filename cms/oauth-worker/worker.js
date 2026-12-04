// Login relay for the LICHTZEN content editor (Decap CMS at /admin) — a Cloudflare Worker.
//
// GitHub Pages has no server, so this small Worker does the one step that needs a secret: it trades the
// GitHub login code for a token and hands the token back to the /admin window. Nothing is stored here.
//
// Settings (Cloudflare dashboard > Workers > this worker > Settings > Variables and Secrets):
//   GITHUB_CLIENT_ID      the OAuth App's Client ID            (plain text)
//   GITHUB_CLIENT_SECRET  the OAuth App's Client secret         (Secret — never put it in this file)
//   ALLOWED_ORIGIN        https://lichtzen01-commits.github.io  (the site that may receive the token;
//                         several may be given, separated by commas, e.g. when a custom domain is added)
//
// Routes: GET /auth -> GitHub login page,  GET /callback -> token to the opener window.

const SCOPE = 'public_repo';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/auth') return auth(url, env);
    if (url.pathname === '/callback') return callback(request, url, env);
    return new Response('LICHTZEN CMS login relay', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  },
};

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

// The handshake Decap CMS expects: the popup says "authorizing:github", the editor window answers,
// and the popup sends the result only to that window, and only if it is on an allowed origin.
function page(env, status, content) {
  const allowed = (env.ALLOWED_ORIGIN || '').split(',').map((s) => s.trim()).filter(Boolean);
  const msg = `authorization:github:${status}:${JSON.stringify(content)}`;
  const html = `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<title>로그인</title></head><body><p>로그인 처리 중입니다. 이 창은 자동으로 닫힙니다.</p><script>
(function () {
  var allowed = ${JSON.stringify(allowed)};
  var msg = ${JSON.stringify(msg)};
  function receive(e) {
    if (allowed.indexOf(e.origin) === -1) return;
    window.opener.postMessage(msg, e.origin);
    window.removeEventListener('message', receive, false);
    setTimeout(function () { window.close(); }, 500);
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
