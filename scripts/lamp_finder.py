"""UV Lamp Finder data: build the public search file, and import the lamp DB workbooks.

    python3 scripts/lamp_finder.py build [site]            -> deploy/site/assets/lamp-finder.json
    python3 scripts/lamp_finder.py import DB.xlsx SUPPLIERS.xlsx [--dry-run]
                                                           -> data/lamp-finder/imported_public.json

Scope: electrode-type industrial UV curing lamps (mercury, metal halide, gallium). Electrodeless, excimer,
amalgam, UV LED and germicidal sources are not recommended as equivalents.

The public file holds only what a person approved:
- LICHTZEN catalogue models as our own product pages publish them (code, lamp family, the family's range).
  The per-model dimension columns on those pages are not used: they need checking by engineering first.
- Rows of the lamp DB whose public column is marked approved, and only their reviewed fields.
- The source list (appendix links of the brief, and the supplier workbook once imported).

The workbooks stay outside this public repository. Customer names, order history, test memos, cost and margin
are never read into the output. Importing the same file twice gives the same output (records are keyed by
their IDs and written sorted); values that changed since the last import are listed for review.
"""
import datetime
import html
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "lamp-finder")
IMPORTED = os.environ.get("LF_IMPORTED") or os.path.join(DATA, "imported_public.json")   # LF_IMPORTED: tests only

# ------------------------------------------------------------------ identifiers
DASHES = "‐‑‒–—―−－ー_"


def key1(s):
    """Search key: full-width to ASCII, upper case, every dash, space or underscore as one hyphen.
    Suffixes, leading zeros and digits after a slash are kept (H04-L41 and H04-L428-220 stay different)."""
    s = unicodedata.normalize("NFKC", str(s)).upper().strip()
    s = re.sub("[" + DASHES + r"\s]+", "-", s)
    return re.sub(r"-{2,}", "-", s).strip("-")


def key2(s):
    """Secondary key without punctuation, for a second index only."""
    return re.sub(r"[^0-9A-Z]", "", key1(s))


# ------------------------------------------------------------------ LICHTZEN catalogue (our own pages)
CATALOGUE = [  # page key, family, dopant, range note (as the page states it), page title
    ("mercury-uv-lamp", "Hg", None, ("power_density_range", "50–200", "W/cm", "made-to-order range of the product family"), "Mercury (Hg) lamp"),
    ("metal-halide-uv-lamp", "MH", "Fe", ("power_density_range", "50–200", "W/cm", "made-to-order range of the product family"), "Metal halide (Fe) lamp"),
    ("gallium-uv-lamp", "MH", "Ga", ("peak_nm", "420", "nm", "peak wavelength stated for the product family"), "Gallium (Ga) lamp"),
]


def catalogue(site):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import india_pages as ip
    lamps, sources = [], []
    for key, fam, dop, rng, title in CATALOGUE:
        page = open(os.path.join(site, "en", "products", key, "index.html"), encoding="utf-8").read()
        page = re.sub(r'<ul class="in-mcards".*?</ul>', "", page, flags=re.S)
        src = f"ltz-{key}"
        sources.append({"id": src, "group": "lichtzen", "org": "LICHTZEN", "title": f"{title} product page",
                        "url": f"/en/products/{key}/", "country_service": "Korea"})
        for code in ip.model_names(page):
            lamps.append({
                "id": f"ltz-{key}-{key1(code).lower()}", "code": code, "issuer": "LICHTZEN", "family": fam, "dopant": dop,
                "group": "catalogue", "aliases": [],
                "specs": [{"f": rng[0], "v": rng[1], "u": rng[2], "basis": rng[3], "src": src}],
                "unconfirmed": ["arc_mm", "emit_mm", "overall_mm", "power_w"],
                "ltz": "made-to-order", "url": f"/en/products/{key}/"})
    return lamps, sources


# ------------------------------------------------------------------ workbook import
APPROVED = {"Y", "YES", "O", "TRUE", "1", "공개", "승인", "APPROVED", "PUBLIC"}
FAMILY = {"수은": "Hg", "HG": "Hg", "MERCURY": "Hg", "메탈": "MH", "메탈할라이드": "MH", "MH": "MH", "METAL HALIDE": "MH",
          "갈륨": "MH", "GALLIUM": "MH", "GA": "MH", "철": "MH", "FE": "MH"}
