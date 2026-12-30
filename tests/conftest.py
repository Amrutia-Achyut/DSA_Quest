from datetime import date
import pytest

from app import create_app
from app.clock import FixedClock


DAY_0 = date(2026, 1, 1)


@pytest.fixture
def fixed_clock():
    return FixedClock(DAY_0)


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test_dsa_quest.db"


@pytest.fixture
def app(fixed_clock, db_path):
    application = create_app(
        clock=fixed_clock,
        config_overrides={"TESTING": True, "DB_PATH": str(db_path)},
    )
    return application


@pytest.fixture
def client(app):
    return app.test_client()
