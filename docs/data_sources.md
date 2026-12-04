# Data Dictionary & Sources

## Category Demand Index (0-100)
`CDI = 0.35 * norm(order_share) + 0.25 * norm(growth_rate) + 0.20 * norm(repeat_rate) + 0.10 * norm(rating) + 0.10 * norm(margin)`
where `norm(x)` is min-max scaled to `[0, 100]` across the evaluated category cohort.

## Restaurant Contribution Formula
`Restaurant Contribution = Revenue - Food Cost - Packaging - Platform Fees - Promotions - Other Variable Costs`

## External & Public Sources
- Open-Meteo Weather API (`https://api.open-meteo.com/v1/forecast`, no key required, `PUBLIC_DATA`)
- Python `holidays` India calendar (`PUBLIC_DATA`)
- Kaggle & Public Reference Datasets via `download_datasets.py` (`HISTORICAL_DATASET`)
- Commerce360 Simulator (`SYNTHETIC_DATA`)
