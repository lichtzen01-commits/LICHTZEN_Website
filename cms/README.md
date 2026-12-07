# 홈페이지 관리 화면 (/admin)

직원이 홈페이지의 글과 사진을 고치는 화면입니다. 배치와 디자인은 바뀌지 않고, 내용만 바뀝니다.

- 눌러서 고치기: https://lichtzen01-commits.github.io/LICHTZEN_Website/admin/ (`cms/admin/index.html`, `editor.js`)
- 소식·전시회 전용 화면: https://lichtzen01-commits.github.io/LICHTZEN_Website/admin/cms/ (Decap CMS 3.17.3, `cms/admin/cms/`)
- 고친 내용은 이 저장소의 `content/` 폴더에 저장됩니다. 저장소에 올라가면 홈페이지가 자동으로 다시 만들어집니다.

## 고칠 수 있는 것

| 메뉴 | 내용 | 저장 위치 |
|---|---|---|
| 페이지 문구·사진 | 모든 한국어 페이지의 글, 사진, 사진 설명, 검색 결과 제목·설명, 외국어 번역 | `content/pages/*.json` |
| 소식 | 소식 글 쓰기·고치기·삭제 (목록 카드와 글 페이지가 함께 만들어짐) | `content/news/*.json` |
| 전시회 목록 | 전시회 표, 위쪽 강조 카드 3개 | `content/exhibitions.json` |

메뉴·바닥글처럼 모든 페이지에 나오는 부분은 "페이지 문구·사진 > ★ 모든 페이지 공통"에서 한 번만 고치면 됩니다.

## 처음 한 번 설정 (관리자)

GitHub Pages에는 서버가 없어서, 로그인 한 단계만 Cloudflare Worker(무료)가 맡습니다.

### 1. GitHub OAuth App 만들기

1. GitHub → Settings → Developer settings → OAuth Apps → New OAuth App
2. 다음처럼 입력합니다.
   - Application name: `LICHTZEN 홈페이지 관리`
   - Homepage URL: `https://lichtzen01-commits.github.io/LICHTZEN_Website/`
   - Authorization callback URL: `https://<Worker 주소>/callback` (2단계에서 주소를 받은 뒤 고쳐도 됩니다)
3. Client ID를 적어 두고, Generate a new client secret으로 비밀값을 만듭니다.
   비밀값은 채팅·메일·저장소에 붙여 넣지 말고, 3단계의 Cloudflare 화면에만 넣습니다.

### 2. Cloudflare Worker 올리기

`cms/oauth-worker/` 폴더에서:

```bash
npx wrangler login
```

```bash
npx wrangler deploy
```

```bash
npx wrangler secret put GITHUB_CLIENT_SECRET
```

대시보드에서 올려도 됩니다: Workers & Pages → Create → Worker → `worker.js` 내용 붙여넣기 → Deploy.

### 3. Worker 설정값

Cloudflare → 이 Worker → Settings → Variables and Secrets:

| 이름 | 값 | 종류 |
|---|---|---|
| `GITHUB_CLIENT_ID` | 1단계의 Client ID | Text |
| `GITHUB_CLIENT_SECRET` | 1단계의 Client secret | **Secret** |
| `ALLOWED_ORIGIN` | `https://lichtzen01-commits.github.io` | Text |

나중에 자체 도메인(예: www.lichtzen.com)을 쓰면 `ALLOWED_ORIGIN`에 쉼표로 추가합니다.

### 4. 관리 화면에 Worker 주소 적기

`cms/admin/cms/config.yml`의 `base_url`과 `cms/admin/editor.js`의 `AUTH`을 Worker 주소로 바꿉니다.

```yaml
  base_url: https://ltz-cms-auth.<계정이름>.workers.dev
```

### 5. 직원 계정

- 직원마다 GitHub 계정을 만들고 2단계 인증(2FA)을 켜게 합니다.
- 저장소 Settings → Collaborators에서 **Write** 권한으로 초대합니다. 퇴사하면 바로 제거합니다.
- 눌러서 고치기 화면은 `main`에 바로 저장합니다. `main`에 승인 필수 보호 규칙을 걸면 이 화면의 게시가 막히니, 걸지 마세요 (기록은 모두 남습니다).

