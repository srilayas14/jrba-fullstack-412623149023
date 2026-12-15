
import sqlite3
import pytest
import app as app_module
from pathlib import Path


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_arena.db"

    monkeypatch.setattr(app_module, "DATABASE_PATH", str(db_path))

    base_dir = Path(app_module.BASE_DIR)

    with sqlite3.connect(db_path) as db:
        db.executescript((base_dir / "schema.sql").read_text())
        db.executescript((base_dir / "seed.sql").read_text())

    app_module.app.config["TESTING"] = True

    with app_module.app.test_client() as test_client:
        yield test_client
