"""Make English, Chinese, Japanese, Hindi and Spanish versions of the Korean PDF catalogs on the resources page.

Usage: python3 scripts/catalog_i18n.py deploy/site      (run after build_langs.py, which links the files)

The Korean catalogs are designed pages saved as images (no text layer), so OCR cannot be trusted. Each catalog is
described below as structured content (Korean text read from the page, tables, chart data) plus image crops taken
straight from the original PDF. Text is translated with the site dictionary (docs/i18n/<lang>.json via
scripts/i18n_dict.js), so wording matches the website and missing phrases are reported like the site build.
Pages are laid out in HTML in the catalog's own style and printed to PDF with Playwright (Chromium).
Output: assets/catalogs/<pdf name>-<lang>.pdf  (build_langs.py points the foreign pages' download links there).
To add a catalog: add an entry to CATALOGS (read the page images, write the Korean text, give crop boxes).
"""
import html
import json
import os
import subprocess
import sys
import tempfile

import fitz  # PyMuPDF
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANGS = ["en", "zh", "ja", "hi", "es"]
e = html.escape
V = 2.4  # crop boxes below are in 900x1300 "view" coordinates of a 2160x3120 page image

CONTACT = {  # overseas contacts on foreign versions (ltz@ is the domestic address)
    "web": "www.lichtzen.com", "mail": "itl@lichtzen.com", "tel": "+82-70-4088-6117",
    "addr": "2, Gugunpo 3-gil, Gunpo-si, Gyeonggi-do 15842, Korea", "name": "LICHTZEN Co., Ltd.",
}

# ------------------------------------------------------------------ catalog content (Korean, read from the pages)
FAR_UVC = {
    "pdf": "assets/legacy/9f9d0b83d1bc.pdf",
    "band": ("Far-UVC", "Safe Disinfection in Occupied Spaces", "Wonder-Ray® Far-UVC(222nm)"),
    "pages": [
        [("h2", "사람이 있는 공간에서도 운영 가능"),
         ("ul", ["UV-C LED(파장 275nm) 또는 UV-C 램프(파장 254nm) 대비 피부와 눈에 안전",
                 "사람이 있는 공간에서 공기 및 표면 지속적 살균 가능",
                 "살균 효과는 기존 UV 램프와 동등 (동일 광량 기준)"]),
         ("cols", [
             [("h2", "피부에 안전"),
              ("figlabels", (0, (35, 335, 440, 722)), [
                  ((175, 340, 292, 398), "Far-UVC 222nm"), ((305, 340, 440, 400), "기존 자외선 254/275nm"),
                  ((48, 478, 215, 546), "표피 세포"), ((48, 548, 248, 624), "편평 상피 세포"),
                  ((52, 664, 308, 720), "기저 세포")])],
             [("h2", "Far-UVC 살균 테스트"),
              ("p", "리트젠 결과 (30cm, 13분, 시험기관: KCL)"),
              ("ul", ["<i>E. coli</i> : 99.9% 살균", "<i>S. enterica</i> : 99.9% 살균"]),
              ("pics", [((0, (510, 410, 630, 540)), "Far-UVC 비조사"), ((0, (697, 410, 830, 540)), "조사량 27mJ/cm²")]),
              ("table", [["TLV¹⁾ (mJ/cm²)", "피부", "눈"], ["Far-UVC (222nm)", "479", "161"], ["기존 자외선 (254nm)", "10", "6"]]),
              ("small", "1) TLV(허용 노출 한계치)는 미국 산업위생학회(ACGIH)에서 제정")]]),
         ("h2", "Far-UVC 적용 가능 장소"),
         ("grid3", [((0, b), cap) for b, cap in [
             ((35, 782, 293, 918), "병원 & 헬스케어"), ((320, 782, 580, 918), "대중교통"), ((606, 782, 866, 918), "자동차 실내"),
             ((35, 950, 293, 1077), "학교 & 사무실"), ((320, 950, 580, 1077), "카페"), ((606, 950, 866, 1077), "치과병원"),
             ((35, 1107, 293, 1236), "식·음료 사업장"), ((320, 1107, 580, 1236), "헬스클럽 & 피트니스센터"),
             ((606, 1107, 866, 1236), "축사 (가축 전염병 예방)")]])],
        [("h1", "LTZ Far-UVC 데이터"),
         ("cols", [
             [("h2", "스펙트럼"), ("pic", (1, (40, 220, 415, 505)), "")],
             [("h2", "LTZ Far-UVC (타입 A)"), ("pic", (1, (570, 238, 720, 322)), "구조 및 디자인"),
              ("pics", [((1, (478, 362, 655, 458)), "Far-UVC 램프 (플랫 타입)"), ((1, (668, 362, 848, 458)), "컴팩트한 파워 모듈")])]]),
         ("cols", [
             [("h2", "스펙 (타입 A)"),
              ("ul", ["입력 전원 : DC 12V", "소비 전력 : 6W", "UV-C 광 세기 : 500μW/cm² (거리 5cm), 30μW/cm² (거리 30cm)",
                      "크기 : 40 × 60 × 70mm", "수명 : 10,000시간 이상"])],
             [("h2", "고객을 위한 핵심 가치"),
              ("icons", [((1, (505, 563, 618, 645)), "살균"), ((1, (690, 563, 775, 648)), "안전"),
                         ((1, (520, 693, 602, 752)), "소형"), ((1, (695, 692, 770, 755)), "긴 수명")])]]),
         ("h2", "LTZ Far-UVC 모델 라인업 (용도별)"),
         ("modeltable", [["", "타입 A", "타입 B", "타입 C"], ["적용 장소", "작은 공간", "실내용", "넓은 공간"],
                         ["소비 전력", "~6W", "~12W", "~30W"]],
          [(1, (262, 945, 432, 1077)), (1, (466, 945, 605, 1077)), (1, (643, 945, 840, 1077))]),
         ("footer",)],
    ],
}

