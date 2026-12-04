"""News posts written in /admin ("소식"), built from content/news/*.json.

Usage: python3 scripts/news_pages.py deploy/site   (run before engineering_pages.py, whose /news/ list copies
the cards from resources/index.html)

Each file makes /news/<slug>/ and a card at the top of the news list. The body is Markdown
(## heading, - list, > quote, **bold**, [link](url), ![photo](src "caption")); every character is escaped,
so typed HTML or scripts never reach the page. Translations typed in the same file go to
docs/i18n/content/news_<lang>.json; SEO data (title, description, date) to docs/seo/pages.content.json.
Pages made here carry <meta name="ltz-cms" content="news">, so a post deleted in /admin loses its page too.
"""
import glob
import html
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
import cms_lib as C  # noqa: E402
from engineering_pages import ARROW, shell  # noqa: E402

e = html.escape
SITE = ["deploy/site"]
NEWS_DIR = os.path.join(C.CONTENT, "news")
SEO_FILE = os.path.join(C.ROOT, "docs", "seo", "pages.content.json")
SUFFIX = " | 리트젠 LICHTZEN"
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MARK = '<meta content="news" name="ltz-cms"/>'
CATS = {"소식": ("News", "新闻", "お知らせ", "समाचार", "Noticias"), "수상": ("Award", "获奖", "受賞", "पुरस्कार", "Premio"),
        "전시회": ("Exhibition", "展会", "展示会", "प्रदर्शनी", "Feria"), "신제품": ("New product", "新产品", "新製品", "नया उत्पाद", "Nuevo producto"),
        "제품 자료": ("Product material", "产品资料", "製品資料", "उत्पाद सामग्री", "Material de producto")}
FIXED = {"리트젠 소식": ("LICHTZEN news", "Lichtzen新闻", "Lichtzenのお知らせ", "Lichtzen समाचार", "Noticias de LICHTZEN"),
         "소식 목록 보기": ("Back to news", "返回新闻列表", "お知らせ一覧へ", "समाचार सूची देखें", "Volver a noticias"),
         "출처:": ("Source:", "出处:", "出典:", "स्रोत:", "Fuente:")}


# ---------------------------------------------------------------- safe Markdown
def safe_url(u):
    u = (u or "").strip()
    if re.match(r"^(https?://|mailto:|tel:|/)", u) and not u.startswith("//"):
        return u
    return ""


ESC = re.compile(r"\\([\\`*_{}\[\]()#+\-.!>~|<\"'])")
UNESC = re.compile("[\ue000-\ue07f]")


def inline(t):
    """**bold** and [text](url); Markdown backslash escapes (\\* etc., which the editor writes) become plain characters."""
    t = ESC.sub(lambda m: chr(0xE000 + ord(m.group(1))), t)
    return UNESC.sub(lambda m: e(chr(ord(m.group(0)) - 0xE000)), _inline(t))


def _inline(t):
    out, pos = [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)", t):
        out.append(e(t[pos:m.start()]))
        if m.group(1) is not None:
            out.append(f"<strong>{e(m.group(1))}</strong>")
        else:
            u = safe_url(m.group(3))
            if not u:
                out.append(e(m.group(2)))
            elif u.startswith("/"):
                out.append(f'<a href="{e(u)}">{e(m.group(2))}</a>')
            else:
                out.append(f'<a href="{e(u)}" rel="noopener noreferrer" target="_blank">{e(m.group(2))}</a>')
        pos = m.end()
    out.append(e(t[pos:]))
    return "".join(out)


