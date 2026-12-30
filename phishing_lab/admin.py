from collections import Counter
from datetime import date

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy.orm import joinedload

from .accounts import issue_enrollment
from .access import company_record, requires_role
from .extensions import db
from .mail_content import MAIL_PROFILES
from .models import (
    Campaign, CompanyEnrollment, Scenario, SimulationResult, TrainingAttempt, TrainingModule,
    TrainingResult, User, utc_now,
)
from .reporting import TRAINING_CHANNELS, company_report, evidence_csv, training_evidence
from .scenarios import (
    CUSTOM_THEME, MAX_DESCRIPTION_LENGTH, MIN_DESCRIPTION_LENGTH, SCENARIO_THEMES, THEMES,
    ScenarioError, generate_scenario, validate_scenario,
)
from .training_content import ACTIVE_MODULE_IDS, SHORT_MODULE_TITLES

bp = Blueprint("admin", __name__, url_prefix="/admin")
admin_only = requires_role("admin")
CAMPAIGN_FILTERS = {"all": "Toate", "draft": "Schițe", "launched": "Lansate"}


@bp.get("/")
@admin_only
def dashboard():
    return render_template(
        "dashboard.html", report=company_report(current_user.company_id), short_titles=SHORT_MODULE_TITLES,
    )


@bp.get("/raport-instruire")
@admin_only
def audit_report():
    start_text = request.args.get("de-la", "")
    end_text = request.args.get("pana-la", "")
    try:
        start = date.fromisoformat(start_text) if start_text else None
        end = date.fromisoformat(end_text) if end_text else None
        if start and end and start > end:
            raise ValueError("Invalid date range")
        rows = training_evidence(current_user.company_id, start, end)
    except (ValueError, OverflowError):
        abort(400)
    if request.args.get("format") == "csv":
        return Response(
            evidence_csv(current_user.company.name, rows),
            content_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="raport-instruire.csv"'},
        )
    return render_template(
        "audit_report.html", rows=rows, start=start, end=end, generated_at=utc_now(), channels=TRAINING_CHANNELS,
        participants=len({attempt.user_id for attempt, _, _, _ in rows}),
        completed=len({(attempt.user_id, attempt.module_id) for attempt, _, _, _ in rows}),
    )


@bp.get("/utilizatori")
@admin_only
def users():
    records = db.session.scalars(
        db.select(User).filter_by(company_id=current_user.company_id).order_by(User.role, User.name)
    ).all()
    enrollment = db.session.get(CompanyEnrollment, current_user.company_id)
    active_enrollment = enrollment if enrollment and enrollment.expires_at > utc_now() else None
    return render_template("users.html", users=records, enrollment=active_enrollment)


@bp.get("/utilizatori/<int:user_id>/istoric")
@admin_only
def user_history(user_id):
    employee = company_record(User, user_id)
    if employee.role != "employee":
        abort(404)

    messages = db.session.scalars(
        db.select(SimulationResult).filter_by(user_id=employee.id, company_id=employee.company_id)
        .options(joinedload(SimulationResult.campaign).joinedload(Campaign.scenario))
        .order_by(SimulationResult.received_at.desc(), SimulationResult.campaign_id.desc())
    ).all()
    modules = db.session.execute(
        db.select(TrainingModule.title, TrainingResult.score)
        .outerjoin(TrainingResult, db.and_(
            TrainingResult.user_id == employee.id,
            TrainingResult.module_id == TrainingModule.id,
        ))
        .where(TrainingModule.id.in_(ACTIVE_MODULE_IDS))
        .order_by(TrainingModule.id)
    ).all()
    attempts = db.session.execute(
        db.select(TrainingAttempt, TrainingModule.title).join(TrainingModule)
        .where(TrainingAttempt.user_id == employee.id)
        .order_by(TrainingAttempt.completed_at.desc(), TrainingAttempt.id.desc())
    ).all()
    completed = sum(score is not None for _, score in modules)
    return render_template(
        "user_history.html", employee=employee, messages=messages,
        modules=modules, completed=completed, attempts=attempts, channels=TRAINING_CHANNELS,
    )


@bp.post("/utilizatori/cod-inscriere")
@admin_only
def enrollment_code():
    action = request.form.get("action")
    if action == "revoke":
        db.session.execute(db.delete(CompanyEnrollment).filter_by(company_id=current_user.company_id))
        db.session.commit()
        flash("Codul de înscriere a fost revocat.", "success")
        return redirect(url_for("admin.users"))
    if action != "issue":
        abort(400)

    domain = current_user.email.rsplit("@", 1)[1]
    code, expires_at = issue_enrollment(current_user.company_id, domain)
    return render_template(
        "account_code.html", code=code, expires_at=expires_at, page_title="Cod de înscriere",
        instructions=f"Trimite codul angajaților cu adrese din domeniul {domain}. Codul este afișat aici o singură dată.",
        continue_url=url_for("admin.users"), continue_label="Înapoi la utilizatori",
    )


@bp.post("/utilizatori/<int:user_id>/stare")
@admin_only
def change_user_state(user_id):
    user = company_record(User, user_id)
    if user.role != "employee":
        abort(403)
    value = request.form.get("active")
    if value not in ("yes", "no"):
        abort(400)
    active = value == "yes"
    db.session.execute(
        db.update(User).where(User.id == user.id, User.company_id == current_user.company_id, User.active != active)
        .values(active=active, session_version=User.session_version + 1)
    )
    db.session.commit()
    flash("Starea contului a fost actualizată.", "success")
    return redirect(url_for("admin.users"))


