"""Build the India-targeted English home (/en/) and /en/label-printing/ for Indian B2B buyers.

Decided 2026-12-08: the English site is aimed at the Indian market (one English in the language menu, no flags,
no Hindi). The other /en/ pages stay the translations written by build_langs.py.

Usage: python3 scripts/india_pages.py deploy/site      (run after build_langs.py: it replaces the translated /en/ home)

Layout chosen 2026-12-08 (proposal A + B + C):
- /en/ : engineering-partner home (A) with a finder, product cards, quick specs, FAQ and a sticky quote form (B).
- /en/label-printing/ : process story for label and package printing (C).
Facts come only from docs/reference/company_facts.md and the English product pages (wavelengths, sizes, outputs).
Not published until confirmed: 50 Hz / 415 V compatibility per model, India customers. WhatsApp +82 10-4271-9995 (2026-12-09).
"""
import html
import json
import os
import re
import sys
from urllib.parse import quote, urlencode

DOMAIN = "https://www.lichtzen.com"
CSS = '<link href="/assets/india.css?v=20261216m" rel="stylesheet"/>'
JS = '<script defer="" src="/assets/india.js?v=20261216e"></script>'
MAIL, TEL, TEL_TXT = "itl@lichtzen.com", "+827040886117", "+82-70-4088-6117"
WA, WA_TXT = "https://wa.me/821042719995", "+82 10-4271-9995"   # sales WhatsApp, set 2026-12-09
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

# Lamp prices for India (set by sales in content/prices.json, editable in /admin/cms): ₹ by arc (lighted) length,
# door to door (DAP India), per piece, + GST. The lamp finder and the quotation PDF (india.js) read the same file.
PRICE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "prices.json")
_P = json.load(open(PRICE_FILE, encoding="utf-8"))
HG_BANDS = [(b["arc_from_mm"], b["inr"]) for b in _P["mercury"]]
MH_BANDS = [(b["arc_from_mm"], b["inr"]) for b in _P["metal_halide_gallium"]]
assert HG_BANDS and MH_BANDS and all(a < b for (a, _), (b, _) in zip(HG_BANDS, HG_BANDS[1:])), "price bands must go up by length"
DELIVERY = _P.get("delivery") or "1–2 weeks"


def inr(n):
    return f"₹{n:,}"   # all bands are under ₹1 lakh, so Western grouping equals Indian grouping


def bands_text(bands):
    return " · ".join(f"{mm:,} mm+ {inr(r)}" for mm, r in bands)


HG_FROM, MH_FROM = inr(HG_BANDS[0][1]), inr(MH_BANDS[0][1])
PRICE_BANDS = (f"By arc length, mercury lamps: {bands_text(HG_BANDS)}. "
               f"Metal halide and gallium lamps: {bands_text(MH_BANDS)}.")
PRICE_NOTE = ("India promotional price, per lamp, door to door to your factory in India (DAP). "
              "Prices apply to delivery addresses in India; for other countries, please ask for a quote. "
              "Import duty and IGST (GST) are paid on arrival. The exact price depends on power and quantity.")
DOOR = "India promotional price · door to door to your factory"
BANDS = {"mercury-uv-lamp": HG_BANDS, "metal-halide-uv-lamp": MH_BANDS, "gallium-uv-lamp": MH_BANDS}
PRICES = {
    "mercury-uv-lamp": f"Mercury (Hg) lamps from {HG_FROM}",
    "metal-halide-uv-lamp": f"Metal halide (Fe) lamps from {MH_FROM}",
    "gallium-uv-lamp": f"Gallium (Ga) lamps from {MH_FROM}",
}


