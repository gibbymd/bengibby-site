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
- Lead email address and the booking button (Contact section)
- Privacy policy link (footer)

## Before pointing the domain here

1. Replace every placeholder above. When none are left, also delete the `.phl` CSS rule.
2. Remove `<meta name="robots" content="noindex">` from `index.html`.
3. Connect the three forms to a real service, such as Formspree or Netlify Forms, or remove them. Right now they send nothing and tell the visitor to call or text instead.
4. Add a `CNAME` file containing `bengibby.com`. Then set the custom domain under Settings > Pages and update DNS at the registrar.
