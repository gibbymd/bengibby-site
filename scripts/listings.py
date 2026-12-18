"""Builds a page for each of Ben's listings (listings/<slug>.html) and the listing
cards on the home page, from data/listings.json. Run from render.py."""
import json, os, re
import render as R

E = R.E
ROOT = R.ROOT
LISTINGS = json.load(open(os.path.join(ROOT, "data", "listings.json")))
LIST_V = R.asset_ver("listing.js")
FORMS_V = R.asset_ver("forms.js")


def specs(l):
    return f'{R.money(l["price"])} · {l["beds"]} beds · {l["baths"]} baths · {l["sqft"]:,} sq ft'


def status_badge(l):
    # Only a home that is for sale now gets a badge. Example homes get none.
    if l["status"].lower() != "active":
        return ""
    return f'<span class="lstatus on">{E(l["status"])}</span>'


def card(l):
    url = f'listings/{l["slug"]}.html'
    n = len(l["photos"])
    tray = "".join(
        f'<a href="{url}#photo-{i + 1}" tabindex="-1" aria-hidden="true"><img src="img/listings/{f}" alt="" loading="lazy"></a>'
        for i, (f, _) in enumerate(l["photos"]))
    f0, a0 = l["photos"][0]
    return f'''<article class="card home">
  <a class="hero" href="{url}" tabindex="-1" aria-hidden="true"><img src="img/listings/{f0}" alt="" loading="lazy"><span class="count">{n} photos</span></a>
  <div class="tray" aria-hidden="true">{tray}</div>
  <div class="in">
    <h3><a class="stretch" href="{url}">{E(l["addr"])}</a></h3>
    <p class="town">{E(l["town"])}, Utah{(" " + status_badge(l)) if status_badge(l) else ""}</p>
    <p class="specs">{E(specs(l))}</p>
    <span class="more" aria-hidden="true">See photos and details</span>
  </div>
</article>'''


def cards_html():
    return "\n".join(card(l) for l in LISTINGS)


def tk_page_exists(tk):
    return bool(tk) and os.path.exists(os.path.join(ROOT, "towns", f"{tk}.html"))


