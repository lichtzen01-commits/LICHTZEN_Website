"""Shared helpers for the content editor (Decap CMS at /admin).

How editing works
-----------------
deploy/site holds the pages as the build scripts make them (the layout and the base text).
Staff edit text and photos in /admin; Decap saves those edits to content/pages/*.json.
When the site is deployed, scripts/cms_apply.py lays the edits over a copy of deploy/site
and the foreign-language pages are rebuilt from the edited Korean pages.

So the layout can change freely: an edit is matched by the Korean text it replaces ("base"),
not by its position on the page. scripts/cms_sync.py refreshes content/pages/*.json after
layout changes and keeps every edit whose base text is still on the page.

Regions that are built from their own content files (news posts, the exhibition list) carry
data-cms-skip and are edited in their own collections instead.
"""
import glob
import json
import os
import re

from bs4 import BeautifulSoup
from bs4.element import Comment, NavigableString

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CONTENT = os.path.join(ROOT, "content")
PAGES_DIR = os.path.join(CONTENT, "pages")
BASE_DIR = os.path.join(CONTENT, "_base")   # translation snapshots (not edited in the CMS)
LANGS = ("en", "zh", "ja", "hi", "es")
SKIP_TOP = ("en/", "zh/", "ja/", "hi/", "es/", "in/", "admin/", "test/", "assets/")
SKIP_TAGS = {"script", "style", "svg", "path", "noscript", "template", "code", "pre", "title"}
HAS_WORD = re.compile(r"[0-9A-Za-zÀ-ɏЀ-ӿऀ-ॿ぀-ヿ㐀-鿿가-힣]")
COMMON = "_common"

TAG_LABEL = {"h1": "큰 제목", "h2": "제목", "h3": "소제목", "h4": "소제목", "h5": "소제목", "p": "문단", "li": "목록",
             "a": "링크", "button": "버튼", "figcaption": "사진 설명", "td": "표", "th": "표 제목", "label": "입력란 이름",
             "dt": "항목", "dd": "내용", "blockquote": "인용", "summary": "펼침 제목", "option": "선택 항목",
             "strong": "강조", "em": "강조", "span": "문구", "small": "작은 글씨", "time": "날짜", "caption": "표 제목"}
BLOCK = ("h1", "h2", "h3", "h4", "h5", "p", "li", "figcaption", "td", "th", "label", "dt", "dd", "blockquote",
         "summary", "option", "button", "a", "caption")


