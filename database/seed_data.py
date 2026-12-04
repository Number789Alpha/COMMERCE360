"""
Commerce360 Database Seeder:
Seeds master taxonomy, 28 states + 8 UTs, 15 companies, data sources,
and deterministic multi-industry historical/synthetic datasets so all 20 modules
work out of the box with clear data_class labels.
"""
from __future__ import annotations

import hashlib
import random
from datetime import date, datetime, timedelta
from typing import Dict, List

import holidays as py_holidays
import numpy as np
from sqlalchemy.orm import Session

import config
from backend.database import init_db, session_scope
from backend.models.orm import (
    CampaignMetric,
    Category,
    CategoryMapping,
    CategoryPerformance,
    Company,
    CompanyPerformance,
    CostRecord,
    CustomerMetric,
    DailyKpiSnapshot,
    DataQualityResult,
    DataSource,
    Delivery,
    Driver,
    Experiment,
    ExperimentAssignment,
    ExperimentEvent,
    ExperimentVariant,
    IndianHoliday,
    Industry,
    IngestionLog,
    Location,
    MarketingCampaign,
    Order,
    OrderItem,
    OrderStatusEvent,
    Platform,
    Product,
    ProfitabilitySnapshot,
    RefreshHistory,
    Restaurant,
    Ride,
    RideStatusEvent,
    Subcategory,
    WeatherObservation,
)
from database.taxonomy.taxonomy import (
    CATEGORY_MAPPINGS,
    EXTRA_MAJOR_CITIES,
    INDIA_STATES_AND_UTS,
    TAXONOMY,
    slugify,
)
from frontend.theme import COMPANY_THEME


