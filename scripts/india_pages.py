"""Build the India-targeted English home (/en/) and /en/label-printing/ for Indian B2B buyers.

Decided 2026-12-08: the English site is aimed at the Indian market (one English in the language menu, no flags,
no Hindi). The other /en/ pages stay the translations written by build_langs.py.

Usage: python3 scripts/india_pages.py deploy/site      (run after build_langs.py: it replaces the translated /en/ home)

Layout chosen 2026-12-08 (proposal A + B + C):
- /en/ : engineering-partner home (A) with a finder, product cards, quick specs, FAQ and a sticky quote form (B).
- /en/label-printing/ : process story for label and package printing (C).
Facts come only from docs/reference/company_facts.md and the English product pages (wavelengths, sizes, outputs).
Not published until confirmed: 50 Hz / 415 V compatibility per model, WhatsApp (no number yet), India customers.
"""
import html
import json
import os
import re
import sys

DOMAIN = "https://www.lichtzen.com"
CSS = '<link href="/assets/india.css?v=20261208c" rel="stylesheet"/>'
JS = '<script defer="" src="/assets/india.js?v=20261208c"></script>'
MAIL, TEL, TEL_TXT = "itl@lichtzen.com", "+827040886117", "+82-70-4088-6117"
PROFILE = "/assets/legacy/f30181a15503.pdf"
ARROW = '<svg aria-hidden="true" viewbox="0 0 24 24"><path d="M4 12h15M13 6l6 6-6 6"></path></svg>'
e = html.escape


def img(src, alt, w, h, small=None, eager=False, sizes="(max-width: 900px) 100vw, 50vw"):
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    ss = f' sizes="{sizes}" srcset="{small[0]} {small[1]}w, {src} {w}w"' if small else ""
    return f'<img alt="{e(alt)}" decoding="async" height="{h}" {load} src="{src}"{ss} width="{w}"/>'


def a(href, text, cls="in-btn"):
    return f'<a class="{cls}" href="{href}">{text}</a>'


# ------------------------------------------------------------------ shared content
PHOTO = {
    "led": img("/assets/media/eng/led-system.webp", "LICHTZEN UV LED curing system with conveyor in the Gunpo factory", 980, 653,
               ("/assets/media/eng/led-system-640.webp", 640), eager=True),
    "cfd": img("/assets/media/eng/cfd-lamp-cooling.webp", "Thermal and air-flow simulation of a UV lamp housing", 784, 394),
    "assembly": img("/assets/media/eng/assembly.webp", "Curing equipment being assembled in the LICHTZEN factory", 562, 374),
    "verify": img("/assets/media/eng/verify.webp", "Measuring the UV output of a UV LED curing unit with a radiometer", 840, 430,
                  ("/assets/media/eng/verify-640.webp", 640)),
    "lamps": img("/assets/media/lamps/mercury-uv-lamps.webp", "Mercury UV curing lamps made by LICHTZEN", 1280, 854, eager=True),
}

PRODUCTS = [  # (key, name, chips, text, photo, details link, industries for the finder)
    ("linear-uv-led", "Linear UV LED module", ["365 / 385 / 395 / 405 nm", "100–2,100 mm", "Air or water cooled"],
     "Line-irradiation curing on printing, coating and film lines.",
     img("/assets/legacy/c47e8b6a7d0e.webp", "Linear type UV LED module", 750, 387), "/en/products/linear-uv-led/", "label film pcb bonding"),
    ("mercury-uv-lamp", "Mercury UV lamps", ["365 nm centre", "50–200 W/cm", "Custom length"],
     "Curing lamps for inks, varnishes and coatings, and replacement lamps made to your length.",
     img("/assets/media/lamps/mercury-uv-lamps.webp", "Mercury UV curing lamps", 1280, 854), "/en/products/mercury-uv-lamp/", "label film pcb"),
    ("roll-to-roll-uv-system", "Roll-to-roll UV system", ["Hg or metal halide 3–16 kW", "300–1,500 mm width"],
     "UV curing for film and coating lines, combined with your coater.",
     img("/assets/optimized/b624afd8869d.webp", "Roll-to-roll UV curing system", 750, 386), "/en/products/roll-to-roll-uv-system/", "film label"),
    ("mir-drying-systems", "MIR drying system", ["MIR lamps 2–6 µm", "Conveyor type"],
     "Infrared drying for water-based paints, inks and coatings.",
     img("/assets/media/mir-700.webp", "MIR conveyor drying system", 1440, 640), "/en/products/mir-drying-systems/", "drying label film"),
]

