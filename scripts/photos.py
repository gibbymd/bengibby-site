"""Find and download a free-to-use photo of each town from Wikimedia Commons.

Run by .github/workflows/town-photos.yml (on demand only).

For each town it gathers candidate photos from the town's Commons category,
a Commons search and the lead image of its Wikipedia article. It keeps only
landscape JPEG photos with a free license (public domain, CC0, CC BY or
CC BY-SA), then picks one:
  - the file named for that town in data/photo_picks.json, if there is one;
  - otherwise the best-scoring candidate.

It saves two sizes per town in assets/towns/ (hero and card thumbnail),
the credit and license for each in data/photos.json, and a review sheet of
the top candidates in data/photo_candidates.json.
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from towns import TOWNS  # noqa: E402

API = "https://commons.wikimedia.org/w/api.php"
WP_API = "https://en.wikipedia.org/w/api.php"
UA = "bengibby-site-build/1.0 (https://github.com/gibbymd/bengibby-site)"
OUT = ROOT / "assets" / "towns"
PICKS = ROOT / "data" / "photo_picks.json"
FREE = re.compile(r"^(cc0|cc[ -]by(-sa)?( \d(\.\d)?)?|public domain|pd\b|pd-)", re.I)
BAD = re.compile(r"map|seal|logo|flag|locator|diagram|chart|coat of arms|plat|sign\b|signage|interior|document|census|svg", re.I)
GOOD = re.compile(r"skyline|downtown|main street|park|mountain|view|panorama|overlook|lake|river|canyon|trail|sunset|valley|street|station|aerial|wasatch|peak|city hall|center", re.I)


def get(url, params, tries=3):
    q = url + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    for i in range(tries):
        try:
            req = urllib.request.Request(q, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print("  retry", i + 1, e)
            time.sleep(3 * (i + 1))
    return {}


def download(url, path, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            path.write_bytes(data)
            return len(data)
        except Exception as e:  # noqa: BLE001
            print("  download retry", i + 1, e)
            time.sleep(4 * (i + 1))
    return 0


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def file_info(titles):
    """imageinfo for up to 50 File: titles."""
    out = {}
    for i in range(0, len(titles), 40):
        d = get(API, {"action": "query", "titles": "|".join(titles[i:i + 40]), "prop": "imageinfo",
                      "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1800})
        for p in d.get("query", {}).get("pages", []):
            ii = (p.get("imageinfo") or [None])[0]
            if ii:
                out[p["title"]] = ii
    return out


def candidates(t):
    town = t["name"]
    place = t.get("wiki", f"{town}, Utah")
    found = {}  # title -> source label

    def add(title, src):
        if title.startswith("File:") and title not in found:
            found[title] = src

    d = get(API, {"action": "query", "list": "categorymembers", "cmtitle": f"Category:{place}",
                  "cmtype": "file", "cmlimit": 100})
    for m in d.get("query", {}).get("categorymembers", []):
        add(m["title"], "category")
    d = get(API, {"action": "query", "list": "search", "srsearch": f'"{place}" filetype:bitmap',
                  "srnamespace": 6, "srlimit": 40})
    for m in d.get("query", {}).get("search", []):
        add(m["title"], "search")
    d = get(WP_API, {"action": "query", "titles": place, "prop": "pageimages", "piprop": "name",
                     "pilicense": "free", "redirects": 1})
    for p in d.get("query", {}).get("pages", []):
        if p.get("pageimage"):
            add("File:" + p["pageimage"], "wikipedia")

    info = file_info(list(found))
    rows = []
    for title, ii in info.items():
        md = ii.get("extmetadata", {})
        lic = clean(md.get("LicenseShortName", {}).get("value"))
        w, h = ii.get("width", 0), ii.get("height", 0)
        why = []
        if ii.get("mime") != "image/jpeg":
            why.append("not a photo")
        if not FREE.match(lic or ""):
            why.append("license " + (lic or "unknown"))
        if w < 1400 or not h or w / h < 1.2:
            why.append("too small or not wide")
        desc = clean(md.get("ImageDescription", {}).get("value"))[:200]
        if BAD.search(title):
            why.append("map, sign or document")
        score = (3 if found.get(title, "search") == "wikipedia" else 0) + (2 if found.get(title, "search") == "category" else 0)
        score += 2 if GOOD.search(title + " " + desc) else 0
        score += min(w, 4000) / 2000
        if town.lower() not in (title + " " + desc).lower():
            score -= 2
        rows.append(dict(
            file=title, source=found.get(title, "search"), ok=not why, why=why, score=round(score, 2),
            width=w, height=h, license=lic, license_url=md.get("LicenseUrl", {}).get("value", ""),
            artist=clean(md.get("Artist", {}).get("value")) or "Unknown",
            credit_needed=md.get("AttributionRequired", {}).get("value", "true") != "false",
            description=desc, page=ii.get("descriptionurl", ""), thumb=ii.get("thumburl", ""),
            original=ii.get("url", "")))
    rows.sort(key=lambda r: (not r["ok"], -r["score"]))
    return rows


def main():
    picks = json.loads(PICKS.read_text()) if PICKS.exists() else {}
    OUT.mkdir(parents=True, exist_ok=True)
    photos, review = {}, {}
    for t in TOWNS:
        s = t["slug"]
        print(f"== {t['name']}")
        rows = candidates(t)
        ok = [r for r in rows if r["ok"]]
        review[s] = [{k: r[k] for k in ("file", "source", "score", "width", "height", "license", "artist",
                                          "description", "page", "thumb", "ok", "why")} for r in rows[:15]]
        choice = None
        want = picks.get(s)
        if want:
            want = want if want.startswith("File:") else "File:" + want
            choice = next((r for r in rows if r["file"] == want), None)
            if not choice:
                info = file_info([want]).get(want)
                print("  pick not among candidates; looked up directly:", bool(info))
                if info:
                    md = info.get("extmetadata", {})
                    lic = clean(md.get("LicenseShortName", {}).get("value"))
                    if FREE.match(lic or ""):
                        choice = dict(file=want, license=lic, license_url=md.get("LicenseUrl", {}).get("value", ""),
                                      artist=clean(md.get("Artist", {}).get("value")) or "Unknown",
                                      page=info.get("descriptionurl", ""), thumb=info.get("thumburl", ""),
                                      width=info.get("width"), height=info.get("height"))
                    else:
                        print("  pick skipped, license:", lic)
        if not choice and ok:
            choice = ok[0]
        if not choice:
            print("  no usable photo")
            continue
        print("  using", choice["file"], "|", choice["license"], "|", choice["artist"])
        big = OUT / f"{s}.jpg"
        small = OUT / f"{s}-card.jpg"
        n1 = download(choice["thumb"], big)
        card_url = re.sub(r"/\d+px-", "/640px-", choice["thumb"])
        n2 = download(card_url, small)
        print(f"  saved {n1} and {n2} bytes")
        if not n1:
            continue
        if not n2:
            small.write_bytes(big.read_bytes())
        photos[s] = dict(file=choice["file"], artist=choice["artist"], license=choice["license"],
                         license_url=choice["license_url"], page=choice["page"],
                         hero=f"assets/towns/{s}.jpg", card=f"assets/towns/{s}-card.jpg")
        time.sleep(1)
    (ROOT / "data" / "photos.json").write_text(json.dumps(photos, indent=1, ensure_ascii=False) + "\n")
    (ROOT / "data" / "photo_candidates.json").write_text(json.dumps(review, indent=1, ensure_ascii=False) + "\n")
    write_review(review, photos)
    print(f"photos for {len(photos)} of {len(TOWNS)} towns")


def write_review(review, photos):
    """A private sheet of candidates, to pick by eye. Not linked from the site."""
    parts = ['<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
             '<title>Town photo candidates</title><style>body{font:14px system-ui;margin:20px}'
             'figure{display:inline-block;width:330px;margin:6px;vertical-align:top}img{width:320px}'
             '.used{outline:4px solid #b89b62}.no{opacity:.45}</style>']
    for t in TOWNS:
        s = t["slug"]
        parts.append(f"<h2>{html.escape(t['name'])}</h2>")
        for i, r in enumerate(review.get(s, [])):
            cls = "used" if photos.get(s, {}).get("file") == r["file"] else ("" if r["ok"] else "no")
            th = re.sub(r"/\d+px-", "/320px-", r["thumb"])
            parts.append(f'<figure class="{cls}"><img loading="lazy" src="{html.escape(th)}"><figcaption>'
                         f'{i + 1}. {html.escape(r["file"][5:])}<br>{html.escape(r["license"])} · {r["width"]}x{r["height"]}'
                         f' · {html.escape(r["source"])}{" · " + html.escape(", ".join(r["why"])) if r["why"] else ""}'
                         f'</figcaption></figure>')
    (ROOT / "photo-review.html").write_text("\n".join(parts))


if __name__ == "__main__":
    main()
