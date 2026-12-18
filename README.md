# bengibby.com

Static marketing site for Ben Gibby, real estate agent with Equity Real Estate (Select), Clearfield, Utah. Plain HTML and CSS with no build step, hosted on GitHub Pages.

## Placeholders to replace before launch

Each one is marked on the page with a small "PLACEHOLDER" label (`<small class="phl">placeholder</small>`). Search `index.html` for `phl` to find them all.

- Areas served (top facts row)
- Seller blurb (Sell section)
- Listing status, price, beds, baths, square feet (`homes` array in the script at the bottom)
- One-line description for each service (`svc` array in the script)
- Bio (About section)
- Three reviews (Reviews section). Replace them with real client reviews used with permission, or remove the section
- Email address shown and the booking button (Contact section)
- Privacy policy link (footer)

## Before pointing the domain here

1. Replace every placeholder above. When none are left, also delete the `.phl` CSS rule.
2. Remove `<meta name="robots" content="noindex">` from `index.html`.
3. Add a `CNAME` file containing `bengibby.com`. Then set the custom domain under Settings > Pages and update DNS at the registrar.

## Town pages and the Hill AFB hub

- `towns/` has one page per town plus a comparison table; `hill-afb.html` is the BAH calculator, gate drive times and PCS timeline.
- These pages are built by `scripts/render.py` from `data/market.json` (market data) and `data/bah.json` (housing allowance).
- `scripts/refresh.py` pulls free public data, with no keys or accounts:
  - Zillow Home Value Index by city (typical home values, 10-year trend)
  - Realtor.com listing data by ZIP (list prices, days on market, homes for sale, price cuts)
  - Freddie Mac mortgage rates from FRED
  - U.S. Census Bureau American Community Survey 5-year estimates (income, taxes, commutes, veterans, schools-age households)
  - OpenStreetMap drive times via the public OSRM server
- `.github/workflows/refresh-data.yml` runs both scripts on the 5th and 20th of each month, commits any changes and republishes the site. Run it any time from the Actions tab with "Run workflow".
- If a source fails, the last good numbers stay on the page and `data/market.json` records the error under `status`.
- Optional: add a free Census API key as the repository secret `CENSUS_API_KEY` if the Census API ever starts refusing requests without one.
- Once a year (DoD usually publishes in December), add the next year's BAH rates to `data/bah.json`.
- Towns, ZIP codes and school districts are set in `scripts/towns.py`. Hill AFB gate locations are in `data/gates.json`.

## Contact forms

The five "Send to Ben" forms email what the visitor typed to Ben's inbox:

- Home value request (`#sell` on the home page)
- Home search request (`#buy`)
- Contact message (`#contact`)
- "Ask Ben about this home" on each listing page (built by `scripts/listings.py`)

How it works:

- `assets/forms.js` checks the required fields, then posts the form to a Google Apps Script web app named "Ben Gibby website forms" in the site owner's Google account. The script emails the fields to Ben, with a subject like "Website: Home value request from Jane Smith" and the visitor's address as reply-to when they gave an email. The receiving address is set in that script, so it isn't in this public repository.
- Spam guards: a hidden "website" field that people never see (bots fill it and get dropped), submissions faster than 3 seconds after the page loads are dropped, and the script stops at 80 emails a day (Gmail's own limit for a personal account is about 100).
- The visitor sees "Thanks! Ben has your message" when the email went out, or a red "That didn't go through" box with Ben's phone number if it didn't.
- To change where the emails go, open script.google.com while signed in to that Google account, open "Ben Gibby website forms", change `TO` at the top, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy. The web app address stays the same.
- The calculators (payment, seller net sheet, BAH, assumable loan, rent or sell) work on the page and send nothing.
