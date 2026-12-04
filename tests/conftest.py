"""
Shared pytest fixture: isolated temporary SQLite database seeded with Commerce360 baseline data.
"""
from __future__ import annotations

import os
import pytest

from backend.database import reset_engines
from database.seed_data import seed_all


@pytest.fixture(scope="session", autouse=True)
def isolated_test_db(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("c360_db") / "test_commerce360.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    os.environ["READONLY_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    os.environ["DB_DIALECT"] = "sqlite"
    reset_engines()
    seed_all()
    yield db_path
    reset_engines()