def seed_master_dimensions(session: Session) -> Dict[str, object]:
    """Seed industries, companies, platforms, categories, subcategories, mappings, locations, data sources."""
    # 1. Industries
    ind_map: Dict[str, Industry] = {}
    descriptions = {
        "Food Delivery": "Online restaurant food ordering and hyperlocal delivery platforms in India.",
        "Quick Commerce": "10-30 minute dark-store grocery and essentials delivery platforms.",
        "E-Commerce": "Horizontal and value online retail marketplaces across India.",
        "Mobility": "Ride-hailing across bikes, autos, cabs, shared, outstation, and rentals.",
    }
    for name in config.INDUSTRY_COMPANIES:
        obj = session.query(Industry).filter_by(name=name).first()
        if not obj:
            obj = Industry(name=name, slug=slugify(name), description=descriptions.get(name, ""))
            session.add(obj)
            session.flush()
        ind_map[name] = obj

    # 2. Companies & Platforms
    comp_map: Dict[str, Company] = {}
    for ind_name, companies in config.INDUSTRY_COMPANIES.items():
        ind = ind_map[ind_name]
        for cname in companies:
            obj = session.query(Company).filter_by(name=cname).first()
            cov = config.COMPANY_DATA_COVERAGE.get(cname, {})
            theme = COMPANY_THEME.get(cname, {})
            if not obj:
                obj = Company(
                    industry_id=ind.id,
                    name=cname,
                    slug=slugify(cname),
                    accent_color=theme.get("accent", "#4F8CFF"),
                    logo_path=theme.get("logo"),
                    primary_data_class=cov.get("primary_data_class", "SYNTHETIC_DATA"),
                    coverage_note=cov.get("coverage_note", ""),
                    is_active=True,
                )
                session.add(obj)
                session.flush()
            comp_map[cname] = obj

            for ptype in ("Consumer App", "Web"):
                if not session.query(Platform).filter_by(company_id=obj.id, name=f"{cname} {ptype}").first():
                    session.add(Platform(company_id=obj.id, name=f"{cname} {ptype}", platform_type=ptype))

    # 3. Categories & Subcategories
    cat_map: Dict[tuple[str, str], Category] = {}
    subcat_map: Dict[tuple[str, str, str], Subcategory] = {}
    for ind_name, cats in TAXONOMY.items():
        ind = ind_map[ind_name]
        for cat_name, subs in cats.items():
            cobj = session.query(Category).filter_by(industry_id=ind.id, name=cat_name).first()
            if not cobj:
                cobj = Category(industry_id=ind.id, name=cat_name, slug=slugify(cat_name))
                session.add(cobj)
                session.flush()
            cat_map[(ind_name, cat_name)] = cobj

            for sname in subs:
                sobj = session.query(Subcategory).filter_by(category_id=cobj.id, name=sname).first()
                if not sobj:
                    sobj = Subcategory(category_id=cobj.id, name=sname, slug=slugify(sname))
                    session.add(sobj)
                    session.flush()
                subcat_map[(ind_name, cat_name, sname)] = sobj

    # 4. Category Mappings
    for ind_name, src_sys, src_lbl, std_cat, std_sub in CATEGORY_MAPPINGS:
        ind = ind_map[ind_name]
        cobj = cat_map[(ind_name, std_cat)]
        sobj = subcat_map.get((ind_name, std_cat, std_sub)) if std_sub else None
        exists = (
            session.query(CategoryMapping)
            .filter_by(industry_id=ind.id, source_system=src_sys, source_label=src_lbl)
            .first()
        )
        if not exists:
            session.add(
                CategoryMapping(
                    industry_id=ind.id,
                    source_system=src_sys,
                    source_label=src_lbl,
                    category_id=cobj.id,
                    subcategory_id=sobj.id if sobj else None,
                    confidence=1.0,
                )
            )

    # 5. Locations (28 States + 8 UTs + Extra Major Cities)
    loc_list: List[Location] = []
    for st_name, st_code, ltype, region, city, lat, lon, tier in INDIA_STATES_AND_UTS + EXTRA_MAJOR_CITIES:
        lobj = session.query(Location).filter_by(state_name=st_name, city_name=city).first()
        if not lobj:
            lobj = Location(
                state_name=st_name,
                state_code=st_code,
                location_type=ltype,
                region=region,
                city_name=city,
                district_name=city,
                city_tier=tier,
                latitude=lat,
                longitude=lon,
                min_sample_threshold=config.MIN_REGION_SAMPLE_SIZE,
            )
            session.add(lobj)
            session.flush()
        loc_list.append(lobj)

    # 6. Data Sources
    sources = [
        ("swiggy_kaggle", "Swiggy Restaurants Dataset (Kaggle)", "dataset", "HISTORICAL_DATASET", "ashishjangra27/swiggy-restaurants-dataset"),
        ("zomato_kaggle", "Zomato Restaurants Data (Kaggle)", "dataset", "HISTORICAL_DATASET", "shrutimehta/zomato-restaurants-data"),
        ("food_prof_kaggle", "Food Delivery Cost & Profitability (Kaggle)", "dataset", "HISTORICAL_DATASET", "romanniki/food-delivery-cost-and-profitability"),
        ("bigbasket_kaggle", "BigBasket 28k Products Proxy (Kaggle)", "dataset", "HISTORICAL_DATASET", "surajjha101/bigbasket-entire-product-list-28k-datapoints"),
        ("amazon_india_kaggle", "Amazon Sales India (Kaggle)", "dataset", "HISTORICAL_DATASET", "karkavelrajaj/amazon-sales-dataset"),
        ("flipkart_kaggle", "Flipkart Products (Kaggle)", "dataset", "HISTORICAL_DATASET", "PromptCloud/flipkart-products"),
        ("uber_kaggle", "Uber Ride Analytics Dashboard (Kaggle)", "dataset", "HISTORICAL_DATASET", "yashdevladdha/uber-ride-analytics-dashboard"),
        ("simulator_engine", "Commerce360 Event Simulator", "simulator", "SYNTHETIC_DATA", "ingestion/synthetic/simulator.py"),
        ("replay_engine", "Commerce360 Historical Replay Job", "replay", "HISTORICAL_DATASET", "ingestion/replay/replay_job.py"),
        ("open_meteo_api", "Open-Meteo Weather API", "public_api", "PUBLIC_DATA", "https://api.open-meteo.com/v1/forecast"),
        ("indian_holidays_pkg", "Indian Holiday Calendar (holidays)", "public_api", "PUBLIC_DATA", "python-holidays:IN"),
    ]
    for skey, sname, stype, dclass, ref in sources:
        if not session.query(DataSource).filter_by(source_key=skey).first():
            session.add(
                DataSource(
                    source_key=skey,
                    name=sname,
                    source_type=stype,
                    data_class=dclass,
                    url_or_ref=ref,
                    refresh_frequency="30 minutes" if stype in ("simulator", "replay", "public_api") else "One-time ETL",
                    status="Active",
                )
            )
    session.flush()
    return {
        "industries": ind_map,
        "companies": comp_map,
        "categories": cat_map,
        "subcategories": subcat_map,
        "locations": loc_list,
    }


def seed_holidays_and_weather(session: Session, locations: List[Location], end_date: date) -> None:
    """Seed Indian holidays and baseline weather observations."""
    in_hols = py_holidays.country_holidays("IN", years=[end_date.year - 1, end_date.year, end_date.year + 1])
    for hdate, hname in in_hols.items():
        if not session.query(IndianHoliday).filter_by(holiday_date=hdate).first():
            session.add(IndianHoliday(holiday_date=hdate, holiday_name=hname, data_class="PUBLIC_DATA"))

    rng = np.random.default_rng(config.RANDOM_SEED)
    major_locs = [loc for loc in locations if loc.city_tier == "Tier 1"][:8]
    for loc in major_locs:
        for d_off in range(0, 180, 3):
            obs_d = end_date - timedelta(days=d_off)
            if session.query(WeatherObservation).filter_by(location_id=loc.id, obs_date=obs_d, obs_hour=12).first():
                continue
            rain = float(max(0.0, rng.normal(2.5, 4.0))) if obs_d.month in (6, 7, 8, 9) else float(max(0.0, rng.normal(0.3, 1.0)))
            temp = float(np.clip(rng.normal(29.0, 4.5), 14.0, 43.0))
            session.add(
                WeatherObservation(
                    location_id=loc.id,
                    obs_date=obs_d,
                    obs_hour=12,
                    temperature_c=round(temp, 2),
                    precipitation_mm=round(rain, 2),
                    weather_code=61 if rain > 2.0 else 1,
                    is_rainy=rain > 2.0,
                    data_class="PUBLIC_DATA",
                )
            )