@bp.get("/campanii")
@admin_only
def campaigns():
    return render_campaigns()


def render_campaigns(*, description="", generation_error=None):
    company_id = current_user.company_id
    active_filter = request.args.get("stare", "all")
    if active_filter not in CAMPAIGN_FILTERS:
        active_filter = "all"
    items = db.session.scalars(
        db.select(Campaign).filter_by(company_id=company_id).options(joinedload(Campaign.scenario))
        .order_by(Campaign.id.desc())
    ).all()
    counts = Counter(item.status for item in items)
    counts["all"] = len(items)
    visible = items if active_filter == "all" else [item for item in items if item.status == active_filter]
    scenarios = db.session.scalars(
        db.select(Scenario).filter_by(company_id=company_id).order_by(Scenario.id.desc())
    ).all()
    return render_template(
        "campaigns.html", campaigns=visible, scenarios=scenarios, themes=SCENARIO_THEMES, preset_themes=THEMES,
        campaign_filters=CAMPAIGN_FILTERS, counts=counts, active_filter=active_filter,
        custom_theme=CUSTOM_THEME, description=description, generation_error=generation_error,
        min_description_length=MIN_DESCRIPTION_LENGTH, max_description_length=MAX_DESCRIPTION_LENGTH,
    )


@bp.post("/scenarii/generare")
@admin_only
def generate():
    theme = request.form.get("theme")
    if theme not in SCENARIO_THEMES:
        abort(400)
    description = request.form.get("description", "").strip()
    try:
        data = generate_scenario(theme, description)
    except ScenarioError as error:
        if theme == CUSTOM_THEME:
            return render_campaigns(
                description=description[:MAX_DESCRIPTION_LENGTH], generation_error=str(error),
            ), 422
        flash(str(error), "danger")
        return redirect(url_for("admin.campaigns"))
    scenario = Scenario(company_id=current_user.company_id, theme=theme, source="ai", **data)
    db.session.add(scenario)
    db.session.commit()
    return redirect(url_for("admin.preview", scenario_id=scenario.id))


@bp.get("/scenarii/<int:scenario_id>")
@admin_only
def preview(scenario_id):
    scenario = company_record(Scenario, scenario_id)
    return render_template(
        "scenario.html", scenario=scenario, theme=SCENARIO_THEMES[scenario.theme], mail=MAIL_PROFILES[scenario.theme],
    )


@bp.post("/scenarii/<int:scenario_id>/aprobare")
@admin_only
def approve(scenario_id):
    scenario = company_record(Scenario, scenario_id)
    if request.form.get("reviewed") != "yes":
        abort(400)
    if scenario.status == "pending":
        try:
            validate_scenario({"title": scenario.title, "content": scenario.content, "signals": scenario.signals})
        except ScenarioError as error:
            flash(str(error), "danger")
        else:
            scenario.status = "approved"
            scenario.approved_at = utc_now()
            db.session.commit()
            flash("Scenariul a fost aprobat.", "success")
    return redirect(url_for("admin.preview", scenario_id=scenario.id))


@bp.post("/campanii/noua")
@admin_only
def create_campaign():
    scenario_id = request.form.get("scenario_id", type=int)
    if scenario_id is None:
        abort(400)
    scenario = company_record(Scenario, scenario_id)
    title = request.form.get("title", "").strip()
    if not 3 <= len(title) <= 100 or not title.isprintable():
        flash("Introdu un nume de campanie de 3–100 de caractere.", "danger")
    else:
        db.session.add(Campaign(company_id=current_user.company_id, scenario_id=scenario.id, title=title))
        db.session.commit()
        flash("Campania a fost salvată ca schiță.", "success")
    return redirect(url_for("admin.campaigns"))


@bp.post("/campanii/<int:campaign_id>/pornire")
@admin_only
def launch(campaign_id):
    campaign = company_record(Campaign, campaign_id)
    company_id = current_user.company_id
    if campaign.scenario.status != "approved":
        flash("Aprobă scenariul înainte de a porni campania.", "danger")
        return redirect(url_for("admin.campaigns"))

    now = utc_now()
    launched = db.session.execute(
        db.update(Campaign)
        .where(Campaign.id == campaign_id, Campaign.company_id == company_id, Campaign.status == "draft")
        .values(status="launched", launched_at=now)
    ).rowcount
    if launched == 0:
        db.session.rollback()
        flash("Campania a fost deja pornită.", "info")
        return redirect(url_for("admin.campaigns"))

    recipients = db.session.scalars(
        db.select(User.id).filter_by(company_id=company_id, role="employee", active=True)
    ).all()
    if not recipients:
        db.session.rollback()
        flash("Campania necesită cel puțin un angajat activ.", "danger")
    else:
        db.session.add_all(
            SimulationResult(campaign_id=campaign_id, user_id=user_id, company_id=company_id, received_at=now)
            for user_id in recipients
        )
        db.session.commit()
        flash(f"Campania a fost livrată în inboxurile interne pentru {len(recipients)} angajați.", "success")
    return redirect(url_for("admin.campaigns"))
