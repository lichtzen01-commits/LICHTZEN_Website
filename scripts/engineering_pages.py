"""Build the ENGINEERING and PROJECTS pages.

Usage: python3 scripts/engineering_pages.py deploy/site      (run before apply_nav.py)

Facts come from docs/reference/company_facts.md (Company Profile 2026, LichtzenProfile 2026.11):
facilities, design tools, analysis work, measuring equipment and the equipment cases (no customer names).
Photos are frames captured from LICHTZEN's own YouTube videos (assets/media/eng/), cropped to drop captions.
The page shell (head, header, footer) is copied from an existing page, so the regular pipeline finishes each page.
"""
import html
import os
import re
import sys

M = "/assets/media/eng/"
ARROW = '<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"></path></svg>'
e = html.escape


def img(name, alt, w, h, eager=False, cls=""):
    c = f' class="{cls}"' if cls else ""
    lazy = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img alt="{e(alt)}"{c} decoding="async" height="{h}" {lazy} sizes="(max-width: 900px) 100vw, 50vw" '
            f'src="{M}{name}.webp" srcset="{M}{name}-640.webp 640w, {M}{name}.webp 1200w" width="{w}"/>')


def loop(name, label, w, h):
    """Short muted clip that plays like a GIF (cut from LICHTZEN's own videos); the poster shows first."""
    return (f'<video aria-label="{e(label)}" autoplay="" class="eng-loop" height="{h}" loop="" muted="" playsinline="" '
            f'poster="{M}{name}.webp" preload="none" width="{w}"><source src="{M}{name}.mp4" type="video/mp4"/></video>')


def link(href, text, cls="inline-link"):
    return f'<a class="{cls}" href="{href}">{text}{ARROW}</a>'


def top(eyebrow, h1, lead, crumb, photo=None):
    bc = ('<a href="/">HOME</a><svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg>'
          f"<span>{crumb}</span>")
    pic = f'<div class="eng-hero-img">{photo}</div>' if photo else ""
    return (f'<section class="page-top eng-top{" has-photo" if photo else ""}"><div class="container eng-top-grid"><div>'
            f'<nav aria-label="현재 위치" class="breadcrumb">{bc}</nav>'
            f'<div class="eyebrow">{eyebrow}</div><h1>{h1}</h1><p>{lead}</p></div>{pic}</div></section>')


def section(inner, cls="", sid=""):
    i = f' id="{sid}"' if sid else ""
    return f'<section class="b2b-section eng-sec {cls}"{i}><div class="container">{inner}</div></section>'


def head(eyebrow, h2, p=""):
    return f'<div class="section-head eng-head"><span class="eyebrow">{eyebrow}</span><h2>{h2}</h2>{f"<p>{p}</p>" if p else ""}</div>'


def cta(title, text, product):
    return section(f'<div class="eng-cta"><div><h2>{title}</h2><p>{text}</p></div>'
                   + link(f"/contact/?need=system&amp;product={e(product)}", "엔지니어 상담 요청", "button")
                   + "</div>", "eng-cta-sec")


# ---------------------------------------------------------------- engineering
STATS = [("1995", "설립 이후 광원·장비 제조"), ("22대", "광측정 장비"), ("14%", "연구개발 인력 비율"), ("18건", "등록 특허")]

ANALYSIS_REAL = ('<figure class="eng-fx eng-fx-real">'
                 '<video aria-label="경화기 램프 냉각 해석 영상" autoplay="" class="eng-loop" height="394" loop="" muted="" playsinline="" '
                 f'poster="{M}cfd-lamp-cooling.webp" preload="none" width="784"><source src="{M}cfd-lamp-cooling.mp4" type="video/mp4"/></video>'
                 '<figcaption>경화기 램프 하우징의 냉각 공기 흐름과 온도 분포 (리트젠 열유동 해석)</figcaption></figure>')