WONDER_RAY = {
    "pdf": "assets/legacy/d9b03e07405b.pdf",
    "band": ("UV-C", "Automated Room Disinfection System", "Wonder-Ray®-S8W4"),
    "pages": [
        [("cover", "UV-C 의료환경 자동화 소독기", "UV-C Automated Room Disinfection System", (0, (240, 340, 660, 1010)),
          "사용 편의성, 확실한 안전, 지속적 사용을 위한 “방역 / 감염전파 차단 / UV 살균” 솔루션", (0, (360, 1150, 540, 1270)))],
        [("h1c", "UV-C 의료환경 자동화 소독기<br/>Wonder-Ray®-S8W4"),
         ("features", (1, (250, 330, 660, 1060)), [
             ("적정 조사량 제공", ["시뮬레이션을 통한 병실 크기와 구조에 따른 적정 조사량 제공"]),
             ("날개형 상부 램프 (특허 보유)", ["사각지대를 최소화한 소독 설계", "자동 상승·하강 구조로 이동·보관 편의성 향상"]),
             ("표시등 상태", ["백색 점등 : 대기 상태", "청색 점멸 : 소독 준비 상태", "청색 점등 : 소독 중", "적색 점등 : 알람"]),
             ("사용 편의성", ["기본 : 본체 터치패널 / 리모컨", "옵션 : 스마트폰(설치 프로그램 제공) / 태블릿(프로그램 설치된 태블릿 제공)"]),
             ("비산방지 필름 적용", ["램프 파손 시 유리 조각의 비산을 방지하는 안전장치"]),
             ("사용 환경을 고려한 자유로운 이동", ["UV 조사 간섭 없는 램프 보호 및 이동용 고강도 손잡이", "의료 환경용 바퀴 적용"]),
             ("360° 모션 감지 센서", ["UV 조사 중 인체 감지 시 램프 전원을 차단하는 안전장치"])])],
        [("h2", "살균력 시험"),
         ("ul", ["대상 장비 : Wonder-Ray®-S8W4", "살균 조건 : 살균력 99.999% 이상 (측정 위치 : 수평면, 거리 2m, 높이 1m)",
                 "테스트 방법 : BS 8628:2022 (유럽 표준에 의한 자체 실험)"]),
         ("bars", [("S. aureus", 6, 6), ("E. coli", 5, 5), ("C. difficile", 5, 5), ("C. albicans", 5.6, 6), ("M. peregrinum", 5.1, 5.8)],
          [((2, (712, 333, 810, 425)), "소독 후"), ((2, (712, 485, 810, 578)), "10⁶개의 세균")]),
         ("h2", "임상평가 결과"),
         ("p", "<b>UV-C 소독기는 일반 청소 소독보다 병실 내 모든 곳에서 높은 살균력을 보였습니다.</b>"),
         ("p", "장소 : 종합병원 4곳, 장기요양시설 2곳"),
         ("clinic", ["chart-before", "chart-after", "chart-uvc"], ["청소 전", "일반 청소 후", "UV-C 소독 후"]),
         ("small", "출처 : 의료환경에 적합한 자외선 소독기 개발과 임상평가 보고서 (2024년)")],
        [("h2", "Specification"),
         ("spec", [("램프 타입 (살균 파장)", "UV-C 램프 (254nm)"), ("램프 길이 × 램프 수량", "상부 : 40cm × 4ea / 하부 : 105cm × 8ea"),
                   ("살균력", "> 99.999% (5 Log)"), ("제품 크기 (cm)", "SIZE"), ("소비 전력", "1,850W (AC220V)"),
                   ("장비 작동 방법", "기본 : 터치 패널, 리모컨 / 옵션 : 태블릿, 스마트폰"),
                   ("안전 대책", "모션 센서 (인체·동물) / 비상 정지 버튼"), ("제품 인증", "KC 인증 (Korea Certificate Mark)"),
                   ("지식재산권", "기능 특허 (등록번호 : 10-2771631)<br/>디자인 특허 (등록번호 : 30-1329825)")]),
         ("h3", "Wonder-Ray® 시리즈 (추가 모델)"),
         ("ul", ["Wonder-Ray-S8 (중형)", "Wonder-Ray-S4 (소형)"]),
         ("h3", "참고"),
         ("ul", ["실제 사용 환경에 따라 살균 효과가 다를 수 있습니다.", "안전을 위해 사람이 없는 공간에서만 기기를 작동하십시오.",
                 "작동 중 기기를 직접 바라보거나 신체 일부를 노출하지 마십시오."]),
         ("footer",)],
    ],
}
SIZE_ROWS = [("", "최대 직경", "최대 높이"), ("작동 시", "115 (상부 기준)", "225"), ("보관 시", "66 (하부 기준)", "159")]

