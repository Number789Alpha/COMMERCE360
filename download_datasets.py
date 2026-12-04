"""
Commerce360 - one-time dataset downloader.
Files are saved in data/raw/<industry>/<dataset>/
"""
import sys
import zipfile
from pathlib import Path

import requests

BASE = Path("data/raw")

# (industry, folder_name, kaggle_slug)
KAGGLE_DATASETS = [
    ("food_delivery", "swiggy_restaurants", "ashishjangra27/swiggy-restaurants-dataset"),
    ("food_delivery", "swiggy_restaurants_2024", "rrkcoder/swiggy-restaurants-dataset"),
    ("food_delivery", "zomato_restaurants", "shrutimehta/zomato-restaurants-data"),
    ("food_delivery", "zomato_bangalore", "himanshupoddar/zomato-bangalore-restaurants"),
    ("food_delivery", "delivery_time_multifactor", "gauravmalik26/food-delivery-dataset"),
    ("food_delivery", "food_delivery_profitability", "romanniki/food-delivery-cost-and-profitability"),
    ("quick_commerce", "bigbasket_products", "surajjha101/bigbasket-entire-product-list-28k-datapoints"),
    ("ecommerce", "olist_orders", "olistbr/brazilian-ecommerce"),
    ("ecommerce", "olist_marketing_funnel", "olistbr/marketing-funnel-olist"),
    ("ecommerce", "amazon_sales_india", "karkavelrajaj/amazon-sales-dataset"),
    ("ecommerce", "flipkart_products", "PromptCloud/flipkart-products"),
    ("mobility", "uber_ride_analytics", "yashdevladdha/uber-ride-analytics-dashboard"),
]

# (industry, folder_name, competition) - accept rules on Kaggle first
KAGGLE_COMPETITIONS = [
    ("quick_commerce", "instacart", "instacart-market-basket-analysis"),
]

# (industry, filename, url)
DIRECT_FILES = [
    (
        "mobility",
        "nyc_yellow_tripdata_2024-01.parquet",
        "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet",
    ),
    (
        "geography",
        "datameet_maps.zip",
        "https://github.com/datameet/maps/archive/refs/heads/master.zip",
    ),
]

results = []


def ensure(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def kaggle_api():
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except Exception as e:
        print(f"Kaggle package problem: {e}\nRun: pip install kaggle")
        return None
    try:
        api = KaggleApi()
        api.authenticate()
        return api
    except Exception as e:
        print(
            f"Kaggle authentication failed: {e}\n"
            "Place kaggle.json in ~/.kaggle/ or set KAGGLE_USERNAME and KAGGLE_KEY."
        )
        return None


def download_kaggle_datasets(api):
    for industry, name, slug in KAGGLE_DATASETS:
        target = ensure(BASE / industry / name)
        if any(target.iterdir()):
            results.append((name, "SKIPPED", "already downloaded"))
            continue
        try:
            print(f"Downloading {slug} ...")
            api.dataset_download_files(slug, path=str(target), unzip=True, quiet=False)
            results.append((name, "OK", slug))
        except Exception as e:
            results.append((name, "FAILED", f"{slug} -> {str(e)[:120]}"))


def download_kaggle_competitions(api):
    for industry, name, comp in KAGGLE_COMPETITIONS:
        target = ensure(BASE / industry / name)
        if any(target.iterdir()):
            results.append((name, "SKIPPED", "already downloaded"))
            continue
        try:
            print(f"Downloading competition {comp} ...")
            api.competition_download_files(comp, path=str(target), quiet=False)
            for z in target.glob("*.zip"):
                with zipfile.ZipFile(z) as zf:
                    zf.extractall(target)
                z.unlink()
            results.append((name, "OK", comp))
        except Exception as e:
            results.append(
                (
                    name,
                    "FAILED",
                    f"accept rules at kaggle.com/c/{comp} first. {str(e)[:100]}",
                )
            )


def download_direct():
    for industry, filename, url in DIRECT_FILES:
        target_dir = ensure(BASE / industry)
        target = target_dir / filename
        if target.exists():
            results.append((filename, "SKIPPED", "already downloaded"))
            continue
        try:
            print(f"Downloading {url} ...")
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                with open(target, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)
            if target.suffix == ".zip":
                with zipfile.ZipFile(target) as zf:
                    zf.extractall(target_dir / target.stem)
            results.append((filename, "OK", url))
        except Exception as e:
            if target.exists():
                target.unlink()
            results.append((filename, "FAILED", f"{url} -> {str(e)[:100]}"))


def main():
    ensure(BASE)
    api = kaggle_api()
    if api:
        download_kaggle_datasets(api)
        download_kaggle_competitions(api)
    else:
        results.append(("ALL KAGGLE", "FAILED", "authentication or package problem"))
    download_direct()
    print("\n" + "=" * 70 + "\nDOWNLOAD SUMMARY\n" + "=" * 70)
    for name, status, note in results:
        print(f"[{status:<7}] {name:<32} {note}")
    failed = [r for r in results if r[1] == "FAILED"]
    print(f"\n{len(results) - len(failed)} succeeded or skipped, {len(failed)} failed.")
    print("Add 'data/raw/' to .gitignore. Do not commit raw datasets.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
