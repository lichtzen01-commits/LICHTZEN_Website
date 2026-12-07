"""Refresh the editable page files in content/pages/ from deploy/site.

Usage: python3 scripts/cms_sync.py deploy/site
Run after any layout or text change in the build scripts (it is the last step of the local pipeline).

- New phrases and photos on a page get an entry with the current Korean text and translations.
- Entries staff have edited are kept as long as their base text is still on the page; edited entries whose
  base text is gone are moved to "orphans" (listed in the output) so nothing typed by staff is lost.
- Unedited entries follow the site: their text and translations are refreshed every run.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import cms_lib as C  # noqa: E402
from build_langs import load_dict  # noqa: E402


def collect(site, rel, common):
    s = C.soup_of(open(os.path.join(site, rel), encoding="utf-8").read())
    items, seen = [], set()
    main_el = s.find("main")
    if not common and main_el is not None and main_el.has_attr("data-cms-skip"):
        return [], ""   # the whole page is built from its own content file (news posts)
    if not common:
        t = (s.title.string or "").strip() if s.title else ""
        d = s.find("meta", attrs={"name": "description"})
        d = d.get("content", "").strip() if d else ""
        for base, w, flag in ((t, "검색 결과 제목 (구글·네이버에 보이는 제목)", "title"), (d, "검색 결과 설명 (제목 아래 2줄)", "description")):
            if base:
                seen.add(("text", base))
                items.append(("text", base, w, flag))
    for reg in C.regions(s, common):
        for kind, base, _n, _a, where in C.slots(reg):
            if (kind, base) in seen:
                continue
            seen.add((kind, base))
            items.append((kind, base, where, None))
    h1 = s.find("h1")
    title = (s.title.string or "").strip() if s.title else ""
    return items, (h1.get_text(" ", strip=True) if h1 else title)


def edited(it, snap):
    if it.get("ko", it["base"]) != it["base"]:
        return True
    tb = snap.get("tr", {}).get(it["base"], {})
    return any((it.get("tr") or {}).get(l, "") != tb.get(l, "") for l in C.LANGS)


def sync_file(name, url, label, items, D):
    path = os.path.join(C.PAGES_DIR, name + ".json")
    snap_path = os.path.join(C.BASE_DIR, name + ".json")
    old = C.load_json(path, {}) or {}
    snap = C.load_json(snap_path, {}) or {}
    prev = {(i["type"], i["base"]): i for i in old.get("items", []) + old.get("orphans", [])}
    new_items, new_tr = [], {}
    for kind, base, where, flag in items:
        tr = {l: D[l].get(base, "") for l in C.LANGS} if kind == "text" else None
        it = {"type": kind, "where": where, "base": base, "ko": base}
        if flag:
            it["seo"] = flag
        if tr is not None:
            it["tr"] = tr
            new_tr[base] = tr
        p = prev.pop((kind, base), None)
        if p and edited(p, snap):
            it["ko"] = p.get("ko", base)
            for f in ("by", "at"):   # who last changed it in the editor, and when
                if p.get(f):
                    it[f] = p[f]
            if tr is not None:
                tb = snap.get("tr", {}).get(base, {})
                it["tr"] = {l: (p["tr"].get(l, "") if p.get("tr", {}).get(l, "") != tb.get(l, "") else tr[l]) for l in C.LANGS}
        new_items.append(it)
    orphans = [p for p in prev.values() if edited(p, snap)]
    data = {"title": label, "url": url, "items": new_items}
    if orphans:
        data["orphans"] = orphans
    C.dump_json(path, data)
    C.dump_json(snap_path, {"tr": new_tr})
    return len(new_items), orphans


def main(site):
    D = {l: load_dict(site, l) for l in C.LANGS}
    pages = C.korean_pages(site)
    keep, total, lost = set(), 0, []
    for rel, url in pages:
        items, h1 = collect(site, rel, common=False)
        if not items:
            continue
        name = C.name_of(url)
        n, orph = sync_file(name, url, f"{h1[:40]}  ({url})", items, D)
        keep.add(name)
        total += n
        lost += [(url, o["base"][:40]) for o in orph]
    items, _ = collect(site, "index.html", common=True)
    have = {(k, b) for k, b, _w, _f in items}
    items += [("text", b, w, None) for b, w in C.chat_strings(site) if ("text", b) not in have]
    n, orph = sync_file(C.COMMON, "*", "★ 모든 페이지 공통: 메뉴 · 바닥글 · 상담 채팅", items, D)
    keep.add(C.COMMON)
    total += n
    lost += [("공통", o["base"][:40]) for o in orph]
    for d in (C.PAGES_DIR, C.BASE_DIR):
        for f in os.listdir(d):
            if f.endswith(".json") and f[:-5] not in keep:
                old = C.load_json(os.path.join(d, f), {})
                if d == C.PAGES_DIR and any(i.get("ko") != i.get("base") for i in old.get("items", [])):
                    print("  page gone but has edits, kept:", f)
                    continue
                os.remove(os.path.join(d, f))
    # Page list for the click-to-edit screen (/admin): which file holds which page.
    index = []
    for f in sorted(os.listdir(C.PAGES_DIR)):
        if f.endswith(".json"):
            d = C.load_json(os.path.join(C.PAGES_DIR, f), {})
            u = d.get("url", "")
            src = os.path.join(site, (u.strip("/") + "/index.html") if u.endswith("/") else u.lstrip("/"))
            if u not in ("", "*", "/") and os.path.exists(src) and 'http-equiv="refresh"' in open(src, encoding="utf-8").read(2000):
                continue   # a page that only forwards to another address: nothing to edit
            index.append({"name": f[:-5], "url": u, "title": d.get("title", "")})
    C.dump_json(os.path.join(C.ROOT, "cms", "admin", "pages.json"), index)
    print(f"cms_sync: {len(keep)} files, {total} editable items")
    for u, b in lost:
        print("  edited text no longer on page (kept under orphans):", u, b)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "deploy/site")
