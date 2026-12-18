#!/usr/bin/env python3
"""Build the town pages and the Hill AFB hub from data/market.json and data/bah.json."""
import datetime as dt, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
from towns import TOWNS, ZIP_NOTES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "data", "market.json")))
BAH = json.load(open(os.path.join(ROOT, "data", "bah.json")))
_PH = os.path.join(ROOT, "data", "photos.json")
PHOTOS = {k: v for k, v in (json.load(open(_PH)) if os.path.exists(_PH) else {}).items()
          if os.path.exists(os.path.join(ROOT, v["hero"]))}
E = html.escape

INSURANCE_MO = 125      # assumed homeowners insurance per month (shown on the page)
DEFAULT_TAX = 0.55      # % of value, used only if Census has no figure for a town
VA_FEE = 2.15           # VA funding fee, first use, under 5% down (va.gov)
VA_ASSUME_FEE = 0.5     # VA funding fee on a loan assumption (va.gov)
ASSUME_YEAR = "2021"    # example year for a loan a buyer could take over
VA_FEES_URL = "https://www.va.gov/housing-assistance/home-loans/funding-fee-and-closing-costs/"
VA_ASSUME_URL = "https://www.benefits.va.gov/HOMELOANS/documents/conf/2023-lender-d3-01-assumptions.pdf"
IRS_523 = "https://www.irs.gov/publications/p523"
GATE_KEYS = ("south_gate", "west_gate", "north_gate")
MONTHS = "January February March April May June July August September October November December".split()

# Phone-width menu: the Menu button opens and closes the site links.
MENU_JS = ('<script>(function(){var b=document.querySelector("header .menu"),h=document.querySelector("header");if(!b)return;'
           'function set(o){h.classList.toggle("open",o);b.setAttribute("aria-expanded",o)}'
           'b.addEventListener("click",function(){set(b.getAttribute("aria-expanded")!=="true")});'
           'document.addEventListener("keydown",function(e){if(e.key==="Escape"&&h.classList.contains("open")){set(false);b.focus()}});'
           'document.getElementById("sitenav").addEventListener("click",function(e){if(e.target.tagName==="A")set(false)})})();</script>')

LOGO = ('<svg viewBox="0 0 586 586" aria-hidden="true"><rect width="586" height="586" fill="#fff"/><g stroke="#b39a6e" fill="none" stroke-linecap="square">'
        '<path d="M16 493H579M62 263V493M295 253H529V493M451 103V253M12 237L292 333M212 179L474 91" stroke-width="13"/>'
        '<path d="M63 181V263M217 98V493M139 253H295" stroke-width="4"/></g><text x="298" y="574" text-anchor="middle" '
        'font-family="Figtree,Arial,sans-serif" font-size="82" fill="#b39a6e" letter-spacing="4">BEN GIBBY</text></svg>')


# ---------------------------------------------------------------- helpers

def asset_ver(name):
    """Short hash of an asset file, so browsers fetch the new copy after a change."""
    import hashlib, pathlib
    path = pathlib.Path(__file__).resolve().parent.parent / "assets" / name
    return hashlib.sha1(path.read_bytes()).hexdigest()[:8]


CSS_V = asset_ver("site.css")
HILL_V = asset_ver("hill.js")
PAY_V = asset_ver("pay.js")
ASSUME_V = asset_ver("assume.js")
RENT_V = asset_ver("rentsell.js")
IDX = "https://benjamin-gibby.equity.us/fine/real/estate/newsearch/cityname/"

def money(v, short=False):
    if v is None:
        return "n/a"
    if short and v >= 1000:
        return f"${v/1000:,.0f}K"
    return f"${v:,.0f}"


def month_name(ym):
    if not ym:
        return ""
    y, m = ym[:7].split("-")
    return f"{MONTHS[int(m)-1]} {y}"


def day_name(iso):
    d = dt.date.fromisoformat(iso[:10])
    return f"{MONTHS[d.month-1]} {d.day}, {d.year}"


def pct_change(new, old):
    return None if not new or not old else 100 * (new - old) / old


def delta(p, unit="%", good_up=True, label="vs a year ago"):
    if p is None:
        return ""
    cls = "up" if (p >= 0) == good_up else "down"
    arrow = "up" if p >= 0 else "down"
    return f'<span class="{cls}">{arrow} {abs(p):.1f}{unit}</span> {label}'


def payment(price, rate, tax_pct, down_pct=0.0, fee_pct=0.0):
    """Monthly principal, interest, tax and insurance."""
    loan = price * (1 - down_pct / 100) * (1 + fee_pct / 100)
    r = rate / 100 / 12
    pi = loan * r / (1 - (1 + r) ** -360)
    return pi + price * tax_pct / 100 / 12 + INSURANCE_MO


def pi_only(loan, rate, years=30):
    r = rate / 100 / 12
    n = years * 12
    return loan * r / (1 - (1 + r) ** -n) if r else loan / n


def by_year():
    """Yearly average 30-year rates from FRED, for the assumable-loan pieces."""
    return D.get("rates", {}).get("rate30", {}).get("by_year") or {}


def page(title, desc, body, prefix, extra_head=""):
    nav = (f'<a href="{prefix}index.html#homes">Homes</a><a href="{prefix}towns/index.html">Towns</a>'
           f'<a href="{prefix}calculators.html">Calculators</a>'
           f'<a href="{prefix}hill-afb.html">Hill AFB moves</a><a href="{prefix}index.html#sell">Sell</a>'
           f'<a href="{prefix}index.html#about">About</a><a href="{prefix}index.html#contact">Contact</a>')
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="robots" content="noindex">
<meta name="description" content="{E(desc)}">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{prefix}assets/site.css?v={CSS_V}">
{extra_head}</head>
<body>
<a class="skip" href="#top">Skip to main content</a>
<header>
  <div class="wrap">
    <a class="brand" href="{prefix}index.html" aria-label="Ben Gibby, home">{LOGO}<span><b>Ben Gibby</b><small>Equity Real Estate (Select)</small></span></a>
    <button class="menu" type="button" aria-expanded="false" aria-controls="sitenav">Menu</button>
    <nav aria-label="Site" id="sitenav">{nav}</nav>
    <a class="btn tan" href="tel:+18017215170">Call (801) 721-5170</a>
  </div>
</header>
{MENU_JS}
<main id="top" tabindex="-1">
{body}
</main>
<footer>
  <div class="wrap">
    <div><b>Ben Gibby</b><br>Real estate agent<br>Equity Real Estate (Select)</div>
    <div>1424 S Legend Hills Dr, Suite 100<br>Clearfield, Utah 84015<br>(801) 721-5170</div>
    <ul class="flinks"><li><a href="https://benjamin-gibby.equity.us">Search homes</a></li><li><a href="{prefix}towns/index.html">Town guides</a></li><li><a href="{prefix}calculators.html">Calculators</a></li><li><a href="{prefix}hill-afb.html">Moving to Hill AFB</a></li></ul>
  </div>
  <div class="wrap legal">© {dt.date.today().year} Ben Gibby. Brokerage: Equity Real Estate (Select). Equal Housing Opportunity. Market figures come from the public sources listed on each page and are estimates, not appraisals.</div>
</footer>
<nav class="bar" aria-label="Quick contact">
  <a href="tel:+18017215170">Call</a><a href="sms:+18017215170">Text</a><a href="{prefix}index.html#sell">Home value</a>
