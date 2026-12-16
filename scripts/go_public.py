"""Launch switch: open the built site to search engines (run on the deploy copy only, never on deploy/site).

Removes the preview's noindex meta from every page and writes a robots.txt that allows crawling and names the sitemap.
The admin, test and /website/ redirect pages stay noindex. Turned on by the GitHub repository variable SITE_PUBLIC=true
(Settings > Secrets and variables > Actions > Variables); see docs/HOSTING_OPTIONS.md.
Run: python3 scripts/go_public.py _site"""
import os, sys

ROOT = sys.argv[1]
assert os.path.abspath(ROOT) != os.path.abspath("deploy/site"), "run on the deploy copy, not deploy/site"
META = '<meta content="noindex,nofollow" name="robots"/>'
KEEP = ("admin/", "test/", "website/", "cms/")
n = 0
for d, _, fs in os.walk(ROOT):
    for f in fs:
        rel = os.path.relpath(os.path.join(d, f), ROOT)
        if not f.endswith(".html") or rel.startswith(KEEP):
            continue
        p = os.path.join(d, f)
        h = open(p, encoding="utf-8").read()
        if META in h:
            open(p, "w", encoding="utf-8").write(h.replace(META, "")); n += 1
with open(os.path.join(ROOT, "robots.txt"), "w") as f:
    f.write("User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /test/\n\nSitemap: https://www.lichtzen.com/sitemap.xml\n")
print(f"go public: noindex removed from {n} pages, robots.txt opened")
