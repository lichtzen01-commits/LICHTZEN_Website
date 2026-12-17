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
import knowledge_pages
import json
import os
import re
import sys
from urllib.parse import quote, urlencode

DOMAIN = "https://www.lichtzen.com"
CSS = '<link href="/assets/india.css?v=20261217x" rel="stylesheet"/>'
JS = '<script defer="" src="/assets/india.js?v=20261217l"></script>'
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
LIFE = {"hg": _P["rated_life_h"]["mercury"], "mh": _P["rated_life_h"]["metal_halide_gallium"]}   # rated hours per lamp
LIFE_KEY = {"mercury-uv-lamp": "hg", "metal-halide-uv-lamp": "mh", "gallium-uv-lamp": "mh"}
WARRANTY = "1-year warranty"


def inr(n):
    return f"₹{n:,}"   # all bands are under ₹1 lakh, so Western grouping equals Indian grouping


def bands_text(bands):
    return " · ".join(f"{mm:,} mm ({mm / 25.4:.0f} in) {inr(r)}" for mm, r in bands)


HG_FROM, MH_FROM = inr(HG_BANDS[0][1]), inr(MH_BANDS[0][1])
PRICE_BANDS = (f"By arc length, mercury lamps: {bands_text(HG_BANDS)}. "
               f"Metal halide and gallium lamps: {bands_text(MH_BANDS)}. Lengths in between are priced in 100 mm steps. "
               "The price does not change with lamp power (kW); we confirm power and tube diameter with you before we make the lamp.")
PRICE_NOTE = ("Online price, per lamp, door to door to your factory in India (DAP). "
              "Prices apply to delivery addresses in India; for other countries, please ask for a quote. "
              "Import duty and IGST (GST) are paid on arrival. Payment in USD by bank transfer (T/T), bank charges for the buyer's account (OUR). "
              f"Online prices cover up to {_P.get('online_max_qty', 2)} lamps of one kind; for more, we send a volume quote by email.")
DOOR = "Online price · door to door to your factory"
INCL = ("<b>Price includes:</b> lamp, export packing, door-to-door delivery to your factory. "
        "<b>Not included:</b> import duty and IGST (GST), paid on arrival; 0% duty on orders over ₹1 lakh with a certificate of origin.")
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
    ("mercury-uv-lamp", "UV curing lamps", ["Mercury · metal halide · gallium", "50–200 W/cm", "Custom length up to 2,500 mm"],
     "Choose the lamp type above. Mercury for inks and thin coatings; metal halide and gallium for thicker coatings. Made to your length.",
     img("/assets/media/lamps/mercury-uv-lamps.webp", "Mercury UV curing lamps", 1280, 854), "/en/products/mercury-uv-lamp/", "label film pcb"),
    ("roll-to-roll-uv-system", "Roll-to-roll UV system", ["Hg or metal halide 3–16 kW", "300–1,500 mm width"],
     "UV curing for film and coating lines, combined with your coater.",
     img("/assets/optimized/b624afd8869d.webp", "Roll-to-roll UV curing system", 750, 386), "/en/products/roll-to-roll-uv-system/", "film label"),
    ("mir-drying-systems", "MIR drying system", ["MIR lamps 2–6 µm", "Conveyor type"],
     "Infrared drying for water-based paints, inks and coatings.",
     img("/assets/media/mir-700.webp", "MIR conveyor drying system", 1440, 640), "/en/products/mir-drying-systems/", "drying label film"),
]

INDUSTRIES = [  # (name, use, link); the first three are the priority buyers in India (2026-12-16)
    ("Display panels", "OCA/OCR bonding on glass and UTG, film annealing", "/en/industries/display/"),
    ("Semiconductor &amp; PCB packages", "Dicing tape, solder resist, excimer cleaning", "/en/industries/semiconductor/"),
    ("Automotive &amp; EV battery", "IR drying of sealants, sensors and battery modules", "/en/industries/automotive/"),
    ("Label &amp; package printing", "UV inks and varnishes, IR drying", "/en/label-printing/"),
    ("Film &amp; coating", "Roll-to-roll curing of film and optical materials", "/en/solutions/film/"),
    ("PCB &amp; electronics", "Solder mask, legend ink and coatings", "/en/solutions/pcb-printing/"),
    ("Bonding &amp; adhesives", "UV adhesives, OCA and OCR", "/en/solutions/bonding/"),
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
    ("What warranty do you give on lamps?",
     f"Lamps carry a 1-year warranty. If a lamp is defective, we send the replacement with your next order. Rated life is {LIFE['hg']:,} hours for mercury lamps and {LIFE['mh']:,} hours for metal halide and gallium lamps. Warranty for systems is set in each contract."),
    ("Who handles customs in India?",
     "Small lamp orders travel by EMS (Korea Post to India Post): customs clears them at the post office of exchange and import duty and IGST are collected on delivery. Systems and larger orders travel with our freight forwarder, and your customs broker clears them. Keep your company's IEC and GSTIN ready. IGST paid on import can be claimed as input tax credit. We issue a Certificate of Origin (Korea) with your shipment on request; ask your customs broker whether preferential duty under the India–Korea CEPA applies to your goods."),
    ("Can you issue a Certificate of Origin?",
     "Yes. Our lamps and systems are made in our own factory in South Korea, and we issue a Certificate of Origin with your shipment on request. Your customs broker can check whether it lowers your import duty under the India–Korea CEPA."),
    ("Do you offer installation, training and AMC for systems?",
     "Yes. Installation, operator training and an annual maintenance contract (AMC) are agreed with you in each system contract, to suit your line and site."),
    ("Will spare parts and lamps stay available?",
     "We make our lamps in our own factory in Korea and have supplied lamps and parts since 1995. For an older or special model, send the model name or a photo and we confirm availability."),
    ("Do you have datasheets for each product?",
     "Our systems and lamps are built to your process, so there is no standard datasheet. Your quotation lists the specification of the system or lamp made for you."),
    ("Will your lamp fit my machine?",
     "Search the code printed on your old lamp, or its arc length and power, in our Lamp Finder at lichtzen.com/en/lamp-finder/. If you cannot find it, send a photo of the lamp and its nameplate with your quote request and an engineer confirms the match within 1 business day."),
    ("Do you work with dealers or partners in India?",
     "Yes. We are looking for dealers and service partners in India. Use the partner form on our India page and we reply by email within 1 business day."),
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
               '<figure><img alt="UV system being assembled in the LICHTZEN factory" decoding="async" loading="lazy" src="/assets/media/eng/assembly.webp"/><figcaption>Built in our own factory</figcaption></figure>'
               '<figure><img alt="Measuring UV output with a radiometer before shipping" decoding="async" loading="lazy" src="/assets/media/eng/verify-640.webp"/><figcaption>UV output measured before shipping</figcaption></figure></span>')


def card_deal(key):
    """Lamp cards: the two selling points, price and delivery, as the biggest thing under the title."""
    if key not in BANDS:
        return ""
    return (f'<div class="in-card-deal"><p class="in-card-price"><small>From</small> <span data-card-from="">{inr(BANDS[key][0][1])}</span> <small>+ GST / lamp, door to door</small></p>'
            f'<span class="in-card-ship">{PLANE}Lamps to India in {DELIVERY}</span>'
            f'<span class="in-card-life" data-card-life="">Rated life {LIFE[LIFE_KEY[key]]:,} h · {WARRANTY}</span></div>')


def lamp_type_select():
    """One lamp card for all three electrode lamp types; india.js swaps the card's key, price and link on change."""
    opts = "".join(f'<option data-from="{inr(BANDS[k][0][1])}" data-life="Rated life {LIFE[LIFE_KEY[k]]:,} h · {WARRANTY}" data-link="/en/products/{k}/" data-name="{n}" value="{k}">{t}</option>'
                   for k, t, n in (("mercury-uv-lamp", "Mercury (Hg)", "Mercury vapour UV curing lamp"),
                                   ("metal-halide-uv-lamp", "Metal halide (Fe)", "Metal halide UV lamp"),
                                   ("gallium-uv-lamp", "Gallium (Ga)", "Gallium UV lamp")))
    return f'<label class="in-card-type"><span>Lamp type</span><select data-lamp-type="">{opts}</select></label>'


def product_cards(items, link_base):
    out = []
    for key, name, chips, text, photo, link, ind in items:
        out.append(
            f'<article class="in-card" data-ind="{ind}" data-qkey="{key}" data-qname="{html.escape(html.unescape(name))}" data-qneed="{"lamp" if key in LAMP_KEYS else "system"}">'
            f'<div class="in-card-img">{photo}{CARD_SLIDES}<span class="in-card-ribbon">Made in our Korea factory</span></div><div class="in-card-body">'
            f'<h3>{name}</h3>{lamp_type_select() if key == "mercury-uv-lamp" else ""}{card_deal(key)}<ul class="in-chips">{"".join(f"<li>{c}</li>" for c in chips)}</ul><p>{text}</p>'
            f'<div class="in-card-act"><a class="in-btn in-btn-sm" data-add-quote="" href="{link_base}?product={key}#quote">Check price</a>'
            f'<a class="in-btn in-btn-sm in-btn-wa" href="{WA}?text={quote("Hi LICHTZEN, I am interested in " + html.unescape(name))}" rel="noopener" target="_blank">{WA_ICON}WhatsApp</a>'
            f'{a(link, "Details", "in-btn in-btn-sm in-btn-line")}</div></div></article>')
    return "".join(out)


def proof_figs():
    figs = [("cfd", "Thermal and air-flow simulation of a lamp housing"), ("assembly", "Assembled in our own factory"),
            ("verify", "UV output measured before shipping")]
    return "".join(f'<figure class="in-proof-fig">{PHOTO[k]}<figcaption>{c}</figcaption></figure>' for k, c in figs)


def proof_strip():
    return (f'<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">ENGINEERING BEHIND IT</span>'
            f'<h2>Designed before it is built.</h2></div><div class="in-proof">{proof_figs()}</div>'
            f'<p class="in-more">{a("/en/engineering/", "How we design, build and verify " + ARROW, "in-link")}</p></div></section>')


def india_strip():
    pic = img("/assets/media/expo/icck-award.webp", "LICHTZEN receiving the ICCK Business Awards 2026 Semiconductor & Advanced Manufacturing award",
              1200, 592, ("/assets/media/expo/icck-award-640.webp", 640))
    items = "".join(f"<li><strong>{t}</strong> {x}</li>" for t, x in [
        ("Supplied in India.", "Hyundai KEFICO India and SASG India use LICHTZEN products."),
        ("Service team in India.", f'Local engineers support you after delivery. Reach them on <a href="{WA}">WhatsApp</a>.'),
        ("Send a photo.", f'<a href="{WA}">WhatsApp</a> a photo of your lamp or machine nameplate and we confirm the matching lamp, free.'),
        ("1-year warranty on lamps.", f"A defective lamp is replaced with your next order. Rated life: mercury {LIFE['hg']:,} h, metal halide and gallium {LIFE['mh']:,} h."),
        ])
    return (f'<section class="in-sec in-sec-alt" id="india"><div class="container"><div class="in-head"><span class="in-eyebrow">FOR INDIA</span>'
            f'<h2>Working with Indian manufacturers.</h2></div><div class="in-india"><figure class="in-proof-fig">{pic}'
            f'<figcaption>ICCK Business Awards 2026: Semiconductor &amp; Advanced Manufacturing award, organised by the Indian Chamber of Commerce in Korea. '
            f'{a("/en/news/icck-business-awards-2026/", "Read the news", "in-link")}</figcaption></figure>'
            f'<ul class="in-india-list">{items}</ul></div>'
            f'<p class="in-note"><b>Certificate of Origin</b> on orders over ₹1 lakh: 0% import duty under the India–Korea CEPA (IGST 18% still applies, creditable). '
            f'Larger and repeat orders: <a href="/en/#quote">ask for project pricing</a>.</p></div></section>')