CATALOGS = [FAR_UVC, WONDER_RAY]
FOOTER_CROPS = ((3, (35, 1088, 240, 1265)), (3, (655, 1105, 875, 1270)))  # building photo and logo (page 4 of the 254nm catalog)

CSS = """
@page{size:540pt 780pt;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Noto Sans CJK KR','Noto Sans Devanagari','Noto Sans',sans-serif;color:#1d232a;font-size:9.6pt;line-height:1.45}
:lang(zh) body,body:lang(zh){font-family:'Noto Sans CJK SC','Noto Sans',sans-serif}
.page{width:540pt;height:780pt;position:relative;overflow:hidden;page-break-after:always;display:flex;flex-direction:column}
.band{background:#71aa35;color:#fff;padding:10pt 22pt 8pt;display:flex;justify-content:space-between;align-items:center}
.band b{display:block;font-size:15pt;line-height:1.15}.band small{font-size:9pt;opacity:.95}.band .co{font-size:15pt;font-weight:800;text-align:right;max-width:170pt;line-height:1.1}
.body{padding:12pt 22pt 14pt;flex:1;display:flex;flex-direction:column;gap:7pt}
h1{font-size:18pt;line-height:1.2}h1.c{text-align:center}
h2{font-size:13pt;border-left:4pt solid #71aa35;padding-left:7pt;line-height:1.2;margin-top:3pt}
h3{font-size:11pt;margin-top:4pt}
ul{padding-left:12pt}li{margin:1pt 0}p{}.small{font-size:7.4pt;color:#555}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:14pt}.cols>div{display:flex;flex-direction:column;gap:6pt}
img{display:block;max-width:100%}
.fig{position:relative}.fig img{width:100%}
.lab{position:absolute;background:#fff;border-radius:3pt;padding:1pt 4pt;font-weight:800;font-size:8.6pt;line-height:1.2;color:#1d232a;display:flex;align-items:center;justify-content:center;text-align:center}
.pics{display:flex;gap:8pt}.pics figure{flex:1;text-align:center;font-size:8pt;font-weight:700}.pics img{margin:0 auto 3pt;max-height:80pt}
figure.one{text-align:center;font-size:8.4pt;font-weight:700}figure.one img{margin:0 auto 3pt;max-height:130pt}
table{border-collapse:collapse;width:100%;font-size:8.6pt}td,th{border:.7pt solid #b9c0c6;padding:3pt 5pt;text-align:center}th{background:#eef1f4}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:6pt}.grid3 figure{border-radius:3pt;overflow:hidden}.grid3 img{width:100%;height:62pt;object-fit:cover}
.grid3 figcaption{background:#71aa35;color:#fff;font-weight:700;font-size:8pt;text-align:center;padding:2pt}
.icons{display:grid;grid-template-columns:1fr 1fr;gap:8pt;text-align:center;font-weight:800;font-size:9pt}.icons img{height:34pt;margin:0 auto 2pt}
.mt img{max-height:60pt;margin:0 auto}
.cover{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:space-between;text-align:center;padding:26pt 30pt}
.cover h1{font-size:25pt}.cover .sub{font-size:12pt;font-weight:700;margin-top:4pt}.cover .hero{max-height:390pt}.cover .tag{font-size:11pt;font-weight:700}.cover .logo{height:60pt}
.feat{display:grid;grid-template-columns:1fr 175pt 1fr;gap:10pt;align-items:center;flex:1}.feat .prod{max-height:470pt;margin:0 auto}
.feat .side{display:flex;flex-direction:column;gap:12pt}.feat .card{border-top:2pt solid #71aa35;padding-top:4pt}.feat .card b{font-size:10.6pt;display:block;margin-bottom:2pt}
.feat .card ul{font-size:8.6pt}
.bars{display:flex;gap:12pt;align-items:center}.bars svg{flex:1}.bars .pics{flex-direction:column;width:90pt}
.legend{font-size:8pt;text-align:center}.legend i{display:inline-block;width:8pt;height:8pt;margin:0 3pt 0 10pt;vertical-align:-1pt}
.clinic{display:grid;grid-template-columns:repeat(3,1fr);gap:8pt}.clinic figure{text-align:center;font-weight:800;font-size:9pt}.clinic img{width:100%;border-radius:4pt;margin-bottom:2pt}
.spec th{width:34%;background:#f3f5f7}.spec td{text-align:left}.spec table.in td,.spec table.in th{text-align:center}
.footer{margin-top:auto;display:grid;grid-template-columns:90pt 1fr 110pt;gap:12pt;align-items:center;border-top:1pt solid #e1e5e9;padding-top:8pt}
.footer .co{border-left:3pt solid #71aa35;padding-left:8pt;font-size:8.6pt;line-height:1.5}.footer .co b{font-size:12pt}
"""