STEPS = [
    ("design", "01", "DESIGN", "설계", "소재와 공정 조건에서 광원과 장비 구성을 정합니다.",
     ["소재·조사 폭·이송 속도·설치 공간 조건 검토", "AutoCAD·Inventor·SolidWorks로 기구와 장비 설계",
      "램프 길이 최대 2,500mm까지 맞춤 사양 설계", "웹에서 램프 사양을 3D로 그려 보는 설계 도구 제공"],
     img("design", "3D 설계 화면을 보며 장비 구조를 검토하는 엔지니어", 960, 640), ("/lamp/", "램프 사양 3D 설계 열기")),
    ("analysis", "02", "ANALYSIS", "해석", "광학·열·기류를 미리 계산해 시행착오를 줄입니다.",
     ["광학 시뮬레이션: 원형·선형·링·듀얼 빔 조사 분포", "방열 설계: 유로를 개선해 팬 수와 LED 온도를 낮춤",
      "열유동 해석: 질소 챔버·램프 하우징·건조기의 기류와 온도", "UV LED 수냉·공냉 블록의 냉각 구조 검토"],
     ANALYSIS_REAL, ("#analysis-cases", "해석 사례 6건 보기")),
    ("manufacturing", "03", "MANUFACTURING", "제작", "램프부터 장비까지 군포 본사와 공장에서 직접 만듭니다.",
     ["장비 조립: 15m 조립 라인, 2.8톤 호이스트", "판금 가공: 밀링기 14대", "램프 제조: 진공 배기 시스템 11대",
      "컨베이어: 관계사 오성유니콘, 40m 생산 라인 조립 가능"],
     loop("manufacture-loop", "석영관 램프를 지그에서 가공하는 모습", 960, 640), ("/company/organization/", "제조시설 보기")),
    ("verification", "04", "VERIFICATION", "검증", "광량과 경화 상태를 측정해 조건이 맞는지 확인합니다.",
     ["광측정 장비 22대로 조도·광량 측정", "무료 샘플 테스트로 경화·건조 조건 확인",
      "ISO 9001 품질경영·ISO 14001 환경경영", "ERP로 부품 단위 이력 추적"],
     loop("verify-loop", "LED 가열 헤드로 시료를 시험하는 모습", 720, 480), ("/contact/?need=test&amp;product=%EC%83%98%ED%94%8C+%ED%85%8C%EC%8A%A4%ED%8A%B8", "샘플 테스트 문의")),
]


# analysis cases: LICHTZEN's own thermal/flow simulation results (열유동해석 진행자료).
# Text only states what each result shows (method, quantity displayed); no measured values are claimed.
# (name, kind, title, target, method tags, what is shown, frame colour of the export)
CFD = [
    ("cfd-lamp-cooling", "video", "경화기 램프 냉각 해석", "UV 경화기 램프 하우징",
     ["열유동 해석", "속도 벡터", "온도 분포"], "하우징 안의 냉각 공기 흐름과 램프 주위의 온도 분포", "#575757", 784, 394),
    ("cfd-n2-chamber", "video", "질소 챔버 유동해석", "질소 퍼지 경화 챔버",
     ["유동 해석", "입자 추적"], "공급된 질소가 챔버 안에서 퍼지는 흐름", "#575757", 788, 464),
    ("cfd-led-water", "video", "UV LED 수냉 해석", "UV LED 수냉 블록",
     ["유동 해석", "유선"], "냉각수가 블록 안의 유로를 지나는 흐름", "#575757", 624, 344),
    ("cfd-led-water-section", "image", "UV LED 수냉 단면 온도", "UV LED 수냉 블록 단면",
     ["열전달 해석", "온도 분포"], "LED 쪽에서 냉각수 유로로 열이 퍼지는 단면 온도", "#575757", 442, 386),
    ("cfd-led-air", "image", "UV LED 공냉 해석", "UV LED 공냉 방열판",
     ["열유동 해석", "유선", "온도 분포"], "방열판 핀 사이를 지나는 공기 흐름과 방열판 온도", "#c3c9d2", 703, 598),
    ("cfd-dryer", "image", "건조기 열유동해석", "열풍 건조기 내부",
     ["열유동 해석", "속도 벡터", "온도 분포"], "건조기 안의 열풍 흐름과 건조 공간의 온도 분포", "#00002a", 485, 550),
]