def partner():
    return (f'<section class="in-sec" id="partner"><div class="container"><div class="in-band in-callback in-partner"><div><span class="in-eyebrow">DEALERS AND PARTNERS</span><h2>Become our partner in India</h2>'
            f'<p>We are looking for dealers and service partners for UV lamps and UV / IR systems. Tell us about your company; we reply by email within 1 business day.</p></div>'
            f'<form class="in-cb-form" data-in-callback="partner" novalidate=""><label><span>Company</span><input autocomplete="organization" name="company" required="" type="text"/></label>'
            f'<label><span>City, State</span><input name="city" required="" type="text"/></label>'
            f'<label><span>Email</span><input autocomplete="email" name="email" required="" type="email"/></label>'
            f'<label class="in-cb-wide"><span>What you do today (products, customers, area)</span><input name="about" required="" type="text"/></label>'
            f'<input aria-hidden="true" class="ltz-hp" name="botcheck" tabindex="-1" type="checkbox"/><div class="ltz-captcha" data-captcha=""></div>'
            f'<button class="in-btn" type="submit">Send partner enquiry</button><p aria-live="polite" class="in-cb-status"></p></form></div></div></section>')


def callback():
    return (f'<section class="in-sec" id="callback"><div class="container"><div class="in-band in-callback"><div><h2>Prefer to talk?</h2>'
            f'<p>Leave your WhatsApp number. An engineer calls or messages you back within 1 business day (India time).</p></div>'
            f'<form class="in-cb-form" data-in-callback="callback" novalidate=""><label><span>Name</span><input autocomplete="name" name="person" required="" type="text"/></label>'
            f'<label><span>WhatsApp number</span><input autocomplete="tel" inputmode="tel" name="phone" placeholder="+91 98xxx xxxxx" required="" type="tel"/></label>'
            f'<label><span>Email</span><input autocomplete="email" name="email" required="" type="email"/></label>'
            f'<input aria-hidden="true" class="ltz-hp" name="botcheck" tabindex="-1" type="checkbox"/><div class="ltz-captcha" data-captcha=""></div>'
            f'<button class="in-btn" type="submit">Request a call back</button><p aria-live="polite" class="in-cb-status"></p></form></div></div></section>')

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
<div class="in-next"><strong>What happens next</strong><ol><li>Within 1 business day (Korea time), an engineer replies by email with a first answer or questions.</li><li>For your technical review: specification sheet and drawings, without prices.</li><li>For purchasing: a quotation in Indian rupees (₹), with a quote number, delivery terms, lead time and payment terms.</li></ol></div>
<div class="in-done" hidden=""><svg aria-hidden="true" class="in-done-ic" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="3" viewBox="0 0 48 48"><circle cx="24" cy="24" pathLength="1" r="21" stroke="#7cc242"/><path d="M14 25l7 7 13-15" pathLength="1" stroke="#3f6e17"/></svg><strong>Thank you.</strong><p>Your receipt number is <b data-ref=""></b>. An engineer will reply to your email within 1 business day (Korea time).</p></div>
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
            f'<span>Door to door · {DELIVERY} · <a href="#details">Quote this model</a></span></p>')


def price_line(key):
    if key not in PRICES:
        return ""
    return (f'<p class="in-price"><span class="in-price-tag">From {inr(BANDS[key][0][1])} + GST</span> '
            f'<small>By arc length: {bands_text(BANDS[key])}. Door to door, India only.</small></p><p class="in-incl">{INCL}</p>')

PRESSES = [  # machines with UV lamps seen in India (installations, Indian makers and trade-show reports, checked 2026-12-17); not a complete list
    ("Label and narrow-web presses", ["Mark Andy", "Gallus", "Nilpeter", "Omet", "MPS", "Lombardi", "Bobst", "Weigang", "Zonten", "Lintec",
                                      "UV Graphic Technologies (Ultraflex)", "Multitec", "Webtech", "Alliance Printech", "Brothers Machinery", "R.K. Label"]),
    ("Sheetfed offset with UV", ["Heidelberg", "Komori", "Koenig & Bauer (KBA)", "Manroland", "RMGT (Ryobi / Mitsubishi)"]),
    ("Flexible packaging and CI flexo", ["Bobst", "Uteco", "Comexi"]),
    ("UV curing systems and dryers", ["IST METZ", "GEW", "Baldwin (AMS)", "Hönle", "Eltosch", "Technigraf", "Prime UV",
                                      "Graphtech", "Unique UV", "Dizario", "Amar Supena", "Pramod Graphics"]),
    ("Screen and digital printing", ["Sakurai", "Durst", "EFI"]),
]


def machine_box():
    """Find by machine: buyers know their press, not the lamp code. Brand names as text only (no logos); no fit is claimed, we match from photos."""
    def chip(name, label=None):
        msg = (f"Hi LICHTZEN, I need a replacement UV lamp for my {name} machine. Model: ___ . I will send photos of the lamp label and the machine nameplate."
               if name else "Hi LICHTZEN, I need a replacement UV lamp. Machine brand and model: ___ . I will send photos of the lamp label and the machine nameplate.")
        return f'<li><a href="{WA}?text={quote(msg)}" rel="noopener" target="_blank">{html.escape(label or name)}</a></li>'
    groups = "".join(f'<details class="lf-machine-group"{" open" if k == 0 else ""}><summary>{html.escape(g)} <span>{len(ns)}</span></summary>'
                     f'<ul class="lf-machine-list">{"".join(chip(n) for n in ns)}</ul></details>' for k, (g, ns) in enumerate(PRESSES))
    return (f'<section class="lf-machine" id="machine"><h2>Find by machine</h2>'
            f'<p>Know your press but not the lamp code? Tap your machine brand: WhatsApp opens with the message ready. '
            f'Add the model and photos of the lamp label and the machine nameplate; an engineer replies within 1 business day with the matching LICHTZEN lamp and its price.</p>'
            f'{groups}<ul class="lf-machine-list lf-machine-other">{chip("", "Other machine")}</ul>'
            f'<p class="lf-note">Machine names are trademarks of their owners and are listed only so you can tell us your machine. We match each lamp from your photos and dimensions.</p></section>')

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
                         f'<button class="button dark" data-add-quote="" type="button">Check price</button></div></li>')
        if not cards:
            return t
        return (t.replace("<table", '<table class="in-cardtable"', 1) +
                f'<ul class="in-mcards" data-qkey="{key}" data-qname="{e(name)}" data-qneed="{need}">{"".join(cards)}</ul>')
    return re.sub(r"<table(?! class=\"in-cardtable\").*?</table>", lambda m: conv(m.group(0)), page, flags=re.S)