def seed_operational_and_analytics_data(
    session: Session,
    dims: Dict[str, object],
    days_back: int = 180,
) -> None:
    """Seed realistic multi-industry orders, rides, campaigns, costs, customers, experiments, and KPI snapshots."""
    if session.query(Order).count() > 0:
        return

    rng = np.random.default_rng(config.RANDOM_SEED)
    py_rng = random.Random(config.RANDOM_SEED)

    ind_map: Dict[str, Industry] = dims["industries"]  # type: ignore
    comp_map: Dict[str, Company] = dims["companies"]  # type: ignore
    cat_map: Dict[tuple[str, str], Category] = dims["categories"]  # type: ignore
    subcat_map: Dict[tuple[str, str, str], Subcategory] = dims["subcategories"]  # type: ignore
    locations: List[Location] = dims["locations"]  # type: ignore

    # Weight locations so Tier 1/2 states have strong coverage, while 4 small UTs have low coverage (<30)
    low_cov_states = {"Lakshadweep", "Ladakh", "Andaman and Nicobar Islands", "Mizoram"}
    high_cov_locs = [l for l in locations if l.state_name not in low_cov_states]
    low_cov_locs = [l for l in locations if l.state_name in low_cov_states]
    loc_weights = np.array(
        [4.5 if l.city_tier == "Tier 1" else (2.0 if l.city_tier == "Tier 2" else 0.6) for l in high_cov_locs],
        dtype=float,
    )
    loc_weights /= loc_weights.sum()

    end_date = date.today()
    start_date = end_date - timedelta(days=days_back - 1)

    # Seed sample Restaurants, Products, Drivers
    for cname in config.INDUSTRY_COMPANIES["Food Delivery"]:
        comp = comp_map[cname]
        for idx in range(12):
            loc = py_rng.choice(high_cov_locs)
            cat_name = py_rng.choice(list(TAXONOMY["Food Delivery"].keys()))
            session.add(
                Restaurant(
                    company_id=comp.id,
                    location_id=loc.id,
                    external_id=f"{comp.slug}-r-{idx+1}",
                    name=f"{cname} Partner Kitchen #{idx+1} ({loc.city_name})",
                    cuisine_raw=cat_name,
                    category_id=cat_map[("Food Delivery", cat_name)].id,
                    avg_cost_for_two=float(py_rng.choice([300, 450, 600, 750])),
                    rating=round(float(rng.uniform(3.8, 4.7)), 2),
                    rating_count=int(rng.integers(50, 2500)),
                    data_class=comp.primary_data_class,
                )
            )

    prod_ids_by_cat: Dict[tuple[int, int], List[int]] = {}
    for ind_name in ("Quick Commerce", "E-Commerce"):
        for cname in config.INDUSTRY_COMPANIES[ind_name]:
            comp = comp_map[cname]
            for cat_name, subs in TAXONOMY[ind_name].items():
                cat = cat_map[(ind_name, cat_name)]
                for s_idx, sname in enumerate(subs[:2]):
                    mrp = float(rng.integers(120, 4500)) if ind_name == "E-Commerce" else float(rng.integers(45, 650))
                    disc = float(rng.integers(5, 35))
                    prod = Product(
                        company_id=comp.id,
                        category_id=cat.id,
                        subcategory_id=subcat_map[(ind_name, cat_name, sname)].id,
                        external_id=f"{comp.slug}-p-{cat.id}-{s_idx}",
                        name=f"{sname} Essentials Pack ({cname})",
                        source_category_label=cat_name,
                        brand=f"{cname} Choice",
                        mrp=mrp,
                        selling_price=round(mrp * (1 - disc / 100.0), 2),
                        discount_pct=disc,
                        rating=round(float(rng.uniform(3.9, 4.8)), 2),
                        stock_status="low_stock" if rng.random() < 0.14 else "in_stock",
                        data_class=comp.primary_data_class,
                    )
                    session.add(prod)
                    session.flush()
                    prod_ids_by_cat.setdefault((comp.id, cat.id), []).append(prod.id)

    drivers_by_comp: Dict[int, List[Driver]] = {}
    for cname in config.INDUSTRY_COMPANIES["Mobility"]:
        comp = comp_map[cname]
        for i in range(15):
            loc = py_rng.choice(high_cov_locs)
            drv = Driver(
                company_id=comp.id,
                location_id=loc.id,
                driver_code=f"DRV-{comp.slug[:3].upper()}-{1000+i}",
                vehicle_type=py_rng.choice(["Bike", "Auto", "Mini", "Sedan", "SUV"]),
                rating=round(float(rng.uniform(4.3, 4.95)), 2),
                is_active=True,
                data_class=comp.primary_data_class,
            )
            session.add(drv)
            session.flush()
            drivers_by_comp.setdefault(comp.id, []).append(drv)

    # Company volume & behavioral profiles (for realistic differentiation)
    company_profiles = {
        "Zomato": {"daily_base": 14, "aov": 410, "cancel": 0.04, "ret": 0.0, "eta": 31, "rating": 4.32, "disc": 0.12},
        "Swiggy": {"daily_base": 13, "aov": 395, "cancel": 0.045, "ret": 0.0, "eta": 29, "rating": 4.28, "disc": 0.13},
        "magicpin": {"daily_base": 5, "aov": 320, "cancel": 0.06, "ret": 0.0, "eta": 36, "rating": 4.05, "disc": 0.18},
        "EatSure": {"daily_base": 4, "aov": 440, "cancel": 0.035, "ret": 0.0, "eta": 33, "rating": 4.38, "disc": 0.11},
        "Domino's India": {"daily_base": 6, "aov": 510, "cancel": 0.03, "ret": 0.0, "eta": 26, "rating": 4.25, "disc": 0.10},
        "Pizza Hut India": {"daily_base": 4, "aov": 540, "cancel": 0.04, "ret": 0.0, "eta": 34, "rating": 4.08, "disc": 0.14},
        "Blinkit": {"daily_base": 11, "aov": 520, "cancel": 0.025, "ret": 0.015, "eta": 13, "rating": 4.45, "disc": 0.09},
        "Zepto": {"daily_base": 9, "aov": 490, "cancel": 0.028, "ret": 0.018, "eta": 12, "rating": 4.40, "disc": 0.11},
        "Swiggy Instamart": {"daily_base": 8, "aov": 505, "cancel": 0.03, "ret": 0.016, "eta": 15, "rating": 4.34, "disc": 0.10},
        "Amazon India": {"daily_base": 10, "aov": 1650, "cancel": 0.04, "ret": 0.085, "eta": 1800, "rating": 4.35, "disc": 0.16},
        "Flipkart": {"daily_base": 9, "aov": 1480, "cancel": 0.05, "ret": 0.115, "eta": 2100, "rating": 4.22, "disc": 0.19},
        "Meesho": {"daily_base": 7, "aov": 590, "cancel": 0.075, "ret": 0.165, "eta": 3200, "rating": 4.02, "disc": 0.22},
        "Uber": {"daily_base": 11, "aov": 245, "cancel": 0.085, "ret": 0.0, "eta": 6, "rating": 4.48, "disc": 0.07},
        "Ola": {"daily_base": 9, "aov": 225, "cancel": 0.105, "ret": 0.0, "eta": 7.5, "rating": 4.18, "disc": 0.09},
        "Rapido": {"daily_base": 10, "aov": 105, "cancel": 0.07, "ret": 0.0, "eta": 4.5, "rating": 4.35, "disc": 0.08},
    }

    customer_pool = [f"CUST_{i:05d}" for i in range(1, 751)]
    seen_cust_company: set[tuple[str, int]] = set()
    cust_stats: Dict[tuple[str, int, int], List[float]] = {}  # (cust, ind_id, comp_id) -> [last_days, freq, spend]

    order_counter = 0
    ride_counter = 0

    for d_idx in range(days_back):
        cur_date = start_date + timedelta(days=d_idx)
        # Gentle upward trend + weekly seasonality (higher on Fri/Sat/Sun)
        trend_mult = 0.85 + 0.35 * (d_idx / max(1, days_back - 1))
        dow_mult = 1.22 if cur_date.weekday() in (4, 5, 6) else 0.94

        # Non-Mobility industries -> Orders
        for ind_name in ("Food Delivery", "Quick Commerce", "E-Commerce"):
            ind = ind_map[ind_name]
            cat_names = list(TAXONOMY[ind_name].keys())
            for cname in config.INDUSTRY_COMPANIES[ind_name]:
                comp = comp_map[cname]
                prof = company_profiles[cname]
                n_orders = max(1, int(rng.poisson(prof["daily_base"] * 0.55 * trend_mult * dow_mult)))

                for _ in range(n_orders):
                    order_counter += 1
                    loc = high_cov_locs[int(rng.choice(len(high_cov_locs), p=loc_weights))]
                    cat_name = py_rng.choice(cat_names)
                    cat = cat_map[(ind_name, cat_name)]
                    sub_name = py_rng.choice(TAXONOMY[ind_name][cat_name])
                    subcat = subcat_map[(ind_name, cat_name, sub_name)]
                    cust = py_rng.choice(customer_pool)

                    is_new = (cust, comp.id) not in seen_cust_company
                    seen_cust_company.add((cust, comp.id))

                    gross = float(max(70.0, rng.normal(prof["aov"], prof["aov"] * 0.28)))
                    disc = round(gross * float(max(0.0, rng.normal(prof["disc"], 0.04))), 2)
                    net = round(max(40.0, gross - disc), 2)
                    is_cancel = bool(rng.random() < prof["cancel"])
                    is_ret = bool((not is_cancel) and (rng.random() < prof["ret"]))
                    status = "cancelled" if is_cancel else ("returned" if is_ret else "delivered")
                    del_min = round(float(max(5.0, rng.normal(prof["eta"], prof["eta"] * 0.18))), 1)
                    rating = None if is_cancel else round(float(np.clip(rng.normal(prof["rating"], 0.35), 2.2, 5.0)), 2)

                    hour = int(py_rng.choice([12, 13, 19, 20, 21, 10, 16, 22]))
                    ots = datetime(cur_date.year, cur_date.month, cur_date.day, hour, int(rng.integers(0, 60)))
                    oref = f"ORD-{comp.slug[:4].upper()}-{cur_date.strftime('%y%m%d')}-{order_counter:06d}"

                    ord_obj = Order(
                        order_ref=oref,
                        industry_id=ind.id,
                        company_id=comp.id,
                        location_id=loc.id,
                        category_id=cat.id,
                        subcategory_id=subcat.id,
                        customer_anon_id=cust,
                        order_timestamp=ots,
                        order_date=cur_date,
                        gross_amount=round(gross, 2),
                        discount_amount=disc,
                        net_amount=net,
                        delivery_fee=round(float(py_rng.choice([0, 19, 29, 39])), 2),
                        platform_commission=round(net * 0.21, 2),
                        payment_method=py_rng.choice(["UPI", "Card", "Wallet", "COD"]),
                        order_status=status,
                        is_cancelled=is_cancel,
                        is_returned=is_ret,
                        rating=rating,
                        delivery_minutes=del_min,
                        is_new_customer=is_new,
                        data_class=comp.primary_data_class,
                    )
                    session.add(ord_obj)

                    # Customer aggregation
                    days_ago = (end_date - cur_date).days
                    key = (cust, ind.id, comp.id)
                    if key not in cust_stats:
                        cust_stats[key] = [float(days_ago), 1.0, net]
                    else:
                        cust_stats[key][0] = min(cust_stats[key][0], float(days_ago))
                        cust_stats[key][1] += 1.0
                        cust_stats[key][2] += net

        # Mobility -> Rides
        mob_ind = ind_map["Mobility"]
        mob_cats = list(TAXONOMY["Mobility"].keys())
        for cname in config.INDUSTRY_COMPANIES["Mobility"]:
            comp = comp_map[cname]
            prof = company_profiles[cname]
            n_rides = max(1, int(rng.poisson(prof["daily_base"] * 0.55 * trend_mult * dow_mult)))
            for _ in range(n_rides):
                ride_counter += 1
                loc = high_cov_locs[int(rng.choice(len(high_cov_locs), p=loc_weights))]
                cat_name = py_rng.choice(mob_cats)
                cat = cat_map[("Mobility", cat_name)]
                cust = py_rng.choice(customer_pool)
                drv = py_rng.choice(drivers_by_comp[comp.id])

                dist = round(float(max(1.2, rng.gamma(2.5, 3.2))), 2)
                dur = round(dist * float(rng.uniform(2.3, 4.2)), 1)
                fare = round(float(max(35.0, prof["aov"] * (0.45 + dist / 10.0))), 2)
                disc = round(fare * prof["disc"], 2)
                net_fare = round(max(25.0, fare - disc), 2)
                is_cancel = bool(rng.random() < prof["cancel"])
                status = "cancelled" if is_cancel else "completed"
                rating = None if is_cancel else round(float(np.clip(rng.normal(prof["rating"], 0.3), 2.5, 5.0)), 2)

                hour = int(py_rng.choice([8, 9, 10, 17, 18, 19, 20, 14, 22]))
                rts = datetime(cur_date.year, cur_date.month, cur_date.day, hour, int(rng.integers(0, 60)))
                rref = f"RIDE-{comp.slug[:3].upper()}-{cur_date.strftime('%y%m%d')}-{ride_counter:06d}"

                session.add(
                    Ride(
                        ride_ref=rref,
                        company_id=comp.id,
                        location_id=loc.id,
                        category_id=cat.id,
                        driver_id=drv.id,
                        customer_anon_id=cust,
                        ride_timestamp=rts,
                        ride_date=cur_date,
                        distance_km=dist,
                        duration_minutes=dur,
                        surge_multiplier=round(float(py_rng.choice([1.0, 1.0, 1.2, 1.5])), 2),
                        fare_amount=fare,
                        discount_amount=disc,
                        net_fare=net_fare,
                        ride_status=status,
                        is_cancelled=is_cancel,
                        rating=rating,
                        data_class=comp.primary_data_class,
                    )
                )
                days_ago = (end_date - cur_date).days
                key = (cust, mob_ind.id, comp.id)
                if key not in cust_stats:
                    cust_stats[key] = [float(days_ago), 1.0, net_fare]
                else:
                    cust_stats[key][0] = min(cust_stats[key][0], float(days_ago))
                    cust_stats[key][1] += 1.0
                    cust_stats[key][2] += net_fare

    # Add small sample orders (< threshold) for low-coverage UTs to validate low-coverage flags
    for loc in low_cov_locs:
        for idx in range(6):
            order_counter += 1
            comp = comp_map["Amazon India"]
            cat = cat_map[("E-Commerce", "Electronics")]
            cur_date = end_date - timedelta(days=idx * 5)
            session.add(
                Order(
                    order_ref=f"ORD-LOW-{loc.state_code}-{order_counter:06d}",
                    industry_id=ind_map["E-Commerce"].id,
                    company_id=comp.id,
                    location_id=loc.id,
                    category_id=cat.id,
                    customer_anon_id=py_rng.choice(customer_pool),
                    order_timestamp=datetime(cur_date.year, cur_date.month, cur_date.day, 15, 0),
                    order_date=cur_date,
                    gross_amount=1499.0,
                    discount_amount=150.0,
                    net_amount=1349.0,
                    delivery_fee=0.0,
                    platform_commission=220.0,
                    payment_method="UPI",
                    order_status="delivered",
                    is_cancelled=False,
                    is_returned=False,
                    rating=4.3,
                    delivery_minutes=2400.0,
                    is_new_customer=False,
                    data_class="SYNTHETIC_DATA",
                )
            )

    session.flush()

    # Seed sample live status events for Live Tracking Center demo
    sample_orders = session.query(Order).order_by(Order.id.desc()).limit(20).all()
    for ord_obj in sample_orders:
        ind_name = next(k for k, v in ind_map.items() if v.id == ord_obj.industry_id)
        flow = config.STATUS_FLOWS[ind_name][:-1]
        for step_idx, st_label in enumerate(flow[:4]):
            session.add(
                OrderStatusEvent(
                    order_ref=ord_obj.order_ref,
                    industry_id=ord_obj.industry_id,
                    company_id=ord_obj.company_id,
                    status=st_label,
                    event_timestamp=ord_obj.order_timestamp + timedelta(minutes=step_idx * 6),
                    notes="Demo simulator lifecycle event",
                    data_class="SYNTHETIC_DATA",
                )
            )
    sample_rides = session.query(Ride).order_by(Ride.id.desc()).limit(10).all()
    for r_obj in sample_rides:
        for step_idx, st_label in enumerate(config.STATUS_FLOWS["Mobility"][:4]):
            session.add(
                RideStatusEvent(
                    ride_ref=r_obj.ride_ref,
                    company_id=r_obj.company_id,
                    status=st_label,
                    event_timestamp=r_obj.ride_timestamp + timedelta(minutes=step_idx * 4),
                    notes="Demo simulator ride event",
                    data_class="SYNTHETIC_DATA",
                )
            )

    # Seed Marketing Campaigns & Daily Metrics (attributed vs incremental kept strictly separate)
    channels = ["Search Ads", "Social & Video", "In-App Coupons", "Push & CRM"]
    for cname, comp in comp_map.items():
        for ch_idx, channel in enumerate(channels[:2]):
            camp = MarketingCampaign(
                company_id=comp.id,
                campaign_name=f"{cname} {channel} Growth Q4",
                channel=channel,
                start_date=start_date,
                end_date=end_date,
                budget=float(rng.integers(250000, 900000)),
                data_class="SYNTHETIC_DATA",
            )
            session.add(camp)
            session.flush()
            for d_off in range(0, 60):
                mdate = end_date - timedelta(days=d_off)
                impr = int(rng.integers(12000, 85000))
                clicks = int(impr * rng.uniform(0.018, 0.045))
                conv = max(5, int(clicks * rng.uniform(0.06, 0.16)))
                spend = round(float(clicks * rng.uniform(3.5, 9.0)), 2)
                attr_rev = round(float(conv * company_profiles[cname]["aov"] * rng.uniform(0.95, 1.3)), 2)
                incr_rev = round(attr_rev * float(rng.uniform(0.55, 0.78)), 2)
                session.add(
                    CampaignMetric(
                        campaign_id=camp.id,
                        metric_date=mdate,
                        impressions=impr,
                        clicks=clicks,
                        conversions=conv,
                        spend=spend,
                        attributed_revenue=attr_rev,
                        incremental_revenue=incr_rev,
                        new_customers=int(conv * 0.38),
                        repeat_orders=int(conv * 0.62),
                        data_class="SYNTHETIC_DATA",
                    )
                )

    # Seed Cost Records & Profitability Snapshots (Restaurant unit vs Platform estimate)
    for cname, comp in comp_map.items():
        prof = company_profiles[cname]
        gross = prof["aov"] * 500.0
        net = gross * (1.0 - prof["disc"])
        food_or_cogs = net * (0.42 if comp.industry_id == ind_map["Food Delivery"].id else 0.58)
        pkg = net * 0.04
        plat_fee = net * 0.21
        promo = gross * prof["disc"] * 0.5
        deliv = net * 0.09
        other = net * 0.03
        total_var = food_or_cogs + pkg + plat_fee + promo + deliv + other
        contrib = net - total_var
        session.add(
            CostRecord(
                company_id=comp.id,
                record_date=end_date,
                cost_scope="restaurant_unit" if comp.industry_id == ind_map["Food Delivery"].id else "unit_economics",
                cogs_or_food_cost=round(food_or_cogs, 2),
                packaging_cost=round(pkg, 2),
                platform_fee=round(plat_fee, 2),
                promo_discount_cost=round(promo, 2),
                delivery_logistics_cost=round(deliv, 2),
                other_variable_cost=round(other, 2),
                tag_status="estimated" if cname in ("Zomato", "Swiggy") else "assumed",
                data_class="ESTIMATED_METRIC",
            )
        )
        session.add(
            ProfitabilitySnapshot(
                period_date=end_date,
                company_id=comp.id,
                gross_revenue=round(gross, 2),
                net_revenue=round(net, 2),
                gross_margin_pct=round(((net - food_or_cogs) / net) * 100, 2),
                contribution_margin=round(contrib, 2),
                contribution_margin_pct=round((contrib / net) * 100, 2),
                marketing_roi=round(float(rng.uniform(1.8, 4.1)), 2),
                cost_per_order=round(total_var / 500.0, 2),
                tag_status="estimated",
                data_class="ESTIMATED_METRIC",
            )
        )

    # Seed CustomerMetrics (RFM + KMeans-like clusters)
    for (cust_id, ind_id, comp_id), (recency, freq, mon) in cust_stats.items():
        if recency <= 14 and freq >= 4:
            seg, clus, risk = "Champions", 0, 0.08
        elif recency <= 30 and freq >= 2:
            seg, clus, risk = "Loyal", 1, 0.18
        elif recency <= 45:
            seg, clus, risk = "Potential Loyalist", 2, 0.34
        else:
            seg, clus, risk = "At Risk", 3, 0.72
        clv = round(mon * (1.4 + 0.25 * min(freq, 8)), 2)
        session.add(
            CustomerMetric(
                customer_anon_id=cust_id,
                industry_id=ind_id,
                company_id=comp_id,
                recency_days=int(recency),
                frequency=int(freq),
                monetary_value=round(mon, 2),
                rfm_segment=seg,
                cluster_id=clus,
                predicted_clv=clv,
                churn_risk=risk,
                data_class="ESTIMATED_METRIC",
            )
        )

    # Seed CompanyPerformance (10 competitive dimensions)
    for cname, comp in comp_map.items():
        prof = company_profiles[cname]
        session.add(
            CompanyPerformance(
                period_date=end_date,
                industry_id=comp.industry_id,
                company_id=comp.id,
                pricing_score=round(float(rng.uniform(65, 92)), 1),
                delivery_speed_score=round(float(rng.uniform(68, 95)), 1),
                availability_score=round(float(rng.uniform(70, 94)), 1),
                rating_score=round((prof["rating"] / 5.0) * 100.0, 1),
                offers_score=round(float(rng.uniform(62, 91)), 1),
                coverage_score=round(float(rng.uniform(60, 95)), 1),
                transactions_score=round(float(rng.uniform(64, 96)), 1),
                retention_score=round(float(rng.uniform(60, 90)), 1),
                marketing_efficiency_score=round(float(rng.uniform(62, 88)), 1),
                financial_contribution_score=round(float(rng.uniform(55, 86)), 1),
                data_class="ESTIMATED_METRIC",
            )
        )

    # Seed A/B Experiments (Section 13)
    exp_defs = [
        (
            "10% vs 20% Weekend Discount",
            "Food Delivery",
            "Zomato",
            "A 20% discount lifts conversion, but 10% yields higher contribution margin per customer.",
            "contribution_per_customer",
            ("10% Discount (Control)", 0.145, 410.0, 52.0),
            ("20% Discount (Variant)", 0.172, 425.0, 41.0),
        ),
        (
            "Free vs Paid Delivery Threshold Rs 199",
            "Quick Commerce",
            "Blinkit",
            "Free delivery above Rs 199 increases basket size and net contribution per customer.",
            "contribution_per_customer",
            ("Paid Delivery Rs 25 (Control)", 0.210, 460.0, 48.0),
            ("Free Delivery >=199 (Variant)", 0.248, 545.0, 59.5),
        ),
        (
            "One-Click UPI Checkout Redesign",
            "E-Commerce",
            "Flipkart",
            "Streamlined UPI intent checkout lowers cart abandonment and increases contribution.",
            "contribution_per_customer",
            ("Legacy Checkout (Control)", 0.112, 1450.0, 130.0),
            ("One-Click UPI (Variant)", 0.136, 1480.0, 152.0),
        ),
        (
            "Peak Rain Driver Surge Incentive",
            "Mobility",
            "Uber",
            "Targeted peak-hour driver incentives reduce cancellations and boost completed ride margin.",
            "contribution_per_customer",
            ("Standard Dispatch (Control)", 0.780, 240.0, 38.0),
            ("Peak Driver Bonus (Variant)", 0.845, 252.0, 44.5),
        ),
    ]
    for ename, ind_name, cname, hyp, pmet, ctrl, var in exp_defs:
        exp = Experiment(
            name=ename,
            industry_id=ind_map[ind_name].id,
            company_id=comp_map[cname].id,
            hypothesis=hyp,
            primary_metric=pmet,
            status="completed",
            start_date=end_date - timedelta(days=21),
            planned_days=14,
            alpha=0.05,
            power=0.80,
            data_class="SYNTHETIC_DATA",
        )
        session.add(exp)
        session.flush()
        v_ctrl = ExperimentVariant(experiment_id=exp.id, variant_name=ctrl[0], is_control=True, traffic_split=0.5)
        v_var = ExperimentVariant(experiment_id=exp.id, variant_name=var[0], is_control=False, traffic_split=0.5)
        session.add_all([v_ctrl, v_var])
        session.flush()

        for uid in range(1, 601):
            cust_id = f"EXP_CUST_{exp.id}_{uid:04d}"
            is_c = uid % 2 == 0
            v_obj = v_ctrl if is_c else v_var
            conv_p, aov_m, contrib_m = (ctrl[1], ctrl[2], ctrl[3]) if is_c else (var[1], var[2], var[3])
            session.add(
                ExperimentAssignment(
                    experiment_id=exp.id,
                    variant_id=v_obj.id,
                    customer_anon_id=cust_id,
                    assigned_at=datetime.utcnow() - timedelta(days=14),
                    data_class="SYNTHETIC_DATA",
                )
            )
            converted = bool(rng.random() < conv_p)
            oval = round(float(max(50.0, rng.normal(aov_m, aov_m * 0.2))), 2) if converted else 0.0
            cval = round(float(rng.normal(contrib_m, max(8.0, contrib_m * 0.25))), 2) if converted else 0.0
            session.add(
                ExperimentEvent(
                    experiment_id=exp.id,
                    variant_id=v_obj.id,
                    customer_anon_id=cust_id,
                    converted=converted,
                    order_value=oval,
                    contribution_value=cval,
                    event_timestamp=datetime.utcnow() - timedelta(days=int(rng.integers(1, 14))),
                    data_class="SYNTHETIC_DATA",
                )
            )

    # Seed initial IngestionLog, DataQualityResult, RefreshHistory
    now = datetime.utcnow()
    ilog = IngestionLog(
        job_name="initial_platform_seed",
        status="SUCCESS",
        records_read=order_counter + ride_counter,
        records_inserted=order_counter + ride_counter,
        records_updated=0,
        records_rejected=0,
        message="Initial multi-industry historical & synthetic baseline seeded.",
        started_at=now - timedelta(seconds=12),
        finished_at=now,
    )
    session.add(ilog)
    session.flush()

    for chk, val, thr in [
        ("null_rate_orders", 0.0, 0.05),
        ("duplicate_order_refs", 0.0, 0.0),
        ("referential_integrity", 1.0, 1.0),
        ("positive_amounts", 1.0, 1.0),
    ]:
        session.add(
            DataQualityResult(
                ingestion_log_id=ilog.id,
                table_name="orders",
                check_name=chk,
                passed=True,
                metric_value=val,
                threshold_value=thr,
                details="Passed initial baseline validation",
            )
        )

    session.add(
        RefreshHistory(
            run_id=f"seed-{now.strftime('%Y%m%d%H%M%S')}",
            trigger_type="initial_seed",
            status="SUCCESS",
            sources_succeeded=11,
            sources_failed=0,
            started_at=now - timedelta(seconds=12),
            finished_at=now,
            next_scheduled_at=now + timedelta(minutes=30),
            summary="Baseline database populated across all 4 industries and 15 companies.",
        )
    )
    session.flush()


def seed_all() -> None:
    """Initialize schema and seed all baseline data."""
    init_db()
    with session_scope(readonly=False) as session:
        dims = seed_master_dimensions(session)
        seed_holidays_and_weather(session, dims["locations"], date.today())  # type: ignore
        seed_operational_and_analytics_data(session, dims, days_back=180)


if __name__ == "__main__":
    seed_all()
    print("Commerce360 database initialized and seeded successfully.")