CAPS = [
    ("광학 시뮬레이션", "원형·선형·링·듀얼 빔 광원의 조사 분포를 계산해 조사 폭과 거리를 정합니다."),
    ("방열 설계", "냉각 유로를 개선해 팬 수와 LED 온도를 낮추는 방향으로 방열 구조를 설계합니다."),
    ("기류·냉각 해석", "질소 챔버와 램프 하우징의 기류, 건조기의 열풍 흐름을 해석해 배치를 정합니다."),
]


def cfd_media(name, kind, title, w, h):
    if kind == "video":
        return (f'<video aria-label="{e(title)} 영상" autoplay="" class="eng-loop" height="{h}" loop="" muted="" playsinline="" '
                f'poster="{M}{name}.webp" preload="none" width="{w}"><source src="{M}{name}.mp4" type="video/mp4"/></video>')
    return f'<img alt="{e(title)} 결과" decoding="async" height="{h}" loading="lazy" src="{M}{name}.webp" width="{w}"/>'


def cfd_spec(target, tags, shown):
    return ('<dl class="cfd-spec">'
            f'<div><dt>해석 대상</dt><dd>{target}</dd></div>'
            f'<div><dt>해석 방법</dt><dd>{" · ".join(tags)}</dd></div>'
            f'<div><dt>결과로 보는 것</dt><dd>{shown}</dd></div></dl>')


LEGEND = ('<div class="cfd-legend" aria-hidden="true"><span>낮음</span><i></i><span>높음</span></div>'
          '<p class="cfd-legend-t">결과 그림의 색은 온도 또는 유속의 크기를 나타냅니다.</p>')


def cfd_cases():
    caps = "".join(f'<li><b>0{i}</b><strong>{t}</strong><span>{d}</span></li>' for i, (t, d) in enumerate(CAPS, 1))
    name, kind, title, target, tags, shown, bg, w, h = CFD[0]
    feat = (f'<article class="cfd-feature mv"><div class="cfd-media" style="background:{bg}">{cfd_media(name, kind, title, w, h)}'
            f'<span class="cfd-badge">CASE 01 · 영상</span></div><div class="cfd-feature-copy">'
            f'<span class="cfd-kicker">대표 사례</span><h3>{title}</h3>{cfd_spec(target, tags, shown)}{LEGEND}</div></article>')
    cards = "".join(
        f'<figure class="cfd-card mv"><div class="cfd-media" style="background:{bg}">{cfd_media(n, k, t, w, h)}'
        f'<span class="cfd-badge">CASE 0{i}{" · 영상" if k == "video" else ""}</span></div>'
        f'<figcaption><strong>{t}</strong><span class="cfd-tags">{"".join(f"<em>{x}</em>" for x in tg)}</span>'
        f'<span class="cfd-shown">{sh}</span></figcaption></figure>'
        for i, (n, k, t, tgt, tg, sh, bg, w, h) in enumerate(CFD[1:], 2))
    flow = ('<ol class="cfd-flow">'
            + "".join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in (
                ("3D 모델", "Inventor·SolidWorks로 만든 장비 모델"), ("해석", "광학·기류·열 계산"),
                ("설계 반영", "유로·팬·배치 수정"), ("실측 확인", "광측정 장비 22대로 측정")))
            + "</ol>")
    return section(head("ANALYSIS", "해석 역량과 사례", "빛·기류·열을 미리 계산해, 시제품을 만들기 전에 장비 구조를 정합니다.")
                   + f'<ul class="cfd-caps">{caps}</ul>' + flow + feat
                   + f'<div class="cfd-grid">{cards}</div>'
                   + f'<div class="cfd-cta"><p>소재·조사 폭·발열 조건을 알려 주시면 엔지니어가 해석이 필요한 부분을 함께 검토합니다.</p>'
                   + link("/contact/?need=system&amp;product=해석·설계 상담", "해석·설계 상담 요청", "button") + "</div>",
                   "eng-cfd-sec", "analysis-cases")