SPECS = [  # verified ranges only (company_facts.md section 6 and English product pages)
    ("Linear UV LED", "/en/products/linear-uv-led/", "UV LED", "365 / 385 / 395 / 405 nm", "Length 100–2,100 mm", "3–10 W/cm²"),
    ("Area UV LED", "/en/products/area-uv-led/", "UV LED", "365 / 385 / 395 / 405 nm", "Working distance 10–50 mm", "3–20 W/cm²"),
    ("Mercury UV lamp", "/en/products/mercury-uv-lamp/", "Lamp", "365 nm centre", "Custom, up to 2,500 mm", "50–200 W/cm"),
    ("Metal-halide UV lamp", "/en/products/metal-halide-uv-lamp/", "Lamp", "265–420 nm (365 nm peak)", "Custom, up to 2,500 mm", "50–200 W/cm"),
    ("Roll-to-roll UV system", "/en/products/roll-to-roll-uv-system/", "Hg / metal halide", "—", "Curing width 300–1,500 mm", "3–16 kW"),
    ("MIR / NIR lamps", "/en/products/mir-lamps/", "IR lamp", "MIR 2–6 µm", "300–2,000 mm", "—"),
]

INDUSTRIES = [  # (name, use, link)
    ("Label &amp; package printing", "UV inks and varnishes, IR drying", "/en/label-printing/"),
    ("Film &amp; coating", "Roll-to-roll curing of film and optical materials", "/en/solutions/film/"),
    ("PCB &amp; electronics", "Solder mask, legend ink and coatings", "/en/solutions/pcb-printing/"),
    ("Bonding &amp; display", "UV adhesives, OCA and OCR", "/en/solutions/bonding/"),
    ("IR heating &amp; drying", "Water-based paints and coatings", "/en/solutions/ir-drying/"),
]

STEPS = [
    ("Process review", "Material, ink or coating, width, line speed, space and site power supply."),
    ("Sample test", "We cure or dry your material in our lab, free of charge, before you decide."),
    ("Design &amp; build", "Optics, cooling and conveyor designed and assembled in our factory in Gunpo, Korea."),
    ("Verify &amp; support", "UV output measured before shipping; replacement lamps made to your specification."),
]

FAQ_HOME = [
    ("Can you test our material before we buy?",
     "Yes. Send us your substrate with the ink or coating and we cure or dry it in our lab free of charge, then share the result with you before you decide."),
    ("Can you make replacement lamps for our existing machine?",
     "We make mercury, metal-halide, MIR and NIR lamps in our own factory, in custom lengths up to 2,500 mm. Send a photo of the lamp with its length, power and end fittings and we will confirm what we can supply."),
    ("Which power supply do your systems use in India?",
     "Tell us your site supply, for example 415 V three-phase 50 Hz, in the quote form. We confirm the electrical specification for the model you need before we quote."),
    ("UV LED or mercury lamp: which should we choose?",
     "UV LED (365–405 nm) gives low heat and suits heat-sensitive film and labels. Mercury lamps (365 nm centre) cover a broad spectrum for thin inks and coatings, and metal-halide lamps suit thicker coatings. A sample test on your material settles the choice."),
    ("What do you need from us for a quote?",
     "Your material, the ink or coating, web or part width, line speed, the space available, your power supply and, if possible, photos or drawings of the line."),
    ("How do you work with customers outside Korea?",
     "Our international sales engineers reply in English by email. LICHTZEN has supplied customers in 39 countries since the company was founded in 1995."),
]

FAQ_LABEL = [
    ("UV LED or mercury lamp for label printing?",
     "UV LED (365–405 nm) runs cooler, which helps on thin films and heat-sensitive labels. Mercury lamps cure a wide range of conventional UV inks and varnishes. We recommend one after a sample test with your ink and substrate."),
    ("Can you supply lamps that fit the curing units on our press?",
     "We make mercury and metal-halide UV lamps in custom lengths up to 2,500 mm. Send a photo of the current lamp with its length, power and end fittings and we will confirm a matching lamp."),
    ("Do you also dry water-based inks and coatings?",
     "Yes. Our MIR and NIR infrared lamps and MIR drying systems dry water-based paints, inks and coatings."),
]


