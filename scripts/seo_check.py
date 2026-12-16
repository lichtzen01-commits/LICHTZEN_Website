"""Fail the build on SEO errors that would hurt indexing (run on the built site before deploy).

Checks every index.html: title, meta description, one canonical pointing at itself, valid JSON-LD, html lang,
and that sitemap.xml and the indexable pages match. Redirect pages (meta refresh) are skipped.
noindex is ignored on purpose: the preview is noindex everywhere until launch.
Run: python3 scripts/seo_check.py deploy/site"""
import json, os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "deploy/site"
SITE = "https://www.lichtzen.com"
SKIP = ("admin/", "test/", "assets/", "cms/", "tools/")
locs = set(re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read()))
errors, pages = [], set()
for d, _, fs in os.walk(ROOT):
    if "index.html" not in fs:
        continue
    rel = os.path.relpath(os.path.join(d, "index.html"), ROOT)
    if rel.startswith(SKIP):
        continue
    url = SITE + "/" + rel[:-len("index.html")]
    h = open(os.path.join(d, "index.html"), encoding="utf-8").read()
    if 'http-equiv="refresh"' in h:
        continue
    pages.add(url)
    head = h.split("</head>", 1)[0]
    if not re.search(r"<title>\s*\S", head): errors.append(f"{url}: no title")
    if not re.search(r'<meta content="[^"]{20,}" name="description"', head): errors.append(f"{url}: no meta description")
    can = re.findall(r'<link href="([^"]+)" rel="canonical"', head)
    if can != [url]: errors.append(f"{url}: canonical {can}")
    if not re.search(r'<html[^>]* lang="[a-zA-Z-]+"', h): errors.append(f"{url}: no html lang")
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try: json.loads(m)
        except ValueError as e: errors.append(f"{url}: invalid JSON-LD ({e})")
    if url not in locs: errors.append(f"{url}: not in sitemap.xml")
errors += [f"{u}: in sitemap.xml but no page" for u in sorted(locs - pages)]
print(f"seo check: {len(pages)} pages, {len(locs)} sitemap URLs, {len(errors)} errors")
for e in errors[:50]:
    print("  " + e)
sys.exit(1 if errors else 0)
