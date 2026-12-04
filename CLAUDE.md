# LICHTZEN_Website

리트젠(LICHTZEN, LTZ) 홈페이지 리뉴얼과 영업 시스템 테스트 저장소입니다. 사용자와는 한국어로 소통합니다.

## 홈페이지를 개선할 때

- 먼저 `docs/reference/README.md`를 읽습니다. 기존 홈페이지 진단, 리뉴얼 제안서, 벤치마킹 사이트, 8주 실행 계획(SEO·GEO 기준)이 요약되어 있습니다. 세부 내용은 같은 폴더의 원본(PDF·PPTX·DOCX)을 확인합니다.
- 두 문서가 다를 때는 최신인 8주 실행 계획 v3를 기본으로 하고, 메뉴처럼 결정이 필요한 항목은 사용자에게 확인합니다.
- 연혁·수출 국가 수·수출액·인증·사례 같은 사실은 근거가 확인된 것만 게시합니다. 제안서의 예시 문구를 실제 사실처럼 쓰지 않습니다.
- 디자인·SEO·GEO·카피·테스트용 스킬이 `.claude/skills/`에 설치되어 있습니다.

## 직원 편집 (관리 화면 /admin)

- 직원은 /admin(실제 홈페이지를 눌러서 고치기, `cms/admin/editor.js`)과 /admin/cms(Decap: 소식·전시회)에서 글·사진·번역을 고칩니다. 안내는 `cms/README.md`.
- 직원 수정은 `content/`(pages·news·exhibitions.json)에 저장되고, 배포 때 `scripts/build_deploy.sh`가 `deploy/site` 복사본에 적용합니다.
- `deploy/site`를 고친 뒤에는 `scripts/build_all.sh`로 다시 만들고(마지막에 `cms_sync.py`) `content/pages`도 함께 커밋합니다. 소식·전시회는 `content/`의 JSON을 고칩니다(`deploy/site`를 직접 고치지 않음).
