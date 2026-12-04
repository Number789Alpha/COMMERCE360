"""Database, taxonomy, geography (28 states + 8 UTs), and read-only enforcement tests."""
from __future__ import annotations

import pytest
from sqlalchemy import text

import config
from backend.database import get_engine
from backend.models.orm import Category, Company, Industry, Location
from backend.database import session_scope
from database.taxonomy.taxonomy import resolve_category


def test_seed_counts_and_industries():
    with session_scope(readonly=True) as s:
        inds = s.query(Industry).all()
        comps = s.query(Company).all()
        cats = s.query(Category).all()
        locs = s.query(Location).all()
        states_uts = {(l.state_name, l.location_type) for l in locs}

    assert len(inds) == 4
    assert len(comps) == 15
    assert len(cats) == 31
    assert len([x for x in states_uts if x[1] == "State"]) == 28
    assert len([x for x in states_uts if x[1] == "Union Territory"]) == 8


def test_category_mapping_resolution():
    assert resolve_category("Quick Commerce", "Beauty & Hygiene", "bigbasket") == "Personal Care"
    assert resolve_category("Food Delivery", "Pizza", "zomato") == "Fast Food"
    assert resolve_category("Mobility", "Go Mini", "uber_analytics") == "Economy Cabs"


def test_readonly_engine_blocks_writes():
    ro_eng = get_engine(readonly=True)
    with pytest.raises(Exception):
        with ro_eng.connect() as conn:
            conn.execute(text("DELETE FROM industries WHERE id = -999"))
