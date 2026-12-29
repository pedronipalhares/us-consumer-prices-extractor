# US · Consumer prices

Macro and credit · Python data pipeline for equity research

**Research use** — Compare the series with company reporting periods. Separate changes in prices, activity and financing conditions when building revenue or cost assumptions.

**Sources** — `api.bls.gov`

## Run locally

Use Python 3.11 from the repository root.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
```

Copy `.env.example` to `.env` and supply your own provider credentials. Recognized variables are `BLS_API_KEY`. Keep the file private. Environment variables take precedence.

```sh
python run.py --check
python run.py
```

The first command prints the download plan without making requests. The second runs `us_consumer_prices.py`. It checks for populated files and reports how many were written. A first run may need to backfill historical data.

## Output

Tables go to `datasets/` and maps to `assets/`. The list below includes selected columns where available. Some files depend on source coverage.

- `US_CONSUMER_PRICES.csv` — Year, Month, PricePerPound, Item, Category, Date

## Reproducibility

Review the [source code](extractors/us_consumer_prices.py) for transformations and the [download plan](source.json) for required files. Preserve a dated local copy when comparing vintages. Source revisions can change prior periods. Generated files, caches and credentials are excluded from Git. Check the provider’s terms before redistributing data.

[Explore the research data portfolio](https://github.com/pedronipalhares/equity-research-data)