DOPANT = {"갈륨": "Ga", "GA": "Ga", "GALLIUM": "Ga", "철": "Fe", "FE": "Fe", "IRON": "Fe", "갈륨·인듐": "Ga-In", "GA-IN": "Ga-In", "GA–IN": "Ga-In"}
# header aliases (Korean and English); the workbook's own header row decides, and unmapped headers are reported
LAMP_COLS = {
    "id": ["램프ID", "램프 ID", "Lamp ID", "ID"], "code": ["원본 코드", "모델", "모델명", "Model", "Code", "품번"],
    "issuer": ["코드 발급사", "제조사", "브랜드", "Issuer", "Brand", "Maker"], "family": ["계열", "램프 계열", "Family", "Type"],
    "dopant": ["첨가 금속", "Dopant"], "aliases": ["별칭", "Aliases", "Alias"], "drive": ["구동 방식", "Drive"],
    "overall_mm": ["전장", "전장(mm)", "Overall length", "Overall length (mm)"], "arc_mm": ["아크 길이", "아크 길이(mm)", "Arc length", "Arc length (mm)"],
    "emit_mm": ["발광장", "발광 길이", "발광장(mm)", "Emitting length"], "shoulder_mm": ["어깨 간 길이", "Shoulder length"],
    "length_mm": ["Length", "길이"], "dia_mm": ["관경", "관경(mm)", "Tube diameter"], "power_w": ["정격 W", "정격전력", "정격 전력(W)", "Power (W)", "Power"],
    "voltage_v": ["램프 전압", "전압", "Voltage"], "current_a": ["램프 전류", "전류", "Current"],
    "wpcm_maker": ["선출력", "제조사 표기 선출력", "W/cm"], "source": ["출처ID", "출처 ID", "Source ID"],
    "public": ["공개", "공개여부", "공개 여부", "검토상태", "검토 상태", "Public", "Review"],
}
REL_COLS = {"equipment": ["장비", "장비 모델", "Equipment"], "maker": ["장비사", "장비 제조사", "Equipment maker"],
            "lamp": ["램프ID", "램프 ID", "Lamp ID"], "target": ["대상 램프ID", "대상 램프 ID", "대체 램프ID", "Target lamp ID"], "type": ["관계", "관계 유형", "Relation"], "source": ["출처ID", "출처 ID", "Source ID"],
            "public": LAMP_COLS["public"]}
SRC_COLS = {"id": ["출처ID", "출처 ID", "Source ID"], "org": ["업체", "업체명", "사이트", "Organization"], "title": ["문서명", "자료명", "Title"],
            "url": ["URL", "링크", "주소"], "country": ["국가", "Country"], "public": ["외부 공개", "공개", "Public"]}
REL_TYPES = {"장비 적용": "fits", "적용": "fits", "OEM": "oem-part", "OEM 부품번호": "oem-part", "대체": "supplier-alt",
             "공급사 대체": "supplier-alt", "리트젠 대응": "ltz-equivalent", "대응": "ltz-equivalent"}
SPEC_FIELDS = ["overall_mm", "arc_mm", "emit_mm", "shoulder_mm", "length_mm", "dia_mm", "power_w", "voltage_v", "current_a", "wpcm_maker"]
UNITS = {"overall_mm": "mm", "arc_mm": "mm", "emit_mm": "mm", "shoulder_mm": "mm", "length_mm": "mm", "dia_mm": "mm",
         "power_w": "W", "voltage_v": "V", "current_a": "A", "wpcm_maker": "W/cm"}


def _cols(header, spec, sheet, report):
    norm = lambda h: re.sub(r"\s+", "", str(h or "")).lower()
    idx = {norm(h): i for i, h in enumerate(header) if h not in (None, "")}
    out = {}
    for field, names in spec.items():
        hit = next((idx[norm(n)] for n in names if norm(n) in idx), None)
        if hit is not None:
            out[field] = hit
    used = set(out.values())
    report.append(f"[{sheet}] mapped: {sorted(out)}; not mapped: {[h for i, h in enumerate(header) if h and i not in used]}")
    return out