### 6. 회사 이메일로 로그인 (선택, GitHub 계정 없는 직원용)

직원이 회사 이메일로 받은 6자리 코드로 로그인합니다 (Cloudflare Access, 50명까지 무료).
저장은 회사 GitHub 토큰 하나로 하고, 고친 기록에는 직원 이메일이 남습니다.
같은 `worker.js`를 Worker 두 개로 올립니다.

1. **Zero Trust 시작**: Cloudflare 대시보드 → Zero Trust → 팀 이름 정하기 → Free 요금제.
2. **이메일 코드 로그인 켜기**: Zero Trust → Integrations → Identity providers → Add new → **One-time PIN**.
3. **회사 GitHub 토큰**: GitHub(lichtzen01-commits) → Settings → Developer settings → Fine-grained tokens →
   저장소는 `LICHTZEN_Website` 하나만, 권한은 Contents·Pull requests·Issues 읽기/쓰기, Actions 읽기.
   만료일이 지나면 새로 만들어 4번의 `GITHUB_TOKEN`만 바꿉니다.
4. **기존 Worker `ltz-cms-auth`**: 새 `worker.js`로 바꾸고 변수 추가:

   | 이름 | 값 | 종류 |
   |---|---|---|
   | `ACCESS_TEAM` | 1번의 팀 이름 | Text |
   | `ACCESS_AUD` | 6번의 AUD 값 | Text |
   | `ALLOWED_EMAILS` | `@회사도메인` 또는 이메일들 (쉼표로 구분) | Text |
   | `GITHUB_TOKEN` | 3번의 토큰 | **Secret** |

5. **새 Worker `ltz-cms-login`**: 같은 `worker.js`로 만들고 `ALLOWED_ORIGIN`, `ACCESS_TEAM`, `ACCESS_AUD`, `ALLOWED_EMAILS`만 넣습니다 (토큰은 넣지 않음).
6. **로그인 잠금**: `ltz-cms-login` → Settings → Domains & Routes → workers.dev 옆 **Enable Cloudflare Access** →
   **Manage Cloudflare Access**에서 정책을 "Emails ending in `@회사도메인`"(또는 직원 이메일), 로그인 방법은 One-time PIN으로 둡니다.
   같은 화면의 **Application Audience (AUD) Tag**를 4·5번의 `ACCESS_AUD`에 넣습니다.

직원 추가·삭제는 6번 정책(누가 코드를 받을 수 있나)과 `ALLOWED_EMAILS`(누가 저장할 수 있나)에서 합니다.

### 7. 자동 번역 (한국어를 고치면 외국어 5개 자동)

1. Cloudflare → Workers → **ltz-cms-auth** → **Bindings** → **Add binding** → **Workers AI** → 이름(Variable name) `AI` → Add.
2. 같은 Worker의 코드를 이 저장소의 `cms/oauth-worker/worker.js`로 바꾸고 **Deploy** (`/translate` 기능이 들어 있음).
3. Workers AI는 하루 무료 사용량이 있고, 넘으면 Cloudflare 요금이 붙습니다 (문구 하나 번역은 아주 적은 양).

설정 전에는 편집 화면에 "자동 번역을 못 했습니다"가 뜨고, 그 문구의 외국어 페이지는 그대로 둡니다.

## 보안

