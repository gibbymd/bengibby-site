# bengibby.com

Static marketing site for Ben Gibby, real estate agent with Equity Real Estate (Select), Clearfield, Utah. Plain HTML and CSS with no build step, hosted on GitHub Pages.

## Placeholders to replace before launch

Each one is marked on the page with a small "PLACEHOLDER" label (`<small class="phl">placeholder</small>`). Search `index.html` for `phl` to find them all.

- Areas served (top facts row)
- Seller blurb (Sell section)
- One-line description for each service (`svc` array in the script)
- Bio (About section)
- Three reviews (Reviews section). Replace them with real client reviews used with permission, or remove the section
- Privacy policy link (footer)

## Before pointing the domain here

1. Replace every placeholder above. When none are left, also delete the `.phl` CSS rule.
2. Remove `<meta name="robots" content="noindex">` from `index.html`.
3. Add a `CNAME` file containing `bengibby.com`. Then set the custom domain under Settings > Pages and update DNS at the registrar.

## Town pages and the Hill AFB hub

- `towns/` has one page per town plus a comparison table; `hill-afb.html` is the BAH calculator, gate drive times and PCS timeline.
- `calculators.html` (built by `render.py`) holds the payment, budget-to-price, seller net sheet, rent-or-sell and assumable-loan calculators. Its town picker fills in each town's typical price and property tax; `calculators.html?town=layton` opens with a town picked, and each town page links there.
- These pages are built by `scripts/render.py` from `data/market.json` (market data) and `data/bah.json` (housing allowance).
- `scripts/refresh.py` pulls free public data, with no keys or accounts:
  - Zillow Home Value Index by city (typical home values, 10-year trend)
  - Realtor.com listing data by ZIP (list prices, days on market, homes for sale, price cuts)
  - Freddie Mac mortgage rates from FRED
  - U.S. Census Bureau American Community Survey 5-year estimates (income, taxes, commutes, veterans, schools-age households)
  - OpenStreetMap drive times via the public OSRM server
- `.github/workflows/refresh-data.yml` runs both scripts every Friday morning, and `.github/workflows/refresh-rates.yml` pulls just the mortgage rates every morning. Each commits and republishes the site only when the numbers changed. Run either any time from the Actions tab with "Run workflow".
- If a source fails, the last good numbers stay on the page and `data/market.json` records the error under `status`.
- Optional: add a free Census API key as the repository secret `CENSUS_API_KEY` if the Census API ever starts refusing requests without one.
- Once a year (DoD usually publishes in December), add the next year's BAH rates to `data/bah.json`.
- Towns, ZIP codes and school districts are set in `scripts/towns.py`. Hill AFB gate locations are in `data/gates.json`.

## Contact forms

The "Send to Ben" forms save what the visitor typed and email it to Ben's inbox:

- Home value request (`#sell` on the home page)
- Home search request (`#buy`)
- Contact message (`#contact`)
- Call request: the "Book a free 20-minute call" button opens a pop-up form (without JavaScript it jumps to `#contact` instead)
- "Ask Ben about this home" on each listing page (built by `scripts/listings.py`)

How it works:

- `assets/forms.js` checks the required fields, then posts the form to a Google Apps Script web app named "Ben Gibby website forms". The script lives inside a Google Sheet named "Ben Gibby website leads" in Ben's own Google account, and runs as that account.
- Every submission is saved as a row on the Sheet's "Leads" tab first (time received, form, each field, the page it came from), then emailed to Ben from his own account with a subject like "Website: Home value request from Jane Smith" and the visitor's address as reply-to when they gave an email. The last column, Email, says "emailed" or "email failed", so nothing is lost if an email doesn't go out. The receiving address is set in the script, so it isn't in this public repository.
- Spam guards: a hidden "website" field that people never see (bots fill it and get dropped), submissions faster than 3 seconds after the page loads are dropped, and the script stops at 80 submissions a day (Gmail's own limit for a personal account is about 100 emails).
- The visitor sees "Thanks! Ben has your message" when the row was saved or the email went out, or a red "That didn't go through" box with Ben's phone number if neither worked.
- To change the script (for example where the emails go), open the "Ben Gibby website leads" Sheet while signed in to Ben's account, choose Extensions > Apps Script, change `TO` at the top, then Deploy > Manage deployments > edit (pencil) > Version: New version > Deploy. The web app address stays the same.
- The calculators (payment, seller net sheet, BAH, assumable loan, rent or sell) work on the page and send nothing.