PRODUCTS = [  # (key, name, chips, text, photo, details link, industries for the finder)
    ("linear-uv-led", "Linear UV LED module", ["365 / 385 / 395 / 405 nm", "100–2,100 mm", "Air or water cooled"],
     "Line-irradiation curing on printing, coating and film lines.",
     img("/assets/legacy/c47e8b6a7d0e.webp", "Linear type UV LED module", 750, 387), "/en/products/linear-uv-led/", "label film pcb bonding"),
    ("mercury-uv-lamp", "Mercury vapour UV curing lamps", ["365 nm centre", "50–200 W/cm", "Custom length"],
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
     "Our international sales engineers reply in English by email, and our service team in India supports you after delivery. Replacement lamps reach India in 1–2 weeks. LICHTZEN has supplied customers in 39 countries since the company was founded in 1995."),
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


WA_ICON = ('<svg aria-hidden="true" fill="none" height="18" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" viewBox="0 0 24 24" width="18">'
           '<path d="M3.5 20.5l1.3-4A8.5 8.5 0 1 1 8 19.6z"/><path d="M9 8.5c0 3.5 2.6 6.5 6.5 6.5l1-1.6-2-1-1 1c-1.2-.5-2.3-1.6-2.9-2.9l1-1-1-2z" fill="currentColor" stroke="none"/></svg>')
PLANE = ('<svg aria-hidden="true" fill="currentColor" height="16" viewBox="0 0 24 24" width="16"><path d="M21 15.5v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V8.5l-8 5v2l8-2.5V18l-2 1.5V21l3.5-1 3.5 1v-1.5L13 18v-5z"/></svg>')


# Card photo story (2026-12-16): product -> our assembly -> output check. Plays on hover, and on its own on touch screens.
CARD_SLIDES = ('<span aria-hidden="true" class="in-card-slides">'
               '<figure><img alt="" decoding="async" loading="lazy" src="/assets/media/eng/assembly.webp"/><figcaption>Built in our own factory</figcaption></figure>'
               '<figure><img alt="" decoding="async" loading="lazy" src="/assets/media/eng/verify-640.webp"/><figcaption>UV output measured before shipping</figcaption></figure></span>')


def card_deal(key):
    """Lamp cards: the two selling points, price and delivery, as the biggest thing under the title."""
    if key not in BANDS:
        return ""
    return (f'<div class="in-card-deal"><p class="in-card-price"><small>From</small> {inr(BANDS[key][0][1])} <small>+ GST / lamp, door to door</small></p>'
            f'<span class="in-card-ship">{PLANE}Lamps to India in {DELIVERY}</span></div>')


def product_cards(items, link_base):
    out = []
    for key, name, chips, text, photo, link, ind in items:
        out.append(
            f'<article class="in-card" data-ind="{ind}" data-qkey="{key}" data-qname="{html.escape(html.unescape(name))}" data-qneed="{"lamp" if key in LAMP_KEYS else "system"}">'
            f'<div class="in-card-img">{photo}{CARD_SLIDES}<span class="in-card-ribbon">Made in our Korea factory</span></div><div class="in-card-body">'
            f'<h3>{name}</h3>{card_deal(key)}<ul class="in-chips">{"".join(f"<li>{c}</li>" for c in chips)}</ul><p>{text}</p>'
            f'<div class="in-card-act"><a class="in-btn in-btn-sm" data-add-quote="" href="{link_base}?product={key}#quote">Get Best Price</a>'
            f'<a class="in-btn in-btn-sm in-btn-wa" href="{WA}?text={quote("Hi LICHTZEN, I am interested in " + html.unescape(name))}" rel="noopener" target="_blank">{WA_ICON}WhatsApp</a>'
            f'{a(link, "Details", "in-btn in-btn-sm in-btn-line")}</div></div></article>')
    return "".join(out)


def proof_strip():
    figs = [("cfd", "Thermal and air-flow simulation of a lamp housing"), ("assembly", "Assembled in our own factory"),
            ("verify", "UV output measured before shipping")]
    cards = "".join(f'<figure class="in-proof-fig">{PHOTO[k]}<figcaption>{c}</figcaption></figure>' for k, c in figs)
    return (f'<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">ENGINEERING BEHIND IT</span>'
            f'<h2>Designed before it is built.</h2></div><div class="in-proof">{cards}</div>'
            f'<p class="in-more">{a("/en/engineering/", "How we design, build and verify " + ARROW, "in-link")}</p></div></section>')


def india_strip():
    pic = img("/assets/media/expo/icck-award.webp", "LICHTZEN receiving the ICCK Business Awards 2026 Semiconductor & Advanced Manufacturing award",
              1200, 592, ("/assets/media/expo/icck-award-640.webp", 640))
    items = "".join(f"<li><strong>{t}</strong> {x}</li>" for t, x in [
        ("Service team in India.", f'Local engineers support you after delivery. Reach them on <a href="{WA}">WhatsApp</a>.'),
        (f"Lamps in {DELIVERY}.", "Replacement lamps, from our factory in Korea to India: start with one to test it."),
        ("Send a photo.", f'<a href="{WA}">WhatsApp</a> a photo of your lamp or machine nameplate and we confirm the matching lamp, free.'),
        ("Supplied in India.", "Already delivered to customers in India."),
        ("Quotation in ₹ or USD.", "With delivery terms, lead time and payment terms."),
        ("Warranty.", "Mercury UV lamps: 1,000 operating hours."),
        ("Regular orders.", "We keep your lamps in stock for faster dispatch, with after-sales service and technical advice for the machines you run. Annual rate contracts: one price for 12 months.")])
    tiers = "".join(f'<tr><th scope="row">{t}</th><td>{b}</td><td>{d}</td></tr>' for t, b, d in [
        ("Over ₹1 lakh", "Certificate of origin included: 0% import duty under the India–Korea CEPA (IGST 18% still applies, creditable)", "1% off"),
        ("Over ₹5 lakh", "Also: wooden crate packing free", "2% off"),
        ("Over ₹10 lakh", "Also: free on-site inspection by our service team in India, and top-priority production", "3% off")])
    return (f'<section class="in-sec in-sec-alt" id="india"><div class="container"><div class="in-head"><span class="in-eyebrow">FOR INDIA</span>'
            f'<h2>Working with Indian manufacturers.</h2></div><div class="in-india"><figure class="in-proof-fig">{pic}'
            f'<figcaption>ICCK Business Awards 2026: Semiconductor &amp; Advanced Manufacturing award, organised by the Indian Chamber of Commerce in Korea. '
            f'{a("/en/news/icck-business-awards-2026/", "Read the news", "in-link")}</figcaption></figure>'
            f'<ul class="in-india-list">{items}</ul></div>'
            f'<h3 class="in-tier-h">Order benefits</h3><div class="in-table-wrap"><table class="in-table in-tiers"><thead><tr><th scope="col">Order value</th>'
            f'<th scope="col">You get</th><th scope="col">Paid in advance</th></tr></thead><tbody>{tiers}</tbody></table></div></div></section>')

# Lamp and part pages: their quote buttons open the "replacement lamp" side of the form (2026-12-09).
LAMP_TYPES = [("mercury-uv-lamp", "Mercury vapour UV curing lamp"), ("metal-halide-uv-lamp", "Metal halide UV lamp"), ("gallium-uv-lamp", "Gallium UV lamp"),
              ("mir-lamps", "MIR / medium-wave IR lamp"), ("nir-lamps", "NIR / short-wave IR lamp"), ("other", "Other lamp or part")]
LAMP_KEYS = {k for k, _ in LAMP_TYPES} | {"capillary-gl-lamps", "exposure-lamps", "uv-cleaning-lamps", "far-uvc-lamps", "water-treatment-lamps",
                                          "lamp-accessories", "uv-reflectors", "uv-filters", "uv-power-supplies", "uv-lamp-applications"}


def quote_form():
    opt = lambda xs: "".join(f'<option value="{x}">{x}</option>' for x in xs)
    return f'''<aside class="in-quote" id="quote"><form class="in-quote-form" data-in-quote="" novalidate="">
<h2>Get a quote</h2><p class="in-quote-sub">An engineer replies within 1 business day (Korea time), by email, in English.</p>
<fieldset class="in-need"><legend>How can we help?</legend>
<label class="in-need-opt"><input checked="" name="need" type="radio" value="system"/><span><strong>Discuss a UV / IR system</strong><small>New line or upgrade: tell us your process, width and line speed.</small></span></label>
<label class="in-need-opt"><input name="need" type="radio" value="lamp"/><span><strong>Find a replacement lamp</strong><small>Send the model name, a nameplate photo or a drawing.</small></span></label>
</fieldset>
<div class="in-qlist" data-qlist="" hidden=""></div>
<div class="in-group" data-need-group="system">
<label><span>Product of interest</span><select id="in-product" name="product"><option value="">Not sure yet</option>{"".join(f'<option value="{p[0]}">{p[1]}</option>' for p in PRODUCTS if p[0] not in LAMP_KEYS)}</select></label>
</div>
<div class="in-group" data-need-group="lamp" hidden="">
<label><span>Lamp type</span><select id="in-lamp" name="lamp"><option value="">Select</option>{"".join(f'<option value="{k}">{n}</option>' for k, n in LAMP_TYPES)}</select></label>
<label><span>Quantity</span><input id="in-qty" inputmode="numeric" name="qty" type="text"/></label>
</div>
<label><span data-label-system="Model (optional)" data-label-lamp="Lamp model or nameplate text">Model (optional)</span><input id="in-model" name="model" type="text"/></label>
<label><span>Email *</span><input autocomplete="email" id="in-email" name="email" required="" type="email"/></label>
<label><span>Company</span><input autocomplete="organization" id="in-company" name="company" type="text"/></label>
<label><span>City, State</span><input autocomplete="address-level2" id="in-city" name="city" type="text"/></label>
<label><span data-label-system="What do you need? *" data-label-lamp="Notes">What do you need? *</span><textarea id="in-message" name="message" placeholder="e.g. UV curing for a 330 mm label press, 60 m/min" rows="3"></textarea></label>
<label><span data-label-system="Photos or drawings" data-label-lamp="Nameplate photo or drawing">Photos or drawings</span><input id="in-files" multiple="" name="attachments[]" type="file"/></label>
{photo_guide(' data-need-group="lamp" hidden=""')}
<details class="in-more-fields in-optional"><summary>More details (optional)</summary>
<div class="in-group" data-need-group="system">
<label><span>Industry</span><select id="in-industry" name="industry"><option value="">Select</option>{opt([i[0].replace("&amp;", "&") for i in INDUSTRIES] + ["Other"])}</select></label>
<label><span>Width and line speed</span><input id="in-size" name="size" placeholder="e.g. 330 mm, 60 m/min" type="text"/></label>
<label><span>Site power supply</span><select id="in-power" name="power">{opt(["415 V, 3-phase, 50 Hz", "230 V, 1-phase, 50 Hz", "Other", "Not sure"])}</select></label>
<label><span>Press or machine model</span><input id="in-machine" name="machine" placeholder="e.g. 8-colour flexo label press" type="text"/></label>
<label><span>Where is the project?</span><select id="in-stage" name="stage">{opt(["Budget estimate", "Technical evaluation", "Ready to order", "Not sure yet"])}</select></label>
<label><span>Target installation</span><input id="in-when" name="when" placeholder="e.g. March 2027" type="text"/></label>
</div>
<div class="in-group" data-need-group="lamp" hidden="">
<label><span>Needed by</span><input id="in-needby" name="need_by" type="date"/></label>
<label><span>Why are you looking?</span><select id="in-reason" name="reason">{opt(["Current lamp discontinued or hard to get", "Second source for an existing lamp", "Custom size or output", "Other"])}</select></label>
<label><span>Arc / heated length and overall length</span><input id="in-lamp-len" name="lamp_len" placeholder="e.g. 250 mm / 370 mm" type="text"/></label>
<label><span>Power and voltage</span><input id="in-lamp-power" name="lamp_power" placeholder="e.g. 3,000 W, 120 W/cm" type="text"/></label>
<label><span>Tube diameter or cross-section</span><input id="in-lamp-dia" name="lamp_dia" placeholder="e.g. 25 mm" type="text"/></label>
<label><span>End cap or lead type</span><input id="in-lamp-cap" name="lamp_cap" placeholder="A photo is enough" type="text"/></label>
<label><span>Reflector coating</span><select id="in-lamp-refl" name="lamp_refl">{opt(["Not sure", "None", "Gold", "White (ceramic)"])}</select></label>
<label><span>Previous LICHTZEN order no.</span><input id="in-prev" name="prev_order" type="text"/></label>
</div>
<label><span>Phone / WhatsApp</span><input autocomplete="tel" id="in-phone" name="phone" type="tel"/></label>
<label><span>How did you find us?</span><select id="in-source" name="found">{opt(["Select", "Web search", "Referral", "IndiaMART or other directory", "Exhibition", "Existing customer", "Other"])}</select></label>
</details>
<input aria-hidden="true" class="in-hp" name="botcheck" tabindex="-1" type="checkbox"/>
<label class="in-consent"><input id="in-consent" name="consent" required="" type="checkbox" value="1"/><span>I agree to the collection and use of personal information to answer my inquiry. <a href="/en/privacy/">View details</a></span></label>
<div class="ltz-captcha" data-captcha=""></div>
<button class="in-btn in-btn-block" type="submit">Send enquiry</button><p aria-live="polite" class="in-status"></p>
<div class="in-next"><strong>What happens next</strong><ol><li>Within 1 business day (Korea time), an engineer replies by email with a first answer or questions.</li><li>For your technical review: specification sheet and drawings, without prices.</li><li>For purchasing: a quotation in Indian rupees (₹) or USD, as you prefer, with a quote number, delivery terms, lead time and payment terms.</li></ol></div>
<div class="in-done" hidden=""><strong>Thank you.</strong><p>Your receipt number is <b data-ref=""></b>. An engineer will reply to your email within 1 business day (Korea time).</p></div>
</form><div class="in-quote-alt"><a href="{WA}">WhatsApp · sales &amp; service in India {WA_TXT}</a><a href="mailto:{MAIL}">Email {MAIL}</a><a href="tel:{TEL}">Call {TEL_TXT}</a><a href="{PROFILE}">Company profile (PDF)</a></div></aside>'''


def model_names(page):
    """Model names from a product page's spec tables: a 'Model | X' table per model, or a table whose first column is MODEL."""
    cells = lambda r: [html.unescape(re.sub(r"<[^>]+>|\s+", " ", c)).strip() for c in re.findall(r"<t[hd][^>]*>.*?</t[hd]>", r, re.S)]
    prefix = re.search(r"ex\)\s*([A-Z]{1,4})-", page)          # e.g. "ex) LH-100 / 800-A": the MODEL column holds the arc length
    out = []
    for t in re.findall(r"<table.*?</table>", page, re.S):
        rows = re.findall(r"<tr.*?</tr>", t, re.S)
        if not rows:
            continue
        head = cells(rows[0])
        if len(head) == 2 and head[0].lower() == "model":
            out.append(head[1])
        elif head and re.fullmatch(r"(?i)model(\s*name)?", head[0]):
            body = re.search(r"<tbody>(.*?)</tbody>", t, re.S)
            for r in re.findall(r"<tr.*?</tr>", body.group(1) if body else t, re.S):
                c = cells(r)
                if c and c[0] and c[0].lower() != "model":
                    out.append(f"{prefix.group(1)}-{c[0]}" if prefix and c[0].isdigit() else c[0])
    seen = []
    for m in out:
        if re.search(r"\d", m) and m not in seen:
            seen.append(m)
    return seen



# Names Indian buyers search for (2026-12-09, from IndiaMART/TradeIndia category and listing titles).
# (search title, other names). Only names that describe the product accurately; "carbon IR / CIR" waits for engineering:
# a carbon-filament emitter is a different construction from a medium-wave quartz emitter.
AKA = {
    "mercury-uv-lamp": ("Mercury Vapour UV Curing Lamp", ["UV curing lamp", "UV tube for printing machines", "replacement UV lamp"]),
    "metal-halide-uv-lamp": ("Metal Halide UV Lamp", ["doped UV curing lamp", "UV exposure lamp"]),
    "gallium-uv-lamp": ("Gallium-Doped UV Lamp", ["Ga UV curing lamp"]),
    "mir-lamps": ("Medium-Wave Infrared Lamp (MIR)", ["medium-wave IR heater", "IR emitter", "IR lamp for drying"]),
    "nir-lamps": ("Short-Wave / Near-Infrared Lamp (NIR)", ["short-wave IR heater", "IR lamp for printing machines"]),
    "linear-uv-led": ("Linear UV LED Curing Module", ["UV LED curing system", "LED UV lamp for printing machines"]),
    "mir-drying-systems": ("Medium-Wave IR Drying System", ["IR dryer", "infrared drying machine"]),
    "uv-power-supplies": ("UV Lamp Power Supply", ["UV lamp ballast", "UV power pack"]),
    "uv-reflectors": ("UV Lamp Reflector", ["reflector for UV curing lamp"]),
    "spot-uv-curing": ("Spot UV Curing System", ["UV spot curing machine"]),
    "handheld-uv-curing": ("Handheld UV Curing Lamp", ["portable UV curing machine"]),
}

RETIRED_AKA = ["UV Curing Machine, Conveyor Type", "UV LED Curing System, Linear", "IR Dryer, Conveyor Type"]


def add_aka(s, key):
    """Indian search names: in the <title>, a line under the h1, and Product.alternateName in the JSON-LD."""
    s = re.sub(r'<p class="in-aka">.*?</p>', "", s)
    for old in RETIRED_AKA:   # names dropped from AKA: take them out of titles written by earlier runs
        s = s.replace(f"<title>{old} – ", "<title>").replace(f'content="{old} – ', 'content="')
    if key not in AKA:
        return s
    main, others = AKA[key]
    s = re.sub(r"<title>(?:[^<|]*? – )?", lambda m: f"<title>{main} – ", s, count=1)
    s = re.sub(r'content="(?:[^"|]*? – )?([^"]*)" property="og:title"', lambda m: f'content="{main} – {m.group(1)}" property="og:title"', s, count=1)
    s = re.sub(r"(<h1[^>]*>.*?</h1>)", lambda m: m.group(1) + f'<p class="in-aka">Also called: {e(main)} · {" · ".join(e(o) for o in others)}</p>', s, count=1, flags=re.S)
    def ld(m):
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        def walk(x):
            if isinstance(x, dict):
                if x.get("@type") == "Product":
                    x["alternateName"] = [main] + others
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(d)
        return m.group(1) + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + m.group(3)
    return re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', ld, s, flags=re.S)


def price_top(key):
    """Price right under the product title, where a buyer looks first."""
    if key not in PRICES:
        return ""
    bands = BANDS[key]
    return (f'<p class="in-price-top"><span class="in-price-tag">From {inr(bands[0][1])} + GST</span>'
            f'<span>{DOOR} (DAP) · lamps to India in {DELIVERY} · {bands_text(bands[1:3])} · '
            f'<a href="#details">Quote this model</a></span></p>')


def price_line(key):
    if key not in PRICES:
        return ""
    return (f'<p class="in-price"><strong>Indicative price:</strong> {PRICES[key]}. By arc length: {bands_text(BANDS[key])}. '
            f'<small>{PRICE_NOTE} Exact quote within 1 business day.</small></p>')

PILOT = {"mercury-uv-lamp"}   # replacement-lamp pilot (2026-12-09): model cards on phones, photo guide, buying steps

PHOTO_GUIDE = [  # what to photograph for a replacement lamp: (label, svg path)
    ("Whole lamp", '<rect x="6" y="20" width="52" height="8" rx="4"/><path d="M2 24h4M58 24h4"/>'),
    ("Nameplate or label", '<rect x="12" y="10" width="40" height="28" rx="3"/><path d="M18 18h28M18 24h20M18 30h24"/>'),
    ("Both ends", '<rect x="4" y="16" width="16" height="16" rx="3"/><rect x="44" y="16" width="16" height="16" rx="3"/><path d="M20 24h8M36 24h8"/><path d="M28 24h8" stroke-dasharray="2 3"/>'),
    ("Length with a ruler", '<rect x="6" y="12" width="52" height="6" rx="3"/><rect x="6" y="26" width="52" height="12" rx="1"/><path d="M12 26v5M20 26v8M28 26v5M36 26v8M44 26v5M52 26v8"/>'),
]


def photo_guide(attr=""):
    items = "".join(f'<li><svg aria-hidden="true" viewbox="0 0 64 48">{d}</svg><span>{t}</span></li>' for t, d in PHOTO_GUIDE)
    return (f'<div class="in-photo-guide"{attr}><strong>Photos that help us match your lamp</strong><ul>{items}</ul>'
            f'<p>Phone photos are fine. A ruler next to the lamp gives us the length.</p></div>')


def table_columns(t):
    """Column labels of a spec table, joining two header rows (rowspan / colspan) into 'Group · Label'."""
    head = re.search(r"<thead>(.*?)</thead>", t, re.S)
    rows = re.findall(r"<tr.*?</tr>", head.group(1) if head else t, re.S)[:2 if head else 1]
    grid = {}
    for ri, r in enumerate(rows):
        ci = 0
        for attrs, body in re.findall(r"<th([^>]*)>(.*?)</th>", r, re.S):
            while (ri, ci) in grid:
                ci += 1
            txt = html.unescape(re.sub(r"<br\s*/?>", " ", body))
            txt = re.sub(r"<[^>]+>|\s+", " ", txt).strip()
            rs = int((re.search(r'rowspan="(\d+)"', attrs) or [0, 1])[1])
            cs = int((re.search(r'colspan="(\d+)"', attrs) or [0, 1])[1])
            for dr in range(rs):
                for dc in range(cs):
                    grid[(ri + dr, ci + dc)] = (txt, dr == 0 and dc == 0, cs > 1)
            ci += cs
    n = max((c for _, c in grid), default=-1) + 1
    labels = []
    for c in range(n):
        top = grid.get((0, c), ("", True, False))
        low = grid.get((len(rows) - 1, c), top)
        labels.append(f"{top[0]} · {low[0]}" if top[2] and low[0] != top[0] else top[0])
    return labels


def model_cards(page, key, name, need):
    """Phone view of a MODEL-column table: one card per model with its values and an 'Get a quote' button."""
    prefix = re.search(r"ex\)\s*([A-Z]{1,4})-", page)
    def conv(t):
        labels = table_columns(t)
        if not labels or not re.fullmatch(r"(?i)model", labels[0]):
            return t
        body = re.search(r"<tbody>(.*?)</tbody>", t, re.S)
        cards = []
        for r in re.findall(r"<tr.*?</tr>", body.group(1) if body else "", re.S):
            vals = [html.unescape(re.sub(r"<[^>]+>|\s+", " ", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
            if not vals or not vals[0]:
                continue
            model = f"{prefix.group(1)}-{vals[0]}" if prefix and vals[0].isdigit() else vals[0]
            rows = "".join(f"<dt>{e(l)}</dt><dd>{e(v)}</dd>" for l, v in zip(labels[1:], vals[1:]) if v)
            first = " · ".join(f"{e(l.split(' (')[0])} {e(v)}" for l, v in list(zip(labels[1:], vals[1:]))[:2] if v)
            cards.append(f'<li class="in-mcard" data-qmodel="{e(model)}"><div class="in-mcard-head"><strong>{e(model)}</strong><span>{first}</span></div>'
                         f'<details><summary>All specifications</summary><dl>{rows}</dl></details>'
                         f'<div class="in-mcard-add"><label>Qty <input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>'
                         f'<button class="button dark" data-add-quote="" type="button">Get Best Price</button></div></li>')
        if not cards:
            return t
        return (t.replace("<table", '<table class="in-cardtable"', 1) +
                f'<ul class="in-mcards" data-qkey="{key}" data-qname="{e(name)}" data-qneed="{need}">{"".join(cards)}</ul>')
    return re.sub(r"<table(?! class=\"in-cardtable\").*?</table>", lambda m: conv(m.group(0)), page, flags=re.S)


def pilot_panel(key):
    return ('<div class="in-pilot"><h3>Replacing a lamp? Three steps.</h3><ol>'
            '<li><strong>Find your lamp</strong> in the table by arc length and lamp power. The model name follows LH-arc length / lamp power-base type.</li>'
            '<li><strong>Have another maker\'s code?</strong> Search it in the <a href="/en/lamp-finder/">Lamp Finder</a>, or send photos. We match the lamp from them.</li>'
            '<li><strong>Press Get Best Price for each item.</strong> Add power supplies or reflectors from their pages too, then open the cart icon at the top and send one request.</li></ol>'
            '<p class="in-pilot-links"><a href="/en/products/uv-power-supplies/">UV power supplies</a><a href="/en/products/uv-reflectors/">UV reflectors</a>'
            '<a href="/en/products/lamp-accessories/">Lamp accessories</a></p>' + photo_guide() + '</div>')


def quote_links(site):
    """English product pages: 'Ask about this product' opens the India quote form with the product filled in.
    Every page gets a quote box (model picker where the page has a model table, quantity, 'Get a quote' adds it to the quote list);
    pilot pages also get model cards for phones, the buying steps and the photo guide."""
    root = os.path.join(site, "en", "products")
    done = 0
    for key in sorted(os.listdir(root)):
        f = os.path.join(root, key, "index.html")
        if not os.path.isfile(f):
            continue
        s = open(f, encoding="utf-8").read()
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S)
        name = html.unescape(re.sub(r"<[^>]+>|\s+", " ", h1.group(1))).strip() if h1 else key
        need = "lamp" if key in LAMP_KEYS else "system"
        q = urlencode({"need": need, "product": key, "name": name})
        s = re.sub(r'href="/en/contact/\?product=(?!Request)[^"]*"', f'href="/en/?{html.escape(q)}#quote"', s)
        s = re.sub(r'<div class="in-modelq".*?</form></div>', "", s, flags=re.S)
        s = add_aka(s, key)
        s = re.sub(r'<p class="in-price-top">.*?</p>', "", s, flags=re.S)
        if key in PRICES:
            anchor = re.search(r'<p class="in-aka">.*?</p>', s, re.S) or re.search(r"<h1[^>]*>.*?</h1>", s, re.S)
            s = s[:anchor.end()] + price_top(key) + s[anchor.end():]
        s = re.sub(r'<div class="in-pilot">.*?</div></div>', "", s, flags=re.S)
        s = re.sub(r'<ul class="in-mcards".*?</ul>', "", s, flags=re.S).replace('<table class="in-cardtable"', "<table")
        models = model_names(s)
        opts = "".join(f'<option value="{e(m)}">{e(m)}</option>' for m in models)
        pick = (f'<label for="in-modelq-{key}">Model</label><select id="in-modelq-{key}" name="model">{opts}</select>' if models else "")
        hint = ('Not listed? Search any lamp code in the <a href="/en/lamp-finder/">Lamp Finder</a>, or send a photo of the old lamp and its nameplate.' if need == "lamp"
                else "Need another length or output? Tell us your width and line speed.")
        block = (f'<div class="in-modelq" data-qkey="{key}" data-qname="{e(name)}" data-qneed="{need}">'
                 f'<form action="/en/#quote" class="in-modelq-form" method="get">'
                 f'<strong class="in-modelq-title">{"Quote this model" if models else "Quote this product"}</strong>'
                 f'<input name="need" type="hidden" value="{need}"/><input name="product" type="hidden" value="{key}"/>'
                 f'<input name="name" type="hidden" value="{e(name)}"/>{pick}'
                 + (f'<label>Arc length <input inputmode="numeric" min="1" max="3000" name="arc" placeholder="mm" type="number"/> mm</label>' if key in BANDS and not models else "")
                 + f'<label>Qty <input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>'
                 f'<button class="button dark" data-add-quote="" type="submit">Get Best Price</button><p>{hint}</p>{price_line(key)}'
                 f'<p aria-live="polite" class="in-added"></p></form></div>')
        start = s.find(">", s.find('id="details"')) + 1     # inside the details article
        i = s.find("<table", start)
        h3 = s.rfind("</h3>", start, i) if i > 0 else -1
        j = h3 + 5 if h3 > 0 else start
        extra = pilot_panel(key) if key in PILOT else ""
        s = s[:j] + extra + block + s[j:]
        if key in PILOT:
            s = model_cards(s, key, name, need)
        for tag, pat in ((CSS, r'<link href="/assets/india\.css\?v=[^"]*" rel="stylesheet"/>'), (JS, r'<script defer="" src="/assets/india\.js\?v=[^"]*"></script>')):
            s = re.sub(pat, tag, s) if re.search(pat, s) else s.replace("</head>", tag + "</head>", 1)
        open(f, "w", encoding="utf-8").write(s)
        done += 1
    return done


# ------------------------------------------------------------------ pages
# Proof bar pictures (2026-12-16), drawn here: service engineer, Korea -> India by air, door to door, our own ISO seals
# (the ISO logo itself may not be used by certified companies). shortcut: engineer icon until a real photo of the India team exists.
_SV = '<svg aria-hidden="true" class="in-pb-ic" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" viewBox="0 0 96 64">'
_GEAR = '<polygon points="85.0,20.0 84.8,22.1 81.4,23.1 80.7,24.4 81.8,27.8 80.1,29.1 77.1,27.4 75.6,27.8 74.0,31.0 71.9,30.8 70.9,27.4 69.6,26.7 66.2,27.8 64.9,26.1 66.6,23.1 66.2,21.6 63.0,20.0 63.2,17.9 66.6,16.9 67.3,15.6 66.2,12.2 67.9,10.9 70.9,12.6 72.4,12.2 74.0,9.0 76.1,9.2 77.1,12.6 78.4,13.3 81.8,12.2 83.1,13.9 81.4,16.9 81.8,18.4"/>'  # 8-tooth gear, drawn as one shape so CSS transforms cannot scatter it
PROOF_ICON = [
    _SV + '<g class="a-gear" fill="currentColor" opacity=".6" stroke="none">' + _GEAR + '</g><circle cx="74" cy="20" r="3.5" fill="#101d24" stroke="none"/>'
          '<path d="M31 28a17 17 0 0 1 34 0"/><path d="M27 28h42"/><path d="M48 11v7M41 13l2 6M55 13l-2 6"/><circle cx="48" cy="35" r="7"/>'
          '<path d="M30 62c1.5-10 8-15 18-15s16.5 5 18 15"/><path d="M43 48l5 6 5-6"/><path d="M48 54v8"/>'
          '</svg>',
    _SV + '<path id="pb-route" class="a-dash" d="M80 14C64 2 28 14 16 48" stroke-dasharray="3 4"/>'
          '<circle class="a-pulse" cx="80" cy="14" r="7" stroke-width="1.2"/><circle cx="80" cy="14" r="3" fill="currentColor" stroke="none"/>'
          '<circle class="a-pulse a-pulse2" cx="16" cy="48" r="7" stroke-width="1.2"/><circle cx="16" cy="48" r="3" fill="currentColor" stroke="none"/>'
          '<text fill="currentColor" font-size="7" font-weight="700" letter-spacing=".6" stroke="none" text-anchor="middle" x="80" y="31">KOREA</text>'
          '<text fill="currentColor" font-size="7" font-weight="700" letter-spacing=".6" stroke="none" text-anchor="middle" x="16" y="64">INDIA</text>'
          '<path class="a-plane" d="M8 0L-2-2l-4-7h-2.5l2 7-5 1-2-2.5h-1.5l1 4.5-1 4.5h1.5l2-2.5 5 1-2 7H-2l4-7z" fill="currentColor" stroke="none">'
          '<animateMotion dur="3.2s" repeatCount="indefinite" rotate="auto"><mpath href="#pb-route"/></animateMotion></path>'
          '<path class="a-plane-still" d="M8 0L-2-2l-4-7h-2.5l2 7-5 1-2-2.5h-1.5l1 4.5-1 4.5h1.5l2-2.5 5 1-2 7H-2l4-7z" fill="currentColor" stroke="none" transform="translate(44 12) rotate(160)"/></svg>',
    _SV + '<path d="M4 58h88" stroke-dasharray="4 4" class="a-road"/>'
          '<path d="M6 30l9-5 9 5v11l-9 5-9-5z"/><path d="M6 30l9 5 9-5M15 35v11"/>'
          '<g class="a-truck"><path d="M32 36h22v16H32z"/><path d="M54 41h7l5 6v5H54"/><circle cx="39" cy="53" r="3.2" fill="#101d24"/><circle cx="60" cy="53" r="3.2" fill="#101d24"/><path d="M36 42h8" opacity=".6"/></g>'
          '<path d="M72 54V34l7-5v5l7-5v25z"/><path d="M77 54v-8h5v8"/><path d="M86 29V20h3v11" opacity=".7"/></svg>',
    _SV + '<polygon points="24.0,9.0 26.7,11.7 30.0,9.8 31.8,13.1 35.5,12.1 36.5,15.7 40.3,15.7 40.3,19.5 43.9,20.5 42.9,24.2 46.2,26.0 44.3,29.3 47.0,32.0 44.3,34.7 46.2,38.0 42.9,39.8 43.9,43.5 40.3,44.5 40.3,48.3 36.5,48.3 35.5,51.9 31.8,50.9 30.0,54.2 26.7,52.3 24.0,55.0 21.3,52.3 18.0,54.2 16.2,50.9 12.5,51.9 11.5,48.3 7.7,48.3 7.7,44.5 4.1,43.5 5.1,39.8 1.8,38.0 3.7,34.7 1.0,32.0 3.7,29.3 1.8,26.0 5.1,24.2 4.1,20.5 7.7,19.5 7.7,15.7 11.5,15.7 12.5,12.1 16.2,13.1 18.0,9.8 21.3,11.7"/><circle class="a-ring" cx="24" cy="32" r="16.5" stroke-dasharray="2.5 2.5" stroke-width="1.2"/><text fill="currentColor" font-size="7" font-weight="700" letter-spacing=".5" stroke="none" text-anchor="middle" x="24" y="29">ISO</text><text fill="currentColor" font-size="8" font-weight="800" stroke="none" text-anchor="middle" x="24" y="39">9001</text><polygon points="72.0,9.0 74.7,11.7 78.0,9.8 79.8,13.1 83.5,12.1 84.5,15.7 88.3,15.7 88.3,19.5 91.9,20.5 90.9,24.2 94.2,26.0 92.3,29.3 95.0,32.0 92.3,34.7 94.2,38.0 90.9,39.8 91.9,43.5 88.3,44.5 88.3,48.3 84.5,48.3 83.5,51.9 79.8,50.9 78.0,54.2 74.7,52.3 72.0,55.0 69.3,52.3 66.0,54.2 64.2,50.9 60.5,51.9 59.5,48.3 55.7,48.3 55.7,44.5 52.1,43.5 53.1,39.8 49.8,38.0 51.7,34.7 49.0,32.0 51.7,29.3 49.8,26.0 53.1,24.2 52.1,20.5 55.7,19.5 55.7,15.7 59.5,15.7 60.5,12.1 64.2,13.1 66.0,9.8 69.3,11.7"/><circle class="a-ring" cx="72" cy="32" r="16.5" stroke-dasharray="2.5 2.5" stroke-width="1.2"/><text fill="currentColor" font-size="7" font-weight="700" letter-spacing=".5" stroke="none" text-anchor="middle" x="72" y="29">ISO</text><text fill="currentColor" font-size="7" font-weight="800" stroke="none" text-anchor="middle" x="72" y="39">14001</text><path class="a-check" d="M44 56l3 3 6-6" stroke-width="2.4"/></svg>',
]


def home():
    finder_opts = "".join(f'<option value="{k}">{n}</option>' for k, n in
                          [("label", "Label &amp; package printing"), ("film", "Film &amp; coating"), ("pcb", "PCB &amp; electronics"),
                           ("bonding", "Bonding &amp; display"), ("drying", "Drying water-based coatings")])
    proof = "".join(f'<div>{PROOF_ICON[i]}<strong>{t}</strong><span>{s}</span></div>' for i, (t, s) in enumerate([
        ("Service team in India", "Local engineers support you after delivery"), (f"Lamps in {DELIVERY}", "Replacement lamps, by air from Korea to India"),
        ("Door to door", "Delivered to your factory in India (DAP)"),
        ("ISO 9001 · 14001", '<a href="/en/company/certifications/">Quality and environmental management</a>')]))
    specs = "".join(f'<tr><th scope="row"><a href="{l}">{n}</a></th><td data-l="Source">{s}</td><td data-l="Wavelength">{w}</td><td data-l="Size">{z}</td><td data-l="Output">{o}</td></tr>' for n, l, s, w, z, o in SPECS)
    inds = "".join(f'<a class="in-ind" href="{l}"><strong>{n}</strong><span>{u}</span>{ARROW}</a>' for n, u, l in INDUSTRIES)
    steps = "".join(f'<li><span>0{i}</span><strong>{t}</strong><p>{x}</p></li>' for i, (t, x) in enumerate(STEPS, 1))
    main = f'''<div class="in-util"><div class="container"><span>UV curing · IR drying systems and lamps, made in Korea since 1995</span>
<span class="in-util-links"><a href="mailto:{MAIL}">{MAIL}</a><a href="{PROFILE}">Company profile (PDF)</a><a href="/en/lamp-finder/">Lamp Finder</a><a href="#quote">Get Best Price</a></span></div></div>
<section class="in-hero"><div class="container in-hero-grid"><div>
<span class="in-eyebrow">UV CURING · IR DRYING · LIGHT SOURCES</span>
<h1>Curing and drying systems, engineered for your production line.</h1>
<p class="in-lead">We make UV lamps, IR lamps and UV LED modules in our own factory in Korea, then design the system around your material, line speed and space.</p>
<ul class="in-badges"><li>Since 1995</li><li>ISO 9001 · 14001</li><li>Made in Korea</li><li>Exports to 39 countries</li></ul>
<form class="in-finder" data-in-finder=""><label><span>Your process</span><select name="ind">{finder_opts}</select></label>
<label><span>Width and line speed</span><input name="size" placeholder="e.g. 330 mm, 60 m/min" type="text"/></label>
<button class="in-btn" type="submit">Show matching systems</button></form></div>
<div class="in-hero-img">{PHOTO["led"]}</div></div></section>
<div class="in-proofbar"><div class="container">{proof}</div></div>
<section class="in-calc" aria-labelledby="in-calc-h"><div class="container"><div class="in-calc-head"><h2 id="in-calc-h">Instant lamp price</h2>
<span>India promotional price · door to door to your factory · + GST</span></div>
<form class="in-calc-form" data-in-calc=""><label><span>Lamp type</span><select name="key"><option value="mercury-uv-lamp">Mercury (Hg)</option>
<option value="metal-halide-uv-lamp">Metal halide (Fe)</option><option value="gallium-uv-lamp">Gallium (Ga)</option></select></label>
<label><span>Arc length (mm)</span><input inputmode="numeric" max="3000" min="1" name="arc" type="number" value="500"/></label>
<label><span>Quantity</span><input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>
<output aria-live="polite" class="in-calc-out"></output><button class="in-btn" type="submit">Get PI</button></form></div></section>
<div class="container in-layout"><div class="in-col">
<section class="in-sec" id="systems"><div class="in-head"><span class="in-eyebrow">SYSTEMS AND LAMPS</span><h2>Start from what you need to cure or dry.</h2></div>
<div class="in-cards">{product_cards(PRODUCTS, "/en/")}</div></section>
<section class="in-sec" id="specs"><div class="in-head"><span class="in-eyebrow">QUICK SPECS</span><h2>Ranges we build to</h2></div>
<div class="in-table-wrap"><table class="in-table in-specs"><thead><tr><th scope="col">Product</th><th scope="col">Source</th><th scope="col">Wavelength</th><th scope="col">Size</th><th scope="col">Output</th></tr></thead><tbody>{specs}</tbody></table></div>
<p class="in-note">Power supply for India: give your site supply in the quote form (for example 415 V, 3-phase, 50 Hz). We confirm the electrical specification for each model before quoting.</p></section>
</div>{quote_form()}</div>
<section class="in-sec in-sec-alt" id="industries"><div class="container"><div class="in-head"><span class="in-eyebrow">INDUSTRIES</span><h2>Or start from your industry.</h2></div><div class="in-inds">{inds}</div></div></section>
<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">HOW WE WORK</span><h2>From your process data to a running line.</h2></div><ol class="in-steps">{steps}</ol></div></section>
{india_strip()}
{proof_strip()}
<section class="in-sec" id="faq"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Questions from buyers</h2></div>{faq_html(FAQ_HOME)}</div></section>'''
    return dict(path="/en/", title="UV Curing &amp; IR Drying Systems for India | LICHTZEN",
                desc="UV curing systems, UV LED modules, UV lamps and IR drying systems for Indian printing, film, PCB and coating lines. Made in Korea since 1995. Service team in India, replacement lamps to India in 1–2 weeks, free sample test.",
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



FAQ_FINDER = [
    ("What can I search?", "The code printed on the lamp, the equipment model, the equipment maker's part number, or another supplier's replacement code. Spaces, hyphens, upper or lower case and full-width characters are all accepted."),
    ("Does a match mean the lamp fits my machine?", "No. A match shows the record and where each value comes from. An engineer confirms the lamp for your machine before we quote."),
    ("My code is not listed. What now?", "Send photos of the label, the whole lamp, both ends and the machine nameplate. We identify the lamp from them and reply within 1 business day."),
    ("Which lamps are covered?", "Electrode-type UV curing lamps: mercury (Hg), metal halide (iron-doped) and gallium-doped lamps. UV LED, electrodeless, excimer and germicidal lamps are not matched here."),
    ("How much does a replacement lamp cost?", PRICE_BANDS + " " + PRICE_NOTE),
]




def flags_html(codes):
    from lamp_finder import COUNTRY_NAME
    return "".join(f'<img alt="{COUNTRY_NAME[c]}" class="lf-flag" decoding="async" height="15" loading="lazy" src="/assets/flags/{c}.svg" width="20"/>' for c in codes[:1])


def brand_item(bid, name):
    """One manufacturer in the A-Z directory: home-country flag (not the company's logo, which is its trademark),
    name and record count. lamp-finder.js builds the same markup for brands that arrive with the lamp DB."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from lamp_finder import COUNTRY
    return (f'<li><a class="lf-dir-item" data-lf-brand="{bid}" href="#brand={bid}">{flags_html(COUNTRY.get(bid, []))}'
            f'<span class="lf-dir-name">{html.escape(name)}</span><span class="lf-brand-n" data-lf-n=""></span></a></li>')


def brand_grid():
    """Find a lamp by manufacturer: A-Z letter bar and an alphabetical directory of lamp makers."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from lamp_finder import BRANDS
    letters = {}
    for b in sorted(BRANDS, key=lambda b: b[1].lower()):
        letters.setdefault(b[1][:1].upper() if b[1][:1].isalpha() else "#", []).append(b)
    az = "".join(f'<a href="#lf-az-{c}" data-lf-az="{c}">{c}</a>' if c in letters else f'<span aria-hidden="true" data-lf-az="{c}">{c}</span>'
                 for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    groups = "".join(f'<div class="lf-az-group" data-lf-group="{c}" id="lf-az-{c}"><h3>{c}</h3><ul class="lf-dir">'
                     + "".join(brand_item(b[0], b[1]) for b in bs) + '</ul></div>' for c, bs in sorted(letters.items()))
    return f'''<section aria-labelledby="lf-brands-h" class="lf-brands" data-lf-brands=""><h2 id="lf-brands-h">Find a lamp by manufacturer</h2>
<p class="lf-note">Choose the brand printed on your lamp. Flags show each maker's home country. Brand names only identify the original lamp; LICHTZEN is not affiliated with these companies.</p>
<nav aria-label="Manufacturers A to Z" class="lf-az">{az}</nav>
<div class="lf-dir-wrap" data-lf-groups="">{groups}</div></section>'''


def finder():
    fam = "".join(f'<option value="{v}">{t}</option>' for v, t in (("", "Any"), ("Hg", "Mercury (Hg)"), ("MH", "Metal halide (any dopant)"), ("Ga", "Gallium-doped (Ga)")))
    basis = "".join(f'<option value="{v}">{t}</option>' for v, t in (("arc_mm", "Arc length"), ("emit_mm", "Emitting length"), ("overall_mm", "Overall length")))
    main = f'''<section class="in-story-top"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>UV Lamp Finder</span></nav>
<span class="in-eyebrow">REPLACEMENT UV LAMPS</span><h1>UV Lamp Finder</h1>
<p class="lf-lead">Type the code on your lamp, your machine model, or another supplier's part number. Or pick the manufacturer below.</p>
<p class="lf-prices"><span class="in-price-tag">Mercury lamps from {HG_FROM} + GST</span><span class="in-price-tag">Metal halide and gallium from {MH_FROM} + GST</span><span class="lf-prices-note">{DOOR}, per lamp (DAP) · India delivery addresses only</span></p></div></section>
<section class="in-sec"><div class="container lf" data-lamp-finder="">
<form class="lf-search" role="search"><label class="lf-label" for="lf-q">Lamp code, machine model or part number</label>
<div class="lf-row"><input autocomplete="off" data-lf-q="" id="lf-q" placeholder="e.g. LH-250, H04-L41, ECS-4011GX" type="search"/><button class="button dark" type="submit">Search</button></div>
<p class="lf-status" data-lf-status="">Loading the lamp list…</p></form>
{brand_grid()}
<details class="lf-specbox" data-lf-specbox=""><summary>Search by size and power</summary>
<form class="lf-specform" data-lf-specform="">
<label>Lamp type <select name="family">{fam}</select></label>
<label>Brand <select name="maker"><option value="">Any</option></select></label>
<fieldset><legend>Rated lamp power</legend><input aria-label="Minimum power" inputmode="decimal" name="pmin" placeholder="min" type="number"/>
<input aria-label="Maximum power" inputmode="decimal" name="pmax" placeholder="max" type="number"/><select aria-label="Power unit" name="unit"><option>W</option><option>kW</option></select></fieldset>
<fieldset><legend>Length</legend><select aria-label="Which length" name="basis">{basis}</select>
<input aria-label="Minimum length in mm" inputmode="decimal" name="lmin" placeholder="min mm" type="number"/><input aria-label="Maximum length in mm" inputmode="decimal" name="lmax" placeholder="max mm" type="number"/></fieldset>
<button class="button" type="submit">Find candidates</button>
<p class="lf-note">Only the length you choose is compared. A close size does not mean two lamps are interchangeable.</p></form></details>
<div aria-live="polite" class="lf-results" data-lf-results=""></div>
<aside class="lf-side"><h2>Can't find it?</h2><p>Send photos. An engineer identifies the lamp and replies within 1 business day.</p>{photo_guide()}
<p><a class="button dark" href="/en/?need=lamp#quote">Send photos</a></p>
<p class="in-price"><strong>Indicative prices:</strong> {PRICE_BANDS} <small>{PRICE_NOTE}</small></p></aside>
</div></section>
<section class="in-sec in-sec-alt"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Lamp Finder questions</h2></div>{faq_html(FAQ_FINDER)}</div></section>
<script defer="" src="/assets/lamp-finder.js?v=20261216c"></script>'''
    return dict(path="/en/lamp-finder/", title="UV Lamp Finder: Replacement UV Curing Lamps by Part Number | LICHTZEN",
                desc="Find a replacement UV curing lamp by the code on the lamp, the machine model or another supplier's part number. Each value shows its source. Mercury, metal halide and gallium lamps.",
                image="/assets/media/lamps/mercury-uv-lamps.webp", main=main, faq=FAQ_FINDER,
                crumbs=[("Home", "/en/"), ("UV Lamp Finder", "/en/lamp-finder/")])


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
    rows = "".join(f"<url><loc>{DOMAIN}{u}</loc></url>\n" for u in ("/en/label-printing/", "/en/lamp-finder/") if f"<loc>{DOMAIN}{u}</loc>" not in s)
    if rows:
        open(sm, "w", encoding="utf-8").write(s.replace("</urlset>", rows + "</urlset>"))
    lf = os.path.join(site, "llms.txt")
    t = open(lf, encoding="utf-8").read().split("\n## India pages")[0].rstrip() + "\n"
    t += ("\n## India pages\n\nThe English home page is written for buyers in India: systems, spec ranges, FAQ and a quote form.\n\n"
          f"- [UV curing and IR drying systems for India]({DOMAIN}/en/): UV LED modules, UV lamps, roll-to-roll UV and MIR drying; spec ranges and quote by email.\n"
          f"- [UV curing for label and package printing]({DOMAIN}/en/label-printing/): UV LED or mercury lamp chosen after a sample test; lamps made to your length; IR drying for water-based inks.\n"
          f"- [UV Lamp Finder]({DOMAIN}/en/lamp-finder/): search a UV curing lamp by its code, equipment model or another supplier's part number; each value shows its source.\n")
    open(lf, "w", encoding="utf-8").write(t)


def main(site):
    # /en/ is written by build_langs.py; this replaces its home page and adds label printing.
    shell = open(os.path.join(site, "en", "engineering", "index.html"), encoding="utf-8").read()
    home_html = open(os.path.join(site, "en", "index.html"), encoding="utf-8").read()
    seo = re.search(r"<!--seo:start-->.*?<!--seo:end-->", home_html, flags=re.S)
    home_links = re.findall(LINK_RE, seo.group(0)) if seo else None   # keep the home page's canonical and hreflang set
    build(site, shell, home(), home_links)
    build(site, shell, label())
    build(site, shell, finder())
    listings(site)
    n = quote_links(site)
    with open(os.path.join(site, "assets", "india-prices.json"), "w", encoding="utf-8") as f:
        json.dump({"hg": HG_BANDS, "mh": MH_BANDS, "delivery": DELIVERY, "valid_days": _P.get("valid_days", 30)}, f, ensure_ascii=False)
    print(f"India pages written: /en/, /en/label-printing/, /en/lamp-finder/; quote links on {n} product pages")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
