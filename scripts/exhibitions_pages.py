"""Exhibitions page and the home-page exhibitions strip, built from content/exhibitions.json.

Usage: python3 scripts/exhibitions_pages.py deploy/site   (run before engineering_pages.py)

The list (shows) and the three highlight cards (features) are edited in /admin ("전시회 목록").
Their translations live in the same file (tr) and are written to docs/i18n/content/exhibitions_<lang>.json.
The rest of the page text is edited like any other page (content/pages/exhibitions.json).

Facts: exhibition list, year and role (참가 = exhibited, 참관 = visited) as given by LICHTZEN (2026-12-03).
Cities are only shown where the show's venue is well known; no city is guessed.
"""
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import cms_lib as C  # noqa: E402
from engineering_pages import link, top, section, head, shell  # noqa: E402

e = html.escape
SITE = ["deploy/site"]
DATA = os.path.join(C.CONTENT, "exhibitions.json")
ROLE = {"참가": '<span class="expo-role is-exhibit">참가</span>', "참관": '<span class="expo-role">참관</span>'}


def load():
    d = C.load_json(DATA, {"shows": [], "features": []})
    shows = [s for s in d.get("shows", []) if (s.get("name") or "").strip()]
    shows.sort(key=lambda s: (s.get("year") or "0000"), reverse=True)   # newest first, undated last
    return shows, d.get("features", [])


def place(s):
    return f"{s['country']} · {s['city']}" if s.get("city") else s.get("country", "")


def translations(shows, feats):
    out = {l: {} for l in C.LANGS}
    for s in shows:
        for l in C.LANGS:
            t = (s.get("tr") or {}).get(l) or {}
            out[l][s["name"]] = t.get("name", "")
            out[l][s.get("country", "")] = t.get("country", "")
            out[l][s.get("field", "")] = t.get("field", "")
            if s.get("city") and t.get("country") and t.get("city"):
                out[l][s["city"]] = t["city"]
                out[l][place(s)] = f"{t['country']} · {t['city']}"
    for f in feats:
        for l in C.LANGS:
            t = (f.get("tr") or {}).get(l) or {}
            for k in ("alt", "tag", "title", "text"):
                out[l][f.get(k, "")] = t.get(k, "")
    C.write_content_tr("exhibitions", out)


def show_card(s):
    pic = C.img_tag(SITE[0], s.get("photo"), s["name"], small=True) if s.get("photo") else ""
    return (f'<li class="expo-card mv{" has-img" if pic else ""}">'
            + (f'<div class="expo-card-img">{pic}</div>' if pic else "")
            + f'<div class="expo-card-top"><span class="expo-year">{e(s.get("year") or "") or "&nbsp;"}</span>{ROLE.get(s.get("role"), "")}</div>'
            f'<h3>{e(s["name"])}</h3><p class="expo-place">{e(place(s))}</p><p class="expo-note">{e(s.get("field", ""))}</p></li>')


def feature(f):
    more = link(e(f["link"]), "기사 보기") if f.get("link") else ""
    pic = C.img_tag(SITE[0], f.get("photo"), f.get("alt", "")) if f.get("photo") else ""
    return (f'<article class="expo-feature mv">' + (f'<div class="expo-feature-img">{pic}</div>' if pic else "")
            + f'<div class="expo-feature-body"><span class="eng-tag">{e(f.get("tag", ""))}</span><h3>{e(f.get("title", ""))}</h3>'
            f'<p>{e(f.get("text", ""))}</p>{more}</div></article>')