- 로그인은 GitHub 계정 또는 회사 이메일 코드(Cloudflare Access)로 합니다. 관리 화면에는 비밀번호나 회사 GitHub 토큰이 저장되지 않습니다.
- 이메일 로그인의 회사 GitHub 토큰은 Worker의 Secret에만 있습니다. Worker는 Access 로그인 증명(서명·만료·허용 이메일)을 확인한 뒤 이 저장소의 글·사진 저장에 필요한 요청만 대신 보냅니다. 강제 덮어쓰기, `main` 삭제, 저장소 설정·권한 변경은 막습니다.
- Worker는 GitHub 로그인 코드를 토큰으로 바꿔 관리 화면 창에만 돌려줍니다. 허용한 주소(`ALLOWED_ORIGIN`)가 아니면 보내지 않고, 아무것도 저장하지 않습니다.
- 권한 범위는 `public_repo`입니다. 저장소에 Write 권한이 없는 사람은 로그인해도 고칠 수 없습니다.
- 관리 화면은 검색엔진에 노출되지 않습니다 (noindex).
- 이 저장소는 공개입니다. 고객 정보, 견적, 계좌 같은 내부 자료는 올리지 마세요.

## 직원 사용법 (눌러서 고치기)

1. https://lichtzen01-commits.github.io/LICHTZEN_Website/admin/ 에서 "GitHub 계정으로 로그인"을 누릅니다. 처음에는 사용 방법 안내가 나옵니다 (프로필 사진 메뉴 → "사용 방법 다시 보기").
2. 실제 홈페이지가 그대로 보입니다. 고칠 글 위에 마우스를 올리면 **파란 점선**과 함께 마지막으로 고친 사람(이메일)과 시간이 보입니다.
3. **글은 누르면 그 자리에서 바로** 지우고 씁니다. **Enter**(또는 다른 곳 누르기) = 저장, **Esc** = 취소, **Shift+Enter** = 줄바꿈.
   - 한국어를 고치면 **영어·중국어·일본어·힌디어·스페인어가 자동으로 번역**됩니다 (아래 "자동 번역 설정").
   - 메뉴·바닥글·상담 채팅은 모든 페이지에 함께 바뀝니다. 입력칸의 회색 안내 글은 칸을 누르면 그 안에서 고칩니다.
   - 그림 속 글자와 사진 설명은 그 자리 아래에 작은 입력칸이 열립니다.
4. **사진·아이콘**은 누르면 바로 파일 고르는 창이 열립니다 (사진 설명이 있으면 "새 사진 고르기 / 사진 설명 고치기"를 고름).
5. 고친 곳은 주황색 테두리로 보입니다 (아직 게시 전). 게시 전 수정은 이 컴퓨터에 임시 저장되어, 창을 닫았다 열어도 남아 있습니다 (새로 올린 사진은 제외).
6. 위쪽 **화면 크기**에서 휴대폰(아이폰·갤럭시), 갤럭시 폴드 접은/펼친 화면, 트라이폴드, 아이패드·아이패드 미니·아이패드 프로, 갤럭시 탭(세로·가로)을 골라 확인합니다. 창보다 크면 줄여서 보여 줍니다.
7. 다 고쳤으면 오른쪽 위 **게시하기**. 고친 문구·자동 번역·고친 사람·시간을 확인하고, 필요 없으면 "이 수정 취소". 3~5분 뒤 홈페이지에 반영됩니다.
8. 맨 위 막대의 "🔒 로그인 중 (이메일)"은 항상 보이고 고치거나 지울 수 없습니다. 게시한 내용에는 이 이메일과 한국 시간이 기록됩니다 (공개 저장소에 남습니다).
9. 소식 글과 전시회 목록은 그 부분을 누르면 전용 편집 화면(/admin/cms/)이 새 탭에서 열립니다.

### 되돌리기

- **한 번의 게시를 되돌리기**: 위쪽 "↩ 고친 기록" → 되돌릴 게시 옆 "되돌리기". 그 게시에서 바꾼 글·사진만 바로 전 모습으로 돌아갑니다. 그 뒤에 다시 고친 문구는 그대로 둡니다. 되돌린 것도 기록에 남아 다시 되돌릴 수 있습니다.
- **한 문구만 되돌리기**: 그 문구를 눌러 처음 문구로 다시 씁니다 (처음 문구로 돌아가면 원래 번역도 돌아옵니다). 사진은 눌러서 "처음 사진으로" → 게시.
- **직원 편집을 시작하기 전 홈페이지 전체**: 커밋 `bcee948` (2026-12-04)에 그대로 보관되어 있습니다.
  - 파일 받기: https://github.com/lichtzen01-commits/LICHTZEN_Website/archive/bcee9486fef983b63708b39fadda591bfdf11cc5.zip
  - 전체 되돌리기(개발자): `git checkout bcee948 -- content` 후 커밋하면 직원이 고친 문구·사진이 모두 처음으로 돌아갑니다.