</nav>
</body>
</html>
'''


def chart(series, label):
    """Inline SVG line chart of a monthly series [[YYYY-MM, value], ...]."""
    if not series or len(series) < 3:
        return ""
    w, h, pl, pr, pt, pb = 680, 230, 64, 16, 14, 30
    vals = [v for _, v in series]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.08 or hi * 0.05
    lo, hi = lo - pad, hi + pad
    n = len(series)
    X = lambda i: pl + (w - pl - pr) * i / (n - 1)
    Y = lambda v: pt + (h - pt - pb) * (1 - (v - lo) / (hi - lo))
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(series))
    area = f"{X(0):.1f},{h-pb} {pts} {X(n-1):.1f},{h-pb}"
    grid = ""
    for k in range(4):
        v = lo + (hi - lo) * (k + 0.5) / 4
        grid += f'<line class="gl" x1="{pl}" x2="{w-pr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/><text x="{pl-8}" y="{Y(v)+4:.1f}" text-anchor="end">{money(v, True)}</text>'
    years = ""
    seen = set()
    for i, (ym, _) in enumerate(series):
        y = ym[:4]
        if ym[5:7] == "01" and y not in seen and 0 < i < n - 1:
            seen.add(y)
            years += f'<text x="{X(i):.1f}" y="{h-8}" text-anchor="middle">{y}</text>'
    (m0, v0), (m1, v1) = series[0], series[-1]
    lo_m, lo_v = min(series, key=lambda x: x[1])
    hi_m, hi_v = max(series, key=lambda x: x[1])
    pct = (v1 - v0) / v0 * 100 if v0 else 0
    summary = (f'In {month_name(m0)} it was {money(v0)}, and in {month_name(m1)} it was {money(v1)}, '
               f'{"up" if pct >= 0 else "down"} {abs(pct):.0f}%. The low was {money(lo_v)} in {month_name(lo_m)} '
               f'and the high was {money(hi_v)} in {month_name(hi_m)}.')
    return (f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{E(label)}">{grid}'
            f'<polygon class="ar" points="{area}"/><polyline class="ln" points="{pts}"/>{years}</svg>'
            f'<p class="note csum">{E(summary)}</p>')


# ---------------------------------------------------------------- mini map
_UM = os.path.join(ROOT, "data", "utah_map.json")
UMAP = json.load(open(_UM)) if os.path.exists(_UM) else None
HILL = (41.124, -111.973)   # middle of the base, for the map marker only
SLC = (40.7608, -111.8910)


def mini_map(t):
    """Two-panel inline SVG: all of Utah with a box around the area, and a close-up with the town marked."""
    if not UMAP:
        return ""
    import math
    W, H, gap = 600, 290, 24
    # left panel: Utah
    u = dict(x0=-114.25, x1=-108.85, y0=36.8, y1=42.2)
    kx = math.cos(math.radians(39.5))
    uh = H - 20
    uw = uh * (u["x1"] - u["x0"]) * kx / (u["y1"] - u["y0"])
    UX = lambda lon: 10 + (lon - u["x0"]) / (u["x1"] - u["x0"]) * uw
    UY = lambda lat: 10 + (u["y1"] - lat) / (u["y1"] - u["y0"]) * uh
    # right panel: close-up of Davis, Weber and Morgan counties
    z = dict(x0=-112.22, x1=-111.72, y0=40.94, y1=41.27)
    kz = math.cos(math.radians(41.1))
    zx0 = 10 + uw + gap
    zw = W - zx0 - 10
    zh = zw * (z["y1"] - z["y0"]) / ((z["x1"] - z["x0"]) * kz)
    zy0 = 10 + (uh - zh) / 2
    ZX = lambda lon: zx0 + (lon - z["x0"]) / (z["x1"] - z["x0"]) * zw
    ZY = lambda lat: zy0 + (z["y1"] - lat) / (z["y1"] - z["y0"]) * zh

    def path(rings, X, Y):
        return "".join("M" + "L".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in r) + "Z" for r in rings)

    lakes = UMAP["lakes"].values()
    left = (f'<path class="st" d="{path([UMAP["utah"]], UX, UY)}"/>' +
            "".join(f'<path class="lk" d="{path(r, UX, UY)}"/>' for r in lakes))
    bx0, by0, bx1, by1 = UX(z["x0"]), UY(z["y1"]), UX(z["x1"]), UY(z["y0"])
    left += (f'<circle class="ref" cx="{UX(SLC[1]):.1f}" cy="{UY(SLC[0]):.1f}" r="3"/>'
             f'<text x="{UX(SLC[1]) + 7:.1f}" y="{UY(SLC[0]) + 4:.1f}">Salt Lake City</text>'
             f'<rect class="box" x="{bx0:.1f}" y="{by0:.1f}" width="{bx1 - bx0:.1f}" height="{by1 - by0:.1f}"/>'
             f'<text class="cap" x="{10 + uw / 2:.1f}" y="{UY(37.25):.1f}" text-anchor="middle">UTAH</text>')
    # lines from the box to the close-up
    links = (f'<line class="lnk" x1="{bx1:.1f}" y1="{by0:.1f}" x2="{zx0:.1f}" y2="{zy0:.1f}"/>'
             f'<line class="lnk" x1="{bx1:.1f}" y1="{by1:.1f}" x2="{zx0:.1f}" y2="{zy0 + zh:.1f}"/>')
    right = (f'<clipPath id="zc"><rect x="{zx0:.1f}" y="{zy0:.1f}" width="{zw:.1f}" height="{zh:.1f}"/></clipPath>'
             f'<rect class="land" x="{zx0:.1f}" y="{zy0:.1f}" width="{zw:.1f}" height="{zh:.1f}"/>'
             f'<g clip-path="url(#zc)">' + "".join(f'<path class="lk" d="{path(r, ZX, ZY)}"/>' for r in lakes) +
             f'<text class="wl" x="{ZX(-112.205):.1f}" y="{ZY(40.975):.1f}">Great Salt Lake</text></g>'
             f'<rect class="frame" x="{zx0:.1f}" y="{zy0:.1f}" width="{zw:.1f}" height="{zh:.1f}"/>')
    for o in TOWNS:
        if o["slug"] != t["slug"]:
            right += (f'<a href="{o["slug"]}.html" aria-label="{E(o["name"])}"><title>{E(o["name"])}</title>'
                      f'<circle class="ot" cx="{ZX(o["lon"]):.1f}" cy="{ZY(o["lat"]):.1f}" r="4"/></a>')
    hx, hy = ZX(HILL[1]), ZY(HILL[0])
    right += (f'<rect class="afb" x="{hx - 5:.1f}" y="{hy - 5:.1f}" width="10" height="10" rx="2"/>'
              f'<text x="{hx:.1f}" y="{hy + 20:.1f}" text-anchor="middle">Hill AFB</text>')
    if t["slug"] != "ogden":
        ox, oy = ZX(-111.9738), ZY(41.2230)
        right += f'<text x="{ox + 7:.1f}" y="{oy - 6:.1f}">Ogden</text>'
    tx, ty = ZX(t["lon"]), ZY(t["lat"])
    anchor, dx = ("end", -11) if tx > zx0 + zw * 0.72 else ("start", 11)
    right += (f'<circle class="me" cx="{tx:.1f}" cy="{ty:.1f}" r="7"/>'
              f'<text class="mel" x="{tx + dx:.1f}" y="{ty + 5:.1f}" text-anchor="{anchor}">{E(t["name"])}</text>')
    label = f'Map: where {t["name"]} is in Utah, with Hill AFB and nearby towns'
    return (f'<svg class="umap" viewBox="0 0 {W} {H}" role="group" aria-label="{E(label)}">'
            f'<g aria-hidden="true">{left}{links}</g>{right}</svg>')


def src_list(t=None, photos_note=False):
    st = D.get("status", {})
    items = []
    z = D.get("zillow", {}).get(t["slug"]) if t else None
    if (t is None and D.get("zillow")) or z:
        mo = z["month"] if z else next(iter(D["zillow"].values()))["month"]
        items.append(f'Typical home values: <a href="https://www.zillow.com/research/data/">Zillow Home Value Index</a>, city level, {month_name(mo)}.')
    if D.get("realtor"):
        mo = next(iter(D["realtor"].values()))["month"]
        items.append(f'Listings, prices and days on market: <a href="https://www.realtor.com/research/data/">Realtor.com residential listings data</a>, by ZIP code, {month_name(mo)}.')
    if D.get("rates"):
        items.append(f'Mortgage rates: Freddie Mac weekly average via <a href="https://fred.stlouisfed.org/series/MORTGAGE30US">FRED</a>, week of {day_name(D["rates"]["rate30"]["date"])}. Your rate will differ.')
    if D.get("census"):
        c = next(iter(D["census"].values()))
        items.append(f'People, income, taxes and commutes: <a href="https://data.census.gov/">U.S. Census Bureau</a> American Community Survey 5-year estimates, {c["period"]}.')
    if D.get("drive"):
        items.append('Drive times: <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>, routed with OSRM, without traffic.')
        if t: items.append('Map: lake outlines from <a href="https://www.naturalearthdata.com/">Natural Earth</a> (public domain).')
    items.append('Schools: <a href="https://reportcard.schools.utah.gov/">Utah School Report Card</a> from the Utah State Board of Education.')
    if t and t["slug"] in PHOTOS:
        items.append(photo_credit(PHOTOS[t["slug"]], "Top photo") + ".")
    elif photos_note and PHOTOS:
        items.append("Town photos: Wikimedia Commons, used under each photographer's free license. Credits are on each town's page.")
    when = day_name(D["updated"]) if D.get("updated") else ""
    return ('<ul class="sources">' + "".join(f"<li>{i}</li>" for i in items) +
            f'<li>This page checks these sources every Friday, and mortgage rates every morning. Last updated {when}.</li></ul>')


def town_summary(t):
    """Numbers used on the town index and the Hill AFB hub."""
    s = t["slug"]
    z = D.get("zillow", {}).get(s)
    c = D.get("census", {}).get(s, {})
    r = [D.get("realtor", {}).get(zp) for zp in t["zips"]]
    r = [x for x in r if x]
    dr = D.get("drive", {}).get(s, {})
    gates = [(k, dr[k]) for k in GATE_KEYS if k in dr]
    near = min(gates, key=lambda g: g[1]["minutes"]) if gates else None
    value = z["latest"] if z else None
    yr = pct_change(z["series"][-1][1], z["series"][-13][1]) if z and len(z["series"]) > 13 else None
    dom = [x["median_days_on_market"] for x in r if x.get("median_days_on_market")]
    lp = [x["median_listing_price"] for x in r if x.get("median_listing_price")]
    return dict(slug=s, name=t["name"], county=t["county"], value=value, value_yr=yr,
                list_price=round(sum(lp) / len(lp)) if lp else None,
                dom=round(sum(dom) / len(dom)) if dom else None,
                active=sum(x.get("active_listing_count") or 0 for x in r) if r else None,
                tax_rate=c.get("tax_rate") or DEFAULT_TAX, income=c.get("median_income"),
                gate=near[1]["name"].replace("Hill AFB ", "") if near else None,
                gate_min=near[1]["minutes"] if near else None, gate_mi=near[1]["miles"] if near else None,
                commute=c.get("commute_min"), veteran_pct=c.get("veteran_pct"),
                drive={k: v for k, v in dr.items()})


def photo_ver(path):
    import hashlib
    return hashlib.sha1(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:8]


def photo_credit(ph, link_text="Photo"):
    """Credit line with author, license and source, as the license asks."""
    lic = E(ph["license"])
    if ph.get("license_url"):
        lic = f'<a href="{E(ph["license_url"])}">{lic}</a>'
    cap = f'{E(ph["caption"])}. ' if ph.get("caption") else ""
    return (f'{cap}<a href="{E(ph["page"])}">{link_text}</a>: {E(ph["artist"])}, {lic}, via Wikimedia Commons')


# ---------------------------------------------------------------- town page
def town_page(t, others):
    s = t["slug"]
    S = town_summary(t)
    z = D.get("zillow", {}).get(s)
    c = D.get("census", {}).get(s)
    rate = D.get("rates", {}).get("rate30", {}).get("value")
    name = t["name"]
    body = []

    lead = []
    if z:
        lead.append(f"The typical home in {name} is worth about {money(z['latest'])}"
                    + (f", {'up' if S['value_yr'] >= 0 else 'down'} {abs(S['value_yr']):.1f}% from a year earlier" if S['value_yr'] is not None else "")
                    + f" (Zillow, {month_name(z['month'])}{', ZIP ' + z['zip'] + ', ' + ZIP_NOTES.get(z['zip'], '') if z.get('zip') else ''}).")
    if S["dom"]:
        lead.append(f"Homes listed for sale in the area sat a median of {S['dom']} days.")
    if S["gate_min"] is not None:
        lead.append(f"The drive to Hill AFB's {S['gate']} takes about {S['gate_min']} minutes without traffic.")
    ph = PHOTOS.get(s)
    hero_attr = (f' class="page-hero photo" style="--img:url(\'../{ph["hero"]}?v={photo_ver(ph["hero"])}\')"' if ph
                 else ' class="page-hero"')
    credit = f'<p class="credit">{photo_credit(ph)}</p>' if ph else ""
    body.append(f'''<section{hero_attr}><div class="wrap">
