# integration tests for the registration flow
# price -> reserve -> payment -> save -> observers

from app.db import get_db
from app.registrations.services import RegistrationError, register_attendee


def _attendee(name="Test Person", email="test@person.test"):
    return {"name": name, "email": email, "dietary": "", "special_requests": ""}


def test_successful_registration_creates_records(app):
    with app.app_context():
        ref = register_attendee(1, 2, _attendee())  # event 1, Standard tier
        assert ref.startswith("EVT-")

        db = get_db()
        reg = db.execute("SELECT * FROM registration WHERE booking_ref = ?", (ref,)).fetchone()
        assert reg is not None
        assert reg["payment_status"] == "paid"

        # email observer should have queued a confirmation
        email = db.execute(
            "SELECT * FROM email_outbox WHERE to_email = ?", ("test@person.test",)
        ).fetchone()
        assert email is not None
        assert ref in email["body"]

        # audit observer should have written a log entry
        audit = db.execute("SELECT * FROM audit_log WHERE action = 'registration'").fetchone()
        assert audit is not None


def test_registration_decrements_remaining(app):
    with app.app_context():
        db = get_db()
        before = db.execute("SELECT quantity_sold FROM ticket_type WHERE id = 2").fetchone()[0]
        register_attendee(1, 2, _attendee())
        after = db.execute("SELECT quantity_sold FROM ticket_type WHERE id = 2").fetchone()[0]
        assert after == before + 1


def test_unknown_ticket_raises(app):
    with app.app_context():
        try:
            register_attendee(1, 999, _attendee())
            assert False, "expected RegistrationError"
        except RegistrationError:
            pass
