"""Lay the staff edits from content/pages/*.json over a built copy of the site.

Usage (deploy only, never on deploy/site itself, which keeps the base text):
  python3 scripts/cms_apply.py <site> --seo-out <merged pages.json>   before seo_enhance.py
  python3 scripts/cms_apply.py <site>                                  after selection_guide.py, before build_langs.py

The second call also writes pages_<lang>.json (the translations staff typed) into the folder named by
the LTZ_CMS_I18N environment variable; scripts/i18n_dict.js merges that folder last when the variable is
set, so build_langs.py run with the same variable uses them. A Korean edit whose translation was not
updated is reported and left untranslated rather than shown with the old (now wrong) translation.
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import cms_lib as C
from bs4 import BeautifulSoup  # noqa: E402
from bs4.element import NavigableString  # noqa: E402

REPORT = []


def files():
    out = {}
    if not os.path.isdir(C.PAGES_DIR):
        return out
    for f in sorted(os.listdir(C.PAGES_DIR)):
        if f.endswith(".json"):
            name = f[:-5]
            out[name] = (C.load_json(os.path.join(C.PAGES_DIR, f), {}), C.load_json(os.path.join(C.BASE_DIR, f), {}) or {})
    return out


def changes(data):
    text, image, seo = {}, {}, {}
    for it in data.get("items", []):
        if it["type"] == "icon":
            new = (it.get("ko") or "").strip()
            if new and new != it["base"]:
                image[it["base"]] = new      # an icon replaced by an uploaded picture
            continue
        new = (it.get("ko") or "").strip() if it["type"] == "text" else (it.get("ko") or "").strip()
        if new == it["base"]:
            continue
        if it.get("seo"):
            if new:
                seo[it["seo"]] = new
                if it["seo"] == "description":
                    text[it["base"]] = new   # the same sentence shown on the page (intro) changes with it
        elif it["type"] == "text":
            text[it["base"]] = new
        elif new:
            image[it["base"]] = new
    return text, image, seo


def fit_image(site, src):
    """Uploaded photos: shrink big JPEG/PNG to a web-sized WebP next to it. Returns (src, w, h)."""
    path = os.path.join(site, src.lstrip("/"))
    if src.lower().endswith(".svg") and os.path.exists(path):
        return src, None, None
    if not os.path.exists(path):
        REPORT.append(f"사진 파일 없음: {src}")
        return src, None, None
    try:
        from PIL import Image
        im = Image.open(path)
        w, h = im.size
        if src.lower().endswith((".jpg", ".jpeg", ".png")):
            if w > 1600:
                im = im.resize((1600, round(h * 1600 / w)))
            out = re.sub(r"\.(jpe?g|png)$", ".webp", path, flags=re.I)
            im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB").save(out, "WEBP", quality=82)
            src = re.sub(r"\.(jpe?g|png)$", ".webp", src, flags=re.I)
            w, h = im.size
        return src, w, h
    except Exception as ex:  # noqa: BLE001
        REPORT.append(f"사진 처리 실패 {src}: {ex}")
        return src, None, None


def apply_regions(site, regions, text, image, done):
    changed = False
    for reg in regions:
        for kind, base, node, attr, _w in C.slots(reg):
            if kind == "text" and base in text:
                new = text[base]
                if attr:
                    node[attr] = new
                else:
                    s = str(node)
                    lead, trail = s[: len(s) - len(s.lstrip())], s[len(s.rstrip()):]
                    node.replace_with(NavigableString(lead + new + trail))
                done.add(("text", base))
                changed = True
            elif kind == "icon":
                node[C.ICON_ATTR] = base          # lets the click editor find the icon on the live page
                if base in image:
                    src = image[base]
                    if not os.path.exists(os.path.join(site, src.lstrip("/"))):
                        REPORT.append(f"아이콘 파일 없음: {src}")
                    else:
                        size = node.get("width") or "48"
                        img = BeautifulSoup(f'<img alt="" class="cms-icon" decoding="async" loading="lazy" src="{html.escape(src)}"'
                                            f' {C.ICON_ATTR}="{base}" style="width:100%;height:100%;max-width:{html.escape(str(size))}px;object-fit:contain"/>',
                                            "html.parser").img
                        node.replace_with(img)
                        done.add(("image", base))
                        changed = True
            elif kind == "image" and base in image:
                src, w, h = fit_image(site, image[base])
                node["src"] = src
                for a in ("srcset", "sizes"):
                    if a in node.attrs:
                        del node[a]
                if w and h:
                    node["width"], node["height"] = str(w), str(h)
                done.add(("image", base))
                changed = True
    return changed


def overlay(all_files):
    """Translations staff typed: {lang: {korean: translation}}; stale ones are reported."""
    out = {l: {} for l in C.LANGS}
    for name, (data, snap) in all_files.items():
        for it in data.get("items", []):
            if it["type"] != "text":
                continue
            ko = (it.get("ko") or "").strip()
            if not ko:
                continue
            base, tr, tb = it["base"], it.get("tr") or {}, snap.get("tr", {}).get(it["base"], {})
            for l in C.LANGS:
                t, b = (tr.get(l) or "").strip(), (tb.get(l) or "").strip()
                if ko != base:
                    if t and t != b:
                        out[l][ko] = t
                    elif re.search(r"[가-힣]", ko):
                        REPORT.append(f"번역 필요 [{l}] {data.get('url', name)}: {ko[:40]}")
                elif t and t != b:
                    out[l][ko] = t
    return out


def seo_out(all_files, path):
    cfg = json.load(open(os.path.join(C.ROOT, "docs", "seo", "pages.json"), encoding="utf-8"))
    for name, (data, _s) in all_files.items():
        _t, _i, seo = changes(data)
        if seo:
            entry = cfg.setdefault(data["url"], {})
            entry.update(seo)
    json.dump(cfg, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def apply_chat(site, common):
    """Edited chat-window phrases (they live in assets/chatbot.js, not in the page) are written into chatbot.js."""
    chat = {b for b, _w in C.chat_strings(site)}
    snap = (C.load_json(os.path.join(C.BASE_DIR, C.COMMON + ".json"), {}) or {}).get("tr", {})
    out = {}
    for it in common.get("items", []):
        b = it["base"]
        if it["type"] != "text" or b not in chat:
            continue
        o = {}
        ko = (it.get("ko") or "").strip()
        if ko and ko != b:
            o["ko"] = ko
        for l in C.LANGS:
            v = ((it.get("tr") or {}).get(l) or "").strip()
            if v and v != snap.get(b, {}).get(l, ""):
                o[l] = v
        if o:
            out[b] = o
    if out:
        path = os.path.join(site, C.CHAT_JS)
        js = open(path, encoding="utf-8").read()
        mark = re.compile(r"/\*LTZ-CMS-CHAT\*/.*?/\*LTZ-CMS-CHAT-END\*/", re.S)
        if mark.search(js):
            blob = json.dumps(out, ensure_ascii=False).replace("</", "<\\/")
            open(path, "w", encoding="utf-8").write(mark.sub(lambda m: "/*LTZ-CMS-CHAT*/" + blob + "/*LTZ-CMS-CHAT-END*/", js, count=1))
            print(f"cms_apply: {len(out)} chat phrases edited")
        else:
            REPORT.append("채팅 문구 자리(LTZ-CMS-CHAT)를 chatbot.js에서 찾지 못함")
    return chat


def main(site, seo_path=None):
    all_files = files()
    if seo_path:
        seo_out(all_files, seo_path)
        print("cms_apply: SEO settings written to", seo_path)
        return
    common = all_files.get(C.COMMON, ({}, {}))[0]
    ct, ci, _ = changes(common)
    pages_changed = 0
    common_done = set()
    for rel, url in C.korean_pages(site):
        name = C.name_of(url)
        data = all_files.get(name, ({}, {}))[0]
        t, i, _ = changes(data)
        path = os.path.join(site, rel)
        raw = open(path, encoding="utf-8").read()
        if not (t or i or ct or ci) and "<svg" not in raw:
            continue
        soup = C.soup_of(raw)
        done = set()
        a = apply_regions(site, C.regions(soup, False), t, i, done)
        b = apply_regions(site, C.regions(soup, True), ct, ci, common_done)
        for k in set(("text", x) for x in t) | set(("image", x) for x in i):
            if k not in done:
                REPORT.append(f"페이지에서 찾지 못함 (레이아웃 변경?) {url}: {k[1][:40]}")
        if a or b:
            pages_changed += 1
        if a or b or soup.find("svg", attrs={C.ICON_ATTR: True}):
            open(path, "w", encoding="utf-8").write(str(soup))
    chat = apply_chat(site, common)
    for k in set(("text", x) for x in ct) | set(("image", x) for x in ci):
        if k not in common_done and k[1] not in chat:
            REPORT.append(f"공통 영역에서 찾지 못함: {k[1][:40]}")
    ov = overlay(all_files)
    d = os.environ.get("LTZ_CMS_I18N")
    if d:
        os.makedirs(d, exist_ok=True)
        for l in C.LANGS:
            json.dump(ov[l], open(os.path.join(d, f"pages_{l}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    else:
        print("cms_apply: LTZ_CMS_I18N not set, editor translations not written")
    print(f"cms_apply: {pages_changed} pages edited, translations from editor: { {l: len(v) for l, v in ov.items()} }")
    if REPORT:
        print("\n".join("  " + r for r in REPORT[:200]))
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write("### 편집 내용 확인 필요\n\n" + "\n".join("- " + r for r in REPORT[:300]) + "\n")


if __name__ == "__main__":
    args = sys.argv[1:]
    seo = None
    if "--seo-out" in args:
        k = args.index("--seo-out")
        seo = args[k + 1]
        del args[k:k + 2]
    main(args[0] if args else "deploy/site", seo)