<div class="crumbs"><a href="../index.html">Home</a> / <a href="index.html">Towns</a> / {E(name)}</div>
<h1>Living in {E(name)}, Utah</h1>
<p>{E(" ".join(lead)) if lead else E(name + ", " + t["county"] + ". Market figures are on their way.")}</p>
<p style="display:flex;gap:12px;flex-wrap:wrap;margin-top:18px"><a class="btn tan" href="{IDX}{name.replace(' ', '+')}">See {E(name)} homes for sale</a><a class="btn line" href="../index.html#contact">Ask Ben about {E(name)}</a></p>
</div>{credit}</section>''')

    # where it is (beside the numbers, right under the photo) and getting around
    dr = S["drive"]
    trips = [(v["name"], v["minutes"], v["miles"]) for k, v in dr.items() if not (s == "ogden" and k == "ogden")]
    order = {"Hill AFB South Gate": 0, "Hill AFB West Gate": 1, "Hill AFB North Gate": 2}
    trips.sort(key=lambda x: (order.get(x[0], 9), x[1]))
    around = ""
    if trips:
        around = ('<h2>Getting around</h2><p class="note">Driving time without traffic, from the center of town.</p><div class="kv">' +
                  "".join(f"<div><span>{E(n)}</span><b>{m} min, {mi} mi</b></div>" for n, m, mi in trips) + "</div>")
    osm = f'https://www.openstreetmap.org/?mlat={t["lat"]}&amp;mlon={t["lon"]}#map=13/{t["lat"]}/{t["lon"]}'
    where = (f'<h2>Where {E(name)} is</h2>{mini_map(t)}'
             f'<p class="note">The other dots are the other towns on this site; tap one to open it. <a href="{osm}">Open {E(name)} in OpenStreetMap</a> for a street map.</p>')

    # key numbers
    cards = []
    if z:
        cards.append(("Typical home value", money(z["latest"]), delta(S["value_yr"]), f"Zillow, {month_name(z['month'])}" + (f", ZIP {z['zip']}" if z.get("zip") else "")))
        if len(z["series"]) > 61:
            p5 = pct_change(z["series"][-1][1], z["series"][-61][1])
            cards.append(("Change over 5 years", f"{p5:+.0f}%", "", "Zillow Home Value Index"))
    if S["list_price"]:
        cards.append(("Median list price", money(S["list_price"]), "", "Realtor.com, ZIP " + ", ".join(t["zips"])))
    if S["dom"]:
        cards.append(("Median days on market", f"{S['dom']} days", "", "Homes listed for sale"))
    price = (z or {}).get("latest") or S["list_price"]
    tax = S["tax_rate"]
    if price and rate:
        cards.append(("Monthly cost, 20% down", money(payment(price, rate, tax, 20)), f"at {rate:.2f}% for 30 years", "Includes tax and insurance"))
        cards.append(("Monthly cost, VA loan, $0 down", money(payment(price, rate, tax, 0, VA_FEE)), f"funding fee of {VA_FEE}% added to the loan", "Includes tax and insurance"))
    if cards:
        body.append('<section class="band"><div class="wrap split where"><div><h2>The numbers right now</h2><div class="stats">' +
                    "".join(f'<div class="stat"><div class="l">{E(a)}</div><div class="k">{E(b)}</div><div class="d">{d}</div><div class="d">{E(e)}</div></div>' for a, b, d, e in cards) +
                    f'</div><p class="note" style="margin-top:14px">Monthly costs use the typical home value, the Census property tax rate for {E(name)} ({tax:.2f}% of value a year) and an assumed {money(INSURANCE_MO)} a month for insurance. They are estimates to compare towns, not a loan quote.</p></div><div>' + where + '</div></div></section>')
    else:
        body.append(f'<section class="band"><div class="wrap narrow">{where}</div></section>')
    if price and rate:
        body.append(pay_section(t, price, rate, tax, more=more_calcs_link(s, name, "../")))
        box = assume_box(t, price, rate)
        if box:
            body.append(box)
    if z:
        body.append(f'<section class="band alt"><div class="wrap"><h2>Home values over 10 years</h2><p class="note">Typical value of a mid-priced home in {E(name)}, each month.</p>{chart(z["series"], "Typical home value in " + name + " over 10 years")}</div></section>')

    # listings by ZIP
    rows = ""
    for zp in t["zips"]:
        r = D.get("realtor", {}).get(zp)
        if not r:
            continue
        lp_yy = r.get("median_listing_price_yy")
        rows += (f'<tr><td>{zp} <span class="note">{E(ZIP_NOTES.get(zp, ""))}</span></td>'
                 f'<td class="n">{money(r.get("median_listing_price"))}</td>'
                 f'<td class="n">{"" if lp_yy is None else f"{lp_yy*100:+.1f}%"}</td>'
                 f'<td class="n">{int(r["active_listing_count"]) if r.get("active_listing_count") is not None else "n/a"}</td>'
                 f'<td class="n">{int(r["median_days_on_market"]) if r.get("median_days_on_market") is not None else "n/a"}</td>'
                 f'<td class="n">{"" if r.get("price_reduced_share") is None else "%.0f%%" % (r["price_reduced_share"] * 100)}</td>'
                 f'<td class="n">{money(r.get("median_listing_price_per_square_foot"))}</td></tr>')
    if rows:
        mo = month_name(next(iter(D["realtor"].values()))["month"])
        body.append(f'''<section class="band"><div class="wrap"><h2>Homes for sale, by ZIP code</h2>
