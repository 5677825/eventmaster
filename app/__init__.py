# application factory lives in create_app() below

import os

from flask import Flask, redirect, render_template, session, url_for


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    # default config then SECRET_KEY from env var overrides it in production
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev"),
        DATABASE=os.path.join(app.instance_path, "eventmaster.sqlite"),
        UPLOAD_FOLDER=os.path.join(app.static_folder, "uploads"),
    )

    if test_config is not None:
        # tests pass their own config so the db goes to a temp file
        app.config.update(test_config)

    # instance/ is where the sqlite file lives
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    from . import db

    db.init_app(app)

    # register blueprints
    from .auth import routes as auth_routes
    from .events import routes as event_routes
    from .registrations import routes as registration_routes
    from .reports import routes as report_routes

    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(event_routes.bp)
    app.register_blueprint(registration_routes.bp)
    app.register_blueprint(report_routes.bp)

    @app.route("/")
    def index():
        # logged in goes to dashboard and otherwise the login page
        if session.get("user_id"):
            return redirect(url_for("events.dashboard"))
        return redirect(url_for("auth.login"))

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("403.html"), 403

    return app
