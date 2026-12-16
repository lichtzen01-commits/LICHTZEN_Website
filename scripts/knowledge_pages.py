"""Knowledge centre for the India English site (/en/knowledge/): practical guides written by our application engineers.

Called from india_pages.main() (it reuses that module's page shell and helpers). Facts about LICHTZEN come from
docs/reference/company_facts.md and content/prices.json only; the rest is general UV curing practice.
AUTHOR and the dates are what to change when a named engineer reviews a guide."""
import html

AUTHOR = "LICHTZEN application engineering team"
PUBLISHED = "2026-12-16"


def _faq(ip, items):
    return ip.faq_html(items)


def articles(ip):
    hg_price = ip._P["mercury"][1]["inr"]          # the 500 mm mercury lamp price set by sales
    hg_life, mh_life = ip.LIFE["hg"], ip.LIFE["mh"]
    per_hour = round(hg_price / hg_life, 1)
    return [
        dict(slug="mercury-vs-led-uv-label-printing",
             title="Mercury lamp or UV LED for label printing? | LICHTZEN",
             name="Mercury lamp or UV LED for label printing?",
             desc="Mercury UV lamp or UV LED for a label press: spectrum, heat, inks, running cost and when each makes sense, from engineers who make both.",
             answer=("Choose UV LED when your inks are LED-curable and your films are heat-sensitive: it runs cool, switches on instantly and "
                     "saves energy. Keep mercury lamps when you run conventional UV inks and varnishes, need strong surface cure on clear coats, "
                     "or want the lowest upfront cost on an existing press. Many converters run both on one press."),
             body=f'''
<h2>How the two light sources differ</h2>
<p>A medium-pressure mercury lamp is an electric arc in a quartz tube. It gives a broad spectrum, from short-wave UV-C through UV-B and UV-A,
and a lot of infrared (heat). Photoinitiators in conventional UV inks are designed around this spectrum, which is why mercury lamps
cure almost any UV ink or varnish.</p>
<p>A UV LED module gives a narrow band, usually 365, 385, 395 or 405 nm, with very little infrared. It needs inks and varnishes made for LED
curing. In return it switches on and off instantly, puts much less heat into the substrate and uses less power.</p>
<div class="in-table-wrap"><table class="in-table"><thead><tr><th scope="col"></th><th scope="col">Mercury UV lamp</th><th scope="col">UV LED</th></tr></thead><tbody>
<tr><th scope="row">Spectrum</th><td>Broad, UV-C to UV-A, centre 365 nm</td><td>Narrow band, 365–405 nm</td></tr>
<tr><th scope="row">Heat on the web</th><td>High (infrared)</td><td>Low</td></tr>
<tr><th scope="row">Start-up</th><td>Warm-up of a few minutes; standby shutters</td><td>Instant on/off</td></tr>
<tr><th scope="row">Inks and varnishes</th><td>Conventional UV inks</td><td>LED-curable inks only</td></tr>
<tr><th scope="row">Surface cure of clear varnish</th><td>Strong (short-wave UV)</td><td>Harder; needs the right varnish and dose</td></tr>
<tr><th scope="row">Ozone</th><td>Yes, needs extraction</td><td>No</td></tr>
<tr><th scope="row">Rated life</th><td>{hg_life:,} hours for our mercury lamps</td><td>Much longer; modules last many years</td></tr>
<tr><th scope="row">Upfront cost</th><td>Low; a replacement lamp from {ip.HG_FROM}</td><td>Higher</td></tr>
</tbody></table></div>
<h2>When mercury lamps still make sense</h2>
<p>If your press already has mercury lamp housings and you print with conventional UV inks, a new lamp of the right length is the cheapest way to
restore full cure. Mercury lamps also give the short-wave UV that hardens the surface of clear varnishes and coatings, so many printers keep at
least one mercury station for the final varnish.</p>
<h2>When UV LED wins</h2>
<p>LED is the better choice on thin and heat-sensitive films such as shrink sleeves, thin PE and in-mould labels, where heat from a mercury lamp
can stretch or wrinkle the web. It also pays off on presses that stop and start often, because there is no warm-up and no standby power, and in
plants where energy cost matters. Check first that your ink supplier offers LED-curable versions of the inks and varnishes you use.</p>
<h2>Running both on one press</h2>
<p>A common route is to add LED modules for pinning or for the colour stations and keep a mercury lamp for the final varnish. Water-based inks and
coatings are a separate case: they need drying, not curing, which medium-wave (MIR) or short-wave (NIR) infrared does well.</p>
<h2>Checklist before you decide</h2>
<ul><li>Are LED-curable versions of your inks and varnishes available, and at what price?</li>
<li>What is the heat limit of your thinnest substrate?</li>
<li>Line speed and web width: these set the UV dose you need.</li>
<li>Space on the press, cooling (air or water) and your site power supply.</li>
<li>Budget: upfront cost against energy and lamp replacement over 3–5 years.</li></ul>
<h2>Test it on your own material</h2>
<p>We make both mercury and metal halide lamps and UV LED modules, so we have no reason to push one. Send us your substrate with the ink or
varnish and we cure it in our lab free of charge with both light sources, then share the result before you decide.</p>''',
             faq=[("Can I put UV LED on my existing press?", "Usually yes. LED modules can be fitted in place of a lamp housing or added as a pinning station. We check the space, cooling and power supply of your press first."),
                  ("Do LED inks cost more?", "LED-curable inks often cost more per kilogram than conventional UV inks. The energy saved and the longer source life usually balance this on presses that run many hours a day; your ink supplier can give exact figures."),
                  ("Which is better for water-based inks?", "Neither: water-based inks and coatings are dried, not cured. Medium-wave (MIR) or short-wave (NIR) infrared lamps dry them; UV is used for UV inks and varnishes.")],
             links=[("UV LED curing", "/en/products/linear-uv-led/"), ("Mercury UV lamps", "/en/products/mercury-uv-lamp/"), ("Label printing", "/en/label-printing/")]),
        dict(slug="choose-replacement-uv-lamp",
             title="How to choose a replacement UV curing lamp | LICHTZEN",
             name="How to choose a replacement UV curing lamp",
             desc="Arc length, overall length, W/cm, W/inch, kW, tube diameter and end caps: what to measure on your old UV lamp to order the right replacement.",
             answer=("Match five things to your old lamp: arc length, overall length, power (W/cm or kW), tube diameter and the end caps or leads. "
                     "Also match the lamp type (mercury, iron-doped metal halide or gallium) and your power supply's voltage and current. "
                     "A photo of the lamp and its nameplate is usually enough for us to confirm the match."),
             body='''
<h2>Arc length and overall length</h2>
<p>The arc length is the distance between the two electrodes, the part of the tube that glows. It sets the curing width and, with the power per
centimetre, the total power. The overall length is the full lamp including end caps and must fit your lamp housing. Measure both in millimetres;
our prices are set by arc length.</p>
<h2>Power: W/cm, W/inch and kW</h2>
<p>Lamp power is quoted per unit of arc length. Europe and Asia use watts per centimetre, India and the USA often use watts per inch, and many
press manuals give the total in kilowatts. They are linked by two simple rules:</p>
<ul><li>W/inch = W/cm × 2.54</li><li>kW = W/cm × arc length in cm ÷ 1,000</li></ul>
<div class="in-table-wrap"><table class="in-table"><thead><tr><th scope="col">W/cm</th><th scope="col">W/inch (approx.)</th><th scope="col">Total at 500 mm arc</th><th scope="col">Total at 1,000 mm arc</th></tr></thead><tbody>
<tr><td>80</td><td>200</td><td>4.0 kW</td><td>8.0 kW</td></tr>
<tr><td>120</td><td>300</td><td>6.0 kW</td><td>12.0 kW</td></tr>
<tr><td>160</td><td>400</td><td>8.0 kW</td><td>16.0 kW</td></tr>
<tr><td>200</td><td>500</td><td>10.0 kW</td><td>20.0 kW</td></tr>
</tbody></table></div>
<p>So a "6 kW, 20 inch" lamp is about 120 W/cm over a 500 mm arc. We make lamps from 50 to 200 W/cm, in custom lengths up to 2,500 mm. Our
price does not change with power; it depends on arc length and lamp type.</p>
<h2>The power supply decides the power</h2>
<p>A lamp must match the voltage and current of the transformer or electronic ballast that drives it. A lamp of higher power than your supply
will not reach full output, and one of lower power will run hot and age fast. If you want more UV, change the supply and the lamp together.</p>
<h2>Tube diameter and end caps</h2>
<p>The quartz tube diameter must fit the reflector and the lamp holders. End caps come in many forms: ceramic caps with screw or plug contacts,
flexible leads with ring terminals, or metal sleeves. Photograph both ends of the old lamp next to a ruler.</p>
<h2>Lamp type: mercury, metal halide or gallium</h2>
<p>Standard mercury lamps suit most inks and clear varnishes. Iron-doped metal halide lamps give more long-wave UV-A, which helps cure thick
and pigmented layers such as white inks and adhesives. Gallium-doped lamps add output near 400–420 nm for heavily pigmented inks and some
photoresists. Use the same type as before unless your ink supplier recommends a change.</p>
<h2>What to send us</h2>
<ul><li>A photo of the lamp and of the nameplate or code printed on it</li><li>Arc length and overall length in mm</li>
<li>Power (W/cm, W/inch or kW) and the supply voltage</li><li>Tube diameter and photos of both ends</li><li>The press or UV unit it runs in</li></ul>
<p>You can also search the code printed on your lamp in our Lamp Finder. If it is not listed, send the photos with your quote request and an
engineer confirms the match within 1 business day.</p>''',
             faq=[("Is arc length the same as lamp length?", "No. Arc length is the glowing part between the electrodes; overall length includes the end caps. Your housing sets the overall length, and the curing width sets the arc length."),
                  ("Can I use a higher-power lamp for faster curing?", "Only with a power supply made for it. The supply's voltage and current decide the lamp power, so change both together."),
                  ("Do you price lamps by kW?", "No. Our lamp price depends on arc length and lamp type; power does not change it. We confirm power and tube diameter with you before we make the lamp.")],
             links=[("Lamp Finder", "/en/lamp-finder/"), ("Metal halide lamps", "/en/products/metal-halide-uv-lamp/"), ("Gallium lamps", "/en/products/gallium-uv-lamp/")]),
        dict(slug="uv-lamp-life-replacement",
             title="UV lamp life: when to replace a curing lamp | LICHTZEN",
             name="UV lamp life: when to replace a curing lamp",
             desc="How long UV curing lamps last, what shortens their life, the signs of an ageing lamp and how to decide when to replace it, with cost per hour.",
             answer=(f"Our mercury lamps are rated for {hg_life:,} hours and our metal halide and gallium lamps for {mh_life:,} hours. "
                     "Replace a lamp when its measured UV output has fallen well below its new value or when cure fails at your normal speed, "
                     "not just when the hour meter reaches the rating."),
             body=f'''
<h2>Rated life is a guide, not a deadline</h2>
<p>UV output falls slowly as a lamp ages: the quartz loses transparency and the electrodes wear. Rated life is the number of hours after which
output is expected to have dropped to a level where many lines need a new lamp. How long your lamp really lasts depends on how it is run.</p>
<h2>What shortens lamp life</h2>
<ul><li><strong>Frequent switching.</strong> Every start wears the electrodes. Use the standby or shutter mode for short stops instead of switching off.</li>
<li><strong>Wrong cooling.</strong> Too little cooling overheats the quartz; too much can stop the lamp reaching full output.</li>
<li><strong>Contamination.</strong> Fingerprints, dust and ink mist burn onto hot quartz and block UV. Never touch the tube with bare hands.</li>
<li><strong>Running outside the rating.</strong> A lamp driven above or below its rated power ages faster.</li>
<li><strong>Dirty reflectors.</strong> A dull reflector loses much of the UV and makes a good lamp look old. Clean or replace reflectors when you change lamps.</li></ul>
<h2>Signs of an ageing lamp</h2>
<ul><li>Ink or varnish stays tacky, or you have to slow the press to get full cure</li>
<li>Quartz looks milky or white (devitrification), or the ends are dark</li><li>The arc flickers or the lamp is slow to strike</li></ul>
<h2>Measure, do not guess</h2>
<p>A UV radiometer or dose strip at a fixed point on the line gives a clear answer. Record the reading when a lamp is new and check it every few
weeks. A common rule of thumb is to replace the lamp when the dose has fallen by about 20–30% from its new value, or earlier if a cure test at
your normal speed fails. We measure the UV output of every system before shipping.</p>
<h2>Simple maintenance routine</h2>
<ul><li>Wear clean gloves; wipe the quartz with isopropyl alcohol and a lint-free cloth when cold</li>
<li>Clean or replace reflectors and check cooling air or water at each lamp change</li>
<li>Log lamp hours and UV readings</li><li>Keep one spare lamp of each length so a failure does not stop the line</li></ul>
<h2>Cost per hour</h2>
<p>Divide the lamp price by its rated life. A 500 mm mercury lamp at ₹{hg_price:,} with a rated life of {hg_life:,} hours costs about
₹{per_hour} per hour of operation, before GST. Our lamps carry a 1-year warranty; a defective lamp is replaced with your next order.</p>''',
             faq=[("How many hours does a UV curing lamp last?", f"Our mercury lamps are rated for {hg_life:,} hours and our metal halide and gallium lamps for {mh_life:,} hours. Real life depends on switching, cooling and cleanliness."),
                  ("Does switching the lamp off save its life?", "Not for short stops. Each start wears the electrodes, so use the standby or shutter mode for breaks and switch off only for long stops."),
                  ("Why does my new lamp cure poorly?", "Check the reflector first: a dull or dirty reflector loses much of the UV. Also check cooling and that the lamp matches your power supply.")],
             links=[("Mercury UV lamps", "/en/products/mercury-uv-lamp/"), ("Lamp Finder", "/en/lamp-finder/"), ("Request a lamp quote", "/en/?need=lamp#quote")]),
    ]


