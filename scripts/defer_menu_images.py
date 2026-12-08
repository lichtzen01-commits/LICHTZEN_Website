"""Dropdown-menu photo cards: load their pictures only when a menu is opened (or after the page has loaded).

Runs on the built copy after the staff edits are applied (cms_apply works on src), so the editor still
sees normal <img src>. nav-mega.js puts data-src back into src.
Usage: python3 scripts/defer_menu_images.py <site dir>
"""
import glob, os, re, sys

site = sys.argv[1]
card = re.compile(r'(<span class="mega-card-img[^"]*"><img\b[^>]*?) src="([^"]+)"')
pages = changed = 0
for path in glob.glob(os.path.join(site, "**", "*.html"), recursive=True):
    text = open(path, encoding="utf-8").read()
    new, n = card.subn(r'\1 data-src="\2"', text)
    if n:
        open(path, "w", encoding="utf-8").write(new)
        pages += 1; changed += n
print(f"menu photos deferred: {changed} on {pages} pages")
