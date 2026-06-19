# capacity test
# fill a tier then check the next registration gets refused

from app.db import get_db
from app.registrations.services import RegistrationError, register_attendee


def _make_small_tier(app, cap=2):
    with app.app_context():
        db = get_db()
        cur = db.execute(
            """INSERT INTO ticket_type (event_id, name, pricing_strategy, price,
                                        quantity_cap, sales_start, sales_end)
               VALUES (1, 'Tiny', 'standard', 10, ?, '2026-01-01 00:00', '2026-12-31 23:59')""",
            (cap,),
        )
        db.commit()
        return cur.lastrowid


def test_cannot_register_beyond_cap(app):
    tier_id = _make_small_tier(app, cap=2)
    with app.app_context():
        register_attendee(1, tier_id, {"name": "A", "email": "a@test.test"})
        register_attendee(1, tier_id, {"name": "B", "email": "b@test.test"})

        # third should be refused
        try:
            register_attendee(1, tier_id, {"name": "C", "email": "c@test.test"})
            assert False, "expected sold out"
        except RegistrationError as err:
            assert "sold out" in str(err).lower()

        # sold count should never go above cap
        db = get_db()
        sold = db.execute(
            "SELECT quantity_sold, quantity_cap FROM ticket_type WHERE id = ?",
            (tier_id,),
        ).fetchone()
        assert sold["quantity_sold"] <= sold["quantity_cap"]