def dict_for(lang):
    out = subprocess.run(["node", os.path.join(REPO, "scripts/i18n_dict.js"), os.path.join(REPO, "deploy/site"), lang],
                         capture_output=True, text=True, check=True, cwd=REPO).stdout
    return json.loads(out)


class Book:
    def __init__(self, cat, lang, D, tmp, missing):
        self.cat, self.lang, self.D, self.tmp, self.missing = cat, lang, D, tmp, missing
        self.doc = fitz.open(os.path.join(REPO, "deploy/site", cat["pdf"]))
        self.page_imgs = {}
        self.n = 0
        self.tag = f"{lang}-{os.path.splitext(os.path.basename(cat['pdf']))[0]}"  # temp file names must not collide between books

    def t(self, s):  # translate a Korean string (inline tags kept)
        import re
        if not re.search("[가-힣]", s):
            return s
        key = re.sub(r"<[^>]+>", "", s).strip() if s.startswith("<b>") else s
        v = self.D.get(s) or self.D.get(key)
        if v is None:
            self.missing.add(s)
            return s
        return f"<b>{v}</b>" if s.startswith("<b>") and not v.startswith("<b>") else v

    def page_img(self, i, doc=None):
        doc = doc or self.doc
        k = (id(doc), i)
        if k not in self.page_imgs:
            xref = doc[i].get_images(full=True)[0][0]
            pix = fitz.Pixmap(doc, xref)
            p = os.path.join(self.tmp, f"{self.tag}-p{len(self.page_imgs)}.png")
            pix.save(p)
            self.page_imgs[k] = Image.open(p).convert("RGB")
        return self.page_imgs[k]

    def crop(self, ref, doc=None):
        i, (x0, y0, x1, y1) = ref
        im = self.page_img(i, doc).crop((int(x0 * V), int(y0 * V), int(x1 * V), int(y1 * V)))
        self.n += 1
        p = os.path.join(self.tmp, f"{self.tag}-c{self.n}.jpg")
        if max(im.size) > 1400:  # print size is at most ~5 in, so 1400 px is plenty
            im.thumbnail((1400, 1400))
        im.save(p, quality=84)
        return "file://" + p, im.size

    def footer(self):
        wr = fitz.open(os.path.join(REPO, "deploy/site", WONDER_RAY["pdf"]))
        b, _ = self.crop(FOOTER_CROPS[0], wr)
        lg, _ = self.crop(FOOTER_CROPS[1], wr)
        c = CONTACT
        return (f'<div class="footer"><img src="{b}"/><div class="co"><b>{c["name"]}</b><br/>Homepage : {c["web"]}<br/>'
                f'E-mail : {c["mail"]}<br/>T : {c["tel"]}<br/>{c["addr"]}</div><img src="{lg}"/></div>')

    def block(self, b):
        k = b[0]
        t = self.t
        if k == "h1":
            return f"<h1>{t(b[1])}</h1>"
        if k == "h1c":
            return '<h1 class="c">' + "<br/>".join(t(x) for x in b[1].split("<br/>")) + "</h1>"
        if k in ("h2", "h3"):
            return f"<{k}>{t(b[1])}</{k}>"
        if k == "p":
            return f"<p>{t(b[1])}</p>"
        if k == "small":
            return f'<p class="small">{t(b[1])}</p>'
        if k == "ul":
            return "<ul>" + "".join(f"<li>{t(x)}</li>" for x in b[1]) + "</ul>"
        if k == "cols":
            return '<div class="cols">' + "".join("<div>" + "".join(self.block(x) for x in col) + "</div>" for col in b[1]) + "</div>"
        if k == "pic":
            src, _ = self.crop(b[1])
            return f'<figure class="one"><img src="{src}"/>{t(b[2]) if b[2] else ""}</figure>'
        if k == "pics":
            return '<div class="pics">' + "".join(f'<figure><img src="{self.crop(r)[0]}"/>{t(cap)}</figure>' for r, cap in b[1]) + "</div>"
        if k == "figlabels":
            (pi, box), labels = b[1], b[2]
            src, (w, h) = self.crop((pi, box))
            bx0, by0 = box[0], box[1]
            bw, bh = box[2] - box[0], box[3] - box[1]
            labs = "".join(
                f'<span class="lab" style="left:{(x0 - bx0) / bw * 100:.1f}%;top:{(y0 - by0) / bh * 100:.1f}%;'
                f'width:{(x1 - x0) / bw * 100:.1f}%;height:{(y1 - y0) / bh * 100:.1f}%">{t(txt)}</span>'
                for (x0, y0, x1, y1), txt in labels)
            return f'<div class="fig"><img src="{src}"/>{labs}</div>'
        if k == "table":
            rows = b[1]
            return "<table><tr>" + "".join(f"<th>{t(c)}</th>" for c in rows[0]) + "</tr>" + "".join(
                "<tr>" + "".join(f"<td>{t(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</table>"
        if k == "grid3":
            return '<div class="grid3">' + "".join(
                f'<figure><img src="{self.crop(r)[0]}"/><figcaption>{t(cap)}</figcaption></figure>' for r, cap in b[1]) + "</div>"
        if k == "icons":
            return '<div class="icons">' + "".join(f'<div><img src="{self.crop(r)[0]}"/>{t(cap)}</div>' for r, cap in b[1]) + "</div>"
        if k == "modeltable":
            rows, imgs = b[1], b[2]
            body = "".join("<tr>" + f"<th>{t(r[0])}</th>" + "".join(f"<td>{t(c)}</td>" for c in r[1:]) + "</tr>" for r in rows[1:])
            pics = f'<tr class="mt"><th>{t("제품 이미지")}</th>' + "".join(f'<td><img src="{self.crop(r)[0]}"/></td>' for r in imgs) + "</tr>"
            return "<table><tr>" + "".join(f"<th>{t(c)}</th>" for c in rows[0]) + "</tr>" + body + pics + "</table>"
        if k == "cover":
            _, title, sub, hero, tag, logo = b
            return (f'<div class="cover"><div><h1>{t(title)}</h1><div class="sub">{sub}</div></div>'
                    f'<img class="hero" src="{self.crop(hero)[0]}"/><div class="tag">{t(tag)}</div><img class="logo" src="{self.crop(logo)[0]}"/></div>')
        if k == "features":  # the page photo has callout lines drawn over it: use the clean product photo
            src = "file://" + os.path.join(REPO, "deploy/site/assets/media/uvc/wonder-ray-s8w4.webp")
            cards = [f'<div class="card"><b>{t(h)}</b><ul>{"".join(f"<li>{t(x)}</li>" for x in pts)}</ul></div>' for h, pts in b[2]]
            return (f'<div class="feat"><div class="side">{"".join(cards[:4])}</div><img class="prod" src="{src}"/>'
                    f'<div class="side">{"".join(cards[4:])}</div></div>')
        if k == "bars":
            data, pics = b[1], b[2]
            W, H, base, top = 360, 170, 140, 20
            scale = (base - top) / 6
            g = [f'<line x1="30" x2="{W}" y1="{base - v * scale}" y2="{base - v * scale}" stroke="#ddd"/><text x="22" y="{base - v * scale + 3}" font-size="8" text-anchor="end">{v}</text>' for v in (0, 2, 4, 6)]
            bw = 16
            for i, (name, a, c) in enumerate(data):
                x = 45 + i * 58
                for j, (v, col) in enumerate(((a, "#2f7fc1"), (c, "#e8921f"))):
                    xx = x + j * (bw + 2)
                    g.append(f'<rect x="{xx}" y="{base - v * scale}" width="{bw}" height="{v * scale}" fill="{col}"/>'
                             f'<text x="{xx + bw / 2}" y="{base - v * scale - 3}" font-size="7.5" text-anchor="middle">{v}</text>')
                g.append(f'<text x="{x + bw + 1}" y="{base + 12}" font-size="7.5" font-style="italic" text-anchor="middle">{name}</text>')
            g.append(f'<text x="8" y="{(base + top) / 2}" font-size="8" transform="rotate(-90 8 {(base + top) / 2})" text-anchor="middle">{t("Log 감소")}</text>')
            g.append(f'<text x="{W / 2}" y="{base + 28}" font-size="8.5" font-weight="700" text-anchor="middle">{t("병원균 종류")}</text>')
            pass
            svg = f'<svg viewBox="0 0 {W} {H + 4}" xmlns="http://www.w3.org/2000/svg">{"".join(g)}</svg>'
            legend = (f'<p class="legend"><i style="background:#2f7fc1"></i>{t("15분 노출")}<i style="background:#e8921f"></i>{t("30분 노출")}</p>')
            return f'<div class="bars"><div style="flex:1">{svg}{legend}</div>' + self.block(("pics", pics)) + "</div>"
        if k == "clinic":
            base = os.path.join(REPO, "deploy/site/assets/media/uvc/")
            return '<div class="clinic">' + "".join(f'<figure><img src="file://{base}{n}.webp"/>{t(c)}</figure>' for n, c in zip(b[1], b[2])) + "</div>"
        if k == "spec":
            rows = []
            for a, v in b[1]:
                if v == "SIZE":
                    inner = '<table class="in">' + "".join("<tr>" + "".join(f"<td>{t(c)}</td>" for c in r) + "</tr>" for r in SIZE_ROWS) + "</table>"
                    rows.append(f"<tr><th>{t(a)}</th><td style='padding:0'>{inner}</td></tr>")
                else:
                    rows.append(f"<tr><th>{t(a)}</th><td>" + "<br/>".join(t(x) for x in v.split("<br/>")) + "</td></tr>")
            return f'<div class="spec"><table><tr><th>{t("항목")}</th><th>Wonder-Ray®-S8W4</th></tr>{"".join(rows)}</table></div>'
        if k == "footer":
            return self.footer()
        raise ValueError(k)

    def html(self):
        a, b, c = self.cat["band"]
        band = f'<div class="band"><div><b>{a}</b><b>{b}</b><small>{c}</small></div><div class="co">{CONTACT["name"]}</div></div>'
        pages = []
        for pg in self.cat["pages"]:
            cover = pg[0][0] == "cover"
            inner = "".join(self.block(x) for x in pg)
            pages.append(f'<section class="page">{band}{inner if cover else f"<div class=body>{inner}</div>"}</section>')
        return f'<!doctype html><html lang="{self.lang}"><head><meta charset="utf-8"/><style>{CSS}</style></head><body>{"".join(pages)}</body></html>'


def main(site):
    out_dir = os.path.join(site, "assets/catalogs")
    os.makedirs(out_dir, exist_ok=True)
    missing = {}
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for lang in LANGS:
            D = dict_for(lang)
            miss = set()
            for cat in CATALOGS:
                book = Book(cat, lang, D, tmp, miss)
                name = os.path.splitext(os.path.basename(cat["pdf"]))[0]
                hp = os.path.join(tmp, f"{lang}-{name}.html")
                open(hp, "w", encoding="utf-8").write(book.html())
                jobs.append([hp, os.path.abspath(os.path.join(out_dir, f"{name}-{lang}.pdf"))])
            missing[lang] = sorted(miss)
        # print with the Playwright Chromium that node already has (the Python package is not installed)
        js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
              "for(const [h,o] of JSON.parse(process.argv[1])){const p=await b.newPage();await p.goto('file://'+h,{waitUntil:'networkidle'});"
              "await p.pdf({path:o,width:'7.5in',height:'10.8333in',printBackground:true});await p.close();}await b.close();})()")
        subprocess.run(["node", "-e", js, json.dumps(jobs)], check=True)
    m = {l: v for l, v in missing.items() if v}
    path = os.path.join(REPO, "docs/i18n/catalog_missing.json")
    if m:
        json.dump(m, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif os.path.exists(path):
        os.remove(path)
    print("catalogs:", len(CATALOGS), "x", len(LANGS), "languages; untranslated:", {l: len(v) for l, v in missing.items()})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