def pilot_panel(key):
    return ('<div class="in-pilot"><h3>Replacing a lamp? Three steps.</h3><ol>'
            '<li><strong>Find your lamp</strong> in the table by arc length and lamp power. The model name follows LH-arc length / lamp power-base type.</li>'
            '<li><strong>Have another maker\'s code?</strong> Search it in the <a href="/en/lamp-finder/">Lamp Finder</a>, or send photos. We match the lamp from them.</li>'
            '<li><strong>Press Check price for each item.</strong> Add power supplies or reflectors from their pages too, then open the cart icon at the top and send one request.</li></ol>'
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
                 f'<form action="/en/#quote" class="in-modelq-form" method="get" novalidate="">'
                 f'<strong class="in-modelq-title">{"Quote this model" if models else "Quote this product"}</strong>'
                 f'<input name="need" type="hidden" value="{need}"/><input name="product" type="hidden" value="{key}"/>'
                 f'<input name="name" type="hidden" value="{e(name)}"/>{pick}'
                 + (f'<label>Arc length <input inputmode="numeric" min="100" max="3000" name="arc" placeholder="mm" step="50" type="number"/> mm</label>' if key in BANDS and not models else "")
                 + f'<label>Qty <input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>'
                 f'<button class="button dark" data-add-quote="" type="submit">Check price</button><p>{hint}</p>{price_line(key)}'
                 f'<p aria-live="polite" class="in-added"></p></form></div>')
        start = s.find(">", s.find('id="details"')) + 1     # inside the details article
        i = s.find("<table", start)
        h3 = s.rfind("</h3>", start, i) if i > 0 else -1
        h3s = s.rfind("<h3", start, h3) if h3 > 0 else -1
        j = h3s if h3s > 0 else start   # before the table's heading, so "Detailed specifications" stays right above the table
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
# Proof bar drawings (2026-12-16). One system, after the icon sets of Siemens, Maersk, DHL and Stripe: one grid (144 x 88),
# 2 px round strokes, a light tint fill (duotone), one accent colour, motion only where it tells the story.
# The map is cut from our own world map (assets/world-land.svg). The ISO logo itself may not be used by certified companies,
# so the seals are ours. shortcut: engineer drawing until a real photo of the India team exists.
_SV = '<svg aria-hidden="true" class="in-pb-ic" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" viewBox="0 0 144 88">'
_LAND = "M743,114L740,115L738,115L738,118L737,119L731,118L729,124L728,124L722,125L725,130L723,131L723,132L721,132L720,131L710,131L706,130L705,130L704,132L700,131L698,131L697,133L696,133L692,135L691,137L690,137L689,136L685,136L685,133L683,133L684,131L680,128L676,129L672,129L670,127L668,126L668,114L743,114ZM668,135L668,126L670,127L672,129L676,129L680,128L684,131L683,133L685,133L685,136L689,136L690,137L691,137L692,135L696,133L698,133L696,135L698,136L700,135L703,136L699,138L696,138L696,136L693,137L692,139L690,140L688,140L687,141L689,142L690,144L688,147L686,146L685,146L685,144L681,143L678,142L676,141L673,139L672,136L671,135L668,136L668,135ZM884,257L884,262L876,262L871,260L870,261L869,261L869,259L867,258L870,257L872,257L871,256L867,256L866,254L864,254L863,253L866,252L868,251L872,252L873,253L873,258L876,259L879,256L882,255L884,255L884,257L847,262L873,262L827,238L826,241L828,244L827,245L830,248L827,248L826,250L826,252L824,254L824,257L823,261L822,260L819,261L818,260L816,260L815,259L811,260L810,258L806,258L806,254L804,254L803,251L803,246L805,244L805,246L807,248L809,247L810,248L812,246L814,246L816,247L818,246L820,242L821,241L822,238L827,238L859,258L862,259L863,261L861,260L859,259L857,260L855,259L856,258L859,258L852,260L850,260L850,259L853,259L854,260L852,260L855,244L856,246L857,246L858,247L857,249L856,249L856,251L857,252L856,252L855,251L854,247L854,245L855,244L842,248L845,248L847,245L848,246L846,249L834,249L833,251L836,254L837,253L843,252L842,253L841,253L840,254L838,255L840,259L840,260L842,262L838,262L836,260L836,257L834,258L834,262L832,262L832,260L831,260L830,258L831,256L832,254L833,250L833,248L836,246L838,247L842,248L834,262L801,262L790,253L790,255L791,256L793,257L795,258L794,262L785,262L784,260L782,258L780,256L778,252L776,250L775,247L774,245L771,243L770,241L768,239L765,236L765,235L771,235L773,238L775,240L777,241L780,244L782,244L785,246L786,248L788,250L787,252L789,253L790,253ZM760,114L884,114L884,114L668,122L668,122ZM785,216L784,213L786,210L792,210L795,211L796,210L798,210L799,212L799,216L794,218L795,220L792,220L790,221L788,220L786,219L785,216ZM792,210L786,210L784,213L785,216L782,215L780,215L780,213L778,213L778,216L776,220L775,222L776,224L777,224L779,227L779,229L781,231L782,231L784,233L783,234L781,234L781,233L778,232L777,231L776,230L775,228L774,227L773,228L773,225L774,222L775,220L777,217L776,214L776,213L775,212L773,209L773,208L774,208L775,205L774,203L772,201L770,199L772,198L773,195L775,195L776,194L778,193L779,194L780,196L781,196L781,201L784,200L786,200L787,199L789,199L791,202L791,204L793,207L793,209L792,210ZM798,210L796,210L795,211L792,210L793,209L793,207L791,204L791,202L789,199L787,199L786,200L784,200L781,201L781,196L780,196L779,194L778,193L779,192L781,190L781,191L783,191L782,188L784,188L785,190L787,192L790,192L791,195L789,196L792,198L794,201L796,204L798,206L799,208L798,210ZM778,193L776,194L775,195L773,195L772,198L770,199L772,201L774,203L775,205L774,208L773,208L773,209L775,212L776,213L776,214L777,217L775,220L774,222L774,218L773,217L774,214L772,212L772,209L771,205L770,203L768,204L765,206L762,206L763,202L762,199L760,196L760,195L758,195L757,193L756,190L757,191L757,189L759,188L758,187L759,186L759,183L761,184L763,182L763,180L764,178L764,176L768,174L770,175L770,173L771,172L770,172L772,171L773,173L774,174L774,178L772,180L771,184L774,183L775,186L776,186L776,189L778,190L779,190L781,189L781,190L779,192L778,193ZM790,221L792,220L795,220L794,218L799,216L799,212L798,210L799,208L798,206L796,204L794,201L792,198L789,196L791,195L790,192L787,192L785,190L784,188L785,187L790,187L793,185L794,186L796,187L796,188L797,189L800,190L796,192L794,195L794,197L796,200L798,204L801,205L802,208L804,213L803,218L801,219L798,221L796,224L792,226L791,224L792,222L790,221ZM863,133L862,133L861,134L860,134L860,136L859,137L858,138L857,138L856,139L854,140L854,141L855,142L856,143L855,144L853,144L852,145L847,145L846,144L847,143L848,143L848,140L846,140L845,139L847,137L850,136L852,134L854,135L856,135L856,133L860,132L861,131L863,132ZM850,145L852,145L853,144L855,144L856,143L859,146L860,148L860,151L859,152L856,153L854,154L851,154L851,153L852,151L850,148L852,148L850,145ZM744,114L823,114L821,116L822,117L823,117L826,118L828,116L830,117L833,119L832,120L826,120L824,121L822,123L818,124L815,126L812,125L811,125L809,126L810,128L811,128L809,129L807,131L804,132L799,132L795,133L792,134L787,134L783,132L776,132L771,131L768,131L766,130L765,127L763,127L760,125L756,125L753,124L752,123L753,120L751,118L747,116L744,115L744,114ZM770,172L771,172L770,173L770,175L768,174L764,176L764,178L763,180L763,182L761,184L759,183L759,186L758,187L759,188L757,189L756,184L755,184L755,186L753,185L754,183L755,183L757,181L755,180L750,180L750,178L748,178L746,176L745,178L747,180L745,181L745,182L746,183L746,184L747,186L747,190L742,190L742,192L740,194L736,196L733,199L731,201L728,203L728,204L727,205L724,206L723,206L722,208L723,212L723,214L722,216L722,221L720,221L719,224L720,224L717,225L716,227L715,228L713,225L712,221L710,219L709,217L708,215L707,211L707,209L704,206L703,200L702,197L702,191L698,192L696,192L692,189L694,188L693,186L689,184L691,182L697,182L697,180L695,178L695,176L693,175L696,172L699,172L702,170L704,167L707,164L707,162L709,160L707,159L706,157L705,155L706,154L714,154L716,151L719,155L719,157L720,158L720,160L718,159L719,162L721,164L725,166L724,167L722,170L725,171L728,172L731,174L735,174L737,176L739,176L742,177L745,177L745,173L746,172L747,174L747,175L749,176L751,175L753,176L756,176L756,174L755,173L757,172L760,170L763,169L765,169L767,168L768,170L767,171L770,172ZM757,189L757,191L756,190L757,193L756,191L756,190L755,188L754,187L751,187L752,188L751,189L747,189L747,186L746,184L746,183L745,182L745,181L747,180L745,178L746,176L748,178L750,178L750,180L755,180L757,181L755,183L754,183L753,185L755,186L755,184L756,184L757,189ZM755,173L756,174L756,176L753,176L751,175L749,176L747,175L747,174L748,172L750,171L752,172L754,172L755,173ZM745,173L745,177L742,177L739,176L737,176L735,174L731,174L728,172L725,171L722,170L724,167L725,166L729,166L732,168L733,169L734,170L736,170L738,172L742,172L745,173ZM716,151L714,154L706,154L705,155L706,157L707,159L709,160L707,162L707,164L704,167L702,170L699,172L696,172L693,175L695,176L695,178L697,180L697,182L691,182L689,184L687,184L686,182L684,179L679,180L671,180L672,177L676,176L676,174L674,174L674,172L672,170L670,169L669,167L674,169L676,168L681,168L684,167L684,165L686,163L688,163L688,162L692,162L692,160L694,158L695,157L694,156L697,156L698,155L698,154L699,152L699,151L698,150L700,149L703,148L706,148L707,147L709,147L711,148L712,150L716,151ZM685,146L686,146L688,147L689,147L691,146L692,147L693,146L695,146L695,145L696,144L697,143L698,144L698,145L699,145L698,147L700,148L700,147L702,147L704,146L708,146L709,147L707,147L706,148L703,148L700,149L698,150L699,151L699,152L698,154L698,155L697,156L694,156L695,157L694,158L692,160L692,162L688,162L688,163L686,163L684,165L684,167L681,168L676,168L674,169L669,167L672,165L671,163L669,162L669,161L668,158L669,157L668,156L669,154L670,151L673,152L675,152L676,150L678,150L679,149L680,147L682,146L683,145L684,146L685,146ZM688,147L690,144L689,142L687,141L688,140L690,140L692,139L693,137L696,136L696,138L697,138L696,139L693,139L693,140L696,140L699,141L705,140L705,143L708,143L708,146L704,146L702,147L700,147L700,148L698,147L699,145L698,145L698,144L697,143L696,144L695,145L695,146L693,146L692,147L691,146L689,147L688,147ZM697,133L698,131L700,131L704,132L705,130L706,130L710,131L720,131L721,132L723,132L723,133L718,134L717,136L714,136L713,138L710,137L708,138L705,139L705,140L699,141L696,140L693,140L693,139L696,139L697,138L699,138L703,136L700,135L698,136L696,135L698,133L697,133ZM668,134L668,136L671,135L672,136L673,139L676,141L678,142L681,143L685,144L685,146L684,146L683,145L682,146L680,147L679,149L678,150L676,150L675,152L673,152L670,151L670,149L668,148L668,134ZM668,167L668,148L670,149L670,151L669,154L668,156L669,157L668,158L669,161L669,162L671,163L672,165L669,167L670,169L672,170L674,172L674,174L676,174L676,176L672,177L671,180L668,180L668,167ZM727,229L727,232L726,233L723,233L722,231L721,227L723,223L725,224L726,226L727,229ZM804,200L802,199L802,196L803,195L806,194L808,194L808,195L807,196L806,198L804,200L723,132L723,131L725,130L722,125L728,124L729,124L731,118L737,119L738,118L738,115L740,115L743,114L744,114L744,115L747,116L751,118L753,120L752,123L753,124L756,125L760,125L763,127L765,127L766,130L768,131L771,131L776,132L783,132L787,134L792,134L795,133L799,132L804,132L807,131L809,129L811,128L810,128L809,126L811,125L812,125L815,126L818,124L822,123L824,121L826,120L832,120L833,119L830,117L828,116L826,118L823,117L822,117L821,116L823,114L859,114L863,115L864,117L868,117L870,116L875,115L874,118L872,119L872,122L870,125L866,124L864,125L865,128L864,131L863,131L863,132L861,131L860,132L856,133L856,135L854,135L852,134L850,136L847,137L845,139L841,140L839,141L836,142L838,141L837,140L839,138L838,136L836,137L832,139L831,141L828,141L826,142L828,144L830,145L830,146L832,147L836,145L838,146L840,146L840,147L836,148L835,150L832,151L831,153L834,155L835,157L837,160L839,162L839,164L837,165L838,166L839,167L839,169L838,172L836,172L834,175L832,178L830,182L826,184L822,187L819,187L817,188L816,187L815,189L811,190L808,191L807,194L805,194L804,192L805,191L801,190L800,190L797,189L796,188L796,187L794,186L793,185L790,187L785,187L784,188L782,188L783,191L781,191L781,189L779,190L778,190L776,189L776,186L775,186L774,183L771,184L772,180L774,178L774,174L773,173L772,171L770,172L767,171L768,170L767,168L765,169L763,169L760,170L757,172L755,173L754,172L752,172L750,171L748,172L747,174L746,172L745,173L742,172L738,172L736,170L734,170L733,169L732,168L729,166L725,166L721,164L719,162L718,159L720,160L720,158L719,157L719,155L716,151L712,150L711,148L709,147L708,146L708,143L705,143L705,139L708,138L710,137L713,138L714,136L717,136L718,134L723,133L723,132ZM838,182L837,187L835,189L834,187L834,185L835,182L838,180L839,181L838,182ZM836,215L834,213L837,213L838,214L837,216L836,215L840,222L841,222L842,220L843,220L843,222L845,219L844,221L843,222L842,224L842,225L840,223L840,222L851,227L851,228L852,230L850,233L850,230L848,231L849,233L848,234L845,233L844,231L845,230L843,228L842,229L841,229L839,231L839,230L840,228L842,227L843,226L844,227L846,226L847,225L848,225L848,223L851,224L851,227L829,224L826,227L827,225L829,223L830,221L832,218L832,221L831,222L829,224L840,199L839,200L840,202L840,205L838,206L838,210L841,210L844,212L844,213L845,214L845,215L842,214L842,212L841,213L839,212L835,212L835,210L836,210L835,209L835,210L834,208L833,207L833,204L834,206L834,201L835,199L840,199L839,218L839,217L840,218L842,218L842,219L841,220L839,221L839,218L849,216L849,219L847,219L847,220L848,221L847,222L847,220L846,220L845,218L847,218L847,217L845,215L848,215L849,216ZM778,232L781,233L781,234L783,234L784,233L786,235L787,236L787,241L788,242L788,243L790,246L788,247L785,244L782,242L781,241L780,239L779,237L778,235L779,233L778,232L827,238L822,238L821,241L820,242L818,246L816,247L814,246L812,246L810,248L809,247L807,248L805,246L805,244L807,245L809,245L809,242L810,242L814,241L816,239L817,237L818,239L819,238L820,238L821,236L821,235L823,233L824,231L825,231L827,232L827,233L829,234L831,235L831,236L829,236L830,238L827,238ZM821,235L821,236L820,238L819,238L818,239L817,237L818,236L821,235ZM884,141L884,154L881,154L877,157L875,156L875,154L870,154L867,156L864,156L867,158L865,163L863,164L862,163L862,160L861,159L860,158L862,157L864,155L866,154L868,152L874,151L877,151L880,146L882,148L884,145L884,128L868,157L869,155L871,156L872,154L874,155L874,156L873,158L872,157L870,158L870,159L868,158L868,157Z"
_PLANE = "M8 0L-2-2l-4-7h-2.5l2 7-5 1-2-2.5h-1.5l1 4.5-1 4.5h1.5l2-2.5 5 1-2 7H-2l4-7z"
_SHIP = "M-9-1h18l-3 5h-12z M-5-1v-4h7l2 4 M-2-5v-3h3v3"
PROOF_ICON = [
    _SV + '<circle class="d" cx="72" cy="46" r="38" stroke="none" opacity=".5"/>'
          '<path class="d" d="M56 36a16 16 0 0 1 32 0z"/><path d="M52 36h40M72 20v6M65 22l2 6M79 22l-2 6"/><circle cx="72" cy="44" r="7.5"/>'
          '<path class="d" d="M54 82c1.5-13 8-25 18-25s16.5 12 18 25z"/><path d="M67 58l5 7 5-7M72 65v17"/>'
          '<path d="M86 66q6-6 10-13"/><circle class="d" cx="97" cy="51" r="3.5"/>'
          '<g><animateTransform attributeName="transform" dur="2.4s" repeatCount="indefinite" type="rotate" values="0 97 51;-10 97 51;0 97 51"/>'
          '<g transform="translate(97 51) rotate(22) scale(.9)"><path class="d" stroke-linejoin="round" d="M-3 5V-24L-7.5-28V-42H-2.5V-33H2.5V-37H7.5V-28L3-24V5A3 3 0 0 1-3 5Z"/>'
          '<path d="M-2 -27.5h4M-2 -30h4" stroke-width="1.2"/><circle cx="0" cy="0" r="1.4"/></g></g>'
          '<path class="d" d="M34 48s-11-10-11-18a11 11 0 0 1 22 0c0 8-11 18-11 18z"/>'
          '<text fill="currentColor" font-size="8" font-weight="800" stroke="none" text-anchor="middle" x="34" y="33">IN</text></svg>',
    _SV + '<svg height="88" preserveAspectRatio="xMidYMid slice" viewBox="680 120 212 130" width="144">'
          '<defs><radialGradient id="pb-fade" cx=".5" cy=".5" r=".56"><stop offset=".45" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>'
          '<mask id="pb-mask"><rect fill="url(#pb-fade)" height="130" width="212" x="680" y="120"/></mask></defs>'
          '<g mask="url(#pb-mask)"><path d="' + _LAND + '" fill="currentColor" opacity=".24"/></g>'
          '<path d="M738 228q3-3 6 0t6 0M814 214q3-3 6 0t6 0M866 182q3-3 6 0t6 0" opacity=".5" stroke-width="1.2"/>'
          '<path id="pb-air" d="M855 149Q800 104 714 194" stroke-dasharray="3 4" stroke-width="1.6"/>'
          '<path id="pb-sea" d="M858 153C850 175 822 195 815 210S795 240 789 245C780 244 772 236 768 232S745 216 724 214" opacity=".8" stroke-dasharray="1.5 3.5" stroke-width="1.6"/>'
          '<circle class="pb-pulse" cx="855" cy="149" r="8" stroke-width="1.4"/><circle cx="855" cy="149" r="3.4" fill="currentColor" stroke="none"/>'
          '<circle class="pb-pulse pb-pulse2" cx="714" cy="194" r="8" stroke-width="1.4"/><circle cx="714" cy="194" r="3.4" fill="currentColor" stroke="none"/>'
          '<text fill="currentColor" font-size="9" font-weight="800" letter-spacing=".8" stroke="none" text-anchor="end" x="884" y="140">KOREA</text>'
          '<text fill="currentColor" font-size="9" font-weight="800" letter-spacing=".8" stroke="none" x="690" y="214">INDIA</text>'
          '<path class="a-move" d="' + _PLANE + '" fill="currentColor" stroke="none"><animateMotion begin="indefinite" dur="3.4s" fill="freeze" rotate="auto"><mpath href="#pb-air"/></animateMotion></path>'
          '<path class="a-move" d="' + _SHIP + '" fill="currentColor" stroke="#101d24" stroke-width=".8"><animateMotion begin="indefinite" dur="6s" fill="freeze"><mpath href="#pb-sea"/></animateMotion></path>'
          '<path class="a-still" d="' + _PLANE + '" fill="currentColor" stroke="none" transform="translate(722 186) rotate(125)"/>'
          '<path class="a-still" d="' + _SHIP + '" fill="currentColor" stroke="none" transform="translate(730 216)"/></svg></svg>',
    _SV + '<path d="M4 76h136" opacity=".35"/>'
          '<path class="d" d="M6 74V52l8-6v6l8-6v6l8-6v28z"/><path d="M12 74v-8h6v8"/>'
          '<text fill="currentColor" font-size="7" font-weight="800" letter-spacing=".6" stroke="none" text-anchor="middle" x="18" y="86">KOREA</text>'
          '<g class="pb-truck" transform="translate(-44 0)"><animateTransform id="pb-drive" attributeName="transform" begin="indefinite" calcMode="spline" dur="2.6s" fill="freeze" keySplines=".25 .1 .25 1" keyTimes="0;1" type="translate" values="-44 0;0 0"/>'
          '<path class="d" d="M56 48h30v22H56z"/><path class="d" d="M86 54h9l6 7v9H86z"/><path d="M89 57h5l4 5h-9z" stroke-width="1.4"/>'
          '<circle cx="65" cy="72" r="4.5" fill="#101d24"/><circle cx="93" cy="72" r="4.5" fill="#101d24"/><path d="M61 56h12" opacity=".6"/></g>'
          '<path class="d" d="M106 74V44l10-7v7l10-7v7l10-7v37z"/><path class="d" d="M114 74V60h10v14"/>'
          '<text fill="currentColor" font-size="7" font-weight="800" letter-spacing=".6" stroke="none" text-anchor="middle" x="121" y="86">YOUR FACTORY</text>'
          '<g class="pb-done" opacity="0"><animate attributeName="opacity" begin="indefinite" data-delay="2.6" dur=".4s" fill="freeze" to="1"/>'
          '<circle cx="121" cy="22" r="10" fill="currentColor" stroke="none"/><path d="M116.5 22l3 3 5.5-6" stroke="#101d24" stroke-width="2.4"/></g></svg>',
    _SV + '<path class="d" d="M37 60l-4 22 9-5 4 7 4-20z M55 60l4 22-9-5-4 7-4-20z"/><polygon class="d" points="46.0,11.0 49.1,14.2 53.0,11.9 55.2,15.8 59.5,14.6 60.6,19.0 65.1,18.9 65.0,23.4 69.4,24.5 68.2,28.8 72.1,31.0 69.8,34.9 73.0,38.0 69.8,41.1 72.1,45.0 68.2,47.2 69.4,51.5 65.0,52.6 65.1,57.1 60.6,57.0 59.5,61.4 55.2,60.2 53.0,64.1 49.1,61.8 46.0,65.0 42.9,61.8 39.0,64.1 36.8,60.2 32.5,61.4 31.4,57.0 26.9,57.1 27.0,52.6 22.6,51.5 23.8,47.2 19.9,45.0 22.2,41.1 19.0,38.0 22.2,34.9 19.9,31.0 23.8,28.8 22.6,24.5 27.0,23.4 26.9,18.9 31.4,19.0 32.5,14.6 36.8,15.8 39.0,11.9 42.9,14.2"/><circle class="a-ring" cx="46" cy="38" r="18" stroke-dasharray="2 3" stroke-width="1.4"/><text fill="currentColor" font-size="8" font-weight="700" letter-spacing="1" stroke="none" text-anchor="middle" x="46" y="35">ISO</text><text fill="currentColor" font-size="10" font-weight="800" stroke="none" text-anchor="middle" x="46" y="46">9001</text><path class="d" d="M89 60l-4 22 9-5 4 7 4-20z M107 60l4 22-9-5-4 7-4-20z"/><polygon class="d" points="98.0,11.0 101.1,14.2 105.0,11.9 107.2,15.8 111.5,14.6 112.6,19.0 117.1,18.9 117.0,23.4 121.4,24.5 120.2,28.8 124.1,31.0 121.8,34.9 125.0,38.0 121.8,41.1 124.1,45.0 120.2,47.2 121.4,51.5 117.0,52.6 117.1,57.1 112.6,57.0 111.5,61.4 107.2,60.2 105.0,64.1 101.1,61.8 98.0,65.0 94.9,61.8 91.0,64.1 88.8,60.2 84.5,61.4 83.4,57.0 78.9,57.1 79.0,52.6 74.6,51.5 75.8,47.2 71.9,45.0 74.2,41.1 71.0,38.0 74.2,34.9 71.9,31.0 75.8,28.8 74.6,24.5 79.0,23.4 78.9,18.9 83.4,19.0 84.5,14.6 88.8,15.8 91.0,11.9 94.9,14.2"/><circle class="a-ring" cx="98" cy="38" r="18" stroke-dasharray="2 3" stroke-width="1.4"/><text fill="currentColor" font-size="8" font-weight="700" letter-spacing="1" stroke="none" text-anchor="middle" x="98" y="35">ISO</text><text fill="currentColor" font-size="8.5" font-weight="800" stroke="none" text-anchor="middle" x="98" y="46">14001</text></svg>',
]