### 전용 편집 화면 (/admin/cms/, Decap CMS)

소식 글 쓰기, 전시회 목록, 그리고 목록 형태로 모든 문구를 보는 화면입니다. 여기서 저장하면 "작성 중 → 검토 중 → 게시 준비 → 게시" 단계를 거치고, 저장할 때마다 자동 검사(Actions → Check editor changes)가 돌아갑니다.

### 꼭 지켜 주세요

- 외국어는 자동 번역입니다. 중요한 문구(제품명, 인증, 수치)는 게시 전 확인 창에서 번역을 한 번 보고, 고칠 것이 있으면 전용 편집 화면(/admin/cms/)의 번역 칸에서 고칩니다. 자동 번역을 못 한 문구는 검사 결과에 "번역 필요"가 뜹니다.
- 연혁, 수출 국가 수, 수출액, 인증, 고객 사례 같은 사실은 근거가 확인된 것만 씁니다.
- 사진은 회사가 찍었거나 사용 허락을 받은 것만 올립니다. 워터마크·저작권 표시가 있는 사진은 쓰지 않습니다.
- 사진은 가로 1600px 이하 JPG·PNG·WebP를 권장합니다. 큰 JPG·PNG는 게시할 때 WebP로 자동 변환됩니다.
- 항목 오른쪽의 ✕와 끌기 표시는 누르지 않아도 됩니다. 눌러도 홈페이지 문구는 지워지지 않고, 그 항목에 고친 내용만 없어집니다. 문구를 화면에서 없애려면 한국어 칸을 비웁니다.

## 어떻게 동작하나 (개발자용)

- `deploy/site`: 레이아웃과 원래 문구 (개발자가 고침)
- `content/pages/<페이지>.json`: 직원이 고친 문구·사진. 원래 한국어 문구(`base`)를 기준으로 찾아 바꾸므로, 레이아웃을 바꿔도 고친 내용이 유지됩니다. 페이지에서 사라진 문구의 수정은 `orphans`에 보관됩니다.
- `content/_base/`: 마지막 동기화 때의 번역 (직원이 번역을 고쳤는지 판단용)
- 배포할 때(`.github/workflows/deploy-pages.yml`) `scripts/build_deploy.sh`가 `deploy/site`의 복사본에 소식·전시회·직원 수정을 적용하고, 외국어 페이지를 다시 만듭니다. 저장소의 `deploy/site`는 바뀌지 않습니다.
- 개발자가 `deploy/site`를 고친 뒤에는 `scripts/build_all.sh`(마지막에 `cms_sync.py` 실행)로 `content/pages`를 새 문구에 맞춰 갱신하고 함께 커밋합니다.
- 상담 채팅 대화 중에 나오는 말은 `assets/chatbot.js` 안의 한국어 문구를 `_common.json`에 함께 넣어 고치고, 배포 때 `cms_apply.py`가 `chatbot.js`의 `LTZ-CMS-CHAT` 자리에 써 넣습니다. 그림(svg) 속 `<text>` 글자도 일반 문구처럼 고칩니다.
- 소식 글 영역(`data-cms-skip="news"`)과 전시회 표(`data-cms-skip="exhibitions"`)는 페이지 문구 편집에서 빠지고, 각각 소식·전시회 목록 메뉴에서 고칩니다.

### 이 컴퓨터에서 시험하기

```bash
npx decap-server
```

다른 창에서 저장소 루트를 웹 서버로 열고 `cms/admin/` 주소로 들어가면 GitHub 로그인 없이 이 컴퓨터의 파일을 고칩니다 (`local_backend: true`).
