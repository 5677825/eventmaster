# event routes

from datetime import datetime

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from ..auth.decorators import login_required, role_required
from ..db import get_db
from .pricing import quote

bp = Blueprint("events", __name__)


@bp.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    # numbers for the dashboard cards
    upcoming = db.execute("SELECT COUNT(*) AS n FROM event WHERE status = 'published'").fetchone()[
        "n"
    ]
    attendees = db.execute("SELECT COUNT(*) AS n FROM registration").fetchone()["n"]
    pending = db.execute(
        "SELECT COUNT(*) AS n FROM registration WHERE payment_status = 'pending'"
    ).fetchone()["n"]
    revenue = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM registration WHERE payment_status = 'paid'"
    ).fetchone()["total"]
    events = db.execute("SELECT * FROM event ORDER BY start_dt").fetchall()
    return render_template(
        "dashboard.html",
        upcoming=upcoming,
        attendees=attendees,
        pending=pending,
        revenue=revenue,
        events=events,
    )


@bp.route("/events")
@login_required
def list_events():
    db = get_db()
    events = db.execute("SELECT * FROM event ORDER BY start_dt").fetchall()
    return render_template("events_list.html", events=events)


@bp.route("/events/new", methods=("GET", "POST"))
@role_required("organiser")
def new_event():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        venue = request.form.get("venue_address", "").strip()
        room_config = request.form.get("room_config", "").strip()
        capacity = request.form.get("capacity", "0")
        start_dt = request.form.get("start_dt", "")
        end_dt = request.form.get("end_dt", "")
        colour_theme = request.form.get("colour_theme", "").strip() or "#004225"
        logo_url = request.form.get("logo_url", "").strip()

        # validate on the server as browser checks can be bypassed
        errors = []
        if not name:
            errors.append("Event name is required.")
        if not capacity.isdigit() or int(capacity) <= 0:
            errors.append("Capacity must be a positive whole number.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("event_form.html", form=request.form)

        db = get_db()
        cur = db.execute(
            """INSERT INTO event (name, category, status, venue_address, room_config,
                                  start_dt, end_dt, capacity, colour_theme, logo_url, created_by)
               VALUES (?, 'conference', 'draft', ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                name,
                venue,
                room_config,
                start_dt or None,
                end_dt or None,
                int(capacity),
                colour_theme,
                logo_url or None,
                session["user_id"],
            ),
        )
        db.commit()
        flash("Conference created. Add ticket types and sessions next.", "success")
        return redirect(url_for("events.event_detail", event_id=cur.lastrowid))

    return render_template("event_form.html", form={})


def _get_event_or_404(event_id):
    event = get_db().execute("SELECT * FROM event WHERE id = ?", (event_id,)).fetchone()
    if event is None:
        abort(404)
    return event


@bp.route("/events/<int:event_id>")
@login_required
def event_detail(event_id):
    db = get_db()
    event = _get_event_or_404(event_id)
    tickets = db.execute(
        "SELECT * FROM ticket_type WHERE event_id = ? ORDER BY price", (event_id,)
    ).fetchall()
    sessions = db.execute(
        "SELECT * FROM session WHERE event_id = ? ORDER BY start_dt", (event_id,)
    ).fetchall()
    speakers = db.execute(
        "SELECT * FROM speaker WHERE event_id = ? ORDER BY name", (event_id,)
    ).fetchall()

    # work out price and availability for each tier
    now = datetime.now()
    priced = []
    for tk in tickets:
        on_sale, price = quote(tk, now)
        remaining = tk["quantity_cap"] - tk["quantity_sold"]
        priced.append({"row": tk, "on_sale": on_sale, "price": price, "remaining": remaining})

    return render_template(
        "event_detail.html",
        event=event,
        tickets=priced,
        sessions=sessions,
        speakers=speakers,
    )


@bp.route("/events/<int:event_id>/publish", methods=("POST",))
@role_required("organiser")
def publish_event(event_id):
    # TODO would be good to add an edit event view at some point
    db = get_db()
    _get_event_or_404(event_id)
    db.execute("UPDATE event SET status = 'published' WHERE id = ?", (event_id,))
    db.commit()
    flash("Conference published.", "success")
    return redirect(url_for("events.event_detail", event_id=event_id))


@bp.route("/events/<int:event_id>/tickets/add", methods=("POST",))
@role_required("organiser")
def add_ticket(event_id):
    _get_event_or_404(event_id)
    name = request.form.get("name", "").strip()
    strategy = request.form.get("pricing_strategy", "standard")
    price = request.form.get("price", "0")
    cap = request.form.get("quantity_cap", "0")
    s_start = request.form.get("sales_start", "")
    s_end = request.form.get("sales_end", "")

    if not name or not _is_number(price) or not cap.isdigit():
        flash("Ticket needs a name, numeric price and whole-number cap.", "danger")
        return redirect(url_for("events.event_detail", event_id=event_id))

    db = get_db()
    db.execute(
        """INSERT INTO ticket_type (event_id, name, pricing_strategy, price,
                                    quantity_cap, sales_start, sales_end)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (event_id, name, strategy, float(price), int(cap), s_start or None, s_end or None),
    )
    db.commit()
    flash(f"Added ticket tier {name}.", "success")
    return redirect(url_for("events.event_detail", event_id=event_id))


@bp.route("/events/<int:event_id>/sessions/add", methods=("POST",))
@role_required("organiser")
def add_session(event_id):
    _get_event_or_404(event_id)
    title = request.form.get("title", "").strip()
    track = request.form.get("track", "").strip()
    room = request.form.get("room", "").strip()
    start_dt = request.form.get("start_dt", "")
    duration = request.form.get("duration_min", "60")

    if not title:
        flash("Session needs a title.", "danger")
        return redirect(url_for("events.event_detail", event_id=event_id))

    db = get_db()
    db.execute(
        """INSERT INTO session (event_id, title, track, room, start_dt, duration_min)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (
            event_id,
            title,
            track,
            room,
            start_dt or None,
            int(duration) if duration.isdigit() else 60,
        ),
    )
    db.commit()
    flash("Session added to the agenda.", "success")
    return redirect(url_for("events.event_detail", event_id=event_id))


@bp.route("/events/<int:event_id>/speakers/add", methods=("POST",))
@role_required("organiser")
def add_speaker(event_id):
    _get_event_or_404(event_id)
    name = request.form.get("name", "").strip()
    bio = request.form.get("bio", "").strip()
    contact = request.form.get("contact_email", "").strip()

    if not name:
        flash("Speaker needs a name.", "danger")
        return redirect(url_for("events.event_detail", event_id=event_id))

    db = get_db()
    db.execute(
        "INSERT INTO speaker (event_id, name, bio, contact_email) VALUES (?, ?, ?, ?)",
        (event_id, name, bio, contact),
    )
    db.commit()
    flash("Speaker added.", "success")
    return redirect(url_for("events.event_detail", event_id=event_id))


def _is_number(value):
    try:
        float(value)
        return True
    except ValueError:
        return False


@bp.route("/speakers")
@login_required
def speakers():
    # all speakers across all events
    db = get_db()
    speakers = db.execute(
        """SELECT s.*, e.name AS event_name
           FROM speaker s JOIN event e ON s.event_id = e.id
           ORDER BY e.name, s.name"""
    ).fetchall()
    return render_template("speakers.html", speakers=speakers)