VIDEOS = [("5-M4M0e4zOo", "Lamp: how we make UV lamps"), ("QYc2a20WjYQ", "System: high-power UV/IR LED system"),
          ("_c77coPgg1g", "Process: combined UV and IR LED curing and drying line")]


def videos():  # same click-to-play card as scripts/place_videos.py; yt-lite.js is already on the /en/ shell
    play = '<span aria-hidden="true" class="yt-btn"><svg viewBox="0 0 24 24"><path d="M8 5.5v13l11-6.5z"/></svg></span>'
    return "".join(f'<figure class="yt-card"><button aria-label="Play video: {e(c)}" class="yt-thumb" data-yt="{v}" type="button">'
                   f'<img alt="{e(c)}" decoding="async" height="540" loading="lazy" src="/assets/media/yt/{v}.webp" width="960"/>{play}</button>'
                   f'<figcaption>{e(c)}</figcaption></figure>' for v, c in VIDEOS)


def home():
    proof = "".join(f'<div>{PROOF_ICON[i]}<strong>{t}</strong><span>{s}</span></div>' for i, (t, s) in enumerate([
        ("Service team in India", "Local engineers support you after delivery"), (f"Lamps in {DELIVERY}", "Small orders by EMS; larger orders by our forwarder"),
        ("5,000+ systems delivered", "Exported to 39 countries since 1995"),
        ("ISO 9001 · 14001", '<a href="/en/company/certifications/">Quality and environmental management</a>')]))
    steps = "".join(f'<li><span>0{i}</span><strong>{t}</strong><p>{x}</p></li>' for i, (t, x) in enumerate(STEPS, 1))
    ico = lambda d: f'<svg aria-hidden="true" class="in-line-ic" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" viewBox="0 0 32 32">{d}</svg>'
    ICONS = [ico('<path pathLength="1" d="M4 10h24v6H4z"/><path pathLength="1" d="M9 16l-3 7M16 16v7M23 16l3 7"/><path pathLength="1" d="M3 27h26"/>'),   # lamp housing over a line
             ico('<circle pathLength="1" cx="16" cy="16" r="4"/><path pathLength="1" d="M16 4v4M16 24v4M4 16h4M24 16h4M7.5 7.5l2.8 2.8M21.7 21.7l2.8 2.8M7.5 24.5l2.8-2.8M21.7 10.3l2.8-2.8"/>'),   # engineering gear
             ico('<rect pathLength="1" x="5" y="13" width="22" height="6" rx="3"/><path pathLength="1" d="M9 13v-3M23 13v-3M9 19v3M23 19v3"/>')]   # tubular lamp
    lines = "".join(f'<a class="in-line" href="{h}"><span class="in-line-img">{im}</span><span class="in-line-bd">{ICONS[i - 1]}<span class="in-line-n">0{i}</span><strong>{t}</strong><span>{x}</span><em>{c} {ARROW}</em></span></a>'
                    for i, (t, x, im, h, c) in enumerate([
        ("UV curing &amp; IR drying systems", "Roll-to-roll, PCB, display, film and bonding UV systems, UV LED modules, MIR drying and conveyors.",
         img("/assets/optimized/b624afd8869d.webp", "Roll-to-roll UV curing system", 750, 386), "/en/products/", "Explore systems"),
        ("Process engineering", "Optics, cooling and conveyor designed around your material, simulated, built and verified in our own factory.",
         PHOTO["cfd"], "/en/engineering/", "How we engineer"),
        ("Lamps, LEDs &amp; parts", f"Replacement UV and IR lamps made to your length, priced online for India, {DELIVERY} door to door.",
         img("/assets/media/lamps/mercury-uv-lamps.webp", "Mercury UV curing lamps", 1280, 854), "#path-lamp", "Check lamp prices")], 1))
    built = "".join(f'<a class="in-built" href="/en/industries/{d["slug"]}/"><span class="in-built-img">{d["photo"]}</span><span class="in-built-bd"><span class="in-eyebrow">{d["eyebrow"]}</span>'
                    f'<strong>{d["rows"][2][1]}</strong><span>{d["built"][0][1]}: {d["built"][0][2]}</span><em>See the systems {ARROW}</em></span></a>' for d in INDUSTRY_PAGES[:3])
    opts = lambda xs: "".join(f'<option>{x}</option>' for x in xs)
    _qf = quote_form(); _alt = re.search(r'<div class="in-quote-alt">.*?</div>', _qf).group(0); _qf = _qf.replace(_alt, '')   # home: contacts sit under the steps so the form fits one screen
    main = f'''<section class="in-h12"><div class="container in-h12-g"><div class="in-h12-txt"><span class="in-eyebrow">UV CURING · IR DRYING · ENGINEERING</span>
<h1>UV curing &amp; IR drying systems, <em>engineered for your line.</em></h1>
<p>We design, simulate, build and verify UV curing and IR drying systems for your process, and keep them running with our own lamps.</p>
<div class="in-h12-act"><a class="in-btn" href="#quote">Talk to an engineer {ARROW}</a><a class="in-btn in-btn-line" href="/en/products/">Explore systems</a></div>
<a class="in-h12-lamp" href="#path-lamp">Running a UV press? <b>Replacement lamps from {HG_FROM} + GST</b> {ARROW}</a></div>
<form class="in-h12-find" data-in-finder="" novalidate=""><strong>Which system fits your process?</strong>
<label><span>Process</span><select name="industry">{opts([i[0] for i in INDUSTRIES] + ["Other"])}</select></label>
<label><span>Curing or drying</span><select name="method">{opts(["UV lamp (mercury / metal halide)", "UV LED", "IR / MIR drying", "Not sure yet"])}</select></label>
<label><span>Width and line speed</span><input name="size" placeholder="e.g. 330 mm, 60 m/min" type="text"/></label>
<button class="in-btn" type="submit">Get an engineering review {ARROW}</button>
<a class="in-wa-line" data-finder-wa="" href="{WA}" rel="noopener" target="_blank">{WA_ICON}Or send it on WhatsApp</a>
<small>An engineer replies within 1 business day with a first proposal. Free sample test on your material.</small></form></div>
<svg aria-hidden="true" class="in-h12-uv" preserveAspectRatio="none" viewBox="0 0 1200 60"><defs><linearGradient id="uvb" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#9be15d" stop-opacity=".55"/><stop offset="1" stop-color="#9be15d" stop-opacity="0"/></linearGradient></defs>
<g class="in-uv-beam"><rect fill="#2a3440" height="8" rx="2" width="56" x="-28" y="4"/><path d="M-22 12h44l26 40h-96z" fill="url(#uvb)"/></g></svg></section>
<div class="in-proofbar"><div class="container">{proof}</div></div>
<section class="in-sec" id="systems"><div class="container"><div class="in-head in-head-row"><div><span class="in-eyebrow">WHAT WE DO</span><h2>Three businesses, one engineering team.</h2></div>
<p>From a single replacement lamp to a complete curing line, the same engineers own the result.</p></div><div class="in-lines" data-io="">{lines}</div></div></section>
<section class="in-sec in-sec-alt" id="built"><div class="container"><div class="in-head in-head-row"><div><span class="in-eyebrow">SYSTEMS WE HAVE BUILT</span><h2>Proven on lines like yours.</h2></div>
<p>Results from systems we designed and built. <a class="in-link" href="/en/industries/">All industries {ARROW}</a></p></div><div class="in-builts" data-io="" data-count="">{built}</div></div></section>
<section class="in-sec" id="engineering"><div class="container"><div class="in-head"><span class="in-eyebrow">HOW WE WORK</span><h2>From your process data to a running line.</h2></div><ol class="in-steps" data-io="">{steps}</ol>
<div class="in-proof in-proof-tight">{proof_figs()}</div>
<p class="in-more">{a("/en/engineering/", "How we design, build and verify " + ARROW, "in-link")} · <a class="in-link" href="https://www.youtube.com/@LICHTZEN" rel="noopener" target="_blank">See it running on video ↗</a></p></div></section>
<section class="in-sec in-make" id="lamp-made"><div class="container"><div class="in-head in-head-row"><div><span class="in-eyebrow">MADE IN OUR FACTORY</span><h2>How we make your replacement lamp.</h2></div>
<p>Every lamp is built to your arc length and power in our factory in Gunpo, Korea, then tested and packed for export.</p></div>
<ol class="in-make-steps" data-io=""><li style="--i:0"><svg viewBox="0 0 220 90" aria-hidden="true"><rect x="10" y="36" width="200" height="18" rx="9" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<line x1="170" y1="26" x2="170" y2="64" stroke="#e8eef3" stroke-dasharray="4 3"/><circle cx="170" cy="18" r="11" fill="none" stroke="#8b96a3" stroke-width="3" stroke-dasharray="3 2"/>
<path d="M20 74H170" stroke="#7cc242" stroke-width="1.5"/><path d="M20 70v8M170 70v8" stroke="#7cc242" stroke-width="1.5"/><text x="95" y="86" fill="#7cc242" font-size="10" text-anchor="middle" font-family="system-ui">your length</text></svg>
<b>Cut the quartz tube</b><span>High-purity quartz, cut to the length and diameter you need.</span></li><li style="--i:1"><svg viewBox="0 0 220 90" aria-hidden="true"><rect x="50" y="36" width="120" height="18" rx="9" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<g id="mk-el"><path d="M4 45h14" stroke="#c9a46a" stroke-width="2"/><rect x="18" y="41" width="16" height="8" fill="#c9a46a" opacity=".85"/><path d="M34 45h6" stroke="#b7c0c8" stroke-width="2"/><path d="M40 45l3-4 3 8 3-8 3 8 3-8 3 4" fill="none" stroke="#e8eef3" stroke-width="1.6"/></g>
<use href="#mk-el" transform="translate(220 0) scale(-1 1)"/><path d="M62 30l8 0M150 30l8 0" stroke="#7cc242" stroke-width="1.5"/><path d="M66 26l4 4-4 4M154 26l-4 4 4 4" fill="none" stroke="#7cc242" stroke-width="1.5"/>
<text x="26" y="66" fill="#8b96a3" font-size="9" text-anchor="middle" font-family="system-ui">Mo foil</text><text x="52" y="30" fill="#8b96a3" font-size="9" text-anchor="middle" font-family="system-ui">W</text></svg>
<b>Fit the electrodes</b><span>Tungsten electrodes welded to molybdenum foil and the outer leads.</span></li><li style="--i:2"><svg viewBox="0 0 220 90" aria-hidden="true"><path d="M40 36h140a9 9 0 0 1 0 18H40a9 9 0 0 1 0-18z" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<path d="M12 40h28v10H12z" fill="rgba(200,225,255,.22)" stroke="#9fb8c9" stroke-width="2"/><path d="M180 40h28v10h-28z" fill="rgba(200,225,255,.22)" stroke="#9fb8c9" stroke-width="2"/>
<rect x="18" y="43" width="16" height="4" fill="#c9a46a"/><rect x="186" y="43" width="16" height="4" fill="#c9a46a"/>
<rect x="14" y="22" width="24" height="12" rx="2" fill="#5b6874"/><rect x="14" y="56" width="24" height="12" rx="2" fill="#5b6874"/>
<path d="M190 34c-4-8 2-12 4-18 2 6 8 10 4 18z" fill="#4da3ff" opacity=".85"/><path d="M193 34c-2-5 1-7 2-11 1 4 4 6 2 11z" fill="#ffb24d"/></svg>
<b>Pinch seal the ends</b><span>The quartz is heated and pressed onto the foil for a gas-tight seal.</span></li><li style="--i:3"><svg viewBox="0 0 220 90" aria-hidden="true"><path d="M40 40h140a7 7 0 0 1 0 14H40a7 7 0 0 1 0-14z" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<path d="M12 42h28v10H12zM180 42h28v10h-28z" fill="rgba(200,225,255,.22)" stroke="#9fb8c9" stroke-width="2"/>
<path d="M106 40V14h8v26" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<path d="M92 20l0-12M88 12l4-4 4 4" fill="none" stroke="#8b96a3" stroke-width="1.6"/><path d="M128 8l0 12M124 16l4 4 4-4" fill="none" stroke="#7cc242" stroke-width="1.6"/>
<text x="84" y="32" fill="#8b96a3" font-size="9" text-anchor="end" font-family="system-ui">vacuum</text><text x="136" y="32" fill="#7cc242" font-size="9" font-family="system-ui">Ar + Hg</text>
<circle cx="100" cy="48" r="2.6" fill="#d6dde3"/></svg>
<b>Evacuate, fill, tip off</b><span>Air is pumped out, argon and a measured dose of mercury go in, then the exhaust tube is sealed off.</span></li><li style="--i:4"><svg viewBox="0 0 220 90" aria-hidden="true"><defs><radialGradient id="mk-gl"><stop offset="0" stop-color="#cfe2ff" stop-opacity=".55"/><stop offset="1" stop-color="#a98bff" stop-opacity="0"/></radialGradient></defs>
<ellipse cx="110" cy="47" rx="100" ry="30" fill="url(#mk-gl)"/><path d="M40 40h140a7 7 0 0 1 0 14H40a7 7 0 0 1 0-14z" fill="#e9f1ff" stroke="#cfe2ff" stroke-width="2"/>
<path d="M12 42h28v10H12zM180 42h28v10h-28z" fill="rgba(200,225,255,.22)" stroke="#9fb8c9" stroke-width="2"/><circle cx="110" cy="40" r="2" fill="#9fb8c9"/>
<circle cx="196" cy="16" r="10" fill="none" stroke="#8b96a3" stroke-width="2"/><path d="M196 10v6l4 3" fill="none" stroke="#8b96a3" stroke-width="2"/></svg>
<b>Age the lamp</b><span>The lamp runs for a set time so its arc and output settle before testing.</span></li><li style="--i:5"><svg viewBox="0 0 220 90" aria-hidden="true"><path d="M20 58h120a6 6 0 0 1 0 12H20a6 6 0 0 1 0-12z" fill="#e9f1ff" opacity=".85"/>
<rect x="150" y="10" width="62" height="44" rx="6" fill="#121a22" stroke="#5b6874" stroke-width="2"/><text x="181" y="27" fill="#7cc242" font-size="11" font-weight="700" text-anchor="middle" font-family="system-ui">V · A · W</text>
<path d="M158 46v-6M166 46v-10M174 46v-14M182 46v-8M190 46v-12M198 46v-5M204 46v-3" stroke="#a98bff" stroke-width="4"/>
<path d="M140 64c10 0 14-6 22-12" fill="none" stroke="#8b96a3" stroke-width="1.5" stroke-dasharray="3 2"/>
<path d="M30 28l6 6 12-12" fill="none" stroke="#7cc242" stroke-width="3"/></svg>
<b>Test every lamp</b><span>Voltage, current, power and UV output checked against your specification.</span></li><li style="--i:6"><svg viewBox="0 0 220 90" aria-hidden="true"><path d="M40 40h140a7 7 0 0 1 0 14H40a7 7 0 0 1 0-14z" fill="rgba(200,225,255,.12)" stroke="#9fb8c9" stroke-width="2"/>
<rect x="10" y="36" width="34" height="22" rx="5" fill="#eef1f3" stroke="#b7c0c8" stroke-width="2"/><rect x="176" y="36" width="34" height="22" rx="5" fill="#eef1f3" stroke="#b7c0c8" stroke-width="2"/>
<path d="M14 47C4 47 4 70 20 74" fill="none" stroke="#e05a4f" stroke-width="2.2"/><path d="M206 47c10 0 10 23-6 27" fill="none" stroke="#e05a4f" stroke-width="2.2"/>
<text x="27" y="30" fill="#8b96a3" font-size="9" text-anchor="middle" font-family="system-ui">ceramic cap</text></svg>
<b>Fit end caps and leads</b><span>Ceramic end caps and lead wires to match your lamp holder.</span></li><li style="--i:7"><svg viewBox="0 0 220 90" aria-hidden="true"><path d="M20 30l20-14h140l20 14" fill="#b88a56" stroke="#8a6438" stroke-width="2"/><rect x="20" y="30" width="180" height="48" rx="3" fill="#c99a63" stroke="#8a6438" stroke-width="2"/>
<rect x="30" y="38" width="160" height="22" rx="4" fill="#efe9df"/><path d="M48 46h124a3 3 0 0 1 0 6H48a3 3 0 0 1 0-6z" fill="rgba(200,225,255,.35)" stroke="#9fb8c9" stroke-width="1.5"/>
<rect x="38" y="44" width="12" height="10" rx="2" fill="#fff" stroke="#b7c0c8"/><rect x="170" y="44" width="12" height="10" rx="2" fill="#fff" stroke="#b7c0c8"/>
<path d="M150 66l6 6 10-10" fill="none" stroke="#3f6e17" stroke-width="2.5"/><text x="34" y="72" fill="#5a3f1e" font-size="9" font-weight="700" font-family="system-ui">FRAGILE · QUARTZ</text></svg>
<b>Pack for export</b><span>Cushioned in a rigid box and sent door to door to your factory.</span></li>
</ol>
<p class="in-make-note">Illustration of the main steps, not a measurement.</p>
<a class="in-link in-make-cta" href="#path-lamp">See lamp prices {ARROW}</a></div></section>
<section class="in-sec in-h12-lampsec" id="path-lamp"><div class="container in-h12-lg"><div><span class="in-eyebrow">LAMPS &amp; PARTS</span><h2>Replacement UV lamps, priced online.</h2>
<p>Made in our own factory to your length and power. Online price, door to door to your factory in India in {DELIVERY}, {WARRANTY}.</p>
<p class="in-incl">{INCL}</p><p class="in-h12-links"><a class="in-link" href="/en/lamp-finder/">Find your lamp by model {ARROW}</a><a class="in-link" href="/en/lamp-finder/#machine">Find by machine {ARROW}</a><a class="in-link" data-photo-lamp="" href="#quote">No model name? Send a nameplate photo {ARROW}</a></p>
<form class="in-loss" data-in-loss="" data-spare="{HG_FROM}" novalidate=""><strong>What does a stopped line cost you?</strong>
<label><span>Loss per hour of downtime (₹)</span><input inputmode="numeric" name="rate" placeholder="e.g. 15000" type="text"/></label>
<label><span>Hours waiting for a lamp</span><input inputmode="numeric" name="hours" placeholder="e.g. 48" type="text"/></label>
<output aria-live="polite" data-loss-out="">Enter your numbers to compare with a spare lamp.</output><a class="in-link" data-loss-share="" hidden="" href="https://wa.me/" rel="noopener" target="_blank">Share with your team on WhatsApp {ARROW}</a></form></div>
<div class="in-path in-path-lamp"><form aria-label="Replacement UV lamp price" class="in-hero-price" data-in-calc="" novalidate="">
<div class="in-hp-head"><p><b>from {HG_FROM}</b> + GST · door to door · {DELIVERY}</p></div>
<label><span>Lamp type</span><select name="key"><option value="mercury-uv-lamp">Mercury (Hg)</option>
<option value="metal-halide-uv-lamp">Metal halide (Fe)</option><option value="gallium-uv-lamp">Gallium (Ga)</option></select></label>
<label><span>Arc length (mm)</span><input inputmode="numeric" max="3000" min="100" name="arc" step="50" type="number" value="500"/></label>
<label><span>Qty</span><input inputmode="numeric" min="1" name="qty" type="number" value="1"/></label>
<output aria-live="polite" class="in-calc-out"></output><button class="in-btn" type="submit">Request quote</button></form>
<a class="in-wa-line" data-calc-wa="" href="{WA}" rel="noopener" target="_blank">{WA_ICON}Ask this price on WhatsApp</a></div></div></section>
{india_strip()}
<section class="in-sec in-h12-q"><div class="container in-layout"><div class="in-col in-h12-qtxt"><span class="in-eyebrow">START A PROJECT</span><h2>Tell us your process. An engineer replies with a proposal.</h2>
<p>Material, width, line speed and what you need to cure or dry are enough to start. We test your material in our lab free of charge before you decide.</p>
<ol class="in-h12-qsteps"><li><b>Reply in 1 business day</b> with a first answer or questions</li><li><b>Free sample test</b> on your material</li><li><b>Proposal in ₹</b> with specification, lead time and terms</li></ol>{_alt}</div>{_qf}</div></section>
<section class="in-sec in-sec-alt" id="guides"><div class="container"><div class="in-head"><span class="in-eyebrow">GUIDES FROM OUR ENGINEERS</span><h2>Choose, size and look after your UV lamps.</h2></div>
<div class="in-inds">{knowledge_pages.cards(sys.modules[__name__], knowledge_pages.articles(sys.modules[__name__]))}</div>
<p class="in-note"><a href="/en/knowledge/">All guides →</a></p></div></section>
<section class="in-sec" id="faq"><div class="container"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Questions from buyers</h2></div><div class="in-faq-cols">{faq_html(FAQ_HOME[:6])}</div>
<p class="in-more"><a class="in-link" href="/en/faq/">All {len(FAQ_HOME)} questions {ARROW}</a> · <a class="in-link" href="/en/faq/#callback">Prefer to talk? Request a call back {ARROW}</a></p></div></section>'''
    return dict(path="/en/", title="UV Curing &amp; IR Drying Systems for India | LICHTZEN",
                desc="UV curing systems, UV LED modules, UV lamps and IR drying systems for Indian printing, film, PCB and coating lines. Made in South Korea since 1995. Service team in India, replacement lamps to India in 1–2 weeks, free sample test.",
                image="/assets/media/eng/led-system.webp", main=main, faq=FAQ_HOME[:6], crumbs=[("Home", "/en/")])