<p class="note">Realtor.com, {mo}. Listing data is reported by ZIP code, and some ZIP codes cover more than one town.</p>
<div class="tblwrap" role="region" tabindex="0" aria-label="Homes for sale by ZIP code in {E(name)}, scrolls sideways"><table class="data"><thead><tr><th>ZIP code</th><th class="n">Median list price</th><th class="n">vs a year ago</th><th class="n">For sale</th><th class="n">Median days listed</th><th class="n">With a price cut</th><th class="n">Price per sq ft</th></tr></thead><tbody>{rows}</tbody></table></div></div></section>''')

    # people and place
    if c:
        kv = [("Population", f"{c['population']:,.0f}" if c.get("population") else None),
              ("Median household income", money(c.get("median_income")) if c.get("median_income") else None),
              ("Median age", f"{c['median_age']:.1f}" if c.get("median_age") else None),
              ("Homes lived in by their owners", f"{c['owner_pct']}%" if c.get("owner_pct") is not None else None),
              ("Households with children", f"{c['kids_pct']}%" if c.get("kids_pct") is not None else None),
              ("Adults who are veterans", f"{c['veteran_pct']}%" if c.get("veteran_pct") is not None else None),
              ("Adults with a college degree", f"{c['degree_pct']}%" if c.get("degree_pct") is not None else None),
              ("Typical year homes were built", f"{c['median_year_built']:.0f}" if c.get("median_year_built") else None),
              ("Median rent", money(c.get("median_rent")) + " a month" if c.get("median_rent") else None),
              ("Average commute to work", f"{c['commute_min']} minutes" if c.get("commute_min") else None),
              ("Median property tax paid", money(c.get("median_tax")) + " a year" if c.get("median_tax") else None),
              ("Property tax as share of value", f"{c['tax_rate']:.2f}%" if c.get("tax_rate") else None)]
        kv = [x for x in kv if x[1]]
        body.append(f'<section class="band alt"><div class="wrap"><h2>Who lives in {E(name)}</h2><p class="note">U.S. Census Bureau, American Community Survey, {c["period"]} average.</p><div class="kv">' +
                    "".join(f"<div><span>{E(a)}</span><b>{E(b)}</b></div>" for a, b in kv) + "</div></div></section>")

    body.append(f'''<section class="band"><div class="wrap split"><div>{around}</div>
<div id="schools"><h2>Schools</h2><p>{E(name)} is served by <b>{E(t["district"])}</b>. Each school's ratings, test results and enrollment are on the <a href="https://reportcard.schools.utah.gov/">Utah School Report Card</a>.</p>
{school_finder(t)}
<div class="ph"><b>Ben's notes on {E(name)} <small class="phl">placeholder</small></b>Which neighborhoods Ben's buyers ask about most, what is being built, and what to know about traffic and schools in {E(name)}.</div></div></div></section>''')

    body.append(f'''<section class="band alt"><div class="wrap"><h2>Compare other towns</h2>
<div class="townlinks">{"".join(f'<a href="{o["slug"]}.html">{E(o["name"])}</a>' for o in others if o["slug"] != s)}<a href="index.html">All towns side by side</a><a href="../hill-afb.html">Moving to Hill AFB</a></div>
<h3 style="margin-top:32px">Where these numbers come from</h3>{src_list(t)}</div></section>''')

    n = 0
    for i, part in enumerate(body):
        if part.startswith('<section class="band'):
            body[i] = re.sub(r'^<section class="band( alt)?', '<section class="band' + (' alt' if n % 2 else ''), part)
            n += 1
    desc = f"{name}, Utah home values, homes for sale, days on market, property taxes, commutes to Hill AFB and schools, refreshed every week."
    return page(f"Living in {name}, Utah: home prices, taxes and commutes | Ben Gibby", desc, "\n".join(body), "../")


def pay_section(t, price, rate, tax, heading=None, intro=None, taxnote=None, prefix="../", more=None, search=None):
    name = t["name"]
    r15 = D.get("rates", {}).get("rate15", {}).get("value") or rate
    rdate = D["rates"]["rate30"]["date"]
    payload = dict(town=name, price=round(price), rate30=rate, rate15=r15, rate_date=day_name(rdate),
                   tax=round(tax, 2), insurance=INSURANCE_MO, va_fee=VA_FEE, search=search or IDX + name.replace(" ", "+"))
    return f'''<section class="band" id="payment"><div class="wrap">
<h2>{E(heading or "Estimate your payment in " + name)}</h2>
<p class="note">{E(intro or "Starts with the typical " + name + " home and this week's average rate. Change anything, or work backward from the payment you want.")}</p>
<div class="calc">
<form id="payform" onsubmit="return false">
  <div class="row2 seg" role="radiogroup" aria-label="What do you know">
    <label class="chk"><input type="radio" name="p_mode" id="p_mode_price" checked> I know the price</label>
    <label class="chk"><input type="radio" name="p_mode" id="p_mode_budget"> I know my monthly budget</label>
  </div>
  <label id="p_pricewrap">Home price<input id="p_price" type="number" inputmode="numeric" min="0" step="5000"></label>
  <label id="p_budgetwrap" hidden>Monthly payment you want, all in<input id="p_budget" type="number" inputmode="numeric" min="0" step="50" value="2500"></label>
  <div class="row2">
    <label>Loan type<select id="p_type"><option value="conv">Conventional</option><option value="fha">FHA</option><option value="va">VA</option></select></label>
    <label>Down payment (%)<input id="p_down" type="number" inputmode="decimal" min="0" max="100" step="0.5" value="10"></label>
  </div>
  <div class="row2">
    <label>Loan length<select id="p_term"><option value="30">30 years</option><option value="15">15 years</option></select></label>
    <label>Interest rate (%)<input id="p_rate" type="number" inputmode="decimal" min="1" max="15" step="0.05"></label>
  </div>
  <div class="row2">
    <label>Property tax (% a year)<input id="p_tax" type="number" inputmode="decimal" min="0" max="3" step="0.05"></label>
    <label>Insurance a month<input id="p_ins" type="number" inputmode="numeric" min="0" step="10"></label>
  </div>
  <label>HOA a month<input id="p_hoa" type="number" inputmode="numeric" min="0" step="10" value="0"></label>
  <label class="chk" id="p_exemptwrap" hidden><input type="checkbox" id="p_exempt"> I'm exempt from the VA funding fee (for example, I get VA disability pay)</label>
  <p class="note" id="p_ratenote"></p>
</form>
<div class="out" aria-live="polite">
  <div class="note" id="p_head"></div>
  <div class="big" id="p_big">…</div>
  <div class="kv tight" id="p_rows"></div>
  <p class="note" id="p_detail"></p>
  <div class="golist" hidden><a class="btn tan" id="p_list" href="{IDX}">See homes</a><p class="note" id="p_listnote"></p></div>
</div>
</div>
<p class="note" style="margin-top:16px">An estimate to help you plan, not a loan quote or approval. Property tax starts at <span id="p_taxsrc">{E(taxnote or 'the Census rate for ' + name)} ({tax:.2f}% of value a year)</span>; insurance starts at {money(INSURANCE_MO)} a month. FHA premiums follow <a href="https://www.hud.gov/">HUD</a>'s current schedule; VA funding fees follow <a href="https://www.va.gov/housing-assistance/home-loans/funding-fee-and-closing-costs/">VA.gov</a>.</p>
{more or ""}
</div></section>
<script>window.PAY={json.dumps(payload, separators=(",", ":"))};</script>
<script src="{prefix}assets/pay.js?v={PAY_V}" defer></script>'''


def more_calcs_link(slug, name, prefix):
    """Button under a town's payment calculator: the Calculators page with that town picked."""
    q = f"?town={slug}" if slug else ""
    label = f"More calculators for {name}" if slug else "More calculators"
    return f'<p style="margin-top:16px"><a class="btn line" href="{prefix}calculators.html{q}">{E(label)}</a></p>'


def assume_box(t, price, rate):
    old = by_year().get(ASSUME_YEAR)
    if not old:
        return ""
    name = t["name"]
    loan = round(price * 0.9 / 1000) * 1000
    now_pi, old_pi = pi_only(loan, rate), pi_only(loan, old)
    return f'''<section class="band" id="assumable"><div class="wrap narrow">
