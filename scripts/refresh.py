#!/usr/bin/env python3
"""Pull free public data for the town pages and save it to data/market.json.

Sources (no keys or accounts needed):
  - Zillow Research: Zillow Home Value Index by city (typical home value, monthly)
  - Realtor.com Research: listing data by ZIP (list price, days on market, inventory)
  - Freddie Mac PMMS: 30-year and 15-year average mortgage rates (weekly; FRED as a backup)
  - U.S. Census Bureau: American Community Survey 5-year estimates (people, income, taxes, commutes)
  - OpenStreetMap routing (OSRM): drive times without traffic

Each source is fetched on its own. If one fails, the values from the last
good run are kept, so a bad month never blanks a page.
"""
import csv, datetime as dt, gzip, io, json, os, sys, time, urllib.request, urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
from towns import TOWNS, PLACES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "market.json")
GATES = os.path.join(ROOT, "data", "gates.json")
UA = "bengibby-site-data-refresh (GitHub Actions; static real estate site)"
NOW = dt.datetime.now(dt.timezone.utc)


def get(url, timeout=120, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip" or url.endswith(".gz"):
                    data = gzip.decompress(data)
                return data
        except Exception as e:  # network hiccup: wait and retry
            last = e
            time.sleep(3 * (i + 1))
    raise last


def num(v):
    try:
        if v in (None, "", "NA", "null"):
            return None
        f = float(v)
        return None if f != f else f
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- FRED rates
def fred_series(sid):
    rows = list(csv.reader(io.StringIO(get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}").decode())))
    pts = [(r[0], num(r[1])) for r in rows[1:] if len(r) > 1 and num(r[1]) is not None]
    return pts


FREDDIE_CSV = "https://www.freddiemac.com/pmms/docs/PMMS_history.csv"


def freddie_series():
    """Freddie Mac's own weekly survey file: {"rate30": [(iso_date, value)], "rate15": [...]}."""
    rows = list(csv.DictReader(io.StringIO(get(FREDDIE_CSV).decode("utf-8-sig"))))
    out = {"rate30": [], "rate15": []}
    for r in rows:
        try:
            m, d, y = (int(x) for x in r["date"].strip().split("/"))
        except (ValueError, KeyError, AttributeError):
            continue
        iso = f"{y:04d}-{m:02d}-{d:02d}"
        for col, key in (("pmms30", "rate30"), ("pmms15", "rate15")):
            v = num(r.get(col))
            if v is not None:
                out[key].append((iso, v))
    if not out["rate30"] or not out["rate15"]:
        raise ValueError("Freddie Mac file had no rates")
    return out


def rate_series():
    """Freddie Mac first (the survey's own file), then FRED, which republishes it."""
    try:
        return freddie_series(), "freddiemac.com"
    except Exception as e:
        print(f"Freddie Mac file failed, trying FRED: {e}", file=sys.stderr)
    return {"rate30": fred_series("MORTGAGE30US"), "rate15": fred_series("MORTGAGE15US")}, "fred.stlouisfed.org"


def fetch_rates():
    out = {}
    series, source = rate_series()
    print(f"rates from {source}")
    for key in ("rate30", "rate15"):
        pts = series[key]
        last_date, last = pts[-1]
        d = dt.date.fromisoformat(last_date)
        year_ago = [v for (s, v) in pts if dt.date.fromisoformat(s) <= d - dt.timedelta(days=364)]
        out[key] = dict(value=last, date=last_date, year_ago=year_ago[-1] if year_ago else None,
                        recent=[[s, v] for (s, v) in pts[-104:]])
        # Yearly averages, used to show what loans made in past years carry
        # (the assumable-loan explainer). Only full years are kept.
        years = {}
        for s, v in pts:
            years.setdefault(s[:4], []).append(v)
        out[key]["by_year"] = {y: round(sum(v) / len(v), 2) for y, v in years.items()
                               if "2015" <= y < str(d.year)}
    return out


# ---------------------------------------------------------------- Zillow ZHVI
ZHVI = "https://files.zillowstatic.com/research/public_csvs/zhvi/City_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"
ZHVI_ZIP = "https://files.zillowstatic.com/research/public_csvs/zhvi/Zip_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv"


def fetch_zillow():
    text = get(ZHVI, timeout=300).decode("utf-8", "replace")
    rd = csv.reader(io.StringIO(text))
    head = next(rd)
    idx = {h: i for i, h in enumerate(head)}
    dates = [h for h in head if len(h) == 10 and h[4] == "-"]
    want = {(t["zillow"].lower(), t["county"].lower()): t["slug"] for t in TOWNS}
    out = {}
    for row in rd:
        if row[idx["State"]] != "UT":
            continue
        key = (row[idx["RegionName"]].lower(), row[idx["CountyName"]].lower())
        if key not in want:
            continue
        series = [[d[:7], round(num(row[idx[d]]))] for d in dates if num(row[idx[d]]) is not None]
        if not series:
            continue
        out[want[key]] = dict(series=series[-121:], latest=series[-1][1], month=series[-1][0])
    missing = [t for t in TOWNS if t["slug"] not in out]
    if missing:
        zips = {t["zips"][0]: t["slug"] for t in missing}
        rd = csv.reader(io.StringIO(get(ZHVI_ZIP, timeout=300).decode("utf-8", "replace")))
        head = next(rd)
        idx = {h: i for i, h in enumerate(head)}
        dates = [h for h in head if len(h) == 10 and h[4] == "-"]
        for row in rd:
            z = row[idx["RegionName"]].zfill(5)
            if row[idx["State"]] == "UT" and z in zips:
                series = [[d[:7], round(num(row[idx[d]]))] for d in dates if num(row[idx[d]]) is not None]
                if series:
                    out[zips[z]] = dict(series=series[-121:], latest=series[-1][1], month=series[-1][0], zip=z)
    if not out:
        raise RuntimeError("no Utah towns matched in ZHVI file")
    return out


# ---------------------------------------------------------------- Realtor.com
RDC = "https://econdata.s3-us-west-2.amazonaws.com/Reports/Core/RDC_Inventory_Core_Metrics_Zip.csv"
RDC_FIELDS = ["median_listing_price", "median_listing_price_yy", "active_listing_count",
              "active_listing_count_yy", "median_days_on_market", "median_days_on_market_yy",
              "new_listing_count", "price_reduced_share", "pending_listing_count",
              "median_listing_price_per_square_foot", "median_square_feet", "pending_ratio", "quality_flag"]


def fetch_realtor():
    zips = {z for t in TOWNS for z in t["zips"]}
    rd = csv.DictReader(io.StringIO(get(RDC, timeout=300).decode("utf-8", "replace")))
    out = {}
    for row in rd:
        z = (row.get("postal_code") or "").zfill(5)
        if z in zips:
            m = row["month_date_yyyymm"]
            out[z] = dict(month=f"{m[:4]}-{m[4:6]}", **{f: num(row.get(f)) for f in RDC_FIELDS})
    if not out:
        raise RuntimeError("no ZIPs matched in Realtor.com file")
    return out


# ---------------------------------------------------------------- Census ACS
ACS_VARS = {
    "B01003_001E": "population", "B01002_001E": "median_age", "B19013_001E": "median_income",
    "B25077_001E": "median_value", "B25064_001E": "median_rent", "B25003_001E": "occupied",
    "B25003_002E": "owner_occupied", "B25103_001E": "median_tax", "B11005_001E": "households",
    "B11005_002E": "households_kids", "B21001_001E": "adults", "B21001_002E": "veterans",
    "B08013_001E": "travel_agg", "B08303_001E": "commuters", "B15003_001E": "age25",
    "B15003_022E": "ba", "B15003_023E": "ma", "B15003_024E": "prof", "B15003_025E": "phd",
    "B25035_001E": "median_year_built",
}


def census_derive(v, year, period, source):
    v = {k: (None if (x is not None and x < -1000) else x) for k, x in v.items()}  # census null codes
    d = dict(year=year, period=period, source=source)
    for k in ("population", "median_age", "median_income", "median_value", "median_rent",
              "median_tax", "median_year_built"):
        d[k] = v.get(k)
    pct = lambda a, b: round(100 * a / b, 1) if a is not None and b else None
    d["owner_pct"] = pct(v.get("owner_occupied"), v.get("occupied"))
    d["kids_pct"] = pct(v.get("households_kids"), v.get("households"))
    d["veteran_pct"] = pct(v.get("veterans"), v.get("adults"))
    deg = [v.get(k) for k in ("ba", "ma", "prof", "phd")]
    d["degree_pct"] = pct(sum(x for x in deg if x), v.get("age25")) if all(x is not None for x in deg) else None
    d["commute_min"] = round(v["travel_agg"] / v["commuters"], 1) if v.get("travel_agg") and v.get("commuters") else None
    d["tax_rate"] = round(100 * d["median_tax"] / d["median_value"], 2) if d["median_tax"] and d["median_value"] else None
    return d


def fetch_census_api(key):
    names = {t["census"].lower(): t["slug"] for t in TOWNS}
    last_err = None
    for year in range(NOW.year - 1, NOW.year - 4, -1):
        q = urllib.parse.urlencode({"get": "NAME," + ",".join(ACS_VARS), "for": "place:*", "in": "state:49", "key": key})
        try:
            rows = json.loads(get(f"https://api.census.gov/data/{year}/acs/acs5?{q}"))
        except Exception as e:
            last_err = e
            continue
        head = rows[0]
        out = {}
        for r in rows[1:]:
            slug = names.get(r[0].lower())
            if slug:
                v = {ACS_VARS[h]: num(r[i]) for i, h in enumerate(head) if h in ACS_VARS}
                out[slug] = census_derive(v, year, f"{year-4}-{year}", "census.gov")
        if out:
            return out
    raise RuntimeError(f"Census API: {last_err}")


def fetch_census_reporter():
    """Same ACS 5-year tables through Census Reporter's free API (no key)."""
    base = "https://api.censusreporter.org/1.0"
    geo = {}
    for t in TOWNS:
        res = json.loads(get(f"{base}/geo/search?" + urllib.parse.urlencode({"q": t["name"], "sumlevs": "160"})))
        for r in res.get("results", []):
            if r.get("full_name", "").lower() == f"{t['name']}, ut".lower():
                geo[r["full_geoid"]] = t["slug"]
                break
        time.sleep(0.3)
    if not geo:
        raise RuntimeError("no places matched on Census Reporter")
    tables = sorted({k.split("_")[0] for k in ACS_VARS})
    vals = {g: {} for g in geo}
    release = None
    for i in range(0, len(tables), 4):
        q = urllib.parse.urlencode({"table_ids": ",".join(tables[i:i + 4]), "geo_ids": ",".join(geo)})
        res = json.loads(get(f"{base}/data/show/latest?{q}"))
        release = res.get("release", release)
        for g, tabs in res.get("data", {}).items():
            for var, name in ACS_VARS.items():
                tid, col = var.split("_")
                est = tabs.get(tid, {}).get("estimate", {})
                if est:
                    vals[g][name] = num(est.get(tid + col[:3]))
        time.sleep(0.3)
    years = (release or {}).get("years", "")
    year = int(years[-4:]) if years[-4:].isdigit() else None
    return {geo[g]: census_derive(v, year, years, "censusreporter.org") for g, v in vals.items() if v}


def fetch_census_files():
    """ACS 5-year table-based summary files from www2.census.gov (no key)."""
    names = {t["census"].lower(): t["slug"] for t in TOWNS}
    last_err = None
    for year in range(NOW.year - 1, NOW.year - 4, -1):
        base = f"https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF"
        try:
            geos = get(f"{base}/documentation/Geos{year}5YR.txt", timeout=300).decode("latin-1")
        except Exception as e:
            last_err = f"{year} geos: {e}"
            print(f"census files {last_err}", file=sys.stderr)
            continue
        rd = csv.reader(io.StringIO(geos), delimiter="|")
        head = next(rd)
        gi, ni = head.index("GEO_ID"), head.index("NAME")
        geo = {r[gi]: names[r[ni].lower()] for r in rd if len(r) > ni and r[gi].startswith("160") and r[ni].lower() in names}
        if not geo:
            last_err = f"{year}: no places matched"
            continue
        vals = {g: {} for g in geo}
        for tid in sorted({k.split("_")[0] for k in ACS_VARS}):
            text = get(f"{base}/data/5YRData/acsdt5y{year}-{tid.lower()}.dat", timeout=300).decode("latin-1")
            rd = csv.reader(io.StringIO(text), delimiter="|")
            th = next(rd)
            cols = {var: th.index(f"{tid}_E{var.split('_')[1][:3]}") for var in ACS_VARS if var.startswith(tid + "_")
                    and f"{tid}_E{var.split('_')[1][:3]}" in th}
            for r in rd:
                if r and r[0] in geo:
                    for var, ci in cols.items():
                        vals[r[0]][ACS_VARS[var]] = num(r[ci])
        return {geo[g]: census_derive(v, year, f"{year-4}-{year}", "www2.census.gov") for g, v in vals.items()}
    raise RuntimeError(f"Census summary files: {last_err}")


def fetch_census():
    key = os.environ.get("CENSUS_API_KEY")
    if key:
        try:
            return fetch_census_api(key)
        except Exception as e:
            print(f"census.gov API failed, trying summary files: {e}", file=sys.stderr)
    try:
        return fetch_census_files()
    except Exception as e:
        print(f"census summary files failed, trying Census Reporter: {e}", file=sys.stderr)
    return fetch_census_reporter()


# ---------------------------------------------------------------- Drive times
def fetch_drive():
    gates = json.load(open(GATES)) if os.path.exists(GATES) else {}
    places = {}
    for k, p in PLACES.items():
        lat, lon = (gates[k]["lat"], gates[k]["lon"]) if k in gates else (p["lat"], p["lon"])
        if lat is not None:
            places[k] = dict(name=p["name"], lat=lat, lon=lon)
    keys = list(places)
    coords = [f"{t['lon']},{t['lat']}" for t in TOWNS] + [f"{places[k]['lon']},{places[k]['lat']}" for k in keys]
    n = len(TOWNS)
    q = f"sources={';'.join(map(str, range(n)))}&destinations={';'.join(map(str, range(n, n + len(keys))))}&annotations=duration,distance"
    res = json.loads(get("https://router.project-osrm.org/table/v1/driving/" + ";".join(coords) + "?" + q))
    if res.get("code") != "Ok":
        raise RuntimeError(res)
    out = {}
    for i, t in enumerate(TOWNS):
        out[t["slug"]] = {}
        for j, k in enumerate(keys):
            dur, dist = res["durations"][i][j], res["distances"][i][j]
            if dur is not None:
                out[t["slug"]][k] = dict(name=places[k]["name"], minutes=round(dur / 60), miles=round(dist / 1609.34, 1))
    return out


def discover_gates():
    """Print OpenStreetMap features named like a gate around Hill AFB (run once to set data/gates.json)."""
    q = os.environ.get("OVERPASS_QUERY") or '[out:json][timeout:60];(node["name"~"gate",i](41.07,-112.06,41.20,-111.90);way["name"~"gate",i](41.07,-112.06,41.20,-111.90););out center tags;'
    res = json.loads(get("https://overpass-api.de/api/interpreter?data=" + urllib.parse.quote(q)))
    for e in res.get("elements", []):
        c = e.get("center", e)
        print(e["type"], e["id"], c.get("lat"), c.get("lon"), json.dumps(e.get("tags", {}))[:300])


# ---------------------------------------------------------------- main
def main():
    if "--discover-gates" in sys.argv:
        discover_gates()
        return
    # --only=rates (the daily run) pulls just the mortgage rates; no flag pulls everything.
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--only=")), None)
    old = json.load(open(OUT)) if os.path.exists(OUT) else {}
    data = dict(old)
    status = dict(old.get("status", {}))
    changed, tried, ok = [], 0, 0
    for key, fn in (("rates", fetch_rates), ("zillow", fetch_zillow), ("realtor", fetch_realtor),
                    ("census", fetch_census), ("drive", fetch_drive)):
        if only and key not in only:
            continue
        tried += 1
        try:
            data[key] = fn()
            ok += 1
            status[key] = dict(ok=True, fetched=NOW.isoformat(timespec="minutes"))
            if json.dumps(data[key], sort_keys=True) != json.dumps(old.get(key), sort_keys=True):
                changed.append(key)
            print(f"ok   {key}{' (changed)' if key in changed else ' (no change)'}")
        except Exception as e:
            st = status.get(key, {})
            st.update(ok=False, error=str(e)[:300], tried=NOW.isoformat(timespec="minutes"))
            status[key] = st
            print(f"FAIL {key}: {e}", file=sys.stderr)
    if tried and not ok:
        # A source can refuse one run and work the next, and the last good numbers stay
        # on the pages. Fail (so GitHub sends a notice) only when the rates are getting old:
        # Freddie Mac publishes weekly, so 10 days means at least one week was missed.
        last = (old.get("rates") or {}).get("rate30", {}).get("date")
        age = (NOW.date() - dt.date.fromisoformat(last)).days if last else 999
        if only == ["rates"] and age <= 10:
            print(f"::warning::Rate sources failed this run; keeping the rate from {last} ({age} days old)")
            return
        sys.exit(1)
    if not changed:
        # Leave the file untouched, so the pages rebuild the same and nothing is committed.
        print("No new data")
        return
    # Keep a monthly history of ZIP listing data so trends build up over time.
    hist = data.get("realtor_history", {})
    for z, r in (data.get("realtor") or {}).items():
        h = hist.setdefault(z, {})
        h[r["month"]] = {k: r.get(k) for k in ("median_listing_price", "active_listing_count", "median_days_on_market")}
    data["realtor_history"] = hist
    data["status"] = status
    data["updated"] = NOW.isoformat(timespec="minutes")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
