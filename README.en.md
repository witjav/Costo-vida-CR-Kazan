# Cost of living: Costa Rica vs Kazan (Russia)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TU_USUARIO/costo-vida-cr-kazan/blob/main/notebooks/colab_costo_vida.ipynb)

[Español](README.md) · **English** · [Русский](README.ru.md)

A Python project that compares the cost of a supermarket basket in
**Costa Rica (MaxiPalí, Costa Rican colones – CRC)** and **Kazan, Russia (Magnit, Russian rubles – RUB)**.
Prices are scraped in local currency and converted to **US dollars (USD)**.

## Sample result (18 Oct 2026)

Real data downloaded on 18 Oct 2026, with 1 USD = ₡454.24 = 83.21 ₽. There are
44 comparable products, and the monthly basket is for 1 adult:

| | Costa Rica | Kazan | Difference |
|---|---|---|---|
| Budget basket (current prices) | $170.48 | $118.76 | Kazan −30 % |
| Typical basket (median) | $221.07 | $148.30 | Kazan −33 % |
| Budget basket (no promotions) | $175.13 | $129.42 | Kazan −26 % |

Cheapest in Kazan: vegetables, flour, bread, dairy and beverages. More expensive
in Kazan: bananas, citrus, coffee, shampoo and bleach (imported or branded goods).
At today's prices, both baskets would cost the same if the dollar were worth
about **58 ₽** (it is 83 ₽ today). That is why the result depends heavily on the exchange rate.

## Automation and online dashboard

Every Monday, GitHub Actions runs `python main.py update`: it downloads prices and the exchange rate,
validates the data, appends a row to the **history** (`data/history/`) and rebuilds the **dashboard** (`docs/`).
The result is published automatically.

**Dashboard:** `https://YOUR_USER.github.io/costo-vida-cr-kazan/` (trilingual: ES / EN / RU)

![Monthly basket cost](docs/img/canasta_en.svg)
![Cost by category](docs/img/categorias_en.svg)

### Setup (one time)

1. Push the project to GitHub and replace `TU_USUARIO` in the READMEs.
2. **Settings → Pages →** *Deploy from a branch* → branch `main`, folder `/docs`.
3. **Settings → Actions → General → Workflow permissions →** *Read and write permissions*.
4. **Actions → update-data → Run workflow** for the first run; after that it runs every Monday on its own.

### What is stored

| File | Content |
|---|---|
| `data/history/serie.csv` | one row per date and price mode: totals in USD and local currency, exchange rate, store |
| `data/history/categorias.csv` | cost by category on each date |
| `data/history/productos.csv` | unit price of each product (local currency and USD) and which product was picked |

The history is a set of small CSV files versioned in git (the repository is the database). Raw data from each run
(`data/raw/*.json`) and the Excel files are kept as a workflow *artifact* for 90 days and are **not** committed,
so the repository does not grow. Running twice on the same day replaces that date (no duplicates).
`python main.py import-history` rebuilds the history from `data/raw/`.

### Quality control (the series is never polluted)

`update` stops with an error and **does not touch the history** if:

- a store returns results for fewer than 70 % of the products (site block or API change);
- the live exchange rate cannot be fetched (the manual fallback value is never used);
- the CR and Kazan data or the exchange rate are more than 36 h apart, or older than 48 h.

When a run fails, GitHub emails you and the Actions tab shows why.

### If Magnit blocks GitHub's servers

GitHub's servers are in the US and some Russian sites reject those IPs. Options, easiest first:

1. **Self-hosted runner:** in **Settings → Actions → Runners** register your computer as a *self-hosted runner*
   and create the repository variable `RUNNER_LABEL` with the value `self-hosted`. The workflow stays the same
   but runs from your IP (the computer must be on on Mondays).
2. **Scheduled local run:** `python main.py update`, then
   `git add data/history docs && git commit -m "data" && git push`, scheduled with `cron` (Linux/Mac)
   or Task Scheduler (Windows).

### How to read the series

- Trend charts use the products present in **every** measurement, so the basket stays comparable.
- The "budget basket" takes the cheapest product per unit. If the cheapest brand or size changes in a given week,
  the price changes without any inflation. The dashboard marks those cases with `*` in the biggest-changes table.
- The **index** chart separates two effects: shelf prices (in colones and rubles) and the exchange rate.
  Often the dollar gap moves more because of the exchange rate than because of prices.