def faq_html(items):
    return "".join(f'<details class="in-faq-item"><summary>{q}</summary><p>{x}</p></details>' for q, x in items)


def faq_ld(items):
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in items]}


def product_cards(items, link_base):
    out = []
    for key, name, chips, text, photo, link, ind in items:
        out.append(
            f'<article class="in-card" data-ind="{ind}"><div class="in-card-img">{photo}</div><div class="in-card-body">'
            f'<h3>{name}</h3><ul class="in-chips">{"".join(f"<li>{c}</li>" for c in chips)}</ul><p>{text}</p>'
            f'<div class="in-card-act">{a(f"{link_base}?product={key}#quote", "Get quote", "in-btn in-btn-sm")}'
            f'{a(link, "Details", "in-btn in-btn-sm in-btn-line")}</div></div></article>')
    return "".join(out)


def proof_strip():
    figs = [("cfd", "Thermal and air-flow simulation of a lamp housing"), ("assembly", "Assembled in our own factory"),
            ("verify", "UV output measured before shipping")]
    cards = "".join(f'<figure class="in-proof-fig">{PHOTO[k]}<figcaption>{c}</figcaption></figure>' for k, c in figs)
    return (f'<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">ENGINEERING BEHIND IT</span>'
            f'<h2>Designed before it is built.</h2></div><div class="in-proof">{cards}</div>'
            f'<p class="in-more">{a("/en/engineering/", "How we design, build and verify " + ARROW, "in-link")}</p></div></section>')


def quote_form():
    opt = lambda xs: "".join(f'<option value="{x}">{x}</option>' for x in xs)
    return f'''<aside class="in-quote" id="quote"><form class="in-quote-form" data-in-quote="" novalidate="">
<h2>Get a quote</h2><p class="in-quote-sub">An engineer replies by email, in English.</p>
<label><span>Company</span><input autocomplete="organization" id="in-company" name="company" type="text"/></label>
<label><span>Email *</span><input autocomplete="email" id="in-email" name="email" required="" type="email"/></label>
<label><span>Phone / WhatsApp</span><input autocomplete="tel" id="in-phone" name="phone" type="tel"/></label>
<label><span>City, State</span><input autocomplete="address-level2" id="in-city" name="city" type="text"/></label>
<label><span>Industry</span><select id="in-industry" name="industry"><option value="">Select</option>{opt([i[0].replace("&amp;", "&") for i in INDUSTRIES] + ["Other"])}</select></label>
<label><span>Product of interest</span><select id="in-product" name="product"><option value="">Not sure yet</option>{"".join(f'<option value="{p[0]}">{p[1]}</option>' for p in PRODUCTS)}<option value="replacement-lamp">Replacement lamp</option></select></label>
<label><span>Width and line speed</span><input id="in-size" name="size" placeholder="e.g. 330 mm, 60 m/min" type="text"/></label>
<label><span>Site power supply</span><select id="in-power" name="power">{opt(["415 V, 3-phase, 50 Hz", "230 V, 1-phase, 50 Hz", "Other", "Not sure"])}</select></label>
<label><span>Your material and process *</span><textarea id="in-message" name="message" required="" rows="4"></textarea></label>
<label><span>Photos or drawings</span><input id="in-files" multiple="" name="attachments[]" type="file"/></label>
<input aria-hidden="true" class="in-hp" name="botcheck" tabindex="-1" type="checkbox"/>
<label class="in-consent"><input id="in-consent" name="consent" required="" type="checkbox" value="1"/><span>I agree to the collection and use of personal information to answer my inquiry. <a href="/en/privacy/">View details</a></span></label>
<div class="ltz-captcha" data-captcha=""></div>
<button class="in-btn in-btn-block" type="submit">Send enquiry</button><p aria-live="polite" class="in-status"></p>
<div class="in-done" hidden=""><strong>Thank you.</strong><p>An engineer will reply to your email.</p></div>
</form><div class="in-quote-alt"><a href="mailto:{MAIL}">Email {MAIL}</a><a href="tel:{TEL}">Call {TEL_TXT}</a><a href="{PROFILE}">Company profile (PDF)</a></div></aside>'''


