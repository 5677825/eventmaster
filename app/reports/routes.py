# reports page + json endpoints that chart.js fetches

from flask import Blueprint, jsonify, render_template

from ..auth.decorators import login_required
from ..db import get_db

bp = Blueprint("reports", __name__)


@bp.route("/reports")
@login_required
def reports():
    return render_template("reports.html")


@bp.route("/reports/data/registrations-by-day")
@login_required
def registrations_by_day():
    db = get_db()
    rows = db.execute(
        """SELECT DATE(created_at) AS day, COUNT(*) AS n
           FROM registration GROUP BY DATE(created_at) ORDER BY day"""
    ).fetchall()
    return jsonify(
        {
            "labels": [r["day"] for r in rows],
            "values": [r["n"] for r in rows],
        }
    )


@bp.route("/reports/data/ticket-distribution")
@login_required
def ticket_distribution():
    db = get_db()
    rows = db.execute(
        """SELECT t.name AS name, COUNT(r.id) AS n
           FROM ticket_type t
           LEFT JOIN registration r ON r.ticket_type_id = t.id
           GROUP BY t.id ORDER BY t.price"""
    ).fetchall()
    return jsonify(
        {
            "labels": [r["name"] for r in rows],
            "values": [r["n"] for r in rows],
        }
    )


@bp.route("/reports/data/revenue-by-ticket")
@login_required
def revenue_by_ticket():
    db = get_db()
    rows = db.execute(
        """SELECT t.name AS name, COALESCE(SUM(r.amount), 0) AS total
           FROM ticket_type t
           LEFT JOIN registration r
             ON r.ticket_type_id = t.id AND r.payment_status = 'paid'
           GROUP BY t.id ORDER BY t.price"""
    ).fetchall()
    return jsonify(
        {
            "labels": [r["name"] for r in rows],
            "values": [round(r["total"], 2) for r in rows],
        }
    )
