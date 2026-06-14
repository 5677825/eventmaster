# fixtures for the test suite
# each test gets its own fresh db so nothing bleeds between them

import os
import tempfile

import pytest

from app import create_app
from app.db import init_db, seed_db


@pytest.fixture
def app():
    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    app = create_app({"TESTING": True, "DATABASE": db_path, "SECRET_KEY": "test"})

    with app.app_context():
        init_db()
        seed_db()

    yield app

    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login(client):
    """Helper to log a demo user in by role."""
    emails = {
        "organiser": "organiser@brightevents.test",
        "coordinator": "coordinator@brightevents.test",
        "administrator": "admin@brightevents.test",
    }

    def _login(role="organiser"):
        return client.post(
            "/login",
            data={
                "email": emails[role],
                "password": "WM278!",
            },
            follow_redirects=True,
        )

    return _login