def engineering():
    stats = '<div class="eng-stats">' + "".join(f'<div class="eng-stat mv"><strong>{a}</strong><span>{b}</span></div>' for a, b in STATS) + "</div>"
    flow = ('<ol class="eng-flow">' + "".join(
        f'<li><a href="#{sid}"><b>{n}</b><span>{ko}</span><small>{en}</small></a></li>' for sid, n, en, ko, *_ in STEPS) + "</ol>")
    steps = "".join(
        f'<article class="eng-step mv" id="{sid}"><div class="eng-step-media">{media}</div><div class="eng-step-copy">'
        f'<span class="eng-num">{n}<em>{en}</em></span><h3>{ko}</h3><p>{lead}</p>'
        f'<ul>{"".join(f"<li>{x}</li>" for x in pts)}</ul>{link(*more)}</div></article>'
        for sid, n, en, ko, lead, pts, media, more in STEPS)
    feats = "".join(
        f'<a class="eng-case mv" href="/projects/#{c[0]}"><span class="eng-tag">{c[1]}</span><strong>{c[2]}</strong><small>{c[3][0]}</small></a>'
        for c in (CASES[0], CASES[2], CASES[5]))
    tools = "".join(
        f'<a class="eng-tool mv" href="{h}"><strong>{t}</strong><span>{d}</span>{ARROW}</a>' for h, t, d in (
            ("/technology/", "광원 기술 자료", "UV 램프·UV LED·IR 광원의 특징과 검토 기준"),
            ("/lamp/", "램프 사양 3D 설계", "길이·베이스·코팅을 골라 바로 그려 보기"),
            ("/selection-guide/", "제품 선정 가이드", "공정 조건으로 맞는 광원 고르기")))
    return (top("ENGINEERING", "설계부터 검증까지,<br/>공정에 맞춘 광원 엔지니어링",
                "리트젠은 UV·IR 광원과 경화·건조 장비를 직접 설계하고 만듭니다. 고객의 소재와 공정 조건을 받아 설계, 해석, 제작, 검증을 한 회사 안에서 진행합니다.",
                "엔지니어링", img("hero", "장비 제어반을 확인하는 리트젠 엔지니어", 1120, 630, eager=True))
            + section(stats + flow, "eng-intro")
            + section(head("PROCESS", "4단계 엔지니어링", "각 단계의 결과를 다음 단계의 기준으로 넘겨, 처음 정한 공정 조건이 장비까지 이어지게 합니다.") + steps, "eng-steps-sec")
            + cfd_cases()
            + section(head("PROJECTS", "엔지니어링으로 만든 장비", "디스플레이·반도체·배터리·자동차 공정에 맞춰 수행한 장비 사례입니다.")
                      + f'<div class="eng-cases">{feats}</div><p class="eng-more">{link("/projects/", "프로젝트 전체 보기")}</p>', "pale")
            + section(head("RESOURCES", "설계 전에 먼저 확인해 보세요") + f'<div class="eng-tools">{tools}</div>')
            + cta("공정 조건을 알려 주세요", "소재, 조사 폭, 이송 속도, 설치 공간을 알려 주시면 엔지니어가 맞는 구성을 검토합니다.", "엔지니어링 상담"))


