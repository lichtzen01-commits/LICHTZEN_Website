"""India menu and footer on every /en/ page (2026-12-16).

/en/ is the India-targeted English site, but build_langs.py gives it the Korean head-office menu.
This swaps in a buyer-first menu (lamps, industries, systems, guides, about), a "Get a quote" header
button and an India footer. Run after india_pages.py and lamp_finder.py. Other languages are untouched.
Usage: python3 scripts/india_nav.py <site dir>
"""
import hashlib
import glob
import json, html, os, re, sys

Q = "/en/#quote"
MENU = [  # (group, landing page, [(title, blurb, link)])
    ("Engineering", "/en/engineering/", [  # engineering leads: it is what LICHTZEN sells first (user, 2026-12-16)
        ("Engineering overview", "Design, analysis, manufacturing and verification under one roof", "/en/engineering/"),
        ("Design", "Light source and equipment design from your material and process", "/en/engineering/#design"),
        ("Analysis", "Optical, thermal and airflow analysis to cut trial and error", "/en/engineering/#analysis"),
        ("Manufacturing", "Lamps to full lines, made in our own factory in Korea", "/en/engineering/#manufacturing"),
        ("Verification", "Light measurement and sample tests before you decide", "/en/engineering/#verification"),
        ("Projects", "Systems we have built, with key specs", "/en/projects/"),
        ("Light-source technology", "UV lamp, UV LED and IR review criteria", "/en/technology/"),
        ("Lamp spec designer (3D)", "Design a lamp specification in 3D", "/en/lamp/"),
    ]),
    ("Industries", "/en/industries/", None),  # filled from india_pages.INDUSTRIES
    ("UV systems", "/en/products/", [
        ("All products", "Find products by use and light source", "/en/products/"),
        ("UV curing systems", "Conveyor and inline UV curing systems", "/en/products/?category=equipment"),
        ("UV LED", "Spot and line UV LED sources", "/en/products/?category=led"),
        ("IR·MIR drying", "Infrared heating and drying", "/en/products/?category=ir"),
        ("Conveyors", "Conveyors for curing and drying lines", "/en/conveyors/"),
        ("UV-C disinfectors", "254 nm and Far-UVC 222 nm", "/en/uvc-disinfection/"),
        ("Product selection guide", "Choose a light source for your process", "/en/selection-guide/"),
    ]),
    ("Replacement lamps", "/en/lamp-finder/", [
        ("UV lamp prices (₹)", "Door-to-door prices by arc length", "/en/#path-lamp"),
        ("Find your lamp", "Search by part number, machine or size", "/en/lamp-finder/"),
        ("Find by machine", "Tap your press brand, send photos on WhatsApp", "/en/lamp-finder/#machine"),
        ("Mercury UV lamps", "Made to your length in our factory", "/en/products/mercury-uv-lamp/"),
        ("Metal halide UV lamps", "Iron- and gallium-doped lamps", "/en/products/metal-halide-uv-lamp/"),
        ("Gallium UV lamps", "For thick and pigmented layers", "/en/products/gallium-uv-lamp/"),
        ("Power supplies & parts", "Power supplies, reflectors and spares", "/en/products/?category=components"),
        ("How to choose a lamp", "What to measure on your old lamp", "/en/knowledge/choose-replacement-uv-lamp/"),
    ]),
    ("Guides", "/en/knowledge/", None),  # filled from knowledge_pages
    ("About", "/en/company/", [
        ("Company overview", "Founded in 1995 in Korea", "/en/company/"),
        ("Quality & certification", "ISO 9001 and 14001, patents", "/en/company/certifications/"),
        ("R&D & manufacturing", "Research lab and our own factory", "/en/company/organization/"),
        ("History", "Our history since 1995", "/en/company/history/"),
        ("Exhibitions", "Trade shows we attend", "/en/exhibitions/"),
        ("News", "New products and announcements", "/en/news/"),
        ("Become a partner", "Dealers and partners in India", "/en/partner/"),
        ("Contact us", "Email, phone and WhatsApp", "/en/contact/"),
    ]),
]
FOOT_LINKS = [("Engineering", "/en/engineering/"), ("Projects", "/en/projects/"), ("UV lamp prices", "/en/#path-lamp"), ("Find your lamp", "/en/lamp-finder/"), ("Industries", "/en/industries/"),
              ("Guides", "/en/knowledge/"), ("Become a partner", "/en/partner/"), ("Specs & catalogs", "/en/resources/"),
              ("Careers", "/en/company/careers/")]
