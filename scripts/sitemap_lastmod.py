"""Give each sitemap URL the date its content last changed, not the build date (run last in the build).

A page's content is its title, meta description and <main> text. docs/seo/lastmod.json keeps a hash and a date per URL;
when the hash changes the date becomes today. build_all.sh updates the file (commit it with the pages); the deploy
build passes --no-save. shortcut: on deploy, pages changed by staff in the CMS get the deploy date until the next
build_all.sh run records them; fine while build_all runs often.
Run: python3 scripts/sitemap_lastmod.py deploy/site [--no-save]"""
import datetime, hashlib, json, os, re, sys

ROOT, SAVE = sys.argv[1], "--no-save" not in sys.argv
SITE, DB = "https://www.lichtzen.com", "docs/seo/lastmod.json"
today = datetime.date.today().isoformat()
db = json.load(open(DB, encoding="utf-8")) if os.path.exists(DB) else {}


def digest(h):
    head = h.split("</head>", 1)[0]
    m = re.search(r"<main\b.*?</main>", h, re.S)
    body = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", "", m.group(0) if m else "", flags=re.S)
    text = re.sub(r"<[^>]+>", " ", body)
    parts = re.findall(r"<title>(.*?)</title>", head, re.S) + re.findall(r'<meta content="([^"]*)" name="description"', head) + [text]
    return hashlib.sha1(re.sub(r"\s+", " ", " ".join(parts)).strip().encode()).hexdigest()[:16]


def lastmod(url):
    p = os.path.join(ROOT, url[len(SITE) + 1:], "index.html")
    if not os.path.exists(p):
        return today
    d = digest(open(p, encoding="utf-8").read())
    if db.get(url, {}).get("hash") != d:
        db[url] = {"hash": d, "date": today}
    return db[url]["date"]


sm = os.path.join(ROOT, "sitemap.xml")
s = open(sm, encoding="utf-8").read()
s = re.sub(r"<lastmod>[^<]*</lastmod>", "", s)
s = re.sub(r"(<loc>([^<]+)</loc>)", lambda m: f"{m.group(1)}<lastmod>{lastmod(m.group(2))}</lastmod>", s)
open(sm, "w", encoding="utf-8").write(s)
if SAVE:
    json.dump(dict(sorted(db.items())), open(DB, "w", encoding="utf-8"), indent=0)
print(f"sitemap lastmod: {len(re.findall('<loc>', s))} URLs, {sum(1 for v in db.values() if v['date'] == today)} changed today")