def listing_page(l):
    n = len(l["photos"])
    active = l["status"].lower() == "active"
    thumbs = "".join(
        f'<li><button type="button" data-i="{i}" aria-label="Photo {i + 1} of {n}: {E(a)}"><img src="../img/listings/{f}" alt="" loading="lazy"></button></li>'
        for i, (f, a) in enumerate(l["photos"]))
    f0, a0 = l["photos"][0]
    facts = [("Price", R.money(l["price"])), ("Bedrooms", l["beds"]), ("Bathrooms", l["baths"]),
             ("Square feet", f'{l["sqft"]:,}'), ("Lot", l["lot"]), ("Year built", l["year"]), ("Style", l["style"])]
    kv = "".join(f'<div><span>{k}</span><b>{E(str(v))}</b></div>' for k, v in facts)
    desc = "".join(f"<p>{E(p)}</p>" for p in l["desc"])
    note = f'<p class="note">{E(l["status_note"])}</p>' if l.get("status_note") else ""
    rate = R.D["rates"]["rate30"]["value"]
    tk = l.get("tax_key")
    tax = (R.D["census"].get(tk) or {}).get("tax_rate") if tk else None
    taxnote = f'the Census rate for {l["town"]}' if tax else "a typical northern Utah rate"
    tax = tax or R.DEFAULT_TAX
    town_for_search = "Mountain Green" if l["town"] == "Mt. Green" else l["town"]
    pay = R.pay_section({"name": town_for_search}, l["price"], rate, tax,
                        heading="Estimate your payment on this home",
                        intro=f"Starts with the {R.money(l['price'])} price and this week's average rate. Change anything, or work backward from the payment you want.",
                        taxnote=taxnote,
                        more=R.more_calcs_link(tk if tk_page_exists(tk) else None, town_for_search, "../"))
    ask_opts = (["Schedule a showing", "Ask a question about this home", "Find homes like this one"] if active
                else ["Find homes like this one", "Ask a question about this home"])
    opts = "".join(f"<option>{E(o)}</option>" for o in ask_opts)
    showing = '<a class="btn tan" href="#ask">Schedule a showing</a>' if active else '<a class="btn tan" href="#ask">Find homes like this</a>'
    town_link = ""
    tk_page = os.path.join(ROOT, "towns", f"{tk}.html") if tk else None
    if tk_page and os.path.exists(tk_page):
        town_link = f'<p><a href="../towns/{tk}.html">Living in {E(town_for_search)}: prices, taxes, schools and commutes</a></p>'
    mls = (f'<p class="note">MLS listing: <a href="{E(l["mls"])}">UtahRealEstate.com</a> (it may ask you to sign in).</p>'
           if l.get("mls") and active else "")
    body = f'''<section class="band lhead"><div class="wrap">
<p class="lcrumbs"><a href="../index.html">Home</a> / <a href="../index.html#homes">Ben's homes</a> / {E(l["addr"])}</p>
<div class="ltitle">
  <div><h1>{E(l["addr"])}</h1><p class="town">{E(l["town"])}, Utah{(" " + status_badge(l)) if status_badge(l) else ""}</p></div>
  <div class="lprice">{R.money(l["price"])}</div>
</div>
{note}
<div class="lgal" id="gallery" data-n="{n}">
  <div class="lmain">
    <button type="button" class="lzoom" aria-label="Open photo full screen"><img id="lmainimg" src="../img/listings/{f0}" alt="{E(a0)}"></button>
    <button type="button" class="gp" aria-label="Previous photo">&#8249;</button>
    <button type="button" class="gn" aria-label="Next photo">&#8250;</button>
    <span class="lcount" aria-live="polite">1 of {n}</span>
  </div>
  <ul class="ltray" aria-label="All {n} photos">{thumbs}</ul>
</div>
</div></section>
<section class="band alt"><div class="wrap split">
<div>
  <h2>About this home</h2>
  {desc}
  {town_link}
</div>
<div>
  <h2>The facts</h2>
  <div class="kv tight lfacts">{kv}</div>
  <p class="lacts">{showing}<a class="btn line" href="tel:+18017215170">Call Ben</a><a class="btn line" href="sms:+18017215170">Text Ben</a></p>
  {mls}
</div>
</div></section>
{pay}
<section class="band alt" id="ask"><div class="wrap split">
<div>
  <h2>Ask Ben about this home</h2>
  <p>Ben can answer questions about {E(l["addr"])}, set up a time to see it if it's for sale, or send you homes like it that are on the market now.</p>
  <p>Call or text <a href="tel:+18017215170">(801) 721-5170</a></p>
</div>
<form id="askForm" novalidate data-check data-send="listing">
  <div class="row2">
    <div class="fld"><label for="a-name">Name <span class="req">(required)</span></label><input id="a-name" name="name" autocomplete="name" required data-v="name" aria-describedby="a-name-err"><p class="err" id="a-name-err" hidden></p></div>
    <div class="fld"><label for="a-contact">Phone or email <span class="req">(required)</span></label><input id="a-contact" name="contact" autocomplete="email" required data-v="contact" aria-describedby="a-contact-err"><p class="err" id="a-contact-err" hidden></p></div>
  </div>
  <label>I'd like to<select id="a-topic" name="topic">{opts}</select></label>
  <label>Message<textarea id="a-msg" name="message">I'm interested in {E(l["addr"])}, {E(l["town"])}.</textarea></label>
  <div class="hp" aria-hidden="true"><label>Leave this empty<input name="website" tabindex="-1" autocomplete="off"></label></div>
  <button class="btn navy" type="submit">Send to Ben</button>
  <div class="done" role="status" tabindex="-1">Thanks! Ben has your message and will get back to you soon.</div>
  <div class="fail" role="alert" tabindex="-1">That didn't go through. Please try again, or call or text Ben at <a href="tel:+18017215170">(801) 721-5170</a>.</div>
</form>
</div></section>
<script>window.LISTING={json.dumps({"photos": [[f"../img/listings/{f}", a] for f, a in l["photos"]], "title": l["addr"] + ", " + l["town"]}, separators=(",", ":"))};</script>
<script src="../assets/listing.js?v={LIST_V}" defer></script>
<script src="../assets/forms.js?v={FORMS_V}" defer></script>'''
    title = f'{l["addr"]}, {l["town"]}, Utah | Ben Gibby'
    return R.page(title, f'Photos and details for {l["addr"]} in {l["town"]}, Utah.', body, "../")


def build():
    os.makedirs(os.path.join(ROOT, "listings"), exist_ok=True)
    for l in LISTINGS:
        open(os.path.join(ROOT, "listings", f'{l["slug"]}.html'), "w").write(listing_page(l))
    p = os.path.join(ROOT, "index.html")
    s = open(p).read()
    s2 = re.sub(r"(<!--LISTINGS-->).*?(<!--/LISTINGS-->)", lambda m: m.group(1) + "\n" + cards_html() + "\n" + m.group(2), s, flags=re.S)
    s2 = re.sub(r"site\.css\?v=[0-9a-f]+", "site.css?v=" + R.CSS_V, s2)
    open(p, "w").write(s2)
    return len(LISTINGS)