IMG = re.compile(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$')
ONLY_LINK = re.compile(r"^\[([^\]]+)\]\((/[^)\s]*)\)$")


def blocks(md):
    return [b.strip() for b in re.split(r"\n\s*\n", (md or "").replace("\r\n", "\n")) if b.strip()]


def render_block(b):
    lines = [re.sub(r"(\\|\s{2,})$", "", l.rstrip()) for l in b.split("\n")]
    if b.startswith("### "):
        return f"<h3>{inline(b[4:].strip())}</h3>"
    if b.startswith("## "):
        return f"<h2>{inline(b[3:].strip())}</h2>"
    if all(re.match(r"^[-*]\s+", l) for l in lines):
        return "<ul>" + "".join(f"<li>{inline(re.sub(r'^[-*]\s+', '', l))}</li>" for l in lines) + "</ul>"
    if all(l.startswith(">") for l in lines):
        return f'<blockquote class="news-quote"><p>{inline(" ".join(l.lstrip("> ").strip() for l in lines))}</p></blockquote>'
    m = IMG.match(b)
    if m:
        src = safe_url(m.group(2))
        tag = C.img_tag(SITE[0], src, m.group(1)) if src.startswith("/assets/") else ""
        cap = f"<figcaption>{e(m.group(3))}</figcaption>" if m.group(3) else ""
        return f'<figure class="news-fig">{tag}{cap}</figure>' if tag else ""
    m = ONLY_LINK.match(b)
    if m:
        return f'<p><a class="inline-link" href="{e(m.group(2))}">{e(m.group(1))}{ARROW}</a></p>'
    return f"<p>{inline(' '.join(l.strip() for l in lines))}</p>"


def render(md):
    return "".join(render_block(b) for b in blocks(md))


def body_pairs(ko_md, tr_md):
    """Korean -> translation for the text pieces of the body, block by block. Returns (pairs, ok)."""
    kb, tb = blocks(ko_md), blocks(tr_md)
    if not tr_md.strip():
        return {}, False
    if len(kb) != len(tb):
        return {}, False
    pairs, ok = {}, True
    for k, t in zip(kb, tb):
        ks, ts = C.soup_of(render_block(k)), C.soup_of(render_block(t))
        kn = [x.strip() for x in ks.find_all(string=True) if x.strip()]
        tn = [x.strip() for x in ts.find_all(string=True) if x.strip()]
        ka = [i.get("alt", "") for i in ks.find_all("img")]
        ta = [i.get("alt", "") for i in ts.find_all("img")]
        if len(kn) != len(tn) or len(ka) != len(ta):
            ok = False
            continue
        pairs.update(zip(kn, tn))
        pairs.update(zip(ka, ta))
    return pairs, ok


# ---------------------------------------------------------------- posts
def posts():
    out = []
    for f in sorted(glob.glob(os.path.join(NEWS_DIR, "*.json"))):
        d = C.load_json(f, {})
        slug = (d.get("slug") or "").strip().lower()
        if not SLUG.match(slug):
            slug = re.sub(r"[^a-z0-9]+", "-", os.path.basename(f)[:-5].lower()).strip("-")
        if not (d.get("title") or "").strip() or not slug:
            print("  skipped (no title or address):", os.path.basename(f))
            continue
        d["slug"] = slug
        d["date"] = (d.get("date") or "")[:10]
        out.append(d)
    out.sort(key=lambda d: d["date"], reverse=True)
    return out


def dotted(date):
    return date.replace("-", ".")


def page(d):
    cat = d.get("category") or "소식"
    bc = ('<a href="/">HOME</a><svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg>'
          '<a href="/news/">소식</a><svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg>'
          f"<span>{e(cat)}</span>")
    cover = C.img_tag(SITE[0], d.get("cover"), d.get("cover_alt", ""), eager=True) if d.get("cover") else ""
    cap = f"<figcaption>{e(d['cover_caption'])}</figcaption>" if d.get("cover_caption") else ""
    src = ""
    if d.get("source_name"):
        u = safe_url(d.get("source_url"))
        name = f'<a href="{e(u)}" rel="noopener noreferrer" target="_blank">{e(d["source_name"])}</a>' if u else e(d["source_name"])
        src = f'<p class="news-source">출처: {name}</p>'
    return (f'<section class="page-top"><div class="container"><nav aria-label="현재 위치" class="breadcrumb">{bc}</nav>'
            f'<div class="eyebrow">NEWS</div><h1>{e(d["title"])}</h1><p>리트젠 소식</p></div></section>'
            '<section class="content-section"><article class="container legacy-content prose news-post">'
            f'<p class="news-meta"><span>(주)리트젠</span><time datetime="{e(d["date"])}">{e(dotted(d["date"]))}</time></p>'
            + (f'<figure class="news-fig">{cover}{cap}</figure>' if cover else "")
            + render(d.get("body", "")) + src
            + f'<p><a class="inline-link" href="/news/">소식 목록 보기{ARROW}</a></p>'
            "</article></section>")


def card(d):
    pic = C.img_tag(SITE[0], d.get("cover"), "", small=True) if d.get("cover") else ""
    return (f'<a class="news-card" data-cms-news="" href="/news/{d["slug"]}/">'
            + (f'<span class="news-card-media">{pic}</span>' if pic else "")
            + f'<span class="news-card-body"><span class="news-card-meta"><em>{e(d.get("category") or "소식")}</em>'
            f'<time datetime="{e(d["date"])}">{e(dotted(d["date"]))}</time></span><strong>{e(d["title"])}</strong>'
            '<span aria-hidden="true" class="news-card-more">→</span></span></a>')


def update_list(site, ps):
    p = os.path.join(site, "resources/index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'<a class="news-card" data-cms-news="" href="[^"]*">.*?</a>', "", s, flags=re.S)
    for d in ps:   # a hand-made card for the same address (older build) is replaced too
        s = re.sub(r'<a class="news-card" href="/news/' + re.escape(d["slug"]) + r'/">.*?</a>', "", s, flags=re.S)
    s = s.replace('<div class="news-gallery">', '<div class="news-gallery">' + "".join(card(d) for d in ps), 1)
    open(p, "w", encoding="utf-8").write(s)


def translations(ps):
    out = {l: {} for l in C.LANGS}
    for k, v in {**{c: t for c, t in CATS.items()}, **FIXED}.items():
        for i, l in enumerate(C.LANGS):
            out[l][k] = v[i]
    bad = []
    for d in ps:
        for l in C.LANGS:
            t = (d.get("tr") or {}).get(l) or {}
            for k in ("title", "summary", "cover_alt", "cover_caption", "source_name"):
                if d.get(k) and t.get(k):
                    out[l][d[k]] = t[k]
            if d.get("title") and t.get("title"):
                out[l][d["title"] + SUFFIX] = t["title"] + " | LICHTZEN"
            pairs, ok = body_pairs(d.get("body", ""), t.get("body", ""))
            out[l].update(pairs)
            if d.get("body") and not ok:
                bad.append((d["slug"], l))
    for slug, l in bad:
        print(f"  news {slug} [{l}]: body translation missing or its paragraphs do not match the Korean")
    C.write_content_tr("news", out)


def main(site):
    SITE[0] = site
    ps = posts()
    a, rest = shell(site)
    keep = set()
    seo = {}
    for d in ps:
        url = f"/news/{d['slug']}/"
        keep.add(d["slug"])
        title = d["title"] + SUFFIX
        h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", a, count=1, flags=re.S)
        h = re.sub(r'<meta content="[^"]*" name="description"\s*/?>', f'<meta content="{e(d.get("summary", ""))}" name="description"/>', h, count=1)
        h = h.replace("</head>", MARK + "</head>", 1)
        path = os.path.join(site, "news", d["slug"], "index.html")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w", encoding="utf-8").write(h + '<main data-cms-skip="news" id="main">' + page(d) + "</main>" + rest)
        seo[url] = {"title": title, "description": d.get("summary", ""), "datePublished": d["date"]}
    for f in glob.glob(os.path.join(site, "news", "*", "index.html")):
        slug = os.path.basename(os.path.dirname(f))
        if slug not in keep and MARK in open(f, encoding="utf-8").read():
            shutil.rmtree(os.path.dirname(f))
            print("  removed deleted post:", slug)
    update_list(site, ps)
    translations(ps)
    with open(SEO_FILE, "w", encoding="utf-8") as fh:
        json.dump(seo, fh, ensure_ascii=False, indent=1)
    print(f"news pages: {len(ps)} posts from content/news")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
