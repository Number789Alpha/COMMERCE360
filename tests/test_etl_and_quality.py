"""ETL quality validation, simulator, replay, and pipeline tests."""
from __future__ import annotations

import pandas as pd
import pytest

from backend.database import session_scope
from ingestion.quality import run_dataframe_quality_checks
from ingestion.replay.replay_job import run_replay_slice
from ingestion.synthetic.simulator import run_simulation_cycle


def test_quality_checks_pass_and_fail_loudly():
    good = pd.DataFrame({"order_ref": ["A1", "A2"], "net_amount": [100.0, 200.0]})
    reps = run_dataframe_quality_checks(good, "orders", ["order_ref", "net_amount"], unique_col="order_ref", positive_cols=["net_amount"])
    assert all(r.passed for r in reps)

    bad = pd.DataFrame({"order_ref": ["A1", "A1"], "net_amount": [-5.0, 10.0]})
    with pytest.raises(ValueError):
        run_dataframe_quality_checks(bad, "orders", ["order_ref", "net_amount"], unique_col="order_ref", positive_cols=["net_amount"])


def test_simulator_and_replay_tag_data_class():
    with session_scope(readonly=False) as s:
        sim_res = run_simulation_cycle(s, orders_per_cycle=4, rides_per_cycle=2, seed=42)
        rep_res = run_replay_slice(s, slice_size=3)

    assert sim_res["orders"] == 4
    assert sim_res["rides"] == 2
    assert rep_res["replayed_orders"] == 3
