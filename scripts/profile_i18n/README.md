# Company Profile 다국어판 생성기

원본 `deploy/site/assets/legacy/f30181a15503.pdf`(영문 회사소개서)의 글자만 바꿔 넣어
디자인을 그대로 둔 중국어·일본어·힌디어·스페인어판을 만듭니다.

- 번역문: `tr.json` (영문 원문 → [zh, ja, hi, es], `=`는 원문 유지)
- 실행: `python3 scripts/profile_i18n/render.py deploy/site/assets/legacy/f30181a15503.pdf deploy/site/assets/catalogs`
- 필요: PyMuPDF, fontTools, Noto Sans CJK / Noto Sans Devanagari / Noto Sans 글꼴
- 결과: `assets/catalogs/f30181a15503-<lang>.pdf` → `build_langs.py`가 외국어 페이지에 자동 연결
- 외국어판 메일 주소는 사이트 규칙대로 itl@lichtzen.com으로 바꿉니다.
