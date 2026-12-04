# 홈페이지 관리 화면 (/admin)

직원이 홈페이지의 글과 사진을 고치는 화면입니다. 배치와 디자인은 바뀌지 않고, 내용만 바뀝니다.

- 주소: https://lichtzen01-commits.github.io/LICHTZEN_Website/admin/
- 프로그램: Decap CMS 3.17.3 (무료, 오픈소스)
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

`cms/admin/config.yml`의 `base_url`을 Worker 주소로 바꿉니다.

```yaml
  base_url: https://ltz-cms-auth.<계정이름>.workers.dev
```

### 5. 직원 계정

- 직원마다 GitHub 계정을 만들고 2단계 인증(2FA)을 켜게 합니다.
- 저장소 Settings → Collaborators에서 **Write** 권한으로 초대합니다. 퇴사하면 바로 제거합니다.
- 권장: Settings → Branches에서 `main`에 보호 규칙을 걸고, 게시 전에 관리자 승인을 받게 합니다.

## 보안

- 로그인은 GitHub 계정으로만 합니다. 관리 화면에는 비밀번호나 토큰이 저장되지 않습니다.
- Worker는 GitHub 로그인 코드를 토큰으로 바꿔 관리 화면 창에만 돌려줍니다. 허용한 주소(`ALLOWED_ORIGIN`)가 아니면 보내지 않고, 아무것도 저장하지 않습니다.
- 권한 범위는 `public_repo`입니다. 저장소에 Write 권한이 없는 사람은 로그인해도 고칠 수 없습니다.
- 관리 화면은 검색엔진에 노출되지 않습니다 (noindex).
- 이 저장소는 공개입니다. 고객 정보, 견적, 계좌 같은 내부 자료는 올리지 마세요.

## 직원 사용법

1. 관리 화면 주소로 가서 "GitHub으로 로그인"을 누릅니다.
2. 왼쪽에서 메뉴를 고릅니다.
   - 페이지 문구·사진: 페이지를 고르면 그 화면의 글과 사진이 위에서부터 순서대로 나옵니다. 항목을 펼쳐 한국어와 외국어 번역을 고칩니다.
   - 소식: "새 소식 글" 버튼으로 씁니다. 주소(영문)는 게시 후 바꾸지 마세요.
3. 위쪽 "저장"을 누르면 바로 게시되지 않고 "작성 중"으로 저장됩니다.
4. 상태를 "검토 중" → "게시 준비"로 바꾸고 "게시"를 누르면 몇 분 뒤 홈페이지에 반영됩니다.
5. 저장하면 GitHub에서 자동 검사가 돌아갑니다. 검사 결과 페이지(Actions → Check editor changes → Summary)에 고칠 점이 나옵니다.

### 꼭 지켜 주세요

- 한국어를 고치면 외국어 번역도 함께 고칩니다. 번역을 비워 두면 외국어 페이지에 한국어가 그대로 나오고, 검사 결과에 "번역 필요"가 뜹니다.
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
- 소식 글 영역(`data-cms-skip="news"`)과 전시회 표(`data-cms-skip="exhibitions"`)는 페이지 문구 편집에서 빠지고, 각각 소식·전시회 목록 메뉴에서 고칩니다.

### 이 컴퓨터에서 시험하기

```bash
npx decap-server
```

다른 창에서 저장소 루트를 웹 서버로 열고 `cms/admin/` 주소로 들어가면 GitHub 로그인 없이 이 컴퓨터의 파일을 고칩니다 (`local_backend: true`).
