# auth routes

import sqlite3
from datetime import datetime

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from ..db import get_db
from .decorators import login_required, role_required

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM user WHERE email = ? AND active = 1", (email,)).fetchone()

        # same error either way so attackers can't tell which emails are registered
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("Incorrect email or password.", "danger")
            return render_template("login.html")

        session.clear()
        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["name"] = user["name"]
        db.execute(
            "UPDATE user SET last_login = ? WHERE id = ?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), user["id"]),
        )
        db.commit()
        return redirect(url_for("events.dashboard"))

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/users")
@role_required("administrator")
def users():
    db = get_db()
    rows = db.execute("SELECT * FROM user ORDER BY name").fetchall()
    return render_template("users.html", users=rows)


@bp.route("/users/add", methods=("POST",))
@role_required("administrator")
@login_required
def add_user():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    role = request.form.get("role", "")
    password = request.form.get("password", "")

    if not name or not email or role not in ("organiser", "coordinator", "administrator"):
        flash("Please complete all fields with a valid role.", "danger")
        return redirect(url_for("auth.users"))

    db = get_db()
    try:
        db.execute(
            "INSERT INTO user (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, generate_password_hash(password or "ChangeMe1!"), role),
        )
        db.commit()
        flash(f"Added {name}.", "success")
    except sqlite3.IntegrityError:
        flash("That email is already in use.", "danger")
    return redirect(url_for("auth.users"))


@bp.route("/users/<int:user_id>/role", methods=("POST",))
@role_required("administrator")
def set_role(user_id):
    # admin only and you can't change your own role
    role = request.form.get("role", "")
    if role not in ("organiser", "coordinator", "administrator"):
        flash("Please choose a valid role.", "danger")
        return redirect(url_for("auth.users"))
    if user_id == session.get("user_id"):
        flash("You cannot change your own role.", "warning")
        return redirect(url_for("auth.users"))
    db = get_db()
    db.execute("UPDATE user SET role = ? WHERE id = ?", (role, user_id))
    db.commit()
    flash("Role updated.", "success")
    return redirect(url_for("auth.users"))


@bp.route("/users/<int:user_id>/access", methods=("POST",))
@role_required("administrator")
def toggle_active(user_id):
    # revoke or restore access
    if user_id == session.get("user_id"):
        flash("You cannot change your own access.", "warning")
        return redirect(url_for("auth.users"))
    db = get_db()
    row = db.execute("SELECT active FROM user WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        flash("User not found.", "danger")
        return redirect(url_for("auth.users"))
    new_state = 0 if row["active"] else 1
    db.execute("UPDATE user SET active = ? WHERE id = ?", (new_state, user_id))
    db.commit()
    flash("Access " + ("revoked." if new_state == 0 else "restored."), "success")
    return redirect(url_for("auth.users"))
