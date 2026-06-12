"""registration service kept in its own module so tests can call it directly

price -> reserve seat -> payment -> save -> notify observers
capacity check is inside the UPDATE so concurrent requests cant both take the last seat
"""

from datetime import datetime

from ..db import get_db
from ..events.pricing import quote
from ..observers import RegistrationEvent, default_subject
from ..payment import get_gateway
from ..references import reference_generator


class RegistrationError(Exception):
    pass


def register_attendee(event_id, ticket_type_id, attendee, user_id=None, now=None):
    # attendee needs name and email then dietary and special_requests are optional
    # returns booking ref or raises RegistrationError
    now = now or datetime.now()
    db = get_db()

    event = db.execute("SELECT * FROM event WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        raise RegistrationError("Event not found.")

    ticket = db.execute(
        "SELECT * FROM ticket_type WHERE id = ? AND event_id = ?",
        (ticket_type_id, event_id),
    ).fetchone()
    if ticket is None:
        raise RegistrationError("Ticket type not found.")

    on_sale, price = quote(ticket, now)
    if not on_sale:
        raise RegistrationError("This ticket is not currently on sale.")

    # only updates if there's room left
    # so two concurrent requests can't both claim the last seat
    reserved = db.execute(
        """UPDATE ticket_type SET quantity_sold = quantity_sold + 1
           WHERE id = ? AND quantity_sold < quantity_cap""",
        (ticket_type_id,),
    )
    if reserved.rowcount == 0:
        db.rollback()
        raise RegistrationError("This ticket type is sold out.")

    booking_ref = reference_generator.next_ref()

    # take payment and roll back the reserved seat if it fails
    gateway = get_gateway()
    result = gateway.charge(price, booking_ref)
    if not result["authorised"]:
        db.rollback()
        raise RegistrationError("Payment was declined.")

    cur = db.execute(
        """INSERT INTO attendee (name, email, dietary, special_requests)
           VALUES (?, ?, ?, ?)""",
        (
            attendee["name"],
            attendee["email"],
            attendee.get("dietary"),
            attendee.get("special_requests"),
        ),
    )
    attendee_id = cur.lastrowid

    db.execute(
        """INSERT INTO registration (event_id, attendee_id, ticket_type_id,
                                     booking_ref, payment_status, amount)
           VALUES (?, ?, ?, ?, 'paid', ?)""",
        (event_id, attendee_id, ticket_type_id, booking_ref, price),
    )
    db.commit()

    # fire observers
    reg_event = RegistrationEvent(
        booking_ref=booking_ref,
        attendee_name=attendee["name"],
        attendee_email=attendee["email"],
        event_name=event["name"],
        event_id=event_id,
        amount=price,
        user_id=user_id,
    )
    default_subject().notify(reg_event)
    db.commit()

    return booking_ref