WA = "https://wa.me/821042719995"
ARROW = '<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"></path></svg>'
WA_ICO = '<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.6-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.8s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 2c.1.2.1.3 0 .5l-.4.6c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.1 1.3 2.4 1.5.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l2 .9c.3.1.5.2.5.3.1.2.1.7-.1 1.3z" fill="currentColor"></path></svg>'
SEARCH_ICO = '<svg aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="1.8" viewbox="0 0 24 24"><circle cx="11" cy="11" r="6"></circle><path d="m20 20-4.5-4.5"></path></svg>'


def esc(s):
    return html.escape(s, quote=True)


def fill(site):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import india_pages as ip, knowledge_pages as kp
    at = {g: i for i, (g, _, _) in enumerate(MENU)}
    MENU[at["Industries"]] = ("Industries", "/en/industries/", [("All industries", "Every process we cure or dry", "/en/industries/")]
               + [(html.unescape(n), html.unescape(u), l) for n, u, l in ip.INDUSTRIES])
    MENU[at["Guides"]] = ("Guides", "/en/knowledge/", [("All guides", "Written by our application engineers", "/en/knowledge/")]
               + [(html.unescape(d["name"]), d["desc"][:60].rsplit(" ", 1)[0] + "…", f"/en/knowledge/{d['slug']}/") for d in kp.articles(ip)]
               + [("Specs & catalogs", "Catalogue PDFs and specifications", "/en/resources/"), ("FAQ", "Common questions", "/en/faq/")])


PIC = {  # photos without Korean text for the lamp cards
    "/en/#path-lamp": "/assets/media/lamps/mercury-uv-lamps-640.webp",
    "/en/products/gallium-uv-lamp/": "/assets/media/lamps/metal-halide-uv-lamps-640.webp",
    "/en/products/?category=components": "/assets/media/uv-reflectors.webp",
    "/en/lamp-finder/": "/assets/media/lamps/gl-lamps-640.webp",
    "/en/knowledge/choose-replacement-uv-lamp/": "/assets/media/lamps/exposure-lamps-640.webp",
}


def pictures(site):
    """Card photos: PIC, else the old menu's photo for the same link, else the page's own share image."""
    pic = dict(PIC)
    for h, s in re.findall(r'<a class="mega-card" href="([^"]+)"><span class="mega-card-img[^"]*"><img[^>]*? src="([^"]+)"',
                           open(os.path.join(site, "en", "engineering", "index.html"), encoding="utf-8").read()):
        pic.setdefault(h, s)
    for _, _, items in MENU:
        for _, _, l in items:
            if l in pic:
                continue
            f = os.path.join(site, l.split("#")[0].split("?")[0].strip("/"), "index.html")
            m = os.path.exists(f) and re.search(r'content="https?://[^/"]+(/[^"]+)" property="og:image"', open(f, encoding="utf-8").read())
            pic[l] = m.group(1) if m else "/assets/optimized/a23e62ee0e74.webp"
    return pic


def desktop(pic):
    out = []
    for g, land, items in MENU:
        cards = "".join(f'<a class="mega-card" href="{esc(l)}"><span class="mega-card-img"><img alt="" decoding="async" height="225" loading="lazy" src="{pic[l]}" width="400"/></span>'
                        f'<strong>{esc(t)}</strong><small>{esc(b)}</small></a>' for t, b, l in items)
        out.append(f'<div class="nav-group"><a href="{land}">{esc(g)}</a><button aria-expanded="false" aria-label="{esc(g)} submenu" class="nav-expand" type="button">⌄</button>'
                   f'<div class="nav-panel nav-mega nav-cards"><div class="mega-head"><strong>{esc(g)}</strong></div><div class="mega-cards">{cards}</div></div></div>')
    return '<nav aria-label="Main menu" class="desktop-nav">' + "".join(out) + "</nav>"