<h2>Taking over a seller's low-rate loan in {E(name)}</h2>
<p>Some homes for sale come with a VA or FHA loan that the buyer can take over at the seller's old rate. On a {money(loan)} loan, principal and interest is <b>{money(now_pi)} a month</b> at this week's {rate:.2f}%, and <b>{money(old_pi)} a month</b> at {old:.2f}%, the average 30-year rate in {ASSUME_YEAR}. That's {money(now_pi - old_pi)} less each month.</p>
<p>A loan you take over usually has a smaller balance than the price, so you pay the seller the difference, in cash or with a second loan. Not every home has one, and the listing or Ben can tell you which do.</p>
<p><a class="btn line" href="../hill-afb.html#assume">How it works, with a calculator</a></p>
<p class="note">Rates: Freddie Mac weekly averages via <a href="https://fred.stlouisfed.org/series/MORTGAGE30US">FRED</a>; the {ASSUME_YEAR} figure is that year's average. A real assumable loan has its own rate, balance and years left.</p>
</div></section>'''


# Each district's own way to find the school assigned to an address.
# Checked Dec 18, 2026: Weber and Ogden publish address lookups; Davis and
# Morgan publish no boundary map or lookup, so their pages point to the district.
SCHOOL_FINDERS = {
    "Weber School District": dict(
        how="Weber School District posts its 2026-27 boundary maps. Open a map and use the magnifying glass in its lower right corner to search your address.",
        links=[("Elementary boundaries", "https://weberschools.maps.arcgis.com/apps/mapviewer/index.html?webmap=2a1aba8d24be4093857a7263c7a4edb2"),
               ("Junior high boundaries", "https://weberschools.maps.arcgis.com/apps/mapviewer/index.html?webmap=93379e48fa0b46a4bd7ed97adde128f3"),
               ("High school boundaries", "https://weberschools.maps.arcgis.com/apps/mapviewer/index.html?webmap=896a6df30c3f4e9593566f18638484aa"),
               ("Weber's boundary maps page", "https://www.wsd.net/o/wsd/page/boundary-maps")],
        call=None),
    "Ogden School District": dict(
        how="Ogden School District has a Find My School tool: type an address and it shows the assigned schools.",
        links=[("Find My School", "https://findmyschool.ogdencity.com/"),
               ("District boundary map and feeder pattern", "https://www.ogdensd.org/o/ocsd/page/schools")],
        call=None),
    "Davis School District": dict(
        how="Davis School District doesn't post a boundary map or an address lookup. It does post which elementary schools feed each junior high and high school (the School Feeder Patterns button), and the district office can tell you the schools for a given address.",
        links=[("Davis feeder patterns and boundary permits", "https://www.davis.k12.ut.us/o/dsd/page/boundary-permits")],
        call=("Davis School District", "801-402-5261")),
    "Morgan School District": dict(
        how="Morgan School District doesn't post a boundary map. Mountain Green has its own elementary and middle school, and Morgan High School is the district's one high school. The district office can confirm the schools for a given address.",
        links=[("Mountain Green Elementary", "https://mges.morgansd.org/"),
               ("Mountain Green Middle", "https://mgms.morgansd.org/"),
               ("Morgan High", "https://mhs.morgansd.org/")],
        call=("Morgan School District", "801-829-3411")),
}


def school_finder(t):
    f = SCHOOL_FINDERS.get(t["district"])
    if not f:
        return ""
    links = "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{E(n)}</a></li>' for n, u in f["links"])
    call = ""
    if f["call"]:
        who, num = f["call"]
        call = f'<p class="note">{E(who)}: <a href="tel:{num}">{num}</a></p>'
    return (f'<div class="schoolfind"><h3>Find the schools for an address</h3><p>{E(f["how"])}</p>'
            f'<ul>{links}</ul>{call}<p class="note">Boundaries can change from year to year, so check before you buy.</p></div>')


# ---------------------------------------------------------------- town index
def town_index():
    rows = ""
    for t in TOWNS:
        S = town_summary(t)
        cell = lambda v, txt: f'<td class="n" data-v="{"" if v is None else v}">{txt if v is not None else "n/a"}</td>'
        rows += (f'<tr><td><a href="{t["slug"]}.html">{E(t["name"])}</a></td>'
                 + cell(S["value"], money(S["value"]))
                 + cell(None if S["value_yr"] is None else round(S["value_yr"], 1), "" if S["value_yr"] is None else f"{S['value_yr']:+.1f}%")
                 + cell(S["dom"], f"{S['dom']} days" if S["dom"] else "")
                 + cell(S["gate_min"], f"{S['gate_min']} min" if S["gate_min"] is not None else "")
                 + cell(S["income"], money(S["income"]))
                 + cell(S["tax_rate"], f"{S['tax_rate']:.2f}%") + "</tr>")
    cards = ""
    if PHOTOS:
        tiles = []
        for t in TOWNS:
            S = town_summary(t)
            ph = PHOTOS.get(t["slug"])
            img = (f'<img src="../{ph["card"]}?v={photo_ver(ph["card"])}" alt="" loading="lazy" width="640" height="427">'
                   if ph else '<div class="noimg"></div>')
            facts = ", ".join(x for x in [money(S["value"]) if S["value"] else "",
                                          f'{S["gate_min"]} min to Hill AFB' if S["gate_min"] is not None else ""] if x)
            tiles.append(f'<a class="tcard" href="{t["slug"]}.html">{img}<span><b>{E(t["name"])}</b>{E(facts)}</span></a>')
        cards = '<div class="tgrid">' + "".join(tiles) + "</div>"
    body = f'''<section class="page-hero"><div class="wrap">
<div class="crumbs"><a href="../index.html">Home</a> / Towns</div>
<h1>Northern Utah towns, side by side</h1>
<p>Home values, how fast homes sell, the drive to Hill AFB, incomes and property taxes for {len(TOWNS)} towns Ben works in. Tap a column to sort, or a town for its full guide.</p>
</div></section>
<section class="band"><div class="wrap">
{cards}
<div class="tblwrap" role="region" tabindex="0" aria-label="Town comparison table, scrolls sideways"><table class="data" id="cmp"><thead><tr><th><button type="button">Town</button></th><th class="n"><button type="button">Typical home value</button></th><th class="n"><button type="button">1-year change</button></th><th class="n"><button type="button">Median days listed</button></th><th class="n"><button type="button">Drive to Hill AFB</button></th><th class="n"><button type="button">Household income</button></th><th class="n"><button type="button">Property tax</button></th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="note" style="margin-top:12px">Days listed come from ZIP code data, so towns that share a ZIP code show the same figure. Drive time is to the nearest gate, without traffic. Property tax is the median tax paid as a share of median home value.</p>
<h2 class="h3" style="margin-top:32px">Where these numbers come from</h2>{src_list(photos_note=True)}
</div></section>
<script>
(function(){{var t=document.getElementById('cmp');var b=t.tBodies[0];var dir={{}};
t.querySelectorAll('th button').forEach(function(btn,i){{btn.addEventListener('click',function(){{
dir[i]=!dir[i];var rows=[].slice.call(b.rows);rows.sort(function(a,c){{
if(i===0){{return (dir[i]?1:-1)*a.cells[0].textContent.localeCompare(c.cells[0].textContent);}}
var x=parseFloat(a.cells[i].dataset.v),y=parseFloat(c.cells[i].dataset.v);
if(isNaN(x))return 1;if(isNaN(y))return -1;return dir[i]?x-y:y-x;}});rows.forEach(function(r){{b.appendChild(r);}});}});}});}})();
</script>'''
    return page("Northern Utah towns compared: home values, taxes, commutes | Ben Gibby",
                "Compare home values, days on market, Hill AFB commutes, incomes and property taxes across Layton, Kaysville, Syracuse, Clearfield, Roy, Ogden and more.",
                body, "../")


# ---------------------------------------------------------------- Hill AFB hub
def growth_5y(z):
    """Average yearly change in Zillow's typical value over the past five years."""
    if not z or len(z["series"]) < 61:
        return None
    a, b = z["series"][-61][1], z["series"][-1][1]
    return round(((b / a) ** (1 / 5) - 1) * 100, 1)


def assume_form():
    """Loan-takeover calculator markup; assets/assume.js runs it."""
    return '''<div class="calc one">
<form id="assumeform" onsubmit="return false">
  <div class="row2">
    <label>Price<input id="a_price" type="number" inputmode="numeric" min="0" step="5000"></label>
    <label>Loan balance you'd take over<input id="a_bal" type="number" inputmode="numeric" min="0" step="5000"></label>
  </div>
  <div class="row2">
    <label>Rate on that loan (%)<input id="a_rate" type="number" inputmode="decimal" min="0" max="15" step="0.125"></label>
    <label>Years left on it<input id="a_left" type="number" inputmode="numeric" min="1" max="30" step="1"></label>
  </div>
  <div class="row2">
    <label>Loan type<select id="a_type"><option value="va">VA</option><option value="fha">FHA</option></select></label>
    <label>Today's rate for a new loan (%)<input id="a_today" type="number" inputmode="decimal" min="1" max="15" step="0.05"></label>
  </div>
  <label class="chk" id="a_exemptwrap"><input type="checkbox" id="a_exempt"> I'm exempt from the VA funding fee (for example, I get VA disability pay)</label>