P_ = "/en/products/"
INDUSTRY_PAGES = [
    dict(slug="display", name="Display panels", eyebrow="DISPLAY PANELS",
         h2="Bond glass, UTG and touch panels without heat damage.",
         photo=img("/assets/optimized/b8950e0255bb.webp", "OLED and AMOLED panel UV curing system", 750, 387),
         rows=[("THE CHALLENGE", "Full cure of OCA and OCR on thin, heat-sensitive glass",
                "Ultra-thin glass and touch sensors leave little room for heat, and every panel must cure the same at your tact time."),
               ("OUR APPROACH", "Low-temperature UV LED, multi-channel optics",
                "We design the UV LED channels, optics and cooling around your panel size and tact time, then confirm the result with a sample test."),
               ("THE RESULT", "Curing below 60 °C in systems we have built",
                "Our UTG + TSP OCA/OCR line cures below 60 °C with 90% uniformity; our cell-level glass + DPM system runs a 7.5-second tact.")],
         built=[("utg-oca", "UTG + TSP OCA/OCR UV LED curing system", "12 channels · 400 × 180 mm · 500 mW/cm² or more · curing below 60 °C · 90% uniformity · CE"),
                ("glass-dpm", "Glass + DPM cell-level UV LED curing", "10–13 inch cells · 7.5 s tact · 385 nm, 3,000 mW/cm² × 4 · robot loading"),
                ("film-anneal", "Display film annealing, 32 m IR + hot-air dryer", "110–160 °C · ±3 °C uniformity · 480 kW")],
         links=[("OLED &amp; AMOLED panel UV system", "oled-amoled-uv-system"), ("Display printing UV system", "display-printing-uv"),
                ("Camera module &amp; LCD bonding UV", "camera-module-bonding"), ("Ultra-low-temperature UV system", "low-temperature-uv-system"),
                ("Area UV LED", "area-uv-led")],
         faq=[("Can you cure OCA or OCR below 60 °C?",
               "Yes. Our UTG + TSP OCA/OCR UV LED curing system cures below 60 °C with 90% uniformity over 400 × 180 mm. A sample test on your panel and resin confirms the conditions for your line."),
              ("Can you match our tact time?",
               "We size the UV LED output and channels to your tact time. Our cell-level glass + DPM curing system for 10–13 inch cells runs a 7.5-second tact with robot loading."),
              ("Can you test our panels before we order?",
               "Yes. Send panels with your adhesive and we cure them in our lab free of charge, then share the result before you decide.")],
         title="UV Curing for Display Panels: OCA/OCR, UTG Bonding | LICHTZEN",
         desc="Low-temperature UV LED curing for display panels in India: OCA/OCR bonding on UTG and touch panels below 60 °C, cell-level curing at 7.5 s tact, IR film annealing. Free sample test. LICHTZEN, Korea, since 1995.",
         image="/assets/optimized/b8950e0255bb.webp"),
    dict(slug="semiconductor", name="Semiconductor &amp; PCB packages", eyebrow="SEMICONDUCTOR &amp; PCB PACKAGES",
         h2="UV for wafers and packages, with the atmosphere under control.",
         photo=img("/assets/optimized/772994bd3cb4.webp", "Wafer tape remover UV system", 750, 386),
         rows=[("THE CHALLENGE", "Repeatable dose on wafers and package substrates",
                "Dicing tape release, solder resist and surface cleaning all need a controlled UV dose, often under nitrogen, with no contamination."),
               ("OUR APPROACH", "Lamp, chamber and conveyor designed together",
                "We build the UV source, the nitrogen chamber and the transport for your wafer size or panel, and measure UV output before shipping."),
               ("THE RESULT", "Dose held to ±200 mJ/cm² in systems we have built",
                "Our double-sided PSR curing system delivers 2,000 mJ/cm² ±200 at 3.5 m/min; our dicing tape system handles 6, 8 and 10 inch wafers under nitrogen purge.")],
         built=[("dicing-tape", "Dicing tape UV curing with nitrogen purge", "4.2 kW high-pressure mercury lamp · 6 / 8 / 10 inch wafers · 70 mW/cm²"),
                ("psr", "Non-contact double-sided PSR UV curing", "Metal halide lamps, 3 top and 3 bottom · 2,000 mJ/cm² ±200 · 3.5 m/min"),
                ("excimer", "Excimer conveyor for DFR residue removal", "172 nm, 640 W · nitrogen chamber · ozone and oxygen sensors")],
         links=[("Wafer tape remover UV system", "wafer-tape-remover"), ("Double-sided PCB UV system", "double-sided-pcb-uv"),
                ("Spot UV LED", "spot-uv-led"), ("Area UV LED", "area-uv-led"), ("Metal halide UV lamps", "metal-halide-uv-lamp")],
         faq=[("Do you supply UV curing for dicing tape?",
               "Yes. We have built a dicing tape UV curing system with nitrogen purge: a 4.2 kW high-pressure mercury lamp, 70 mW/cm², for 6, 8 and 10 inch wafers."),
              ("Can you cure both sides of a package substrate at once?",
               "Yes. Our non-contact double-sided PSR curing system uses three metal halide lamps above and three below, giving 2,000 mJ/cm² ±200 at 3.5 m/min."),
              ("Do you build excimer (172 nm) systems?",
               "Yes. We have built an excimer conveyor for DFR residue removal: 172 nm, 640 W, in a nitrogen chamber with ozone and oxygen sensors.")],
         title="UV Curing for Semiconductor &amp; PCB Packages | LICHTZEN",
         desc="UV systems for semiconductor and PCB package lines in India: dicing tape UV curing under nitrogen, double-sided PSR curing at 2,000 mJ/cm² ±200, 172 nm excimer cleaning. Free sample test. LICHTZEN, Korea.",
         image="/assets/optimized/772994bd3cb4.webp"),
    dict(slug="automotive", name="Automotive &amp; EV battery", eyebrow="AUTOMOTIVE &amp; EV BATTERY",
         h2="Dry sealants, sensors and battery modules inline, zone by zone.",
         photo=img("/assets/media/eng/ir-oven.webp", "IR drying oven built by LICHTZEN", 720, 480),
         rows=[("THE CHALLENGE", "Fast, even drying on large or shaped parts",
                "Sealants, coatings and battery modules need the right temperature everywhere on the part, inside the takt of your line."),
               ("OUR APPROACH", "IR lamps plus hot air, with zone control",
                "We combine our own MIR or NIR lamps with hot air and design the zones, conveyor or pallets around your parts."),
               ("THE RESULT", "80 °C in 5 minutes for EV battery modules",
                "Our CTP module NIR + hot-air inline oven reaches 80 °C in 5 minutes at 30 kW; our sealing dryer works at 130–160 °C.")],
         built=[("sealing", "IR + hot-air hybrid dryer for waterproof sealing", "130–160 °C · 144 kW"),
                ("bumper-sensor", "Pallet-type IR dryer for bumper sensor process", "24 kW × 4 lines · zone control"),
                ("ctp-oven", "EV battery CTP module NIR + hot-air inline oven", "80 °C in 5 minutes · 30 kW"),
                ("solid-battery", "Solid-state battery film roll-to-roll UV LED curing", "365 nm, 2,000 mW/cm² · 600 mm/s · nitrogen chamber")],
         links=[("MIR drying system", "mir-drying-systems"), ("NIR lamps", "nir-lamps"), ("MIR lamps", "mir-lamps"),
                ("Curved-surface (3D) UV system", "three-dimensional-uv"), ("UNI-CON conveyor", "conveyor")],
         faq=[("Can you dry sealants on automotive parts?",
               "Yes. We have built an IR + hot-air hybrid dryer for waterproof sealing that works at 130–160 °C (144 kW), and a pallet-type IR dryer for a bumper sensor process with four 24 kW lines and zone control."),
              ("Do you build ovens for EV battery modules?",
               "Yes. Our CTP module NIR + hot-air inline oven reaches 80 °C in 5 minutes at 30 kW."),
              ("Can you test our parts before we order?",
               "Yes. Send sample parts with your coating or sealant and we dry or cure them in our lab free of charge, then share the result before you decide.")],
         title="IR Drying &amp; UV Curing for Automotive and EV Battery Lines | LICHTZEN",
         desc="IR + hot-air drying for automotive sealing and sensor lines, NIR ovens for EV battery modules (80 °C in 5 min) and UV LED curing for battery film, for factories in India. Free sample test. LICHTZEN, Korea.",
         image="/assets/media/eng/ir-oven.webp"),
]