def mobile():
    out = [f'<a class="mobile-quote" href="{Q}">Get a quote →</a>']
    for i, (g, _, items) in enumerate(MENU):
        out.append(f'<details class="mobile-group"{" open" if i == 0 else ""}><summary>{esc(g)}</summary><div class="mobile-sub">'
                   + "".join(f'<a href="{esc(l)}">{esc(t)}</a>' for t, _, l in items) + "</div></details>")
    return '<nav aria-label="Mobile menu" class="mobile-nav" id="mobile-nav">' + "".join(out) + "</nav>"


def current(h, path):
    """Mark the menu group that holds this page (same idea as apply_nav.py's aria-current).
    Exact link match wins; otherwise the longest menu link that is a parent folder of the page."""
    best, size = None, 0
    for g, land, items in MENU:
        for l in [land] + [l for _, _, l in items]:
            l = l.split("#")[0].split("?")[0]
            if l in ("/en/", ""):
                continue
            n = 10**6 if path == l else (len(l) if l.endswith("/") and path.startswith(l) else 0)
            if n > size:
                best, size = (g, land), n
    if not best:
        return h
    g, land = best
    h = h.replace(f'<a href="{land}">{esc(g)}</a><button', f'<a aria-current="page" href="{land}">{esc(g)}</a><button', 1)
    return h.replace(f'<summary>{esc(g)}</summary>', f'<summary aria-current="page">{esc(g)}</summary>', 1)


def footer(h):
    h = re.sub(r'<div class="fc-card fc-duo">(?:(?!</div>).)*?Domestic inquiries.*?</div>',
               f'<a class="fc-card fc-wa" href="{WA}" rel="noopener noreferrer" target="_blank"><span aria-hidden="true" class="fc-ico">{WA_ICO}</span>'
               '<span class="fc-label">WhatsApp</span><strong>+82 10-4271-9995</strong></a>', h, count=1, flags=re.S)
    h = re.sub(r'<a class="fc-card fc-as" href="/en/support/lamp-as/">.*?</a>',
               f'<a class="fc-card fc-find" href="/en/lamp-finder/"><span aria-hidden="true" class="fc-ico">{SEARCH_ICO}</span>'
               '<span class="fc-label">Replacement lamps</span><strong>Find your lamp →</strong></a>', h, count=1, flags=re.S)
    return re.sub(r'(<div class="footer-links"><nav aria-label="Quick links">).*?(<a href="https://www.osucon)',
                  lambda m: m.group(1) + "".join(f'<a href="{l}">{esc(t)}</a>' for t, l in FOOT_LINKS) + m.group(2), h, count=1, flags=re.S)


def main(site):
    fill(site)
    pic = pictures(site)
    nav_d, nav_m = desktop(pic), mobile()
    n = 0
    for f in glob.glob(os.path.join(site, "en", "**", "index.html"), recursive=True):
        h = open(f, encoding="utf-8").read()
        if 'class="desktop-nav"' not in h:
            continue
        path = "/" + os.path.relpath(os.path.dirname(f), site).replace(os.sep, "/") + "/"
        new = re.sub(r'<nav aria-label="Main menu" class="desktop-nav">.*?</nav>(?=<a class="header-cta")', lambda m: nav_d, h, count=1, flags=re.S)
        new = re.sub(r'<nav aria-label="Mobile menu" class="mobile-nav" id="mobile-nav">.*?</nav>(?=</div></header>|</header>)', lambda m: nav_m, new, count=1, flags=re.S)
        new = re.sub(r'<a class="header-cta" href="[^"]*">[^<]*', f'<a class="header-cta" href="{Q}">Get a quote', new, count=1)
        new = footer(current(new, path))
        new = re.sub(r'/assets/optimized/(\w+)\.webp', lambda m: m.group(0)[:-5] + "-en.webp" if os.path.exists(os.path.join(site, "assets", "optimized", m.group(1) + "-en.webp")) else m.group(0), new)   # English diagrams (scripts/en_diagrams.py)
        new = new.replace('<a href="/en/">HOME</a>', '<a href="/en/">Home</a>')
        new = re.sub(r'<a class="phone" href="tel:\+82314196700">\+82-31-419-6700</a><p>[^<]*</p>',   # India site: WhatsApp and international sales, not the Korean desk
                     f'<a class="phone" href="{WA_URL}" rel="noopener" target="_blank">WhatsApp +82 10-4271-9995</a><p>Sales and service for India · international sales +82-70-4088-6117</p>', new)
        if "in-search-ic" not in new:   # site search icon (2026-12-17), next to the quote-list cart
            new = new.replace('<details class="language-picker"', SEARCH_IC + '<details class="language-picker"', 1)
        assert new.count('class="desktop-nav"') == 1 and "Domestic inquiries" not in new[new.find("<footer"):], f
        if new != h:
            open(f, "w", encoding="utf-8").write(new); n += 1
    print(f"india menu and footer: {n} /en/ pages")
    slim_i18n(site)
    search_index(site)