def article(ip, d):
    path = f"/en/knowledge/{d['slug']}/"
    url = ip.DOMAIN + path
    links = "".join(f'<a class="in-ind" href="{l}"><strong>{n}</strong>{ip.ARROW}</a>' for n, l in d["links"])
    main = f'''<article class="in-sec"><div class="container in-narrow in-prose">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><a href="/en/knowledge/">Knowledge</a><span>{d["name"]}</span></nav>
<span class="in-eyebrow">KNOWLEDGE</span><h1>{d["name"]}</h1>
<p class="in-byline">By the {AUTHOR} · Published <time datetime="{PUBLISHED}">{PUBLISHED}</time></p>
<div class="in-answer"><strong>Short answer</strong><p>{d["answer"]}</p></div>
{d["body"]}
<div class="in-author"><strong>About the authors</strong><p>Written by LICHTZEN's application engineers in Gunpo, South Korea. We have made UV and IR lamps,
UV LED modules and curing and drying systems since 1995 and have delivered more than 5,000 systems.</p></div>
<h2>Questions</h2>{_faq(ip, d["faq"])}
<h2>Related</h2><div class="in-inds">{links}</div>
<div class="in-actions">{ip.a("/en/?need=sample#quote", "Request a free sample test")}{ip.a("/en/knowledge/", "All guides", "in-btn in-btn-line")}</div>
</div></article>'''
    ld = [{"@type": "TechArticle", "@id": url + "#article", "headline": d["name"], "description": d["desc"], "inLanguage": "en",
           "datePublished": PUBLISHED, "dateModified": PUBLISHED, "author": {"@type": "Organization", "name": "LICHTZEN", "url": ip.DOMAIN + "/en/"},
           "publisher": {"@id": ip.DOMAIN + "/#organization"}, "mainEntityOfPage": url, "image": ip.DOMAIN + "/assets/media/eng/led-system.webp"}]
    return dict(path=path, title=d["title"], desc=d["desc"], image="/assets/media/eng/led-system.webp", main=main, faq=d["faq"], ld=ld,
                crumbs=[("Home", "/en/"), ("Knowledge", "/en/knowledge/"), (d["name"], path)])