def industry(d):
    path = f"/en/industries/{d['slug']}/"
    tabs = "".join(f'<a class="in-tab{" is-on" if l == path else ""}" href="{l}"{" aria-current=\"page\"" if l == path else ""}>{n}</a>' for n, _, l in INDUSTRIES)
    story = "".join(f'<div class="in-story-row"><span>{k}</span><div><h3>{h}</h3><p>{p}</p></div></div>' for k, h, p in d["rows"])
    built = "".join(f'<tr><th scope="row"><a href="/en/projects/#{i}">{n}</a></th><td data-l="Key specs">{x}</td></tr>' for i, n, x in d["built"])
    links = "".join(f'<a class="in-ind" href="{P_}{k}/"><strong>{n}</strong>{ARROW}</a>' for n, k in d["links"])
    main = f'''<section class="in-story-top"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><a href="/en/industries/">Industries</a><span>{d["name"]}</span></nav>
<span class="in-eyebrow">CHOOSE YOUR PROCESS</span><h1>Every line is different. Start with yours.</h1>
<nav aria-label="Industries" class="in-tabs">{tabs}</nav></div></section>
<section class="in-sec"><div class="container in-story"><div class="in-story-img">{d["photo"]}</div><div>
<span class="in-eyebrow">{d["eyebrow"]}</span><h2>{d["h2"]}</h2>{story}
<div class="in-actions">{a("/en/?need=sample#quote", "Send a sample for testing")}{a("#built", "Systems we have built", "in-btn in-btn-line")}</div></div></div></section>
<section class="in-sec in-sec-alt" id="built"><div class="container"><div class="in-head"><span class="in-eyebrow">SYSTEMS WE HAVE BUILT</span><h2>Designed and assembled in our factory in Korea</h2></div>
<div class="in-table-wrap"><table class="in-table in-specs"><thead><tr><th scope="col">System</th><th scope="col">Key specs</th></tr></thead><tbody>{built}</tbody></table></div>
<p class="in-note">Customer names are kept confidential. Every system is built to the customer's process; your figures are confirmed by a sample test.</p></div></section>
<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">FOR THIS PROCESS</span><h2>Systems and light sources</h2></div><div class="in-inds">{links}</div></div></section>
{proof_strip()}
<section class="in-sec in-sec-alt"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Questions from engineers</h2></div>{faq_html(d["faq"])}</div></section>
<section class="in-sec"><div class="container"><div class="in-band"><div><h2>Send us your parts. We test them free of charge.</h2><p>We cure or dry your samples in our lab in Korea and reply with the result and a proposal for your line.</p></div>
<div class="in-actions">{a("/en/?need=sample#quote", "Request a free sample test")}{a(PROFILE, "Company profile (PDF)", "in-btn in-btn-line in-btn-dark")}</div></div></div></section>'''
    return dict(path=path, title=d["title"], desc=d["desc"], image=d["image"], main=main, faq=d["faq"],
                crumbs=[("Home", "/en/"), ("Industries", "/en/industries/"), (html.unescape(d["name"]), path)])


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
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><a href="/en/industries/">Industries</a><span>Label &amp; package printing</span></nav>
<span class="in-eyebrow">CHOOSE YOUR PROCESS</span><h1>Every line is different. Start with yours.</h1>
<nav aria-label="Industries" class="in-tabs">{tabs}</nav></div></section>
<section class="in-sec"><div class="container in-story"><div class="in-story-img">{PHOTO["lamps"]}</div><div>
<span class="in-eyebrow">LABEL &amp; PACKAGE PRINTING</span><h2>UV inks and varnishes that cure fully at your press speed.</h2>{story}
<div class="in-actions">{a("/en/?need=sample#quote", "Send a sample for testing")}{a("/en/products/", "See all products", "in-btn in-btn-line")}</div></div></div></section>
<section class="in-sec in-sec-alt"><div class="container"><div class="in-head"><span class="in-eyebrow">WHERE WE FIT IN YOUR LINE</span><h2>Printing line, step by step</h2></div><ol class="in-line">{line}</ol></div></section>
<section class="in-sec"><div class="container"><div class="in-head"><span class="in-eyebrow">FOR THIS PROCESS</span><h2>Systems and lamps for label presses</h2></div><div class="in-cards in-cards-3">{product_cards(picks, "/en/")}</div></div></section>
{proof_strip()}
<section class="in-sec in-sec-alt"><div class="container in-narrow"><div class="in-head"><span class="in-eyebrow">FAQ</span><h2>Label printing questions</h2></div>{faq_html(FAQ_LABEL)}</div></section>
<section class="in-sec"><div class="container"><div class="in-band"><div><h2>Send us your ink and substrate.</h2><p>We test the cure in our lab and reply with a proposal for your press.</p></div>
<div class="in-actions">{a("/en/?need=sample#quote", "Request a sample test")}{a(PROFILE, "Company profile (PDF)", "in-btn in-btn-line in-btn-dark")}</div></div></div></section>'''
    return dict(path="/en/label-printing/", title="UV Curing for Label &amp; Package Printing in India | LICHTZEN",
                desc="UV LED modules, mercury UV lamps and IR drying for label and package printing presses. Sample test on your ink and substrate, lamps made to your length. LICHTZEN, Korea, since 1995.",
                image="/assets/media/lamps/mercury-uv-lamps.webp", main=main, faq=FAQ_LABEL,
                crumbs=[("Home", "/en/"), ("Industries", "/en/industries/"), ("Label & package printing", "/en/label-printing/")])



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
{machine_box()}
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
<script defer="" src="/assets/lamp-finder.js?v=20261217c"></script>'''
    return dict(path="/en/lamp-finder/", title="UV Lamp Finder: Replacement UV Curing Lamps by Part Number | LICHTZEN",
                desc="Find a replacement UV curing lamp by the code on the lamp, the machine model or another supplier's part number. Each value shows its source. Mercury, metal halide and gallium lamps.",
                image="/assets/media/lamps/mercury-uv-lamps.webp", main=main, faq=FAQ_FINDER,
                crumbs=[("Home", "/en/"), ("UV Lamp Finder", "/en/lamp-finder/")])