def slim_i18n(site):
    """/en/ pages load the English-only dictionaries (scripts/i18n_en.js), deferred, so they do not block the first paint on slow 4G."""
    js = os.path.join(site, "assets", "i18n-en.js")
    ver = hashlib.md5(open(js, "rb").read()).hexdigest()[:8]
    n = 0
    for f in glob.glob(os.path.join(site, "en", "**", "*.html"), recursive=True):
        h = open(f, encoding="utf-8").read()
        new = re.sub(r'<script>\(function\(\)\{var l=new URLSearchParams\(location\.search\)\.get\("lang"\);if\([^)]*\)document\.write\(.*?\);\}\)\(\);</script>|<script defer="" src="/assets/i18n-en\.js\?v=[^"]*"></script>',
                     f'<script defer="" src="/assets/i18n-en.js?v={ver}"></script>', h)
        new = new.replace('aria-label="현재 위치"', 'aria-label="You are here"')
        new = new.replace("<span data-language-name=\"\">Korean</span>", "<span data-language-name=\"\">English</span>")  # no flash of the wrong label before i18n runs
        if new != h:
            open(f, "w", encoding="utf-8").write(new); n += 1
    print(f"i18n-en: {n} /en/ pages")


WA_URL = "https://wa.me/821042719995"
SEARCH_IC = ('<a aria-label="Search the site" class="in-search-ic" href="/en/search/"><svg aria-hidden="true" fill="none" height="22" stroke="currentColor" '
             'stroke-linecap="round" stroke-width="2" viewBox="0 0 24 24" width="22"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></svg></a>')


def search_index(site):
    """assets/search-en.json for /en/search/: every /en/ page (title, h1, description) plus each FAQ question."""
    from bs4 import BeautifulSoup
    rows = []
    for f in sorted(glob.glob(os.path.join(site, "en", "**", "index.html"), recursive=True)):
        path = "/" + os.path.relpath(os.path.dirname(f), site).replace(os.sep, "/") + "/"
        if path.startswith(("/en/search/", "/en/lamp/")):
            continue
        soup = BeautifulSoup(open(f, encoding="utf-8").read(), "html.parser")
        t = (soup.title.string or "").split(" | ")[0].strip() if soup.title else ""
        h1 = soup.h1.get_text(" ", strip=True) if soup.h1 else ""
        d = soup.find("meta", attrs={"name": "description"})
        rows.append({"u": path, "t": h1 or t, "d": d.get("content", "").strip() if d else "", "k": t})
        if path == "/en/faq/":
            for q in soup.select("main details summary"):
                ans = q.parent.get_text(" ", strip=True)[len(q.get_text(" ", strip=True)):].strip()
                rows.append({"u": path, "t": q.get_text(" ", strip=True), "d": ans[:220], "k": ""})
    json.dump(rows, open(os.path.join(site, "assets", "search-en.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"search index: {len(rows)} entries")


if __name__ == "__main__":
    main(sys.argv[1])