# ---------------------------------------------------------------- projects
GROUPS = [("display", "디스플레이·반도체"), ("pcb", "PCB·전자"), ("mobility", "배터리·자동차"), ("film", "필름·인쇄")]
CASES = [  # id, industry tag, title, specs, group, light
    ("utg-oca", "디스플레이", "UTG+TSP OCA/OCR UV LED 경화 시스템",
     ["12채널 · 400×180mm", "500mW/㎠ 이상", "60°C 이하 저온 경화", "균일도 90% · CE"], "display", "UV LED"),
    ("glass-dpm", "디스플레이", "Glass+DPM 셀 단위 UV LED 경화",
     ["10~13인치 셀", "Tact 7.5초", "385nm 3,000mW/㎠ × 4", "로봇 로딩"], "display", "UV LED"),
    ("dicing-tape", "반도체", "다이싱 테이프 UV 경화 (질소 퍼지)",
     ["4.2kW 고압 수은 램프", "6/8/10인치 웨이퍼", "70mW/㎠"], "display", "UV 램프"),
    ("psr", "PCB 패키지", "비접촉 양면 PSR UV 경화",
     ["메탈할라이드 상3·하3", "2,000mJ/㎠ ±200", "3.5m/min"], "pcb", "UV 램프"),
    ("excimer", "PCB 패키지", "엑시머 컨베이어 (DFR 잔사 제거)",
     ["172nm 640W", "질소 챔버", "오존·산소 센서"], "pcb", "엑시머"),
    ("ctp-oven", "EV 배터리", "CTP 모듈 NIR+열풍 인라인 오븐",
     ["80°C · 5분", "30kW"], "mobility", "NIR"),
    ("solid-battery", "2차전지", "고체전지 필름 롤투롤 UV LED 경화",
     ["365nm 2,000mW/㎠", "600mm/s", "질소 챔버"], "mobility", "UV LED"),
    ("sealing", "자동차", "IR+열풍 하이브리드 건조 (방수 실링)",
     ["130~160°C", "144kW"], "mobility", "IR"),
    ("bumper-sensor", "자동차", "범퍼 센서 공정 팔레트형 IR 건조",
     ["24kW × 4라인", "존별 제어"], "mobility", "IR"),
    ("film-anneal", "필름", "디스플레이 필름 어닐링 32m IR+열풍 건조",
     ["110~160°C", "±3°C 균일도", "480kW"], "film", "IR"),
    ("steel-inkjet", "인쇄", "컬러강판 고속 잉크젯 건조 라인",
     ["10초 안에 160°C", "540kW"], "film", "IR"),
]
SITE_PHOTOS = [("led-system", "공장에서 시운전 중인 UV LED 경화 시스템", 980, 653), ("ir-oven", "UV·IR LED 경화·건조 복합 시스템 내부", 720, 480),
               ("lamp-line", "직접 생산하는 중적외선(MIR) 램프", 810, 540), ("shutter-housing", "자동 셔터 UV 램프 하우징 시험", 570, 380)]


def projects():
    chips = '<nav aria-label="산업별 사례" class="prj-chips">' + "".join(f'<a href="#{g}">{t}</a>' for g, t in GROUPS) + "</nav>"
    groups = ""
    for g, t in GROUPS:
        cards = "".join(
            f'<article class="prj-card mv" id="{cid}"><div class="prj-top"><span class="eng-tag">{tag}</span><span class="prj-light">{light}</span></div>'
            f'<h3>{title}</h3><ul>{"".join(f"<li>{s}</li>" for s in specs)}</ul>'
            f'<a class="inline-link" href="/contact/?need=system&amp;product={e(title)}">비슷한 공정 상담{ARROW}</a></article>'
            for cid, tag, title, specs, grp, light in CASES if grp == g)
        groups += f'<div class="prj-group" id="{g}"><h2>{t}</h2><div class="prj-grid">{cards}</div></div>'
    photos = "".join(f'<figure class="mv">{img(n, alt, w, h)}<figcaption>{alt}</figcaption></figure>' for n, alt, w, h in SITE_PHOTOS)
    return (top("PROJECTS", "공정에 맞춰 만든<br/>장비 수행 사례",
                "회사소개서에 실린 수행 장비입니다. 고객사 이름은 밝히지 않고 공정과 핵심 사양만 소개합니다.", "프로젝트")
            + section(chips + groups, "prj-sec")
            + section(head("ON SITE", "제작·시험 현장", "리트젠 유튜브 영상에서 가져온 장면입니다.") + f'<div class="prj-photos">{photos}</div>', "pale")
            + cta("비슷한 공정을 준비하고 계신가요?", "공정과 목표 사양을 알려 주시면 수행 사례를 바탕으로 구성을 제안합니다.", "프로젝트 상담"))


# ---------------------------------------------------------------- news list (cards are the ones on /resources/)
def news_list(site):
    r = open(os.path.join(site, "resources/index.html"), encoding="utf-8").read()
    m = re.search(r'<div class="news-gallery">.*?</div>(?=</section>)', r, re.S)
    gallery = m.group(0) if m else ""
    return (top("NEWS", "리트젠 소식", "전시회 참가, 신제품, 제품 자료 등 리트젠의 새 소식을 전합니다.", "소식")
            + section(gallery, "news-list-sec"))