# ------------------------------------------------------------------ pages
def home():
    finder_opts = "".join(f'<option value="{k}">{n}</option>' for k, n in
                          [("label", "Label &amp; package printing"), ("film", "Film &amp; coating"), ("pcb", "PCB &amp; electronics"),
                           ("bonding", "Bonding &amp; display"), ("drying", "Drying water-based coatings")])
    proof = "".join(f'<div><strong>{t}</strong><span>{s}</span></div>' for t, s in [
        ("Since 1995", "UV equipment and light sources, Korea"), ("Made in-house", "UV and IR lamps, UV LED modules"),
        ("Free sample test", "On your material, before you decide"), ("ISO 9001 · 14001", "Quality and environmental management")])
    specs = "".join(f'<tr><th scope="row"><a href="{l}">{n}</a></th><td>{s}</td><td>{w}</td><td>{z}</td><td>{o}</td></tr>' for n, l, s, w, z, o in SPECS)
    inds = "".join(f'<a class="in-ind" href="{l}"><strong>{n}</strong><span>{u}</span>{ARROW}</a>' for n, u, l in INDUSTRIES)
    steps = "".join(f'<li><span>0{i}</span><strong>{t}</strong><p>{x}</p></li>' for i, (t, x) in enumerate(STEPS, 1))
    main = f'''<div class="in-util"><div class="container"><span>UV curing · IR drying systems and lamps, made in Korea since 1995</span>
<span class="in-util-links"><a href="mailto:{MAIL}">{MAIL}</a><a href="{PROFILE}">Company profile (PDF)</a><a href="#quote">Get a quote</a></span></div></div>
<section class="in-hero"><div class="container in-hero-grid"><div>
<span class="in-eyebrow">UV CURING · IR DRYING · LIGHT SOURCES</span>
<h1>Curing and drying systems, engineered for your production line.</h1>
<p class="in-lead">We make UV lamps, IR lamps and UV LED modules in our own factory in Korea, then design the system around your material, line speed and space.</p>
<form class="in-finder" data-in-finder=""><label><span>Your process</span><select name="ind">{finder_opts}</select></label>
<label><span>Width and line speed</span><input name="size" placeholder="e.g. 330 mm, 60 m/min" type="text"/></label>
<button class="in-btn" type="submit">Show matching systems</button></form></div>
<div class="in-hero-img">{PHOTO["led"]}</div></div></section>
<div class="in-proofbar"><div class="container">{proof}</div></div>
<div class="container in-layout"><div class="in-col">
<section class="in-sec" id="systems"><div class="in-head"><span class="in-eyebrow">SYSTEMS AND LAMPS</span><h2>Start from what you need to cure or dry.</h2></div>
<div class="in-cards">{product_cards(PRODUCTS, "/en/")}</div></section>
<section class="in-sec" id="specs"><div class="in-head"><span class="in-eyebrow">QUICK SPECS</span><h2>Ranges we build to</h2></div>
<div class="in-table-wrap"><table class="in-table"><thead><tr><th scope="col">Product</th><th scope="col">Source</th><th scope="col">Wavelength</th><th scope="col">Size</th><th scope="col">Output</th></tr></thead><tbody>{specs}</tbody></table></div>
<p class="in-note">Power supply for India: give your site supply in the quote form (for example 415 V, 3-phase, 50 Hz). We confirm the electrical specification for each model before quoting.</p></section>
</div>{quote_form()}</div>
<section class="in-sec in-sec-alt" id="industries"><div class="container"><div class="in-head"><span class="in-eyebrow">INDUSTRIES</span><h2>Or start from your industry.</h2></div><div class="in-inds">{inds}</div></div></section>
<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">HOW WE WORK</span><h2>From your process data to a running line.</h2></div><ol class="in-steps">{steps}</ol></div></section>
{proof_strip()}
<section class="in-sec in-sec-alt" id="faq"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Questions from buyers</h2></div>{faq_html(FAQ_HOME)}</div></section>'''
    return dict(path="/en/", title="UV Curing &amp; IR Drying Systems for India | LICHTZEN",
                desc="UV curing systems, UV LED modules, UV lamps and IR drying systems for Indian printing, film, PCB and coating lines. Made in Korea since 1995. Free sample test and quote by email.",
                image="/assets/media/eng/led-system.webp", main=main, faq=FAQ_HOME, crumbs=[("Home", "/en/")])


