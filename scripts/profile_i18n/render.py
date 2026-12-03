import fitz, json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from units import page_lines, KEEP

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUTDIR = sys.argv[1], sys.argv[2]
LANGS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['zh', 'ja', 'hi', 'es']
IDX = {'zh': 1, 'ja': 2, 'hi': 3, 'es': 4}
FONTS = {
    'zh': ('fonts/cjk-sc-Regular.otf', 'fonts/cjk-sc-Bold.otf'),
    'ja': ('fonts/cjk-jp-Regular.otf', 'fonts/cjk-jp-Bold.otf'),
    'hi': ('/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf', '/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf'),
    'es': ('/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf', '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf'),
}
LATIN = ('/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf', '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf')
EMOJI = re.compile(r'[\U0001F000-\U0001FFFF☀-➿️]')

def ensure_cjk():
    os.makedirs(os.path.join(HERE, 'fonts'), exist_ok=True)
    if all(os.path.exists(os.path.join(HERE, p)) for k in ('zh', 'ja') for p in FONTS[k]):
        return
    from fontTools.ttLib import TTCollection
    for w in ('Regular', 'Bold'):
        for f in TTCollection(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc').fonts:
            n = f['name'].getDebugName(1)
            if n in ('Noto Sans CJK SC', 'Noto Sans CJK JP'):
                f.save(os.path.join(HERE, 'fonts', f'cjk-{n[-2:].lower()}-{w}.otf'))


ensure_cjk()
rows = {k: [k] + v for k, v in json.load(open(os.path.join(HERE, 'tr.json'), encoding='utf-8')).items()}


def containers(page):
    out = []
    for d in page.get_drawings():
        r = d['rect']
        fill, stroke = d.get('fill'), d.get('color')
        visible = (fill is not None and min(fill) < 0.97) or (stroke is not None and (d.get('width') or 0) > 0 and d.get('stroke_opacity', 1) > 0)
        if visible and r.width > 8 and r.height > 6 and r.get_area() < page.rect.get_area() * 0.4:
            out.append(r)
    return out


def right_limit(page, r, us, obst):
    lim = page.rect.width - 8
    for o in [x['rect'] for x in us] + obst:
        if o.x0 >= r.x1 - 1 and o.y0 < r.y1 - 1 and o.y1 > r.y0 + 1:
            lim = min(lim, o.x0 - 3)
    return max(lim, r.x1 + 2)


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def build(lang):
    doc = fitz.open(SRC)
    reg, bold = [p if p.startswith('/') else os.path.join(HERE, p) for p in FONTS[lang]]
    if lang in ('zh', 'ja'):
        import subprocess
        chars = ''.join(sorted(set(''.join(r[IDX[lang]] for r in rows.values())) | set(map(chr, range(32, 127)))))
        sd = os.path.join(HERE, 'sub', lang); os.makedirs(sd, exist_ok=True)
        open(os.path.join(sd, 'chars.txt'), 'w').write(chars)
        outs = []
        for p in (reg, bold):
            o = os.path.join(sd, os.path.basename(p))
            subprocess.run(['pyftsubset', p, '--text-file=' + os.path.join(sd, 'chars.txt'), '--output-file=' + o, '--layout-features=*'], check=True)
            t = o[:-4] + '.ttf'
            subprocess.run([sys.executable, os.path.join(HERE, 'otf2ttf.py'), o, t], check=True)
            outs.append(t)
        reg, bold = outs
    arch = fitz.Archive()
    for p in (reg, bold, *LATIN):
        arch.add(os.path.dirname(p))
    css_fonts = (
        f"@font-face {{font-family: F; src: url({os.path.basename(reg)});}}"
        f"@font-face {{font-family: F; src: url({os.path.basename(bold)}); font-weight: bold;}}"
        f"@font-face {{font-family: L; src: url({os.path.basename(LATIN[0])});}}"
        f"@font-face {{font-family: L; src: url({os.path.basename(LATIN[1])}); font-weight: bold;}}"
    )
    missing = []
    scratch = fitz.open()
    for page in doc:
        us = page_lines(page)
        pix = page.get_pixmap()
        unders = [d['rect'] for d in page.get_drawings() if d['rect'].height < 2.5 and d['rect'].width > 10]
        conts = containers(page)
        obst = [fitz.Rect(i['bbox']) for i in page.get_image_info()] + [d['rect'] for d in page.get_drawings()]
        todo = []
        for u in us:
            t = u['text']
            if KEEP.match(t):
                continue
            row = rows.get(t)
            if not row:
                missing.append(t)
                continue
            tr = row[IDX[lang]]
            if tr == '=':
                if 'ltz@' not in t:
                    continue
                tr = t
            tr = EMOJI.sub('', tr.replace('ltz@', 'itl@')).strip()
            if tr == t:
                continue
            todo.append((u, tr))
            for lr in u['lines']:
                h = lr.height
                page.add_redact_annot(fitz.Rect(lr.x0, lr.y0 + h * .22, lr.x1, lr.y1 - h * .22), fill=False)
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE, graphics=fitz.PDF_REDACT_LINE_ART_NONE,
                              text=fitz.PDF_REDACT_TEXT_REMOVE)
        # cover the title-shadow images that sit on the green header bar
        bar = [d for d in page.get_drawings() if d['rect'].y0 < 1 and d['rect'].height < 80 and d['rect'].width > page.rect.width * .9 and d.get('fill')]
        if bar and any(u['rect'].y1 < bar[0]['rect'].y1 for u, _ in todo):
            for im in page.get_image_info():
                b = fitz.Rect(im['bbox'])
                if b.y1 <= bar[0]['rect'].y1 + 1 and b.x1 < page.rect.width * .82:
                    page.draw_rect(b, color=None, fill=bar[0]['fill'], overlay=True)
        for u, tr in todo:
            r = fitz.Rect(u['rect'])
            fs = u['size']
            align = 'left'
            box = fitz.Rect(r.x0 - 1, r.y0, r.x1 + 2, r.y1)
            lim = fitz.Rect(box.x0, r.y0 - fs * .45, box.x1, r.y1 + fs * .45)
            cands = [c for c in conts if c.x0 - 1 <= r.x0 and c.x1 + 1 >= r.x1 and c.y0 - 1 <= r.y0 and c.y1 + 1 >= r.y1]
            if cands:
                c = min(cands, key=lambda x: x.get_area())
                lpad, rpad = r.x0 - c.x0, c.x1 - r.x1
                if lpad > 4 and abs(lpad - rpad) < max(4, c.width * 0.12):
                    align = 'center'
                    box.x0, box.x1 = c.x0 + 2, c.x1 - 2
                else:
                    box.x1 = c.x1 - 2
                lim = fitz.Rect(box.x0, max(c.y0 + .5, r.y0 - fs * .9), box.x1, min(c.y1 - .5, r.y1 + fs * .9))
            else:
                same_x = sum(1 for o in us if o is not u and abs(o['rect'].x0 - r.x0) < 2)
                cx0 = (r.x0 + r.x1) / 2
                same_c = sum(1 for o in us if o is not u and abs((o['rect'].x0 + o['rect'].x1) / 2 - cx0) < 2.5)
                if same_c >= 2 and same_x == 0:
                    align = 'center'
                    w = max(r.width * 1.5, r.width + 30)
                    box.x0, box.x1 = max(2, cx0 - w / 2), min(page.rect.width - 2, cx0 + w / 2)
                    lim.x0, lim.x1 = box.x0, box.x1
                else:
                    box.x1 = lim.x1 = right_limit(page, r, [o for o in us if o is not u], obst)
            deco = ''
            for ul in unders:
                if r.y1 - 5 <= ul.y0 <= r.y1 + 5 and ul.x0 >= r.x0 - 6 and ul.x1 <= r.x1 + 80 and min(ul.x1, r.x1) - max(ul.x0, r.x0) > r.width * .5:
                    px = pix.pixel(int(min(max(ul.x0 + 1, 0), pix.width - 1)), int(min(ul.y1 + 2, pix.height - 1)))
                    page.draw_rect(fitz.Rect(ul.x0 - .5, ul.y0 - .8, ul.x1 + .5, ul.y1 + .8), color=None, fill=[v / 255 for v in px[:3]], overlay=True)
                    deco = ' text-decoration: underline;'
            col = '#%06x' % u['color']
            wt = 'bold' if u['bold'] else 'normal'
            css = css_fonts + (f"* {{font-family: F, L; font-size: {fs:.2f}px; color: {col}; font-weight: {wt};"
                               f" line-height: 1.2; margin: 0; padding: 0; text-align: {align};{deco}}}")
            if lang == 'hi':
                parts = re.split(r'([A-Za-z0-9][A-Za-z0-9 .,:;/+\-–~()²㎠°μ%&#Ø]*)', tr)
                body = ''.join(f'<span style="font-family: L">{esc(x)}</span>' if i % 2 else esc(x) for i, x in enumerate(parts))
            else:
                body = esc(tr)
            html = f"<p>{body}</p>"
            # measure natural height at full size
            mp = scratch.new_page(width=page.rect.width, height=2000)
            spare, _ = mp.insert_htmlbox(fitz.Rect(0, 0, box.width, 2000), html, css=css, archive=arch)
            need = 2000 - spare
            g = None
            for b in mp.get_text('dict')['blocks']:
                for l in b.get('lines', []):
                    for sp_ in l['spans']:
                        if sp_['text'].strip():
                            g = fitz.Rect(sp_['bbox']) if g is None else g | fitz.Rect(sp_['bbox'])
            scratch.delete_page(-1)
            cy = (r.y0 + r.y1) / 2
            gh = g.height if g else need
            if gh <= lim.height + 1:
                top = cy - (g.y0 + g.y1) / 2 if g else cy - need / 2
                gy0 = top + (g.y0 if g else 0)
                top += max(0, lim.y0 - gy0) - max(0, gy0 + gh - lim.y1)
                fb = fitz.Rect(box.x0, top, box.x1, top + need + 1)
            else:
                fb = fitz.Rect(box.x0, lim.y0, box.x1, lim.y1)
            rc = page.insert_htmlbox(fb, html, css=css, archive=arch, scale_low=0.3)
            if rc[0] < 0:
                print('overflow', lang, page.number, tr[:40])
            elif rc[1] < 0.7:
                print('shrunk', lang, page.number, round(rc[1], 2), tr[:40])
    out = os.path.join(OUTDIR, f'f30181a15503-{lang}.pdf')
    doc.set_metadata({**doc.metadata, 'title': {'zh': 'Lichtzen 公司简介', 'ja': 'Lichtzen 会社案内', 'hi': 'Lichtzen कंपनी प्रोफ़ाइल', 'es': 'Lichtzen – Perfil de la empresa'}[lang]})
    doc.save(out, garbage=4, deflate=True, deflate_fonts=True)
    print(lang, out, os.path.getsize(out) // 1024, 'KB', 'missing:', sorted(set(missing)))


for L in LANGS:
    build(L)