</form>
<div class="out" aria-live="polite">
  <div class="note" id="a_head"></div>
  <div class="big" id="a_big">…</div>
  <div class="kv tight" id="a_rows"></div>
  <p class="note" id="a_detail"></p>
</div>
</div>
'''


def rent_form(topts, yopts, old, years_left, show_town=True):
    """Rent-or-sell calculator markup; assets/rentsell.js runs it."""
    return f'''<div class="calc">
<form id="rentform" onsubmit="return false">
  <div class="row2">
    <label{"" if show_town else " hidden"}>Town<select id="r_town">{topts}</select></label>
    <label>Keep it for<select id="r_years">{yopts}</select></label>
  </div>
  <p class="note" id="r_townnote"></p>
  <div class="row2">
    <label>Home value today<input id="r_value" type="number" inputmode="numeric" min="0" step="5000"></label>
    <label>Rent you'd charge a month<input id="r_rent" type="number" inputmode="numeric" min="0" step="25"></label>
  </div>
  <div class="row2">
    <label>Loan balance<input id="r_bal" type="number" inputmode="numeric" min="0" step="5000"></label>
    <label>Loan rate (%)<input id="r_rate" type="number" inputmode="decimal" min="0" max="15" step="0.125" value="{old}"></label>
  </div>
  <div class="row2">
    <label>Years left on the loan<input id="r_left" type="number" inputmode="numeric" min="1" max="30" step="1" value="{years_left}"></label>
    <label>Home values grow (% a year)<input id="r_growth" type="number" inputmode="decimal" min="-10" max="15" step="0.1"></label>
  </div>
  <div class="row2">
    <label>Property manager (% of rent)<input id="r_mgmt" type="number" inputmode="decimal" min="0" max="20" step="0.5" value="8"></label>
    <label>Empty months (% of the year)<input id="r_vac" type="number" inputmode="decimal" min="0" max="50" step="1" value="5"></label>
  </div>
  <div class="row2">
    <label>Upkeep (% of value a year)<input id="r_upkeep" type="number" inputmode="decimal" min="0" max="5" step="0.1" value="1"></label>
    <label>Selling costs (% of price)<input id="r_sell" type="number" inputmode="decimal" min="0" max="15" step="0.5" value="7"></label>
  </div>
  <div class="row2">
    <label>Property tax (% a year)<input id="r_tax" type="number" inputmode="decimal" min="0" max="3" step="0.05"></label>
    <label>Insurance a month<input id="r_ins" type="number" inputmode="numeric" min="0" step="10" value="{INSURANCE_MO}"></label>
  </div>
  <div class="row2">
    <label>HOA a month<input id="r_hoa" type="number" inputmode="numeric" min="0" step="10" value="0"></label>
    <label>What sale money would earn (% a year)<input id="r_return" type="number" inputmode="decimal" min="0" max="15" step="0.5" value="4"></label>
  </div>
</form>
<div class="out" aria-live="polite">
  <div class="note" id="r_head"></div>
  <div class="big" id="r_big">…</div>
  <div class="kv tight" id="r_rows"></div>
  <p class="note" id="r_detail"></p>
  <p class="note" id="r_taxnote" hidden>Taxes can change the answer. To skip capital gains tax on a home sale, the IRS generally wants you to have lived in it 2 of the last 5 years, so renting it out more than 3 years can lose that. Service members on extended duty at least 50 miles away can pause the 5-year clock for up to 10 years (<a href="{IRS_523}">IRS Publication 523</a>). Depreciation taken while it's rented is taxed when you sell. Ask a tax pro before you decide.</p>
</div>
</div>
'''


def hub_extras(towns, rate):
    """Assumable-loan explainer and rent-or-sell calculator for the Hill AFB page."""
    by = by_year()
    old = by.get(ASSUME_YEAR)
    rnow = rate.get("value")
    if not (old and rnow):
        return dict(html="", scripts="")
    ctx = ", ".join(f"{y}: {by[y]:.2f}%" for y in ("2019", "2020", "2021", "2022", "2023") if y in by)
    layton = next((x for x in towns if x["slug"] == "layton"), towns[0])
    price = round((layton["value"] or 450000) / 5000) * 5000
    a_payload = dict(price=price, balance=round(price * 0.72 / 5000) * 5000, old_rate=old, years_left=30 - (int(D["rates"]["rate30"]["date"][:4]) - int(ASSUME_YEAR)),
                     rate30=rnow, va_assume_fee=VA_ASSUME_FEE)
    rtowns = []
    for t in TOWNS:
        z = D.get("zillow", {}).get(t["slug"])
        c = D.get("census", {}).get(t["slug"], {})
        if not (z and c.get("median_rent")):
            continue
        rtowns.append(dict(slug=t["slug"], name=t["name"], value=round(z["latest"] / 1000) * 1000, rent=round(c["median_rent"]),
                           tax=round(c.get("tax_rate") or DEFAULT_TAX, 2), growth=growth_5y(z) if growth_5y(z) is not None else 3.0))
    r_payload = dict(towns=rtowns)
    topts = "".join(f'<option value="{x["slug"]}"{" selected" if x["slug"] == "layton" else ""}>{E(x["name"])}</option>' for x in rtowns)
    yopts = "".join(f'<option value="{n}"{" selected" if n == 3 else ""}>{n} year{"s" if n > 1 else ""}</option>' for n in (1, 2, 3, 4, 5, 7, 10))
    ASSUME_FORM = assume_form()
    html_ = f'''<section class="band" id="assume"><div class="wrap">
<h2>Take over a seller's low-rate loan</h2>
<p>Some homes for sale come with a VA or FHA loan that the buyer can take over, keeping the seller's rate and the years left on it. With this week's average 30-year rate at {rnow:.2f}%, a loan made a few years ago can cut the payment a lot. Average 30-year rates by year: {ctx}.</p>
<div class="split" style="margin-top:20px"><div>
<h3>How it works</h3>
<ol class="tight">
<li><b>You apply with the seller's loan servicer.</b> For a VA loan you have to meet VA's credit standards, and the servicer has to decide within 45 days of getting your complete package (<a href="{VA_ASSUME_URL}">VA lender guidance</a>). FHA loans can be taken over too, with the lender's credit approval.</li>
<li><b>You pay the seller their equity.</b> The loan balance is usually less than the price, so you cover the difference at closing, in cash or with a second loan.</li>
<li><b>VA charges a {VA_ASSUME_FEE}% funding fee</b> on the balance you take over, unless you're exempt (<a href="{VA_FEES_URL}">VA.gov</a>).</li>
<li><b>You don't have to be a veteran to take over a VA loan.</b> But unless the buyer is an eligible veteran who substitutes their own entitlement, the seller's VA entitlement stays tied to the loan (<a href="{VA_ASSUME_URL}">VA lender guidance</a>). That matters to sellers who want to buy again with a VA loan, and it's why veteran buyers are often welcome.</li>
</ol>
<div class="ph" style="margin-top:16px"><b>Homes with a loan you can take over <small class="phl">placeholder</small></b>A current list of homes near Hill whose sellers offer their VA or FHA loan, with the rate and balance. Ask Ben for the latest.</div>
</div><div>
{ASSUME_FORM}
<p class="note" style="margin-top:12px">Starts with a typical Layton price and a loan made in {ASSUME_YEAR} at that year's average rate. Put in the real numbers from a listing. An estimate, not a loan quote or approval.</p>
</div></div>
</div></section>

