import os
import secrets
from datetime import timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from flask import Flask, render_template, request
from sqlalchemy import inspect
from werkzeug.exceptions import HTTPException

from .extensions import csrf, db, login_manager
from .models import SimulationResult, TrainingAttempt, TrainingResult, User


def upgrade_columns():
    with db.engine.begin() as connection:
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        columns = inspect(connection).get_columns(SimulationResult.__tablename__)
        if not any(column["name"] == "submitted_at" for column in columns):
            connection.exec_driver_sql("ALTER TABLE simulation_results ADD COLUMN submitted_at DATETIME")
        columns = inspect(connection).get_columns(TrainingAttempt.__tablename__)
        if not any(column["name"] == "source" for column in columns):
            connection.exec_driver_sql(
                "ALTER TABLE training_attempts ADD COLUMN source VARCHAR(12) NOT NULL DEFAULT 'web' "
                "CHECK (source IN ('web', 'email'))"
            )


def backfill_training_attempts():
    saved_results = db.select(
        TrainingResult.user_id, TrainingResult.module_id, TrainingResult.score, TrainingResult.completed_at,
    ).where(~db.exists().where(
        TrainingAttempt.user_id == TrainingResult.user_id,
        TrainingAttempt.module_id == TrainingResult.module_id,
    ))
    db.session.execute(db.insert(TrainingAttempt).from_select(
        ["user_id", "module_id", "score", "completed_at"], saved_results,
    ))
    db.session.commit()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI="sqlite:///demo.sqlite3",
        OLLAMA_PORT=int(os.getenv("OLLAMA_PORT", "11434")),
        OLLAMA_MODEL=os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=16 * 1024,
        TRUSTED_HOSTS=["127.0.0.1", "localhost", "[::1]"],
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(exist_ok=True, parents=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import admin, auth, employee, seed
    from .training_content import sync_training_modules

    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(employee.bp)
    seed.register_commands(app)

    with app.app_context():
        db.create_all()
        upgrade_columns()
        backfill_training_attempts()
        seed.sync_demo_messages()
        sync_training_modules()

    @app.template_filter("local_date")
    def local_date(value, include_seconds=False):
        if value is None:
            return "—"
        local_time = value.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("Europe/Bucharest"))
        return local_time.strftime("%d.%m.%Y %H:%M:%S" if include_seconds else "%d.%m.%Y %H:%M")

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'; object-src 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(HTTPException)
    def render_http_error(error):
        messages = {
            400: ("Cerere invalidă", "Reîncarcă pagina înainte de a trimite din nou formularul."),
            403: ("Acces restricționat", "Contul tău nu poate folosi această pagină."),
            404: ("Pagină indisponibilă", "Resursa nu a fost găsită."),
            413: ("Cerere prea mare", "Scurtează datele din formular și încearcă din nou."),
        }
        title, detail = messages.get(error.code, ("Cererea nu a putut fi procesată", "Revino la pagina principală."))
        return render_template("error.html", code=error.code, title=title, detail=detail), error.code

    return app


@login_manager.user_loader
def load_user(session_id):
    user_id, separator, version = session_id.partition(":")
    if not separator or not user_id.isdecimal() or not version.isdecimal():
        return None
    user = db.session.get(User, int(user_id))
    if user and user.is_active and user.session_version == int(version):
        return user
    return None
