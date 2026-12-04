"""
Commerce360 Event Simulator:
Generates synthetic orders, rides, status lifecycle events, and experiment events
per refresh cycle, strictly tagged data_class='SYNTHETIC_DATA'.
"""
from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta
from typing import Dict, List

import numpy as np
import pandas as pd
from faker import Faker
from sqlalchemy.orm import Session

import config
from backend.models.orm import (
    Category,
    Company,
    DataSource,
    Experiment,
    ExperimentEvent,
    ExperimentVariant,
    Industry,
    Location,
    Order,
    OrderStatusEvent,
    Ride,
    RideStatusEvent,
)
from ingestion.quality import record_ingestion_and_quality, run_dataframe_quality_checks


def run_simulation_cycle(
    session: Session,
    orders_per_cycle: int = 18,
    rides_per_cycle: int = 8,
    seed: int | None = None,
) -> Dict[str, int]:
    """Generate a deterministic or time-stepped batch of synthetic transactions & status events."""
    started = datetime.utcnow()
    use_seed = seed if seed is not None else int(datetime.utcnow().timestamp()) % 100000
    rng = np.random.default_rng(use_seed)
    py_rng = random.Random(use_seed)
    fake = Faker("en_IN")
    Faker.seed(use_seed)

    industries = {i.name: i for i in session.query(Industry).all()}
    companies = session.query(Company).all()
    locations = session.query(Location).filter(Location.city_tier.in_(["Tier 1", "Tier 2"])).all()
    if not industries or not companies or not locations:
        return {"orders": 0, "rides": 0, "events": 0}

    cats_by_ind: Dict[int, List[Category]] = {}
    for c in session.query(Category).all():
        cats_by_ind.setdefault(c.industry_id, []).append(c)

    non_mob_companies = [c for c in companies if c.industry_id != industries["Mobility"].id]
    mob_companies = [c for c in companies if c.industry_id == industries["Mobility"].id]

    now = datetime.now()
    order_rows = []
    status_event_count = 0

    for _ in range(orders_per_cycle):
        comp = py_rng.choice(non_mob_companies)
        ind_name = next(k for k, v in industries.items() if v.id == comp.industry_id)
        cat = py_rng.choice(cats_by_ind[comp.industry_id])
        loc = py_rng.choice(locations)
        oref = f"SIM-{comp.slug[:4].upper()}-{uuid.uuid4().hex[:10].upper()}"
        gross = round(float(max(95.0, rng.normal(480.0 if ind_name != "E-Commerce" else 1320.0, 180.0))), 2)
        disc = round(gross * float(rng.uniform(0.05, 0.20)), 2)
        net = round(max(50.0, gross - disc), 2)
        flow = config.STATUS_FLOWS[ind_name]
        cur_status = py_rng.choice(flow[:-1])
        is_cancel = cur_status == "cancelled"

        order_rows.append(
            {
                "order_ref": oref,
                "industry_id": comp.industry_id,
                "company_id": comp.id,
                "location_id": loc.id,
                "category_id": cat.id,
                "customer_anon_id": f"CUST_{py_rng.randint(1, 900):05d}",
                "order_timestamp": now,
                "order_date": now.date(),
                "gross_amount": gross,
                "discount_amount": disc,
                "net_amount": net,
                "delivery_fee": float(py_rng.choice([0, 19, 29])),
                "platform_commission": round(net * 0.20, 2),
                "payment_method": py_rng.choice(["UPI", "Card", "Wallet", "COD"]),
                "order_status": cur_status,
                "is_cancelled": is_cancel,
                "is_returned": cur_status == "returned",
                "rating": round(float(np.clip(rng.normal(4.3, 0.35), 2.5, 5.0)), 2),
                "delivery_minutes": round(float(rng.uniform(11, 38)), 1),
                "is_new_customer": bool(rng.random() < 0.22),
                "data_class": "SYNTHETIC_DATA",
            }
        )

    df_orders = pd.DataFrame(order_rows)
    q_reports = run_dataframe_quality_checks(
        df_orders,
        table_name="orders",
        required_cols=["order_ref", "company_id", "location_id", "category_id", "gross_amount", "net_amount", "data_class"],
        unique_col="order_ref",
        positive_cols=["gross_amount", "net_amount"],
    )

    for row in order_rows:
        session.add(Order(**row))
        ind_name = next(k for k, v in industries.items() if v.id == row["industry_id"])
        flow = config.STATUS_FLOWS[ind_name]
        upto = flow.index(row["order_status"]) + 1 if row["order_status"] in flow else 2
        for idx, st_label in enumerate(flow[: min(upto, 4)]):
            session.add(
                OrderStatusEvent(
                    order_ref=row["order_ref"],
                    industry_id=row["industry_id"],
                    company_id=row["company_id"],
                    status=st_label,
                    event_timestamp=now - timedelta(minutes=(upto - idx) * 4),
                    notes=f"Simulated lifecycle step via {fake.city()}",
                    data_class="SYNTHETIC_DATA",
                )
            )
            status_event_count += 1

    # Simulated Mobility rides
    ride_count = 0
    for _ in range(rides_per_cycle):
        if not mob_companies:
            break
        comp = py_rng.choice(mob_companies)
        cat = py_rng.choice(cats_by_ind[comp.industry_id])
        loc = py_rng.choice(locations)
        rref = f"SIMRIDE-{comp.slug[:3].upper()}-{uuid.uuid4().hex[:10].upper()}"
        dist = round(float(max(1.5, rng.gamma(2.4, 3.0))), 2)
        fare = round(float(max(45.0, 40.0 + dist * 16.5)), 2)
        cur_status = py_rng.choice(config.STATUS_FLOWS["Mobility"][:-1])
        session.add(
            Ride(
                ride_ref=rref,
                company_id=comp.id,
                location_id=loc.id,
                category_id=cat.id,
                customer_anon_id=f"CUST_{py_rng.randint(1, 900):05d}",
                ride_timestamp=now,
                ride_date=now.date(),
                distance_km=dist,
                duration_minutes=round(dist * 3.1, 1),
                surge_multiplier=1.0,
                fare_amount=fare,
                discount_amount=round(fare * 0.08, 2),
                net_fare=round(fare * 0.92, 2),
                ride_status=cur_status,
                is_cancelled=cur_status == "cancelled",
                rating=round(float(np.clip(rng.normal(4.35, 0.3), 2.5, 5.0)), 2),
                data_class="SYNTHETIC_DATA",
            )
        )
        session.add(
            RideStatusEvent(
                ride_ref=rref,
                company_id=comp.id,
                status=cur_status,
                event_timestamp=now,
                notes="Simulated ride status event",
                data_class="SYNTHETIC_DATA",
            )
        )
        ride_count += 1
        status_event_count += 1

    # Simulated experiment events for running experiments
    for exp in session.query(Experiment).limit(2).all():
        variants = session.query(ExperimentVariant).filter_by(experiment_id=exp.id).all()
        if len(variants) >= 2:
            for _ in range(4):
                v = py_rng.choice(variants)
                conv = bool(rng.random() < (0.16 if not v.is_control else 0.14))
                session.add(
                    ExperimentEvent(
                        experiment_id=exp.id,
                        variant_id=v.id,
                        customer_anon_id=f"EXP_SIM_{uuid.uuid4().hex[:8]}",
                        converted=conv,
                        order_value=round(float(rng.normal(420, 80)), 2) if conv else 0.0,
                        contribution_value=round(float(rng.normal(48, 12)), 2) if conv else 0.0,
                        event_timestamp=now,
                        data_class="SYNTHETIC_DATA",
                    )
                )

    ds = session.query(DataSource).filter_by(source_key="simulator_engine").first()
    record_ingestion_and_quality(
        session=session,
        job_name="simulator_cycle",
        status="SUCCESS",
        records_read=len(order_rows) + ride_count,
        records_inserted=len(order_rows) + ride_count,
        message=f"Simulated {len(order_rows)} orders, {ride_count} rides, {status_event_count} status events.",
        started_at=started,
        quality_reports=q_reports,
        table_name="orders",
        data_source_id=ds.id if ds else None,
    )
    return {"orders": len(order_rows), "rides": ride_count, "events": status_event_count}
