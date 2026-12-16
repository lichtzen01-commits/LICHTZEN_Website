"""Visible breadcrumb (Home > Section > Page) on pages that have none, built from the page's own BreadcrumbList JSON-LD.
Same markup as the product pages. Idempotent: pages that already show a breadcrumb are left alone."""
import glob, html, json, os, re, sys

SVG = '<svg aria-hidden="true" viewbox="0 0 24 24"><path d="m9 5 7 7-7 7"></path></svg>'
LABEL = {"ko": "현재 위치", "en": "You are here", "zh": "当前位置", "ja": "現在地", "es": "Usted está aquí"}
SKIP = ("/admin/", "/cms/", "/tools/", "/website/")


def crumb(h, title):
    m = re.search(r'"BreadcrumbList","itemListElement":(\[.*?\])\}', h)
    if not m:
        return None
    items = json.loads(m.group(1))
    if len(items) < 2:
        return None
    parts = []
    for i, it in enumerate(items):
        name = html.escape(re.sub(r"[.。]$", "", title if i == len(items) - 1 and title else it["name"]).strip())
        url = re.sub(r"^https://www\.lichtzen\.com", "", it["item"])
        parts.append(f'<span>{name}</span>' if i == len(items) - 1 else f'<a href="{url}">{"HOME" if i == 0 else name}</a>')
    lang = (re.search(r'<html lang="(\w\w)', h) or [None, "ko"])[1]
    return f'<nav aria-label="{LABEL.get(lang, LABEL["en"])}" class="breadcrumb" data-auto="1">' + SVG.join(parts) + "</nav>"


def main(site):
    n = 0
    for f in glob.glob(os.path.join(site, "**", "index.html"), recursive=True):
        u = "/" + os.path.relpath(f, site).replace(os.sep, "/")
        if u.startswith(SKIP) or "/lamp/" in u:
            continue
        h = open(f, encoding="utf-8").read()
        # our own crumbs (data-auto) are rebuilt each time: build_langs copies them from Korean pages untranslated
        h = re.sub(r'<nav aria-label="[^"]*" class="breadcrumb" data-auto="1">.*?</nav>', "", h)
        if re.search(r'class="[^"]*(breadcrumb|in-crumb)', h) or "<main" not in h:
            continue
        t = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
        c = crumb(h, html.unescape(re.sub(r"<[^>]+>", " ", t.group(1))).split("  ")[0].strip() if t else "")
        if not c:
            continue
        main_at = h.index("<main")
        # put it at the top of the first hero, before the eyebrow (or the back link / h1)
        m = re.compile(r'<a class="industrial-back"|<span class="eyebrow"|<h1').search(h, main_at)
        if not m:
            continue
        new = h[:m.start()] + c + h[m.start():]
        if new != open(f, encoding="utf-8").read():
            open(f, "w", encoding="utf-8").write(new)
            n += 1
    print(f"breadcrumbs written: {n} pages")


if __name__ == "__main__":
    main(sys.argv[1])
