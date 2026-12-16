"""Keep search snippets from being cut off: shorten long titles and meta descriptions in the built pages.

Titles over 65 characters lose the " | LICHTZEN" suffix (the site name still shows in results). Meta descriptions over
160 characters in Latin-script pages are cut at the last full sentence, or at a word, that fits. Chinese, Japanese and
Korean pages are left alone (their limits are counted differently). Run late in the build, before sitemap_lastmod.py.
Run: python3 scripts/seo_trim.py deploy/site"""
import html, os, re, sys

ROOT = sys.argv[1]
SKIP = ("admin/", "test/", "cms/")
SUFFIX, TMAX, DMAX = " | LICHTZEN", 65, 160


def short(d):
    if len(d) <= DMAX:
        return d
    cut = d[:DMAX]
    end = max(cut.rfind(". "), cut.rfind(". "))
    return cut[:end + 1] if end > 90 else cut[:cut.rfind(" ")].rstrip(",;:–-") + "…"


nt = nd = 0
for dpath, _, fs in os.walk(ROOT):
    for f in fs:
        rel = os.path.relpath(os.path.join(dpath, f), ROOT)
        if not f.endswith(".html") or rel.startswith(SKIP):
            continue
        p = os.path.join(dpath, f)
        h = open(p, encoding="utf-8").read()
        new = h
        m = re.search(r"<title>(.*?)</title>", new, re.S)
        if m and len(html.unescape(m.group(1).strip())) > TMAX and m.group(1).strip().endswith(SUFFIX):
            new = new.replace(m.group(0), f"<title>{m.group(1).strip()[:-len(SUFFIX)]}</title>", 1); nt += 1
        lang = (re.search(r'<html[^>]* lang="([a-zA-Z-]+)"', new) or [None, ""])[1][:2]
        if lang not in ("zh", "ja", "ko"):
            m = re.search(r'<meta content="([^"]*)" name="description"/>', new)
            if m:
                d = html.unescape(m.group(1))
                if len(d) > DMAX:
                    new = new.replace(m.group(0), f'<meta content="{html.escape(short(d), quote=True)}" name="description"/>', 1); nd += 1
        if new != h:
            open(p, "w", encoding="utf-8").write(new)
print(f"seo trim: {nt} titles, {nd} descriptions shortened")