def cards(ip, items):
    return "".join(f'<a class="in-ind in-kcard" href="/en/knowledge/{d["slug"]}/"><strong>{d["name"]}</strong><span>{html.escape(d["desc"])}</span>{ip.ARROW}</a>' for d in items)


def hub(ip, items):
    main = f'''<section class="in-sec"><div class="container">
<nav aria-label="Breadcrumb" class="in-crumb"><a href="/en/">Home</a><span>Knowledge</span></nav>
<span class="in-eyebrow">KNOWLEDGE</span><h1>Guides from our application engineers</h1>
<p class="in-lead">Practical answers on UV curing lamps, UV LED and IR drying, written by the engineers who design and make them.</p>
<div class="in-inds">{cards(ip, items)}</div></div></section>'''
    return dict(path="/en/knowledge/", title="UV curing guides from our engineers | LICHTZEN",
                desc="Practical guides on UV curing lamps, UV LED and replacement lamps: choosing, sizing and maintaining them, from LICHTZEN's application engineers.",
                image="/assets/media/eng/led-system.webp", main=main, faq=[], crumbs=[("Home", "/en/"), ("Knowledge", "/en/knowledge/")])


def main(site, shell, ip):
    items = articles(ip)
    for d in items:
        ip.build(site, shell, article(ip, d))
    ip.build(site, shell, hub(ip, items))
    return ["/en/knowledge/"] + [f"/en/knowledge/{d['slug']}/" for d in items], items
