# login_required and role_required decorators

import functools

from flask import abort, flash, redirect, session, url_for


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in first.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles):
    """Allow the view only for the given roles. Administrators always pass."""

    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in first.", "warning")
                return redirect(url_for("auth.login"))
            user_role = session.get("role")
            if user_role != "administrator" and user_role not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