# ------------------------------------------------------------------ shell
LINK_RE = r'<link href="[^"]*" (?:hreflang="[^"]*" )?rel="(?:canonical|alternate)"/>'


def seo_block(p, org, links=None):
    url = DOMAIN + p["path"]
    links = links or [f'<link href="{url}" rel="canonical"/>', f'<link href="{url}" hreflang="en" rel="alternate"/>', f'<link href="{url}" hreflang="x-default" rel="alternate"/>']
    title = html.unescape(p["title"])
    graph = [
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "name": title, "description": p["desc"], "inLanguage": "en",
         "about": {"@id": DOMAIN + "/#organization"}, "publisher": {"@id": DOMAIN + "/#organization"}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": DOMAIN + u}
                                                         for i, (n, u) in enumerate(p["crumbs"], 1)]},
    ] + ([faq_ld(p["faq"])] if p["faq"] else []) + p.get("ld", []) + ([org] if org else [])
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


def lamp_tool():
    """3D lamp designer inside the normal site layout (menu and footer), not a full-screen page (2026-12-16)."""
    main = '''<section class="in-sec in-lamp-sec"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><a href="/en/engineering/">Engineering</a><span>Lamp spec designer</span></nav>
<div class="in-lamp-head"><div><span class="in-eyebrow">ENGINEERING TOOL</span><h1>UV lamp spec designer (3D)</h1>
<p class="in-lead">Choose the lamp size, base type, overall and arc length, then download a reference drawing (SVG or DXF) to attach to your quote request.</p></div>
<div class="in-actions"><a class="in-btn" href="/en/#quote">Get a quote</a><a class="in-btn in-btn-line" href="/tools/lamp-configurator.html?lang=en" rel="noopener" target="_blank">Open full screen ↗</a></div></div>
<iframe allow="fullscreen" class="in-lamp-frame" loading="lazy" referrerpolicy="no-referrer" sandbox="allow-scripts allow-downloads allow-modals allow-top-navigation-to-custom-protocols" src="/tools/lamp-configurator.html?lang=en&amp;embed=1" title="UV lamp 3D spec designer"></iframe>
<p class="in-note">The drawing is a reference for discussion. We confirm the final dimensions, power and tube diameter with you before we make the lamp.</p></div></section>'''
    return dict(path="/en/lamp/", title="UV Lamp 3D Spec Designer | LICHTZEN",
                desc="3D UV lamp design tool: choose lamp size, base type, overall and arc length, then download a reference drawing (SVG/DXF) for a quote or sample request.",
                image="/assets/optimized/80ace7326584-main.webp", main=main, faq=[], crumbs=[("Home", "/en/"), ("Engineering", "/en/engineering/"), ("Lamp spec designer", "/en/lamp/")])