def exhibitions():
    shows, feats = load()
    years = []
    for y in sorted({s.get("year") or "" for s in shows}, key=lambda y: y or "0000", reverse=True):
        group = [s for s in shows if (s.get("year") or "") == y]
        years.append(f'<div class="expo-year-group"><h3 class="expo-year-head">{e(y) or "그 밖의 전시회"}</h3>'
                     f'<ul class="expo-grid">{"".join(show_card(s) for s in group)}</ul></div>')
    countries = {s.get("country") for s in shows if s.get("country")}
    stats = (f'<ul class="expo-stats"><li><strong>{len(shows)}</strong><span>해외·국내 전시회</span></li>'
             f'<li><strong>{len(countries)}</strong><span>개 나라</span></li>'
             f'<li><strong>{sum(1 for s in shows if s.get("role") == "참가")}</strong><span>회 부스 참가</span></li></ul>')
    hero = C.img_tag(SITE[0], "/assets/media/expo/venue-hall.webp", "전시회 전시장", eager=True) or \
        C.img_tag(SITE[0], "/assets/media/expo/icck-group.webp", "ICCK 비즈니스 어워즈 2026 수상 기업 단체 사진", eager=True)
    photo_note = any(s.get("photo") for s in shows)
    return (top("EXHIBITIONS", "세계 전시회에서 만나는 리트젠",
                "라벨·인쇄, 전자·디스플레이, 접착·코팅 분야 전시회에 참가하고 참관하며 각 나라 고객의 공정을 직접 만나고 있습니다.",
                "전시회", hero)
            + section('<div data-cms-skip="exhibitions">' + stats + '<div class="expo-features">'
                      + "".join(feature(f) for f in feats) + "</div></div>", "expo-feature-sec")
            + section(head("SHOWS", "참가·참관 전시회", "참가는 부스를 열고 장비를 전시한 전시회, 참관은 시장 조사와 고객 미팅으로 방문한 전시회입니다.")
                      + '<div data-cms-skip="exhibitions">' + "".join(years) + "</div>"
                      + ('<p class="expo-photo-note">전시장 사진은 각 전시회가 열리는 전시장의 모습입니다.</p>' if photo_note else ""),
                      "expo-list-sec")
            + section('<div class="eng-cta"><div><h2>전시회에서 보신 장비가 궁금하신가요?</h2>'
                      '<p>전시 장비와 같은 사양 또는 공정에 맞춘 사양으로 검토해 드립니다.</p></div>'
                      + link("/contact/?product=%EC%A0%84%EC%8B%9C%ED%9A%8C%20%EB%AC%B8%EC%9D%98", "상담 요청", "button")
                      + "</div>", "eng-cta-sec"))


# ---------------------------------------------------------------- home strip
def home_strip():
    shows, _ = load()
    countries = {s.get("country") for s in shows if s.get("country")}
    picks = [s for s in shows if s.get("year")][:8]
    items = "".join(f'<li><span class="expo-year">{e(s["year"])}</span><strong>{e(s["name"])}</strong><em>{e(s.get("country", ""))}</em></li>'
                    for s in picks)
    return ('<!--home-expo:start--><section class="b2b-section home-expo"><div class="container">'
            + head("EXHIBITIONS", "세계 전시회에서 만나는 리트젠",
                   f"{len(countries)}개 나라 {len(shows)}개 전시회에서 라벨·인쇄, 전자·디스플레이, 접착·코팅 분야 고객을 만났습니다.")
            + f'<ul class="home-expo-list" data-cms-skip="exhibitions">{items}</ul><p class="eng-more">{link("/exhibitions/", "전시회 전체 보기")}</p>'
            "</div></section><!--home-expo:end-->")


def update_home(site):
    p = os.path.join(site, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<!--home-expo:start-->.*?<!--home-expo:end-->", "", s, flags=re.S)
    a = s.index('<section class="global-business"')
    b = s.index("</section>", a) + len("</section>")
    s = s[:b] + home_strip() + s[b:]
    open(p, "w", encoding="utf-8").write(s)


def main(site):
    SITE[0] = site
    shows, feats = load()
    translations(shows, feats)
    a, rest = shell(site)
    if "uvc-motion.js" not in rest:
        rest = rest.replace("</body>", '<script defer="" src="/assets/uvc-motion.js?v=20261202a"></script></body>', 1)
    countries = sorted({s.get("country") for s in shows if s.get("country")})
    title = "전시회 · 참가·참관 이력 | 리트젠 LICHTZEN"
    desc = "리트젠이 참가·참관한 세계 전시회: drupa 2024, Labelexpo Europe·India·Asia, NEPCON Vietnam, C-Touch & Display Shenzhen, 접착·접합 EXPO, ATEM FAIR, K-Print, IGAS."
    h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", a, count=1, flags=re.S)
    h = re.sub(r'<meta content="[^"]*" name="description"\s*/?>', f'<meta content="{e(desc)}" name="description"/>', h, count=1)
    path = os.path.join(site, "exhibitions", "index.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(h + '<main id="main" class="eng-page">' + exhibitions() + "</main>" + rest)
    update_home(site)
    print(f"exhibitions page: {len(shows)} shows, {len(countries)} countries + home strip")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
