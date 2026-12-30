from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from . import accounts
from .access import requires_role
from .extensions import db
from .models import EmployeeRecovery, User

bp = Blueprint("auth", __name__)
employee_only = requires_role("employee")
DUMMY_HASH = generate_password_hash("cont demonstrativ inexistent")


def password_problem(password):
    if not 12 <= len(password) <= 128:
        return "Parola trebuie să aibă între 12 și 128 de caractere."
    if password != request.form.get("confirm_password"):
        return "Cele două parole trebuie să coincidă."
    return None


def show_recovery_code(code, continue_url, continue_label):
    return render_template(
        "account_code.html", code=code, page_title="Cod personal de recuperare",
        instructions="Salvează codul într-un loc sigur. Îl poți folosi o singură dată, dacă îți uiți parola.",
        continue_url=continue_url, continue_label=continue_label,
    )


@bp.get("/")
def home():
    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))
    endpoint = "admin.dashboard" if current_user.role == "admin" else "employee.inbox"
    return redirect(url_for(endpoint))


@bp.route("/login", methods=("GET", "POST"))
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if accounts.valid_email(email) and len(password) <= 128:
            user = db.session.scalar(db.select(User).filter_by(email=email))
            password_matches = check_password_hash(user.password_hash if user else DUMMY_HASH, password)
            if user and user.is_active and password_matches:
                session.clear()
                login_user(user)
                return redirect(url_for("auth.home"))
        flash("Adresa sau parola este incorectă.", "danger")
        return render_template("login.html", email=email[:150]), 401
    return render_template("login.html")


@bp.route("/inscriere", methods=("GET", "POST"))
def register():
    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    code = request.form.get("code", "").strip()
    if not 2 <= len(name) <= 80 or not name.isprintable():
        problem = "Introdu un nume de 2–80 de caractere."
    elif not accounts.valid_email(email):
        problem = "Folosește adresa demonstrativă .test a companiei tale."
    else:
        problem = password_problem(password)
    if problem is None:
        try:
            registration = accounts.register_employee(name, email, password, code)
        except IntegrityError:
            db.session.rollback()
            problem = "Adresa de e-mail este deja utilizată."
        else:
            if registration:
                user, recovery_code = registration
                session.clear()
                login_user(user)
                return show_recovery_code(recovery_code, url_for("employee.inbox"), "Deschide inboxul")
            problem = "Verifică dacă ai un cod activ și o adresă din domeniul companiei."
    flash(problem, "danger")
    return render_template("register.html", name=name[:80], email=email[:150]), 422


@bp.route("/recuperare-parola", methods=("GET", "POST"))
def recover():
    if current_user.is_authenticated:
        return redirect(url_for("auth.home"))
    if request.method == "GET":
        return render_template("recover.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    problem = password_problem(password)
    if problem is None:
        code = request.form.get("code", "").strip()
        replacement = accounts.recover_password(email, code, password)
        if replacement:
            session.clear()
            flash("Parola a fost schimbată. Salvează noul cod de recuperare.", "success")
            return show_recovery_code(replacement, url_for("auth.login"), "Mergi la autentificare")
        problem = "Adresa sau codul de recuperare nu este valid."
    flash(problem, "danger")
    return render_template("recover.html", email=email[:150]), 422


@bp.route("/angajat/cont", methods=("GET", "POST"))
@employee_only
def account():
    if request.method == "POST":
        action = request.form.get("action")
        if action not in ("password", "recovery"):
            abort(400)
        password = request.form.get("current_password", "")
        new_password = request.form.get("password", "")
        if not 1 <= len(password) <= 128 or not current_user.accepts_password(password):
            problem = "Parola curentă este incorectă."
        else:
            problem = password_problem(new_password) if action == "password" else None
        if problem:
            flash(problem, "danger")
        else:
            user_id, version = current_user.id, current_user.session_version
            if action == "recovery":
                code = accounts.issue_recovery(user_id, version)
                if code:
                    return show_recovery_code(code, url_for("auth.account"), "Înapoi la contul meu")
            elif accounts.change_password(user_id, version, new_password):
                session.clear()
                login_user(db.session.get(User, user_id))
                flash("Parola a fost schimbată.", "success")
                return redirect(url_for("auth.account"))
            return redirect(url_for("auth.home"))

    has_recovery = db.session.get(EmployeeRecovery, current_user.id) is not None
    status = 200 if request.method == "GET" else 422
    return render_template("account.html", has_recovery=has_recovery), status


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    return redirect(url_for("auth.login"))