<section class="band alt" id="rentsell"><div class="wrap">
<h2>Leaving Hill? Rent it out or sell</h2>
<p>Got orders? Compare selling now with keeping the house as a rental for a few years and selling later. It counts a property manager, empty months, upkeep and selling costs.</p>
{rent_form(topts, yopts, old, a_payload["years_left"])}
<p class="note" style="margin-top:16px">Property manager, empty months, upkeep, selling costs and what sale money would earn are starting guesses, not facts about your home; change them to fit. An estimate to help you plan, not tax or financial advice.</p>
<div class="ph" style="margin-top:16px"><b>Ben's help for Hill families moving away <small class="phl">placeholder</small></b>How Ben prices a home to rent or sell, the property managers he works with, and what a sale from out of state looks like.</div>
</div></section>
'''
    scripts = (f'<script>window.ASSUME={json.dumps(a_payload, separators=(",", ":"))};window.RENTSELL={json.dumps(r_payload, separators=(",", ":"))};</script>'
               f'<script src="assets/assume.js?v={ASSUME_V}"></script><script src="assets/rentsell.js?v={RENT_V}"></script>')
    return dict(html=html_, scripts=scripts)


def hill_page():
    towns = [town_summary(t) for t in TOWNS]
    rate = D.get("rates", {}).get("rate30", {})
    payload = dict(towns=[{k: v for k, v in x.items() if k != "drive"} for x in towns], bah=BAH,
                   rate=rate.get("value"), rate_date=rate.get("date"), va_fee=VA_FEE,
                   insurance=INSURANCE_MO, idx=IDX)
    commute_rows = ""
    for x in sorted(towns, key=lambda x: (x["gate_min"] is None, x["gate_min"] or 0)):
        d = x["drive"]
        g = lambda k: f'{d[k]["minutes"]} min' if k in d else "n/a"
        commute_rows += (f'<tr><td><a href="towns/{x["slug"]}.html">{E(x["name"])}</a></td><td class="n">{g("south_gate")}</td>'
                         f'<td class="n">{g("west_gate")}</td><td class="n">{g("north_gate")}</td>'
                         f'<td class="n">{money(x["value"])}</td></tr>')
    grades = list(next(iter(BAH["years"].values())).keys())
    opts = "".join(f'<option{" selected" if g == "E-5" else ""}>{g}</option>' for g in grades)
    years = sorted(BAH["years"])
    yopts = "".join(f'<option value="{y}">{y} rates</option>' for y in years)
    extra = hub_extras(towns, rate)
    body = f'''<section class="page-hero"><div class="wrap">
<div class="crumbs"><a href="index.html">Home</a> / Moving to Hill AFB</div>
<h1>PCSing to Hill AFB? See what your housing allowance buys.</h1>
<p>Put in your pay grade and see the home price your BAH covers, which towns fit, how long the drive to each gate takes, and what to do between orders and report date.</p>
<p style="display:flex;gap:12px;flex-wrap:wrap;margin-top:18px"><a class="btn tan" href="#calc">Run the numbers</a><a class="btn line" href="#timeline">See the move timeline</a><a class="btn line" href="#assume">Take over a low-rate loan</a><a class="btn line" href="#rentsell">Leaving Hill? Rent or sell</a></p>
</div></section>

<section class="band" id="calc"><div class="wrap">
<h2>What your BAH buys near Hill</h2>
<p class="note">Ogden/Hill AFB housing area ({E(BAH["mha"])}). BAH figures come from DoD's rate files; check yours in the <a href="{E(BAH["official"])}">official BAH lookup</a>.</p>
<div class="calc">
<form id="bahform" onsubmit="return false">
  <div class="row2">
    <label>Pay grade<select id="grade">{opts}</select></label>
    <label>Rates for<select id="year">{yopts}</select></label>
  </div>
  <label class="chk"><input type="checkbox" id="deps" checked> I have dependents</label>
  <div class="row2">
    <label>Extra you'd add each month<input id="extra" type="number" inputmode="numeric" min="0" step="50" value="0"></label>
    <label>Down payment<input id="down" type="number" inputmode="numeric" min="0" step="1000" value="0"></label>
  </div>
  <div class="row2">
    <label>Interest rate (%)<input id="rate" type="number" inputmode="decimal" min="1" max="15" step="0.05"></label>
    <label>Property tax (% a year)<input id="tax" type="number" inputmode="decimal" min="0" max="3" step="0.05"></label>
  </div>
  <div class="row2">
    <label>Insurance a month<input id="ins" type="number" inputmode="numeric" min="0" step="10"></label>
    <label>HOA a month<input id="hoa" type="number" inputmode="numeric" min="0" step="10" value="0"></label>
  </div>
  <label class="chk"><input type="checkbox" id="exempt"> I'm exempt from the VA funding fee (for example, I get VA disability pay)</label>
  <p class="note" id="ratenote"></p>
</form>
<div class="out" aria-live="polite">
  <div class="note" id="bahline"></div>
  <div class="big" id="maxprice">…</div>
  <div class="note" id="breakdown"></div>
  <h3 style="margin-top:20px">How the towns compare</h3>
  <p class="note">Typical home value from Zillow, and what more a month it would take beyond your budget.</p>
  <ul class="fit" id="fit"></ul>
  <p class="note" id="homesnote" style="margin-top:12px"></p>
</div>
</div>
<p class="note" style="margin-top:16px">This is an estimate to help you plan, not a loan approval. A lender sets your real rate and limit. It assumes a 30-year VA loan with the funding fee added to the loan ({VA_FEE}% for first use with under 5% down, per <a href="https://www.va.gov/housing-assistance/home-loans/funding-fee-and-closing-costs/">VA.gov</a>).</p>
</div></section>

<section class="band alt"><div class="wrap">
<h2>The drive to each gate</h2>
<p class="note">Minutes without traffic from the center of each town. The South Gate is open around the clock; the West and North Gates keep shorter hours, posted on <a href="https://www.hill.af.mil/About-Us/Fact-Sheets/Display/Article/2462626/gate-hours/">hill.af.mil</a>.</p>
<div class="tblwrap" role="region" tabindex="0" aria-label="Drive times to Hill AFB gates by town, scrolls sideways"><table class="data"><thead><tr><th>Town</th><th class="n">South Gate</th><th class="n">West Gate</th><th class="n">North Gate</th><th class="n">Typical home value</th></tr></thead><tbody>{commute_rows}</tbody></table></div>
</div></section>

{extra["html"]}
<section class="band" id="timeline"><div class="wrap">
<h2>From orders to keys: a PCS timeline</h2>
<p>Every move is different, but most buyers coming to Hill follow these steps.</p>
<ol class="steps">
<li><div class="when">As soon as you have orders</div><h3>Decide whether to rent or buy</h3><p>Look at base housing and the <a href="https://www.hill.af.mil/About-Us/Newcomers/">Hill AFB newcomers page</a>, then run the numbers above. If you'll be here three years or more, buying often makes sense, but it depends on your plans.</p></li>
<li><div class="when">Right after</div><h3>Get your VA Certificate of Eligibility and talk to a lender</h3><p>Request your COE on <a href="https://www.va.gov/housing-assistance/home-loans/how-to-request-coe/">VA.gov</a> and get pre-approved, so you know your real budget before you shop.</p></li>
<li><div class="when">60 to 90 days out</div><h3>Pick your towns</h3><p>Use the gate drive times and the <a href="towns/index.html">town comparison</a> to narrow it to two or three towns. Ben can send you homes in those towns as they list.</p></li>
<li><div class="when">45 to 60 days out</div><h3>Tour homes, in person or by video</h3><p>Come out for a house-hunting trip, or have Ben walk homes with you on a video call and send you what the listing photos don't show.</p></li>
<li><div class="when">30 to 45 days out</div><h3>Make an offer and set a closing date</h3><p>Line up closing with your report date. The VA appraisal and a home inspection happen while you're under contract.</p></li>
<li><div class="when">Report week</div><h3>Close and move in</h3><p>Sign, get your keys, and schedule your household goods delivery. <a href="https://installations.militaryonesource.mil/in-depth-overview/hill-afb">Military OneSource</a> has Hill's moving and relocation contacts.</p></li>
</ol>
<div class="ph" style="margin-top:20px"><b>Ben's experience with military moves <small class="phl">placeholder</small></b>How many Hill families Ben has helped, what they asked most, and how he handles buyers who can't tour in person.</div>
<p style="margin-top:24px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn navy" href="index.html#contact">Send Ben your orders date</a><a class="btn line" href="tel:+18017215170">Call (801) 721-5170</a></p>
<h3 style="margin-top:32px">Where these numbers come from</h3>{src_list()}
<p class="sources">Housing allowance: {E(BAH["source"])}</p>
</div></section>
<script>window.HILL={json.dumps(payload, separators=(",", ":"))};</script>
<script src="assets/hill.js?v={HILL_V}"></script>{extra["scripts"]}'''
    return page("Moving to Hill AFB: what your BAH buys, commutes and a PCS timeline | Ben Gibby",
                "Calculator for Hill AFB buyers: see what home price your BAH covers, which northern Utah towns fit, drive times to each gate, and a PCS buying timeline.",
                body, "")


# ---------------------------------------------------------------- Calculators page
CALCS_V = asset_ver("calcs.js")
NET_V = asset_ver("net.js")
SEARCH_ALL = "https://benjamin-gibby.equity.us"


def net_form(prefix=""):
    """Seller net sheet markup (same as the home page's); assets/net.js runs it."""
    return f'''    <div class="calc">
      <form id="netform" onsubmit="return false">
        <div class="row2">
          <label>Sale price<input id="n_price" type="number" inputmode="numeric" min="0" step="5000" value="500000"></label>
          <label>Mortgage payoff<input id="n_loan" type="number" inputmode="numeric" min="0" step="1000" value="300000"></label>
        </div>
        <div class="row2">
          <label>Second loan or home equity line<input id="n_loan2" type="number" inputmode="numeric" min="0" step="1000" value="0"></label>
          <label>Listing agent fee (%)<input id="n_list" type="number" inputmode="decimal" min="0" max="10" step="0.25" value="3"></label>
        </div>
        <div class="row2">
          <label>Buyer's agent fee, if you offer one (%)<input id="n_buyer" type="number" inputmode="decimal" min="0" max="10" step="0.25" value="2.5"></label>
          <label>Title, escrow and closing fees (%)<input id="n_title" type="number" inputmode="decimal" min="0" max="5" step="0.1" value="1"></label>
        </div>
        <div class="row2">
          <label>Help with the buyer's costs ($)<input id="n_conc" type="number" inputmode="numeric" min="0" step="500" value="0"></label>
          <label>Repairs and other costs ($)<input id="n_other" type="number" inputmode="numeric" min="0" step="500" value="0"></label>
        </div>
      </form>
      <div class="out" aria-live="polite">
        <div class="note">Estimated cash to you at closing</div>
        <div class="big" id="n_big">…</div>
        <div class="kv tight" id="n_rows"></div>
        <p class="note" id="n_detail"></p>
        <p style="margin-top:14px"><a class="btn navy" id="n_go" href="{prefix}index.html#sell">Ask Ben for a real value</a></p>
      </div>
    </div>
