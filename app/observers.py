"""observers for the registration event
service notifies these after a booking goes through
"""

from .db import get_db


class RegistrationEvent:
    # data passed to each observer
    def __init__(
        self, booking_ref, attendee_name, attendee_email, event_name, event_id, amount, user_id=None
    ):
        self.booking_ref = booking_ref
        self.attendee_name = attendee_name
        self.attendee_email = attendee_email
        self.event_name = event_name
        self.event_id = event_id
        self.amount = amount
        self.user_id = user_id


class Observer:
    def update(self, reg_event):
        raise NotImplementedError


class EmailObserver(Observer):
    def update(self, reg_event):
        # TODO send via smtp once we have a mail account
        # for now just write to the outbox table
        body = (
            f"Hi {reg_event.attendee_name},\n\n"
            f"Your place at {reg_event.event_name} is confirmed.\n"
            f"Booking reference: {reg_event.booking_ref}\n"
            f"Amount paid: GBP {reg_event.amount:.2f}\n"
        )
        get_db().execute(
            "INSERT INTO email_outbox (to_email, subject, body) VALUES (?, ?, ?)",
            (reg_event.attendee_email, "Booking confirmed", body),
        )


class AuditObserver(Observer):
    def update(self, reg_event):
        get_db().execute(
            "INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
            (
                reg_event.user_id,
                "registration",
                f"{reg_event.booking_ref} for event {reg_event.event_id}",
            ),
        )


class CapacityAlertObserver(Observer):
    # log a warning once the event hits 90% full
    def update(self, reg_event):
        db = get_db()
        event = db.execute(
            "SELECT capacity FROM event WHERE id = ?", (reg_event.event_id,)
        ).fetchone()
        sold = db.execute(
            "SELECT COUNT(*) AS n FROM registration WHERE event_id = ?", (reg_event.event_id,)
        ).fetchone()["n"]
        if event and event["capacity"] and sold >= 0.9 * event["capacity"]:
            db.execute(
                "INSERT INTO audit_log (user_id, action, detail) VALUES (?, ?, ?)",
                (
                    None,
                    "capacity_alert",
                    f"event {reg_event.event_id} at {sold}/{event['capacity']}",
                ),
            )


class RegistrationSubject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        self._observers.append(observer)

    def notify(self, reg_event):
        for observer in self._observers:
            observer.update(reg_event)


def default_subject():
    # wire up the three observers
    subject = RegistrationSubject()
    subject.attach(EmailObserver())
    subject.attach(AuditObserver())
    subject.attach(CapacityAlertObserver())
    return subject
