# registration routes

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from ..auth.decorators import login_required, role_required
from ..db import get_db
from .services import RegistrationError, register_attendee

bp = Blueprint("registrations", __name__)


@bp.route("/registrations")
@login_required
def attendee_list():
    db = get_db()
    rows = db.execute(
        """SELECT r.booking_ref, r.payment_status, r.amount, r.checked_in,
                  a.name AS attendee_name, a.email, a.dietary,
                  e.name AS event_name, t.name AS ticket_name
           FROM registration r
           JOIN attendee a ON a.id = r.attendee_id
           JOIN event e ON e.id = r.event_id
           JOIN ticket_type t ON t.id = r.ticket_type_id
           ORDER BY r.created_at DESC"""
    ).fetchall()
    return render_template("registrations.html", registrations=rows)


@bp.route("/events/<int:event_id>/register", methods=("GET", "POST"))
@login_required
def register(event_id):
    db = get_db()
    event = db.execute("SELECT * FROM event WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        flash("Event not found.", "danger")
        return redirect(url_for("events.list_events"))
    tickets = db.execute("SELECT * FROM ticket_type WHERE event_id = ?", (event_id,)).fetchall()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        ticket_type_id = request.form.get("ticket_type_id", "")

        if not name or not email or not ticket_type_id.isdigit():
            flash("Name, email and a ticket type are required.", "danger")
            return render_template("register.html", event=event, tickets=tickets)

        attendee = {
            "name": name,
            "email": email,
            "dietary": request.form.get("dietary", "").strip(),
            "special_requests": request.form.get("special_requests", "").strip(),
        }
        try:
            ref = register_attendee(
                event_id,
                int(ticket_type_id),
                attendee,
                user_id=session.get("user_id"),
            )
            flash(f"Registered. Booking reference {ref}.", "success")
            return redirect(url_for("registrations.attendee_list"))
        except RegistrationError as err:
            flash(str(err), "danger")

    return render_template("register.html", event=event, tickets=tickets)


@bp.route("/checkin")
@role_required("coordinator")
def checkin_queue():
    db = get_db()
    rows = db.execute(
        """SELECT r.id, r.booking_ref, r.checked_in, a.name AS attendee_name,
                  e.name AS event_name
           FROM registration r
           JOIN attendee a ON a.id = r.attendee_id
           JOIN event e ON e.id = r.event_id
           WHERE r.payment_status = 'paid'
           ORDER BY r.checked_in, a.name"""
    ).fetchall()
    return render_template("checkin.html", registrations=rows)


@bp.route("/checkin/<int:reg_id>", methods=("POST",))
@role_required("coordinator")
def do_checkin(reg_id):
    db = get_db()
    db.execute("UPDATE registration SET checked_in = 1 WHERE id = ?", (reg_id,))
    db.execute(
        "INSERT INTO audit_log (user_id, action, detail) VALUES (?, 'checkin', ?)",
        (session.get("user_id"), f"registration {reg_id}"),
    )
    db.commit()
    flash("Attendee checked in.", "success")
    return redirect(url_for("registrations.checkin_queue"))