# ---------------------------------------------------------------- home page: links into the new sections
HOME_FLOW_LINK = ('<!--home-eng:start--><p class="flow-more">' + link("/engineering/", "엔지니어링 4단계 자세히 보기", "button outline")
                  + "</p><!--home-eng:end-->")


def home_projects():
    cards = "".join(
        f'<a class="prj-card mv" href="/projects/#{cid}"><div class="prj-top"><span class="eng-tag">{tag}</span><span class="prj-light">{light}</span></div>'
        f'<h3>{title}</h3><ul>{"".join(f"<li>{x}</li>" for x in specs[:3])}</ul><span class="inline-link">사례 보기{ARROW}</span></a>'
        for cid, tag, title, specs, grp, light in (CASES[0], CASES[2], CASES[5]))
    return ('<!--home-prj:start--><section class="b2b-section home-projects"><div class="container">'
            + head("PROJECTS", "공정에 맞춰 만든 장비", "디스플레이·반도체·배터리 공정에 맞춰 수행한 장비 사례입니다. 고객사 이름은 밝히지 않습니다.")
            + f'<div class="prj-grid home-prj-grid">{cards}</div><p class="eng-more">{link("/projects/", "프로젝트 전체 보기")}</p></div></section><!--home-prj:end-->')


def update_home(site):
    p = os.path.join(site, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<!--home-eng:start-->.*?<!--home-eng:end-->", "", s, flags=re.S)
    s = re.sub(r"<!--home-prj:start-->.*?<!--home-prj:end-->", "", s, flags=re.S)
    a = s.index('<section class="project-flow">')
    b = s.index("</ol>", a) + len("</ol>")
    s = s[:b] + HOME_FLOW_LINK + s[b:]
    a = s.index('<section class="b2b-section apps-section">')
    b = s.index("</section>", a) + len("</section>")
    s = s[:b] + home_projects() + s[b:]
    open(p, "w", encoding="utf-8").write(s)


PAGES = {
    "/engineering/": ("엔지니어링 · 설계·해석·제작·검증 | 리트젠 LICHTZEN",
                      "리트젠 엔지니어링: 소재와 공정 조건에 맞춰 UV·IR 광원과 경화·건조 장비를 설계·해석·제작·검증합니다. 광측정 장비 22대, 15m 조립 라인, 램프 길이 최대 2,500mm.",
                      engineering),
    "/projects/": ("프로젝트 · 장비 수행 사례 | 리트젠 LICHTZEN",
                   "디스플레이 UTG UV LED 경화, 반도체 다이싱 테이프 UV 경화, PCB 양면 PSR, EV 배터리 NIR 오븐, 자동차 IR 건조, 필름 어닐링 등 리트젠 장비 수행 사례와 핵심 사양.",
                   projects),
    "/news/": ("리트젠 소식 · 전시회·신제품·제품 자료 | 리트젠 LICHTZEN",
               "리트젠의 전시회 참가, 신제품 출시, 제품 자료 등 새 소식을 모아 봅니다.", None),
}


def shell(site):
    s = open(os.path.join(site, "technology/index.html"), encoding="utf-8").read()
    a, b = s.split('<main id="main">', 1)
    rest = b.split("</main>", 1)[1]
    a = re.sub(r"<!--seo:start-->.*?<!--seo:end-->", "", a, flags=re.S)
    rest = re.sub(r"<!--videos:start-->.*?<!--videos:end-->", "", rest, flags=re.S)
    return a, rest


def main(site):
    a, rest = shell(site)
    if "uvc-motion.js" not in rest:
        rest = rest.replace("</body>", '<script defer="" src="/assets/uvc-motion.js?v=20261202a"></script></body>', 1)
    for url, (title, desc, fn) in PAGES.items():
        h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", a, count=1, flags=re.S)
        h = re.sub(r'<meta content="[^"]*" name="description"\s*/?>', f'<meta content="{e(desc)}" name="description"/>', h, count=1)
        path = os.path.join(site, url.strip("/"), "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        body = fn() if fn else news_list(site)
        open(path, "w", encoding="utf-8").write(h + '<main id="main" class="eng-page">' + body + "</main>" + rest)
    update_home(site)
    print("engineering pages:", len(PAGES), "+ home sections")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