def label():
    tabs = "".join(f'<a class="in-tab{" is-on" if l == "/en/label-printing/" else ""}" href="{l}"{" aria-current=\"page\"" if l == "/en/label-printing/" else ""}>{n}</a>' for n, _, l in INDUSTRIES)
    flow = [("Unwind", "Substrate in", False), ("Print", "Flexo or offset", False), ("UV curing", "LICHTZEN UV LED or UV lamp", True),
            ("IR drying", "LICHTZEN MIR / NIR, for water-based inks", True), ("Rewind", "Finished roll", False)]
    line = "".join(f'<li class="{"is-ltz" if on else ""}"><strong>{t}</strong><span>{s}</span></li>' for t, s, on in flow)
    rows = [("THE CHALLENGE", "Full cure at press speed, without heat damage",
             "Faster presses, thin films and heat-sensitive labels leave little margin for under-cure or excess heat."),
            ("OUR APPROACH", "Match lamp, optics and cooling to the press",
             "UV LED or mercury lamp, chosen after a sample test on your ink and substrate."),
            ("THE SYSTEM", "UV LED modules, UV lamps and IR drying",
             "Linear UV LED 365–405 nm in lengths of 100–2,100 mm, mercury UV lamps 50–200 W/cm, and MIR/NIR lamps for water-based inks.")]
    story = "".join(f'<div class="in-story-row"><span>{k}</span><div><h3>{h}</h3><p>{p}</p></div></div>' for k, h, p in rows)
    picks = [p for p in PRODUCTS if p[0] in ("linear-uv-led", "mercury-uv-lamp", "mir-drying-systems")]
    main = f'''<section class="in-story-top"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>Label &amp; package printing</span></nav>
<span class="in-eyebrow">CHOOSE YOUR PROCESS</span><h1>Every line is different. Start with yours.</h1>
<nav aria-label="Industries" class="in-tabs">{tabs}</nav></div></section>
<section class="in-sec"><div class="container in-story"><div class="in-story-img">{PHOTO["lamps"]}</div><div>
<span class="in-eyebrow">LABEL &amp; PACKAGE PRINTING</span><h2>UV inks and varnishes that cure fully at your press speed.</h2>{story}
<div class="in-actions">{a("/en/?need=sample#quote", "Send a sample for testing")}{a("/en/#specs", "See spec ranges", "in-btn in-btn-line")}</div></div></div></section>
<section class="in-sec in-sec-alt"><div class="container"><div class="in-head"><span class="in-eyebrow">WHERE WE FIT IN YOUR LINE</span><h2>Printing line, step by step</h2></div><ol class="in-line">{line}</ol></div></section>
<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">FOR THIS PROCESS</span><h2>Systems and lamps for label presses</h2></div><div class="in-cards in-cards-3">{product_cards(picks, "/en/")}</div></div></section>
{proof_strip()}
<section class="in-sec in-sec-alt"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Label printing questions</h2></div>{faq_html(FAQ_LABEL)}</div></section>
<section class="in-sec"><div class="container"><div class="in-band"><div><h2>Send us your ink and substrate.</h2><p>We test the cure in our lab and reply with a proposal for your press.</p></div>
<div class="in-actions">{a("/en/?need=sample#quote", "Request a sample test")}{a(PROFILE, "Company profile (PDF)", "in-btn in-btn-line in-btn-dark")}</div></div></div></section>'''
    return dict(path="/en/label-printing/", title="UV Curing for Label &amp; Package Printing in India | LICHTZEN",
                desc="UV LED modules, mercury UV lamps and IR drying for label and package printing presses. Sample test on your ink and substrate, lamps made to your length. LICHTZEN, Korea, since 1995.",
                image="/assets/media/lamps/mercury-uv-lamps.webp", main=main, faq=FAQ_LABEL,
                crumbs=[("Home", "/en/"), ("Label & package printing", "/en/label-printing/")])


# ------------------------------------------------------------------ shell
LINK_RE = r'<link href="[^"]*" (?:hreflang="[^"]*" )?rel="(?:canonical|alternate)"/>'


