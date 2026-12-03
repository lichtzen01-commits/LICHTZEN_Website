"""Exhibitions page, the ICCK award news post and a home-page strip.

Usage: python3 scripts/exhibitions_pages.py deploy/site   (run before engineering_pages.py, whose /news/ list
reads the news cards from resources/index.html)

Facts:
- Exhibition list, year and role (참가 = exhibited, 참관 = visited) as given by LICHTZEN (2026-12-03).
  Cities are only shown where the show's venue is well known; no city is guessed.
- ICCK Business Awards 2026: 산업일보 (kidd.co.kr/news/248350, 2026-12-02, 김우겸 기자). Photos from that article.
- Photos: drupa 2024 UV LED photos from LICHTZEN's Drive; the Labelexpo Europe 2025 logo was supplied by LICHTZEN.
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from engineering_pages import ARROW, link, top, section, head, shell  # noqa: E402

M = "/assets/media/expo/"
e = html.escape


def img(name, alt, w, h, eager=False, cls=""):
    c = f' class="{cls}"' if cls else ""
    lazy = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img alt="{e(alt)}"{c} decoding="async" height="{h}" {lazy} sizes="(max-width: 900px) 100vw, 50vw" '
            f'src="{M}{name}.webp" srcset="{M}{name}-640.webp 640w, {M}{name}.webp {w}w" width="{w}"/>')


# (year, show, country, city, role, note) — role: "참가" exhibited, "참관" visited, "" not stated
SHOWS = [
    ("2025", "Labelexpo Europe 2025", "스페인", "바르셀로나", "", "라벨·패키지 인쇄"),
    ("2025", "NEPCON Vietnam 2025", "베트남", "", "", "전자 제조"),
    ("2024", "drupa 2024", "독일", "뒤셀도르프", "참가", "인쇄·미디어"),
    ("2024", "Labelexpo India 2024", "인도", "", "참관", "라벨·패키지 인쇄"),
    ("2024", "접착·접합 EXPO (고기능 소재 Week 2024)", "일본", "", "참가", "접착·접합 소재"),
    ("2024", "K-Print 2024", "한국", "고양 킨텍스", "참관", "인쇄·라벨·패키지"),
    ("2024", "ATEM FAIR 2024 (국제 접착·코팅·필름 산업전)", "한국", "고양 킨텍스", "참가", "접착·코팅·필름"),
    ("2023", "Labelexpo Europe 2023", "벨기에", "브뤼셀", "참관", "라벨·패키지 인쇄"),
    ("2023", "C-Touch & Display Shenzhen 2023", "중국", "선전", "참가", "터치·디스플레이"),
    ("2023", "Labelexpo Asia 2023", "중국", "상하이", "참관", "라벨·패키지 인쇄"),
    ("2022", "IGAS 2022", "일본", "도쿄", "참관", "인쇄 기자재"),
    ("", "Sign & Graphic Imaging Middle East", "아랍에미리트", "두바이", "", "사인·그래픽 인쇄"),
]
COUNTRIES = sorted({s[2] for s in SHOWS})

ROLE = {"참가": '<span class="expo-role is-exhibit">참가</span>', "참관": '<span class="expo-role">참관</span>', "": ""}


# Venue photos: public-domain / CC0 pictures of the halls where the show is held (not of the show itself)
VENUE = {
    "Labelexpo Europe 2025": ("venue-barcelona", "바르셀로나 전시장"),
    "drupa 2024": ("venue-dusseldorf", "뒤셀도르프 전시장"),
    "Labelexpo Europe 2023": ("venue-brussels", "브뤼셀 전시장"),
    "IGAS 2022": ("venue-tokyo", "도쿄 전시장"),
}
VENUE = {k: v for k, v in VENUE.items() if os.path.exists(os.path.join(os.path.dirname(__file__), "..", "deploy", "site", "assets", "media", "expo", v[0] + ".webp"))}


def show_card(s):
    year, name, country, city, role, note = s
    place = f"{country} · {city}" if city else country
    v = VENUE.get(name)
    pic = f'<div class="expo-card-img">{img(v[0], v[1], 1200, 800)}</div>' if v else ""
    return (f'<li class="expo-card mv{" has-img" if v else ""}">{pic}<div class="expo-card-top"><span class="expo-year">{year or "&nbsp;"}</span>{ROLE[role]}</div>'
            f'<h3>{e(name)}</h3><p class="expo-place">{e(place)}</p><p class="expo-note">{e(note)}</p></li>')


FEATURES = [
    ("labelexpo-europe-2025", "Labelexpo Europe 2025 로고", 1200, 674, "2025 · 스페인", "Labelexpo Europe 2025",
     "스페인 바르셀로나에서 열린 라벨·패키지 인쇄 전시회에서 라벨 인쇄 업계 고객을 만났습니다.", None),
    ("venue-dusseldorf", "뒤셀도르프 전시장", 1200, 800, "2024 · 독일 참가", "drupa 2024",
     "독일 뒤셀도르프 인쇄 전시회 drupa에 참가해 인쇄·코팅 라인용 UV LED 경화 장비를 선보였습니다.", None),
    ("icck-award", "ICCK 비즈니스 어워즈 2026 반도체·첨단제조 부문 시상", 1200, 592, "2026 · 수상", "ICCK 비즈니스 어워즈 2026",
     "주한인도상공회의소 주관 어워즈에서 반도체·첨단제조 부문을 수상했습니다.", "/news/icck-business-awards-2026/"),
]


def has(name):
    return os.path.exists(os.path.join(os.path.dirname(__file__), "..", "deploy", "site", "assets", "media", "expo", name + ".webp"))


def feature(f):
    name, alt, w, h, tag, title, text, href = f
    more = link(href, "기사 보기") if href else ""
    pic = f'<div class="expo-feature-img">{img(name, alt, w, h)}</div>' if has(name) else ""
    return (f'<article class="expo-feature mv">{pic}'
            f'<div class="expo-feature-body"><span class="eng-tag">{tag}</span><h3>{title}</h3><p>{text}</p>{more}</div></article>')


def exhibitions():
    years = []
    for y in ("2025", "2024", "2023", "2022", ""):
        group = [s for s in SHOWS if s[0] == y]
        label = y or "그 밖의 전시회"
        years.append(f'<div class="expo-year-group"><h3 class="expo-year-head">{label}</h3>'
                     f'<ul class="expo-grid">{"".join(show_card(s) for s in group)}</ul></div>')
    stats = (f'<ul class="expo-stats"><li><strong>{len(SHOWS)}</strong><span>해외·국내 전시회</span></li>'
             f'<li><strong>{len(COUNTRIES)}</strong><span>개 나라</span></li>'
             f'<li><strong>{sum(1 for s in SHOWS if s[4] == "참가")}</strong><span>회 부스 참가</span></li></ul>')
    return (top("EXHIBITIONS", "세계 전시회에서 만나는 리트젠",
                "라벨·인쇄, 전자·디스플레이, 접착·코팅 분야 전시회에 참가하고 참관하며 각 나라 고객의 공정을 직접 만나고 있습니다.",
                "전시회", (img("venue-hall", "전시회 전시장", 1200, 800, eager=True) if has("venue-hall")
                 else img("icck-group", "ICCK 비즈니스 어워즈 2026 수상 기업 단체 사진", 960, 720, eager=True)))
            + section(stats + '<div class="expo-features">' + "".join(feature(f) for f in FEATURES) + "</div>", "expo-feature-sec")
            + section(head("SHOWS", "참가·참관 전시회", "참가는 부스를 열고 장비를 전시한 전시회, 참관은 시장 조사와 고객 미팅으로 방문한 전시회입니다.")
                      + "".join(years)
                      + ('<p class="expo-photo-note">전시장 사진은 각 전시회가 열리는 전시장의 모습으로, 퍼블릭 도메인(CC0) 사진입니다.</p>' if VENUE else ""), "expo-list-sec")
            + section('<div class="eng-cta"><div><h2>전시회에서 보신 장비가 궁금하신가요?</h2>'
                      '<p>전시 장비와 같은 사양 또는 공정에 맞춘 사양으로 검토해 드립니다.</p></div>'
                      + link("/contact/?product=%EC%A0%84%EC%8B%9C%ED%9A%8C%20%EB%AC%B8%EC%9D%98", "상담 요청", "button")
                      + "</div>", "eng-cta-sec"))


# ---------------------------------------------------------------- news post
NEWS_URL = "/news/icck-business-awards-2026/"
NEWS_TITLE = "리트젠, ‘ICCK 비즈니스 어워즈 2026’ 반도체·첨단제조 부문 수상"
NEWS_DATE = ("2026-12-02", "2026.12.02")
SOURCE = "https://kidd.co.kr/news/248350"


def news_post():
    bc = ('<a href="/">HOME</a><svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg>'
          '<a href="/news/">소식</a><svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg><span>수상</span>')
    paras = [
        "리트젠은 주한인도상공회의소(ICCK)가 주관하는 ‘ICCK 비즈니스 어워즈 2026’에서 지난 11월 27일 "
        "반도체·첨단제조(Semiconductor & Advanced Manufacturing) 부문을 수상했습니다.",
        "ICCK 비즈니스 어워즈는 한국과 인도 간 경제·산업 협력에 기여한 기업에 주는 상입니다. 리트젠은 반도체·전자부품 제조용 광 공정 기술과 "
        "인도 현지 기업과의 협력 성과를 인정받았습니다.",
        "리트젠은 UV·IR 램프, 맞춤형 LED 모듈, 반사갓, 전원장치, 광학 필터 같은 핵심 부품을 직접 설계·제조하고, 모회사 오성유니콘의 컨베이어·공장자동화 기술과 "
        "결합해 개별 공정 장비부터 인라인 턴키 생산설비까지 공급합니다.",
        "반도체·전자부품 분야의 주요 장비는 172nm 엑시머 진공자외선(VUV) 건식 세정·표면개질 시스템과 카메라 모듈 UV 본딩 시스템입니다.",
        "리트젠은 2010년부터 인도 조드푸르의 파트너사와 거래해 왔으며, 2026년 4월 대통령 인도 국빈 방문 경제사절단에 참여해 인도 기업 Methods와 "
        "합작법인 설립 업무협약(MOU)을 체결했습니다. 두 회사는 2027년 인도 벵갈루루에 합작법인 ‘LTZ Methods’를 출범해 현지 전자부품·첨단제조 기업에 "
        "공정 장비와 자동화 설비를 공급할 계획입니다.",
    ]
    quote = ("“지난 30여 년간 축적해 온 광 엔지니어링 기술을 국제무대에서 인정받아 뜻깊습니다. 합작법인 LTZ Methods를 통해 인도 전자부품 제조산업의 "
             "발전에 기여하고 양국 간 첨단제조 분야 협력을 이어가겠습니다.” — 성수현 대표")
    body = "".join(f"<p>{e(p)}</p>" for p in paras)
    return (f'<section class="page-top"><div class="container"><nav aria-label="현재 위치" class="breadcrumb">{bc}</nav>'
            f'<div class="eyebrow">NEWS</div><h1>{e(NEWS_TITLE)}</h1><p>리트젠 소식</p></div></section>'
            '<section class="content-section"><article class="container legacy-content prose news-post">'
            f'<p class="news-meta"><span>(주)리트젠</span><time datetime="{NEWS_DATE[0]}">{NEWS_DATE[1]}</time></p>'
            f'<figure class="news-fig">{img("icck-award", "ICCK 비즈니스 어워즈 2026 반도체·첨단제조 부문 시상 장면", 1200, 592, eager=True)}'
            '<figcaption>반도체·첨단제조 부문 시상 (사진: 산업일보)</figcaption></figure>'
            + body
            + f'<blockquote class="news-quote"><p>{e(quote)}</p></blockquote>'
            f'<figure class="news-fig">{img("icck-group", "ICCK 비즈니스 어워즈 2026 수상 기업 단체 사진", 960, 720)}'
            '<figcaption>ICCK 비즈니스 어워즈 2026 수상 기업 (사진: 산업일보)</figcaption></figure>'
            f'<p class="news-source">출처: <a href="{SOURCE}" rel="noopener noreferrer" target="_blank">산업일보 「{e(NEWS_TITLE)}」 (2026.12.02)</a></p>'
            f'<p>{link("/exhibitions/", "리트젠이 참가한 전시회 보기")}</p>'
            "</article></section>")


NEWS_CARD = (f'<a class="news-card" href="{NEWS_URL}"><span class="news-card-media"><img alt="" decoding="async" height="592" loading="lazy" '
             f'src="{M}icck-award-640.webp" width="640"/></span><span class="news-card-body"><span class="news-card-meta"><em>수상</em>'
             f'<time datetime="{NEWS_DATE[0]}">{NEWS_DATE[1]}</time></span><strong>{e(NEWS_TITLE)}</strong>'
             '<span aria-hidden="true" class="news-card-more">→</span></span></a>')


def add_news_card(site):
    p = os.path.join(site, "resources/index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'<a class="news-card" href="' + re.escape(NEWS_URL) + r'">.*?</a>', "", s, flags=re.S)
    s = s.replace('<div class="news-gallery">', '<div class="news-gallery">' + NEWS_CARD, 1)
    open(p, "w", encoding="utf-8").write(s)


# ---------------------------------------------------------------- home strip
def home_strip():
    picks = [s for s in SHOWS if s[0]][:8]
    items = "".join(f'<li><span class="expo-year">{s[0]}</span><strong>{e(s[1])}</strong><em>{e(s[2])}</em></li>' for s in picks)
    return ('<!--home-expo:start--><section class="b2b-section home-expo"><div class="container">'
            + head("EXHIBITIONS", "세계 전시회에서 만나는 리트젠",
                   f"{len(COUNTRIES)}개 나라 {len(SHOWS)}개 전시회에서 라벨·인쇄, 전자·디스플레이, 접착·코팅 분야 고객을 만났습니다.")
            + f'<ul class="home-expo-list">{items}</ul><p class="eng-more">{link("/exhibitions/", "전시회 전체 보기")}</p>'
            "</div></section><!--home-expo:end-->")


def update_home(site):
    p = os.path.join(site, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<!--home-expo:start-->.*?<!--home-expo:end-->", "", s, flags=re.S)
    a = s.index('<section class="global-business"')
    b = s.index("</section>", a) + len("</section>")
    s = s[:b] + home_strip() + s[b:]
    open(p, "w", encoding="utf-8").write(s)


PAGES = {
    "/exhibitions/": ("전시회 · 참가·참관 이력 | 리트젠 LICHTZEN",
                      "리트젠이 참가·참관한 세계 전시회: drupa 2024, Labelexpo Europe·India·Asia, NEPCON Vietnam, C-Touch & Display Shenzhen, 접착·접합 EXPO, ATEM FAIR, K-Print, IGAS.",
                      exhibitions),
    NEWS_URL: (NEWS_TITLE + " | 리트젠 LICHTZEN",
               "리트젠이 주한인도상공회의소 주관 ICCK 비즈니스 어워즈 2026에서 반도체·첨단제조 부문을 수상했습니다. 인도 합작법인 LTZ Methods 설립 추진.",
               news_post),
}


def main(site):
    a, rest = shell(site)
    if "uvc-motion.js" not in rest:
        rest = rest.replace("</body>", '<script defer="" src="/assets/uvc-motion.js?v=20261202a"></script></body>', 1)
    for url, (title, desc, fn) in PAGES.items():
        h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", a, count=1, flags=re.S)
        h = re.sub(r'<meta content="[^"]*" name="description"\s*/?>', f'<meta content="{e(desc)}" name="description"/>', h, count=1)
        path = os.path.join(site, url.strip("/"), "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        cls = "eng-page" if url == "/exhibitions/" else ""
        open(path, "w", encoding="utf-8").write(h + f'<main id="main"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>' + fn() + "</main>" + rest)
    add_news_card(site)
    update_home(site)
    print("exhibitions pages:", len(PAGES), "+ news card + home strip")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