def korean_pages(site):
    """(rel, url) of every Korean page that has a <main>."""
    out = []
    for fn in sorted(glob.glob(os.path.join(site, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(fn, site).replace(os.sep, "/")
        if rel.startswith(SKIP_TOP):
            continue
        out.append((rel, url_of(rel)))
    return out


def url_of(rel):
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def name_of(url):
    if url == "/":
        return "home"
    return re.sub(r"[^0-9A-Za-z_.-]+", "-", url.strip("/").replace("/", "__")).replace(".html", "")


def soup_of(text):
    return BeautifulSoup(text, "html.parser")


SVG_TEXT = ("text", "tspan", "textpath")


def svg_text(el):
    """A label drawn inside an illustration (<svg><text>…</text></svg>): editable like any other text."""
    return getattr(el, "name", None) in SVG_TEXT and el.find_parent("svg") is not None


def skipped(el):
    if svg_text(el):
        return any(getattr(p, "attrs", None) and "data-cms-skip" in p.attrs for p in el.parents)
    for p in [el] + list(el.parents):
        if getattr(p, "attrs", None) and ("data-cms-skip" in p.attrs or p.name in SKIP_TAGS):
            return True
    return False


def where(node):
    """Short Korean label telling the editor where a phrase sits, e.g. '제목 · 생산 설비'."""
    el = node.parent
    if svg_text(el):
        head = node.find_previous(["h1", "h2", "h3"])
        ctx = " ".join(head.get_text(" ", strip=True).split())[:24] if head else ""
        return "그림 속 글자" + (f" · {ctx}" if ctx else "")
    block = el if el.name in BLOCK else el.find_parent(BLOCK) or el
    kind = TAG_LABEL.get(block.name, TAG_LABEL.get(el.name, "문구"))
    if block.find_parent(["header"]) or block.find_parent(class_=re.compile(r"site-header|mega|gnb")):
        kind = "메뉴 · " + kind
    elif block.find_parent(["footer"]):
        kind = "바닥글 · " + kind
    elif block.find_parent(class_=re.compile(r"ltz-chat")):
        kind = "상담 채팅 · " + kind
    head = node.find_previous(["h1", "h2"]) if block.name not in ("h1", "h2") else None
    ctx = " ".join(head.get_text(" ", strip=True).split())[:24] if head else ""
    return f"{kind} · {ctx}" if ctx else kind


def norm_src(src):
    return (src or "").split("?")[0]


ICON_ATTR = "data-cms-icon"


def is_icon(el):
    """Inline SVG icons inside content (why cards, timeline, contact, FAQ ...), not arrows on buttons."""
    if el.name != "svg" or el.find_parent("svg") is not None or el.parent is None:
        return False
    return any("ico" in c for c in (el.parent.get("class") or []))


def icon_key(el):
    """Stable id of an icon: a hash of its drawing, so the same icon gets the same id on every page."""
    import hashlib
    s = re.sub(r'\s' + ICON_ATTR + r'="[^"]*"', "", str(el))
    return "icon:" + hashlib.sha1(re.sub(r"\s+", " ", s).encode("utf-8")).hexdigest()[:12]


def slots(root):
    """Editable things under root, in page order: (kind, base, node_or_el, attr, where)."""
    out = []
    for el in root.descendants:
        if isinstance(el, NavigableString):
            if isinstance(el, Comment) or el.parent is None or skipped(el.parent):
                continue
            t = el.strip()
            if t and HAS_WORD.search(t):
                out.append(("text", t, el, None, where(el)))
            continue
        if getattr(el, "name", None) == "svg" and is_icon(el) and not skipped(el.parent):
            out.append(("icon", icon_key(el), el, None, "아이콘 · " + where_el(el)))
            continue
        if not getattr(el, "name", None) or skipped(el):
            continue
        if el.name == "img":
            src = norm_src(el.get("src"))
            if src.startswith("/assets/"):
                out.append(("image", src, el, "src", "사진 · " + where_el(el)))
            alt = (el.get("alt") or "").strip()
            if alt and HAS_WORD.search(alt):
                out.append(("text", alt, el, "alt", "사진 대체 문구 · " + where_el(el)))
        for attr in ("placeholder",):
            v = (el.get(attr) or "").strip()
            if v and HAS_WORD.search(v):
                out.append(("text", v, el, attr, "입력란 안내 · " + where_el(el)))
    return out


def where_el(el):
    if el.find_parent(["header"]):
        return "메뉴"
    if el.find_parent(["footer"]):
        return "바닥글"
    head = el.find_previous(["h1", "h2"])
    return " ".join(head.get_text(" ", strip=True).split())[:24] if head else "페이지"


def is_common(el):
    """Header, footer, chat widget and skip link: the same on every page, edited once in the common file."""
    cls = el.get("class") or []
    return el.name in ("header", "footer") or "ltz-chat" in cls or "skip" in cls


def regions(soup, common):
    """Top-level parts of <body> that page edits (common=False) or common edits (common=True) cover."""
    body = soup.body or soup
    return [c for c in body.children if getattr(c, "name", None) and c.name not in SKIP_TAGS and is_common(c) == common]


def load_json(path, default=None):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return default


def dump_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ---------------------------------------------------------------- structured content (news, exhibitions)
CONTENT_TR = os.path.join(ROOT, "docs", "i18n", "content")


def write_content_tr(name, pairs):
    """pairs: {lang: {korean: translation}} from a content file; scripts/i18n_dict.js merges these."""
    os.makedirs(CONTENT_TR, exist_ok=True)
    for l in LANGS:
        d = {k: v for k, v in (pairs.get(l) or {}).items() if k and v}
        with open(os.path.join(CONTENT_TR, f"{name}_{l}.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)


def web_image(site, src):
    """(src, width, height, src640 or None) for a site image; uploaded JPEG/PNG get WebP copies (full + 640 px)."""
    if not src:
        return None
    from PIL import Image
    path = os.path.join(site, src.split("?")[0].lstrip("/"))
    if not os.path.exists(path):
        print("  image not found:", src)
        return None
    stem, ext = os.path.splitext(path)
    if ext.lower() in (".jpg", ".jpeg", ".png"):
        full = stem + ".webp"
        if not os.path.exists(full):
            im = Image.open(path)
            if im.width > 1600:
                im = im.resize((1600, round(im.height * 1600 / im.width)))
            im.convert("RGB").save(full, "WEBP", quality=82)
        path, src = full, os.path.splitext(src)[0] + ".webp"
        stem = os.path.splitext(path)[0]
    small = stem + "-640.webp"
    im = Image.open(path)
    w, h = im.size
    if not os.path.exists(small) and w > 700 and not stem.endswith("-640"):
        im.resize((640, round(h * 640 / w))).convert("RGB").save(small, "WEBP", quality=80)
    s640 = os.path.splitext(src)[0] + "-640.webp" if os.path.exists(small) else None
    return src, w, h, s640


def img_tag(site, src, alt, eager=False, sizes="(max-width: 900px) 100vw, 50vw", small=False):
    r = web_image(site, src)
    if not r:
        return ""
    src, w, h, s640 = r
    lazy = 'fetchpriority="high"' if eager else 'loading="lazy"'
    esc = lambda x: x.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")  # noqa: E731
    if small and s640:
        return f'<img alt="{esc(alt)}" decoding="async" height="{round(h * 640 / w)}" {lazy} src="{s640}" width="640"/>'
    ss = f' sizes="{sizes}" srcset="{s640} 640w, {src} {w}w"' if s640 else ""
    return f'<img alt="{esc(alt)}" decoding="async" height="{h}" {lazy}{ss} src="{src}" width="{w}"/>'


CHAT_JS = os.path.join("assets", "chatbot.js")
CHAT_DATA_ONLY = {"홈페이지 채팅"}   # sent with the inquiry e-mail, never shown


def chat_strings(site):
    """Korean phrases the chat window shows while it talks (written in assets/chatbot.js, not in the page)."""
    path = os.path.join(site, CHAT_JS)
    if not os.path.exists(path):
        return []
    out, seen = [], set()
    for line in open(path, encoding="utf-8"):
        if line.lstrip().startswith("//"):
            continue
        for m in re.finditer(r"'((?:[^'\\]|\\.)*)'", line):
            t = m.group(1)
            if re.search("[가-힣]", t) and t not in seen and t not in CHAT_DATA_ONLY:
                seen.add(t)
                out.append((t, "상담 채팅 · " + ("WhatsApp 버튼 안내" if "WhatsApp" in t else "대화 중에 나오는 말")))
    return out

