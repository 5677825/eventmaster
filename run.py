# local dev entry point
# creates and seeds the db on first run
# production uses gunicorn via wsgi.py

from app import create_app
from app.db import get_db, init_db, seed_db

app = create_app()


def ensure_db():

    with app.app_context():
        exists = (
            get_db()
            .execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user'")
            .fetchone()
        )
        if exists is None:
            init_db()
            seed_db()
            print("Database created and seeded with demo data.")


if __name__ == "__main__":
    ensure_db()
    app.run(debug=True)