def seo_block(p, org, links=None):
    url = DOMAIN + p["path"]
    links = links or [f'<link href="{url}" rel="canonical"/>', f'<link href="{url}" hreflang="en" rel="alternate"/>']
    title = html.unescape(p["title"])
    graph = [
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": p["desc"], "inLanguage": "en",
         "about": {"@id": DOMAIN + "/#organization"}, "publisher": {"@id": DOMAIN + "/#organization"}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": DOMAIN + u}
                                                         for i, (n, u) in enumerate(p["crumbs"], 1)]},
        faq_ld(p["faq"]),
    ] + ([org] if org else [])
    meta = [f'<meta content="website" property="og:type"/>', '<meta content="LICHTZEN" property="og:site_name"/>',
            '<meta content="en_US" property="og:locale"/>', f'<meta content="{e(title)}" property="og:title"/>',
            f'<meta content="{e(p["desc"])}" property="og:description"/>', f'<meta content="{url}" property="og:url"/>',
            f'<meta content="{DOMAIN}{p["image"]}" property="og:image"/>', '<meta content="summary_large_image" name="twitter:card"/>']
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":"))
    return "<!--seo:start-->" + "".join(links + meta) + f'<script type="application/ld+json">{ld}</script><!--seo:end-->'


def build(site, shell, p, links=None):
    h = shell
    h = re.sub(r"<title>.*?</title>", f"<title>{p['title']}</title>", h, count=1, flags=re.S)
    h = re.sub(r'<meta content="[^"]*" name="description"/>', f'<meta content="{e(p["desc"])}" name="description"/>', h, count=1)
    old = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, flags=re.S)
    org = next((n for n in json.loads(old.group(1)).get("@graph", []) if n.get("@type") == "Organization"), None) if old else None
    h = re.sub(r"<!--seo:start-->.*?<!--seo:end-->", lambda m: seo_block(p, org, links), h, count=1, flags=re.S)
    h = h.replace("</head>", CSS + JS + "</head>", 1)
    h = h.replace(' aria-current="page"', "")
    # Language picker: the India pages have no translated twins, so each language goes to its home page.
    h = re.sub(r'(<a data-language-code="(\w+)" href=")[^"]*(")', lambda m: m.group(1) + ("/" if m.group(2) == "ko" else f"/{m.group(2)}/") + m.group(3), h)
    h = re.sub(r'<main[^>]*>.*?</main>', lambda m: f'<main class="in-page" id="main">{p["main"]}</main>', h, count=1, flags=re.S)
    out = os.path.join(site, p["path"].strip("/"), "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(h)


def listings(site):
    """Add the label printing page to the sitemap and the India pages to llms.txt (build_langs rewrites both each build)."""
    sm = os.path.join(site, "sitemap.xml")
    s = open(sm, encoding="utf-8").read()
    rows = "".join(f"<url><loc>{DOMAIN}{u}</loc></url>\n" for u in ("/en/label-printing/",) if f"<loc>{DOMAIN}{u}</loc>" not in s)
    if rows:
        open(sm, "w", encoding="utf-8").write(s.replace("</urlset>", rows + "</urlset>"))
    lf = os.path.join(site, "llms.txt")
    t = open(lf, encoding="utf-8").read().split("\n## India pages")[0].rstrip() + "\n"
    t += ("\n## India pages\n\nThe English home page is written for buyers in India: systems, spec ranges, FAQ and a quote form.\n\n"
          f"- [UV curing and IR drying systems for India]({DOMAIN}/en/): UV LED modules, UV lamps, roll-to-roll UV and MIR drying; spec ranges and quote by email.\n"
          f"- [UV curing for label and package printing]({DOMAIN}/en/label-printing/): UV LED or mercury lamp chosen after a sample test; lamps made to your length; IR drying for water-based inks.\n")
    open(lf, "w", encoding="utf-8").write(t)


def main(site):
    # /en/ is written by build_langs.py; this replaces its home page and adds label printing.
    shell = open(os.path.join(site, "en", "engineering", "index.html"), encoding="utf-8").read()
    home_html = open(os.path.join(site, "en", "index.html"), encoding="utf-8").read()
    seo = re.search(r"<!--seo:start-->.*?<!--seo:end-->", home_html, flags=re.S)
    home_links = re.findall(LINK_RE, seo.group(0)) if seo else None   # keep the home page's canonical and hreflang set
    build(site, shell, home(), home_links)
    build(site, shell, label())
    listings(site)
    print("India pages written: /en/, /en/label-printing/")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
