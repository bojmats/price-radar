# PriceRadar

Your own price tracker website. Paste a product link, and it:

1. reads the product (name, photo, barcode) from the page,
2. asks Claude to find other shops selling the exact same product,
3. checks every shop twice a day and shows a price chart per shop,
4. pings your phone when any shop hits your target price.

Everything runs free on GitHub. The only cost is Claude finding the shops, a few cents per product.

![Preview](preview-desktop.png)

## Setup (about 10 minutes)

1. **Phone alerts:** install the free **ntfy** app and subscribe to a long, random topic name, like `priceradar-8f3k2q`. Keep it secret, since anyone with the name can read your alerts.
2. **Claude API key:** create one at [platform.claude.com](https://platform.claude.com) and add a few dollars of credit.
3. **Secrets:** in this repo go to *Settings → Secrets and variables → Actions* and add:
   - `ANTHROPIC_API_KEY` with your Claude API key
   - `NTFY_TOPIC` with your ntfy topic name
   - `SERPAPI_KEY` for the flights tab: a free key from [serpapi.com](https://serpapi.com) (250 searches a month, each flight is checked once a day)
4. **Website:** go to *Settings → Pages*, choose *Deploy from a branch*, branch `main`, folder `/docs`, and save. Your site appears at `https://<your-username>.github.io/<repo-name>/`.
   On a free GitHub account, Pages needs the repo to be public (*Settings → General → Change visibility*). Your secrets stay private either way, and only you can add products.

## Using it

- **Add a product:** paste the link on the website, type your target price and press *Track it*. GitHub opens with the details filled in, press *Create*. About two minutes later it's on the site with all its shops.
- **Add a flight:** open the *Vluchten* tab, fill in the airport codes (like AMS and BCN), dates and a target price. Prices come from Google Flights through SerpApi.
- **Stop tracking:** press *Stop tracking* under the product, then *Create*.
- **Check now:** go to the *Actions* tab, open *Check prices* and press *Run workflow*.

## How it works

| File | What it does |
| --- | --- |
| `docs/index.html` | The website |
| `docs/data.json` | All products, shops and prices |
| `tracker/shop_reader.py` | Reads name, barcode and price from a shop page |
| `tracker/find_shops.py` | Asks Claude to search the web for other shops |
| `tracker/add_product.py` | Adds a product with all its shops |
| `tracker/check_prices.py` | Checks every price and sends alerts |
| `tracker/flights.py`, `tracker/add_flight.py` | Flight prices from Google Flights via SerpApi |
| `.github/workflows/` | Runs the checks on a schedule and handles the website buttons |

If a shop keeps showing "No price found", add a `"selector"` (a CSS selector that points at the price) to that shop in `docs/data.json`. Some shops, Amazon especially, block automatic visits.