- One weekly measurement is enough to see trends; it is not meant for comparing single days.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
playwright install chromium       # optional: only if Magnit blocks requests, or for MegaMarket
```

## Usage

```bash
python main.py all                     # prices + exchange rate + analysis + report
python main.py scrape                  # prices only (MaxiPalí and Magnit)
python main.py fx                      # today's exchange rate only
python main.py analyze                 # uses the latest snapshots in data/raw/
python main.py analyze --precio regular          # without promotions
python main.py analyze --lang en                 # trilingual report that opens in English
python main.py analyze --split-langs             # also one HTML per language (_es, _en, _ru)
python main.py scrape --only arroz leche         # test with a few products
python main.py scrape --magnit-store 161927      # choose another Magnit store
python main.py update                  # full automated run: download + history + dashboard
python main.py dashboard               # rebuild the dashboard from the history
python -m pytest -q                    # tests
```

Outputs in `output/`:

- `reporte_<date>_<mode>.html`: interactive report with KPIs, charts and a filterable table,
  in **Spanish, English and Russian**. Use the switcher at the top right, or add
  `?lang=en` / `?lang=ru` to the URL.
- `costo_vida_<date>_<mode>.xlsx`: sheets for summary, comparison, all candidates and metadata
- `comparacion_*.csv`, `resumen_*.csv`, `detalle_*.csv`

The notebook `notebooks/analisis_costo_vida.ipynb` walks through the analysis
step by step: candidate audit, current vs regular prices, and exchange-rate sensitivity.

> The code, CLI options and column names are in Spanish (e.g. `--precio`, `cr_precio_unit_usd`).

## How it works

```
basket.py ──► scrapers/ ──► data/raw/*.json ──► matcher.py ──► analysis.py ──► export.py / report.py
(45 products)   MaxiPalí (VTEX API)      snapshots    regex + size       USD + basket      Excel, CSV, HTML
                Magnit   (web API)                    + price/unit
fx.py ──► data/raw/fx_*.json  (open.er-api.com, cross-checked with the Central Bank of Russia)
```

1. **Basket** (`src/costovida/basket.py`): 45 products in 8 categories. Each one has
   a search term in Spanish and in Russian, regexes the name must include or exclude,
   a base unit (kg, L or unit) and the monthly consumption of 1 adult. **Edit it
   freely**; it is the core of the analysis.
2. **Scrapers**:
   - **MaxiPalí**: public VTEX API `/api/catalog_system/pub/products/search`. Items priced
     "per kilo" come with `measurementUnit = kg`.
   - **Magnit**: `POST /webgate/v2/goods/search` with the code of a Kazan store. The store
     is picked automatically with `/webgate/shops/v1/shop_by_point`; the default is store
     161927, ул. Карима Тинчурина 9. Prices come in kopecks, and items sold by weight
     include their price per kg.
3. **Matching** (`matcher.py`): filters results with the regexes and parses the size from
   the name (`"4 x 100 g"`, `"930мл"`, `"10шт"`, `"12 Pack - 600 ml"`…). It then computes
   the price per base unit and discards obvious catalog errors (e.g. "200L" instead of 200 ml).
   - **Budget basket**: the cheapest product per unit.
   - **Typical basket**: the median of the valid candidates.
4. **Conversion**: local price ÷ that day's rate (USD). The rate is saved next to the data
   so the analysis is reproducible.

## About MegaMarket

`megamarket.ru` **blocks all connections from outside Russia**, even from a regular
browser (checked on 18 Oct 2026 from Costa Rica). That is why the main Russian store
is **Magnit**, one of the largest chains in Kazan. `scrapers/megamarket.py` is included
as an **experimental, untested module**. It uses Playwright, needs a Russian IP (VPN or
`--proxy`), and the first time you must pick a delivery address in Kazan:

```bash
python main.py scrape --stores megamarket --headful --proxy socks5://host:port
python main.py analyze --ru-store megamarket
```

## Limitations

- Products are not identical: brands and quality differ (e.g. Coca-Cola in Costa Rica
  vs a local cola in Russia). The comparison uses the cheapest option that matches the
  description.
- Many Magnit promotions are "По карте" (loyalty card only). Use `--precio regular` to
  compare without those discounts.
- Size is parsed from the product name. Check the *Candidatos* sheet in the Excel file
  and adjust the regexes if something looks off.
- It only measures supermarket shopping. It does not include housing, transport,
  healthcare or wages.
- In the sample snapshot, **cabbage** is missing for Costa Rica: white cabbage was out
  of stock and only red cabbage was available.
- The sample snapshots are **pre-filtered**: they keep the cheapest candidates for each
  product. A fresh `scrape` stores every result.
- Use the scrapers in moderation (there is a pause between requests) and respect each
  site's terms of use.
