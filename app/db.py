# db helpers

import sqlite3

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        # rows act like dicts so templates can do row["name"]
        g.db.row_factory = sqlite3.Row
        # sqlite has foreign keys off by default so turn them on
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))


def seed_db():
    """Demo data so the app works on first run. Users go in via Python so the
    passwords get hashed first.
    """
    from werkzeug.security import generate_password_hash

    db = get_db()

    users = [
        ("Ejike Ezeh", "organiser@brightevents.test", "organiser", "WM278!"),
        ("Sheri Sankey", "coordinator@brightevents.test", "coordinator", "WM278!"),
        ("Avleen Malhi", "admin@brightevents.test", "administrator", "WM278!"),
    ]
    for name, email, role, pw in users:
        db.execute(
            "INSERT INTO user (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(pw), role),
        )

    # one demo conference with a few sessions and tiers
    cur = db.execute(
        """INSERT INTO event (name, category, status, venue_address, room_config,
                              start_dt, end_dt, capacity, created_by)
           VALUES (?, 'conference', 'published', ?, ?, '2026-09-10 09:00', '2026-09-10 17:00', 200, 1)""",
        (
            "BrightEvents Tech Conference 2026",
            "NAIC, Coventry CV4 7AL",
            "Hall A, Hall B",
        ),
    )
    event_id = cur.lastrowid

    tickets = [
        ("Early Bird", "early_bird", 99.0, 50, "2026-05-01 00:00", "2026-07-31 23:59"),
        ("Standard", "standard", 149.0, 120, "2026-05-01 00:00", "2026-09-09 23:59"),
        ("VIP", "vip", 299.0, 30, "2026-05-01 00:00", "2026-09-09 23:59"),
    ]
    for name, strat, price, cap, s_start, s_end in tickets:
        db.execute(
            """INSERT INTO ticket_type (event_id, name, pricing_strategy, price,
                                        quantity_cap, sales_start, sales_end)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (event_id, name, strat, price, cap, s_start, s_end),
        )

    cur = db.execute(
        "INSERT INTO speaker (event_id, name, bio, contact_email) VALUES (?, ?, ?, ?)",
        (
            event_id,
            "Dr Avleen Malhi",
            "Keynote on modern web development practice.",
            "avleen.malhi@brightevents.test",
        ),
    )
    speaker_id = cur.lastrowid
    db.execute(
        """INSERT INTO session (event_id, title, track, room, speaker_id, start_dt, duration_min)
           VALUES (?, 'Opening Keynote', 'Main', 'Hall A', ?, '2026-09-10 09:30', 60)""",
        (event_id, speaker_id),
    )
    db.execute(
        """INSERT INTO session (event_id, title, track, room, start_dt, duration_min)
           VALUES (?, 'Web Development Workshop', 'Dev', 'Hall B', '2026-09-10 11:00', 90)""",
        (event_id,),
    )

    db.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    seed_db()
    click.echo("Initialised the database and added demo data.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