def _rows(ws, header_row):
    rows = list(ws.iter_rows(values_only=True))
    return rows[header_row - 1], rows[header_row:]


def _num(v):
    """A formula cell with an empty cache comes back as None: it stays unknown, never 0."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.search(r"-?\d+(?:[.,]\d+)?", str(v).replace(",", ""))
    return float(m.group(0)) if m else None


def _text(v):
    return None if v is None else str(int(v)) if isinstance(v, float) and v.is_integer() else str(v).strip()


def import_workbooks(db_path, sup_path, dry=False):
    import openpyxl
    report, review = [], []
    db = openpyxl.load_workbook(db_path, data_only=True)
    need = ["램프 마스터", "장비·호환 관계", "자료 출처", "당사 제작·시험"]
    missing = [n for n in need if n not in db.sheetnames]
    if missing:
        sys.exit(f"Sheets not found in {db_path}: {missing}. Found: {db.sheetnames}")

    head, rows = _rows(db["램프 마스터"], 1)
    c = _cols(head, LAMP_COLS, "램프 마스터", report)
    lamps = {}
    for n, r in enumerate(rows, 2):
        get = lambda f: r[c[f]] if f in c and c[f] < len(r) else None
        lid, code = _text(get("id")), _text(get("code"))
        if not lid or not code:
            continue
        if str(get("public") or "").strip().upper() not in APPROVED:
            continue
        fam_raw = str(get("family") or "").strip().upper()
        dop_raw = str(get("dopant") or "").strip().upper()
        rec = {"id": lid, "code": code, "issuer": _text(get("issuer")), "family": FAMILY.get(fam_raw, "unknown"),
               "dopant": DOPANT.get(dop_raw), "group": "reference",
               "aliases": [a.strip() for a in re.split(r"[;,\n]", _text(get("aliases")) or "") if a.strip()],
               "specs": [], "unconfirmed": []}
        src = _text(get("source"))
        for f in SPEC_FIELDS:
            raw = get(f)
            v = _num(raw)
            if v is None:
                rec["unconfirmed"].append(f)
                continue
            rec["specs"].append({"f": f, "v": raw if isinstance(raw, str) else v, "u": UNITS[f],
                                 "basis": "basis not stated" if f == "length_mm" else "as stated in the source", "src": src})
        p = next((s["v"] for s in rec["specs"] if s["f"] == "power_w"), None)
        a = next((s["v"] for s in rec["specs"] if s["f"] == "arc_mm"), None)
        p, a = _num(p), _num(a)
        if p and a and p > 0 and a > 0:   # W x 10 / mm, only from a rated W and a stated arc length
            rec["specs"].append({"f": "wpcm_calc", "v": round(p * 10 / a), "u": "W/cm", "basis": f"calculated: {p:g} W × 10 ÷ {a:g} mm arc", "src": src})
        if not src:
            review.append(f"램프 마스터 row {n} ({code}): no source ID")
        lamps[lid] = rec

    head, rows = _rows(db["장비·호환 관계"], 1)
    c = _cols(head, REL_COLS, "장비·호환 관계", report)
    equipment, relations = {}, []
    for n, r in enumerate(rows, 2):
        get = lambda f: r[c[f]] if f in c and c[f] < len(r) else None
        if str(get("public") or "").strip().upper() not in APPROVED:
            continue
        lid, eq = _text(get("lamp")), _text(get("equipment"))
        if lid not in lamps:
            review.append(f"장비·호환 관계 row {n}: lamp {lid} is not a public lamp")
            continue
        rtype = REL_TYPES.get(_text(get("type")) or "", "unknown")
        if eq:
            eid = f"eq-{key1((_text(get('maker')) or '') + '-' + eq).lower()}"
            e = equipment.setdefault(eid, {"id": eid, "code": eq, "maker": _text(get("maker")), "lamps": []})
            e["lamps"].append({"id": lid, "rel": rtype, "src": _text(get("source"))})
        else:
            tid = _text(get("target"))
            if tid not in lamps:
                review.append(f"장비·호환 관계 row {n}: target lamp {tid} is not a public lamp")
                continue
            relations.append({"a": lid, "b": tid, "type": rtype, "src": _text(get("source"))})   # direction kept; never chained

    head, rows = _rows(db["자료 출처"], 1)
    c = _cols(head, SRC_COLS, "자료 출처", report)
    sources = {}
    for r in rows:
        get = lambda f: r[c[f]] if f in c and c[f] < len(r) else None
        sid, url = _text(get("id")), _text(get("url"))
        if sid and url:
            pub = str(get("public") or "Y").strip().upper()
            sources[sid] = {"id": sid, "group": "db", "org": _text(get("org")), "title": _text(get("title")), "url": url,
                            "country_service": _text(get("country")), "public": pub in APPROVED}
    # 당사 제작·시험 is internal: only counted here, never copied
    report.append(f"[당사 제작·시험] rows: {db['당사 제작·시험'].max_row - 1} (internal, not exported)")

    sup = openpyxl.load_workbook(sup_path, data_only=True)
    for sheet, grp in (("국가별 전문 판매처", "dealer"), ("B2B 마켓·유통자료", "market")):
        if sheet not in sup.sheetnames:
            review.append(f"supplier workbook: sheet {sheet} not found")
            continue
        head, rows = _rows(sup[sheet], 3)   # headers on row 3, data from row 4
        c = _cols(head, {"country": ["국가", "Country"], "org": ["업체", "업체명", "판매처", "Company"], "url": ["URL", "링크", "주소", "Website"]}, sheet, report)
        k = 0
        for r in rows:
            get = lambda f: r[c[f]] if f in c and c[f] < len(r) else None
            url = _text(get("url"))
            if not url:
                continue
            k += 1
            sid = f"sup-{grp}-{k:03d}"
            sources[sid] = {"id": sid, "group": grp, "org": _text(get("org")), "url": url, "country_service": _text(get("country")), "public": True}
        report.append(f"[{sheet}] {k} rows with a URL")

    out = {"imported": datetime.date.today().isoformat(), "db": os.path.basename(db_path), "suppliers": os.path.basename(sup_path),
           "lamps": sorted(lamps.values(), key=lambda x: x["id"]), "equipment": sorted(equipment.values(), key=lambda x: x["id"]),
           "relations": relations, "sources": sorted(sources.values(), key=lambda x: x["id"])}
    if os.path.exists(IMPORTED):   # values that changed since the last import go back to review
        old = {x["id"]: x for x in json.load(open(IMPORTED, encoding="utf-8"))["lamps"]}
        for x in out["lamps"]:
            if x["id"] in old and old[x["id"]]["specs"] != x["specs"]:
                review.append(f"changed since last import: {x['id']} {x['code']}")
    print("\n".join(report))
    print(f"\npublic lamps: {len(lamps)}, equipment: {len(equipment)}, sources: {len(sources)}")
    print("review list:\n  " + "\n  ".join(review) if review else "review list: empty")
    if not dry:
        json.dump(out, open(IMPORTED, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("written", IMPORTED)



# Lamp manufacturers buyers can browse (2026-12-10): only companies that make UV lamps themselves, each seen in the
# sources of the brief. Equipment-only makers (coating lines, conveyors) are left out, and so are makers not yet
# confirmed to produce their own lamps (GEW, Miltec). Lamp issuers from the imported DB are added automatically.
BRANDS = [  # id, name, other spellings, what they make, evidence source IDs
    ("lichtzen", "LICHTZEN", [], "UV lamp maker", ["ltz-mercury-uv-lamp"]),
    ("ist-metz", "IST METZ", ["IST", "IST UV"], "UV system and lamp maker", ["src-017", "src-027"]),
    ("excelitas", "Excelitas", ["Excelitas Technologies", "OmniCure"], "UV lamp and spot-curing maker", ["src-029"]),
    ("heraeus", "Heraeus Noblelight", ["Heraeus", "Noblelight"], "UV and IR lamp maker", []),
    ("ushio", "Ushio", ["USHIO"], "UV lamp maker", ["src-054"]),
    ("eye-iwasaki", "EYE Graphics / Iwasaki", ["EYE", "Iwasaki", "EYE Graphics", "Iwasaki Electric"], "UV lamp and system maker", ["src-043", "src-049", "src-050"]),
    ("alpha-cure", "Alpha-Cure", ["Alphacure"], "Replacement lamp maker", ["src-015", "src-053"]),
]


# Home country of each brand (head office), shown as a flag on its tile instead of the company's logo.
# Flags: /assets/flags/*.svg from flag-icons (MIT). One flag per brand.
COUNTRY = {"lichtzen": ["kr"], "ist-metz": ["de"], "excelitas": ["us"], "heraeus": ["de"], "ushio": ["jp"], "eye-iwasaki": ["jp"], "alpha-cure": ["gb"]}
COUNTRY_NAME = {"kr": "Korea", "de": "Germany", "gb": "United Kingdom", "us": "USA", "jp": "Japan"}


def brand_list(lamps, equipment):
    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
    out = []
    for bid, name, alias, kind, src in BRANDS:
        names = {norm(name)} | {norm(a) for a in alias}
        out.append({"id": bid, "name": name, "kind": kind, "src": src, "names": sorted(names), "country": COUNTRY.get(bid, [])})
    known = set().union(*[set(b["names"]) for b in out])
    for n in sorted({x.get("issuer") for x in lamps}):
        if n and norm(n) not in known:
            out.append({"id": "b-" + norm(n), "name": n, "kind": "UV lamp maker (lamp DB)", "src": [], "names": [norm(n)], "country": []})
            known.add(norm(n))
    for b in out:
        b["lamps"] = sum(norm(x.get("issuer")) in b["names"] for x in lamps)
        b["equipment"] = sum(norm(e.get("maker")) in b["names"] for e in equipment)
    return sorted(out, key=lambda b: (b["id"] != "lichtzen", b["name"].lower()))

# ------------------------------------------------------------------ public file
def prices():
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import india_pages as ip
    return {"hg_from": ip.HG_FROM, "mh_from": ip.MH_FROM, "note": ip.PRICE_NOTE, "bands": ip.PRICE_BANDS, "delivery": ip.DELIVERY}


def build(site):
    lamps, sources = catalogue(site)
    appendix = json.load(open(os.path.join(DATA, "sources_appendix.json"), encoding="utf-8"))["sources"]
    equipment, relations, imported = [], [], None
    if os.path.exists(IMPORTED):
        imported = json.load(open(IMPORTED, encoding="utf-8"))
        lamps += imported["lamps"]
        equipment, relations = imported["equipment"], imported["relations"]
        appendix += [s for s in imported["sources"] if s.get("public")]
    seen, src = set(), []
    for s in sources + appendix:   # one entry per URL; a site listed twice is still one source
        u = s["url"].rstrip("/").lower()
        if u in seen:
            continue
        seen.add(u)
        src.append({k: s.get(k) for k in ("id", "group", "org", "title", "url", "country_service")})
    for x in lamps:
        x["k1"] = sorted({key1(x["code"])} | {key1(a) for a in x["aliases"]})
        x["k2"] = sorted({key2(x["code"])} | {key2(a) for a in x["aliases"]})
    for e in equipment:
        e["k1"], e["k2"] = [key1(e["code"])], [key2(e["code"])]
    out = {"generated": datetime.date.today().isoformat(),
           "status": "lamp DB import pending" if not imported else f"lamp DB imported {imported['imported']}",
           "counts": {"lamps": len(lamps), "catalogue": sum(x["group"] == "catalogue" for x in lamps),
                      "reference": sum(x["group"] == "reference" for x in lamps), "equipment": len(equipment), "sources": len(src)},
           "brands": brand_list(lamps, equipment), "prices": prices(),
           "lamps": lamps, "equipment": equipment, "relations": relations, "sources": src}
    path = os.path.join(site, "assets", "lamp-finder.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"lamp finder: {out['counts']} ({out['status']})")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        build(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "deploy", "site"))
    elif cmd == "import":
        if len(sys.argv) < 4:
            sys.exit("usage: lamp_finder.py import DB.xlsx SUPPLIERS.xlsx [--dry-run]")
        import_workbooks(sys.argv[2], sys.argv[3], "--dry-run" in sys.argv)
    else:
        sys.exit(__doc__)