'''


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def calc_page():
    """Every money tool on one page, with a town picker that fills in each town's numbers."""
    rate = D.get("rates", {}).get("rate30", {}).get("value")
    old = by_year().get(ASSUME_YEAR)
    years_left = 30 - (int(D["rates"]["rate30"]["date"][:4]) - int(ASSUME_YEAR))
    towns = []
    for t in TOWNS:
        S = town_summary(t)
        z = D.get("zillow", {}).get(t["slug"])
        c = D.get("census", {}).get(t["slug"], {})
        price = S["value"] or S["list_price"]
        if not price:
            continue
        towns.append(dict(slug=t["slug"], name=t["name"], price=round(price), tax=round(S["tax_rate"], 2),
                          value=round(price / 1000) * 1000, rent=round(c["median_rent"]) if c.get("median_rent") else None,
                          growth=(growth_5y(z) if z and growth_5y(z) is not None else 3.0),
                          search=IDX + t["name"].replace(" ", "+")))
    n = len(towns)
    anyt = dict(slug="any", name="", price=round(_median([x["price"] for x in towns]) / 5000) * 5000,
                tax=round(_median([x["tax"] for x in towns]), 2),
                rent=round(_median([x["rent"] for x in towns])), growth=round(_median([x["growth"] for x in towns]), 1),
                search=SEARCH_ALL)
    anyt["value"] = anyt["price"]
    rtowns = [dict(slug="any", name=f"the middle of the {n} towns on this site", value=anyt["value"], rent=anyt["rent"],
                   tax=anyt["tax"], growth=anyt["growth"])]
    rtowns += [dict(slug=x["slug"], name=x["name"], value=x["value"], rent=x["rent"], tax=x["tax"], growth=x["growth"])
               for x in towns if x["rent"]]
    topts_r = "".join(f'<option value="{x["slug"]}">{E(x["name"])}</option>' for x in rtowns)
    yopts = "".join(f'<option value="{k}"{" selected" if k == 3 else ""}>{k} year{"s" if k > 1 else ""}</option>' for k in (1, 2, 3, 4, 5, 7, 10))
    picker = (f'<option value="any">Any town (the middle of all {n})</option>'
              + "".join(f'<option value="{x["slug"]}">{E(x["name"])}</option>' for x in towns))
    pay = pay_section({"name": ""}, anyt["price"], rate, anyt["tax"],
                      heading="Monthly payment, or the price you can afford",
                      intro="Starts with the price and property tax for the town you pick above, and this week's average rate. Change anything, or switch to your monthly budget to see the highest price it covers.",
                      taxnote=f"the middle Census rate across the {n} towns", prefix="", search=SEARCH_ALL)
    a_payload = dict(price=anyt["price"], balance=round(anyt["price"] * 0.72 / 5000) * 5000, old_rate=old,
                     years_left=years_left, rate30=rate, va_assume_fee=VA_ASSUME_FEE)
    payload = dict(any=anyt, towns=towns, n=n)
    body = f'''<section class="page-hero"><div class="wrap">
<div class="crumbs"><a href="index.html">Home</a> / Calculators</div>
<h1>Home calculators</h1>
<p>Monthly payments, the price your budget covers, your cash from a sale, renting out versus selling, and taking over a seller's low-rate loan. Pick a town to start with its typical price and property tax.</p>
</div></section>
<section class="band calcpick"><div class="wrap">
<div class="pickrow">
  <label class="townpick">Town<select id="c_town">{picker}</select></label>
  <p class="note" id="c_townnote" aria-live="polite"></p>
</div>
<nav class="jump" aria-label="Calculators on this page">
  <a href="#payment">Monthly payment</a><a href="#payment" data-mode="budget">Price you can afford</a><a href="#net">Cash from selling</a><a href="#rentsell">Rent out or sell</a><a href="#assume">Take over a low-rate loan</a><a href="hill-afb.html#calc">Military housing allowance (BAH)</a>
</nav>
</div></section>
{pay}
<section class="band alt" id="net"><div class="wrap">
<h2>What would you walk away with if you sold?</h2>
<p class="note">Put in a price and what you owe to see your cash at closing. It works out here on the page, and nothing is sent to anyone.</p>
{net_form("")}
<p class="note" style="margin-top:16px">The fees are starting estimates, not quotes, and agent fees are negotiable. A title company's estimate and Ben's pricing plan will be more exact. Property tax owed for the year, HOA fees and any home warranty can also come out at closing.</p>
</div></section>
<section class="band" id="rentsell"><div class="wrap">
<h2>Rent it out or sell?</h2>
<p>Compare selling now with keeping the house as a rental for a few years and selling later. It counts a property manager, empty months, upkeep and selling costs.</p>
{rent_form(topts_r, yopts, old, years_left, show_town=False)}
<p class="note" style="margin-top:16px">Property manager, empty months, upkeep, selling costs and what sale money would earn are starting guesses, not facts about your home; change them to fit. An estimate to help you plan, not tax or financial advice.</p>
</div></section>
<section class="band alt" id="assume"><div class="wrap">
<h2>Take over a seller's low-rate loan</h2>
<p>Some homes for sale come with a VA or FHA loan that the buyer can take over at the seller's old rate and years left. Compare that payment with a new loan at this week's rate. <a href="hill-afb.html#assume">How taking over a loan works</a>.</p>
<div class="narrowcalc">{assume_form()}</div>
<p class="note" style="margin-top:12px">Starts with the typical price for the town you picked and a loan made in {ASSUME_YEAR} at that year's average rate ({old:.2f}%). Put in the real numbers from a listing. An estimate, not a loan quote or approval.</p>
</div></section>
<section class="band"><div class="wrap">
<h2 class="h3">Moving with the military?</h2>
<p>The <a href="hill-afb.html#calc">Hill AFB page</a> shows the home price your housing allowance (BAH) covers, by pay grade, and which towns fit.</p>
</div></section>
<script>window.ASSUME={json.dumps(a_payload, separators=(",", ":"))};window.RENTSELL={json.dumps(dict(towns=rtowns), separators=(",", ":"))};window.CALCS={json.dumps(payload, separators=(",", ":"))};</script>
<script src="assets/net.js?v={NET_V}" defer></script>
<script src="assets/assume.js?v={ASSUME_V}" defer></script>
<script src="assets/rentsell.js?v={RENT_V}" defer></script>
<script src="assets/calcs.js?v={CALCS_V}" defer></script>'''
    return page("Home calculators: payment, affordability, seller net, rent or sell | Ben Gibby",
                "Free home calculators for northern Utah: monthly payment, the price your budget covers, cash from a sale, rent out or sell, and taking over a low-rate loan, with each town's typical price and tax.",
                body, "")


def main():
    os.makedirs(os.path.join(ROOT, "towns"), exist_ok=True)
    for t in TOWNS:
        open(os.path.join(ROOT, "towns", f"{t['slug']}.html"), "w").write(town_page(t, TOWNS))
    open(os.path.join(ROOT, "towns", "index.html"), "w").write(town_index())
    open(os.path.join(ROOT, "hill-afb.html"), "w").write(hill_page())
    open(os.path.join(ROOT, "calculators.html"), "w").write(calc_page())
    import listings
    k = listings.build()
    print("rendered", len(TOWNS), "town pages, town index, Hill AFB hub,", k, "listing pages")


if __name__ == "__main__":
    main()
