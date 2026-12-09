import os
import pathlib

DB = pathlib.Path(__file__).parent / "_test.db"
DB.unlink(missing_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{DB.as_posix()}"
os.environ["REPLAY_ENABLED"] = "false"
os.environ.pop("DB_HOSTADDR", None)
os.environ["DB_HOSTADDR"] = ""

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def plant_db():
    from app.core.db import get_engine
    from app.models import Base
    from app.services.fleet import get_fleet

    Base.metadata.create_all(get_engine())
    fleet = get_fleet()
    fleet.seed()
    return fleet


@pytest.fixture(scope="session")
def client(plant_db):
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)