def faq_page():
    """All buyer questions (the home page shows the first 6) and the call-back form, moved off the home page (2026-12-17)."""
    main = f'''<section class="in-sec"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>FAQ</span></nav>
<span class="in-eyebrow">FAQ</span><h1>Questions from buyers in India</h1>
<p class="in-lead">Testing, lamps, power supply, customs, warranty and how we work with customers outside Korea. Not answered here? Ask us on <a href="{WA}">WhatsApp</a> or <a href="/en/#quote">send your requirement</a>.</p>
<div class="in-faq-cols">{faq_html(FAQ_HOME)}</div></div></section>
{callback()}'''
    return dict(path="/en/faq/", title="FAQ for Buyers in India: UV Lamps &amp; Systems | LICHTZEN",
                desc="Answers for Indian buyers of UV curing systems and replacement UV lamps: free sample tests, lamps for existing machines, 415 V supply, customs, Certificate of Origin, warranty and spare parts.",
                image="/assets/media/eng/led-system.webp", main=main, faq=FAQ_HOME, crumbs=[("Home", "/en/"), ("FAQ", "/en/faq/")])


def partner_page():
    main = f'''<section class="in-sec"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><a href="/en/company/">About</a><span>Become a partner</span></nav>
<span class="in-eyebrow">DEALERS AND PARTNERS</span><h1>Become our partner in India</h1>
<p class="in-lead">Sell and service UV lamps and UV / IR systems made in our factory in Korea since 1995.</p></div></section>
{partner()}'''
    return dict(path="/en/partner/", title="Become a LICHTZEN Partner in India | UV Lamps &amp; Systems",
                desc="LICHTZEN is looking for dealers and service partners in India for UV lamps and UV / IR curing and drying systems made in South Korea.",
                image="/assets/media/eng/led-system.webp", main=main, faq=[], crumbs=[("Home", "/en/"), ("Become a partner", "/en/partner/")])


def industries_hub(site):
    """One door for every industry (2026-12-16): label printing, /en/solutions/* and /en/industries/* were three separate lists."""
    def pic(link):
        f = os.path.join(site, link.strip("/"), "index.html")
        m = os.path.exists(f) and re.search(r'content="https?://[^/"]+(/[^"]+)" property="og:image"', open(f, encoding="utf-8").read())
        return m.group(1) if m else "/assets/optimized/a23e62ee0e74.webp"
    cards = "".join(f'<a class="in-ind in-ind-pic" href="{l}"><img alt="" decoding="async" height="225" loading="lazy" src="{pic(l)}" width="400"/><strong>{n}</strong><span>{u}</span>{ARROW}</a>' for n, u, l in INDUSTRIES)
    main = f'''<section class="in-sec"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>Industries</span></nav>
<span class="in-eyebrow">INDUSTRIES</span><h1>UV curing and IR drying by industry</h1>
<p class="in-lead">Pick your industry to see the processes we cure or dry, the systems we have built and the questions engineers ask us. Not listed? Send us your process and we test your samples free of charge.</p>
<div class="in-inds in-inds-pic">{cards}</div>
<p class="in-note"><a href="/en/?need=sample#quote">Send us your process →</a></p></div></section>'''
    return dict(path="/en/industries/", title="UV Curing &amp; IR Drying by Industry | LICHTZEN",
                desc="UV curing and IR drying for display panels, semiconductor and PCB packages, automotive and EV battery, label printing, film, bonding and coatings, from LICHTZEN in Korea.",
                image="/assets/optimized/a23e62ee0e74.webp", main=main, faq=[], crumbs=[("Home", "/en/"), ("Industries", "/en/industries/")])


def listings(site, extra=()):
    """Add the label printing page to the sitemap and the India pages to llms.txt (build_langs rewrites both each build)."""
    sm = os.path.join(site, "sitemap.xml")
    s = open(sm, encoding="utf-8").read()
    rows = "".join(f"<url><loc>{DOMAIN}{u}</loc></url>\n" for u in ("/en/label-printing/", "/en/lamp-finder/") + tuple(f"/en/industries/{d['slug']}/" for d in INDUSTRY_PAGES) + tuple(extra) if f"<loc>{DOMAIN}{u}</loc>" not in s)
    if rows:
        open(sm, "w", encoding="utf-8").write(s.replace("</urlset>", rows + "</urlset>"))
    lf = os.path.join(site, "llms.txt")
    t = open(lf, encoding="utf-8").read().split("\n## India pages")[0].rstrip() + "\n"
    t = "".join(l for l in t.splitlines(True) if f"]({DOMAIN}/en/):" not in l)   # build_langs listed the old /en/ home; the India entry below replaces it
    t += ("\n## India pages\n\nThe English home page is written for buyers in India: systems, spec ranges, FAQ and a quote form.\n\n"
          f"- [UV curing and IR drying systems for India]({DOMAIN}/en/): UV curing and IR drying systems and replacement UV lamps (mercury, metal halide, gallium) made in South Korea; lamp prices in rupees door to door, quote by email, reply within 1 business day.\n"
          f"- [UV curing for label and package printing]({DOMAIN}/en/label-printing/): UV LED or mercury lamp chosen after a sample test; lamps made to your length; IR drying for water-based inks.\n"
          f"- [UV Lamp Finder]({DOMAIN}/en/lamp-finder/): search a UV curing lamp by its code, equipment model or another supplier's part number; each value shows its source.\n"
          + "".join(f"- [{html.unescape(d['name'])}]({DOMAIN}/en/industries/{d['slug']}/): {html.unescape(d['desc'])}\n" for d in INDUSTRY_PAGES)
          + "\n## Guides\n\nPractical guides from our application engineers.\n\n"
          + "".join(f"- [{d['name']}]({DOMAIN}/en/knowledge/{d['slug']}/): {d['desc']}\n" for d in knowledge_pages.articles(sys.modules[__name__])))
    open(lf, "w", encoding="utf-8").write(t)


def search_page():
    main = f'''<section class="in-sec"><div class="container in-narrow">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>Search</span></nav>
<span class="in-eyebrow">SEARCH</span><h1>Search LICHTZEN</h1>
<form class="lf-search" data-site-search="" role="search"><label class="lf-label" for="ss-q">Product, lamp code, arc length, industry or question</label>
<div class="lf-row"><input autocomplete="off" autofocus="" id="ss-q" name="q" placeholder="e.g. mercury lamp, 770 mm, label printing, GST" type="search"/><button class="button dark" type="submit">Search</button></div></form>
<div aria-live="polite" class="ss-results" data-ss-results=""></div>
<p class="in-note">Can't find it? <a href="{WA}?text={quote("Hi LICHTZEN, I am looking for: ")}" rel="noopener" target="_blank">Ask us on WhatsApp</a> or <a href="/en/#quote">send a quote request</a>.</p>
</div></section>
<script defer="" src="/assets/site-search.js?v=20261217a"></script>'''
    return dict(path="/en/search/", title="Search | LICHTZEN", desc="Search LICHTZEN UV curing systems, replacement UV lamps, guides and FAQ.",
                image="/assets/media/eng/led-system.webp", main=main, faq=[], crumbs=[("Home", "/en/"), ("Search", "/en/search/")])


def main(site):
    # /en/ is written by build_langs.py; this replaces its home page and adds label printing.
    shell = open(os.path.join(site, "en", "engineering", "index.html"), encoding="utf-8").read()
    home_html = open(os.path.join(site, "en", "index.html"), encoding="utf-8").read()
    seo = re.search(r"<!--seo:start-->.*?<!--seo:end-->", home_html, flags=re.S)
    home_links = re.findall(LINK_RE, seo.group(0)) if seo else None   # keep the home page's canonical and hreflang set
    build(site, shell, home(), home_links)
    build(site, shell, label())
    build(site, shell, finder())
    for d in INDUSTRY_PAGES:
        build(site, shell, industry(d))
    import knowledge_pages
    build(site, shell, industries_hub(site))
    build(site, shell, faq_page())
    build(site, shell, partner_page())
    build(site, shell, search_page())
    lp = os.path.join(site, "en", "lamp", "index.html")
    old = re.search(r"<!--seo:start-->.*?<!--seo:end-->", open(lp, encoding="utf-8").read(), flags=re.S)
    build(site, shell, lamp_tool(), re.findall(LINK_RE, old.group(0)) if old else None)
    t = open(lp, encoding="utf-8").read()   # language picker: each language's own designer, not its home page
    open(lp, "w", encoding="utf-8").write(re.sub(r'(<a data-language-code="(\w+)" href=")[^"]*(")', lambda m: m.group(1) + ("/lamp/" if m.group(2) == "ko" else f"/{m.group(2)}/lamp/") + m.group(3), t))
    kpaths, _ = knowledge_pages.main(site, shell, sys.modules[__name__])
    listings(site, ["/en/industries/", "/en/faq/", "/en/partner/", "/en/search/"] + kpaths)
    n = quote_links(site)
    with open(os.path.join(site, "assets", "india-prices.json"), "w", encoding="utf-8") as f:
        json.dump({"hg": HG_BANDS, "mh": MH_BANDS, "delivery": DELIVERY, "valid_days": _P.get("valid_days", 30), "life": LIFE, "max_qty": _P.get("online_max_qty", 2)}, f, ensure_ascii=False)
    print(f"India pages written: /en/, /en/label-printing/, /en/lamp-finder/; quote links on {n} product pages")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
