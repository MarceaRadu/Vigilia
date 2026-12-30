from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_login import current_user
from sqlalchemy.orm import joinedload

from .access import requires_role
from .extensions import db
from .mail_content import MAIL_PROFILES
from .models import Campaign, RiskScore, SimulationResult, TrainingModule, TrainingResult, utc_now
from .risk import update_risk
from .scenarios import SCENARIO_THEMES
from .training import save_training_attempt
from .training_content import ACTIVE_MODULE_IDS, active_training_modules

bp = Blueprint("employee", __name__, url_prefix="/angajat")
employee_only = requires_role("employee")


def own_result(campaign_id):
    return db.first_or_404(
        db.select(SimulationResult).filter_by(
            campaign_id=campaign_id, user_id=current_user.id, company_id=current_user.company_id
        )
    )


@bp.get("/inbox", endpoint="inbox")
@bp.get("/inbox/<int:campaign_id>", endpoint="message")
@employee_only
def inbox(campaign_id=None):
    messages = db.session.scalars(
        db.select(SimulationResult).filter_by(user_id=current_user.id, company_id=current_user.company_id)
        .options(joinedload(SimulationResult.campaign).joinedload(Campaign.scenario))
        .order_by(SimulationResult.received_at.desc(), SimulationResult.campaign_id.desc())
    ).all()
    if campaign_id is None:
        selected = messages[0] if messages else None
    else:
        selected = next((message for message in messages if message.campaign_id == campaign_id), None)
        if selected is None:
            abort(404)
    return render_template(
        "inbox.html", messages=messages, selected=selected, detail_open=campaign_id is not None,
        mail_profiles=MAIL_PROFILES,
    )


@bp.get("/inbox/<int:campaign_id>/simulare")
@employee_only
def simulation(campaign_id):
    result = own_result(campaign_id)
    if result.accessed_at is None or result.reported_at or result.submitted_at:
        return redirect(url_for("employee.message", campaign_id=campaign_id))
    scenario = result.campaign.scenario
    _, organization = SCENARIO_THEMES[scenario.theme]
    return render_template(
        "simulation.html", result=result, scenario=scenario, mail=MAIL_PROFILES[scenario.theme],
        organization=organization,
    )


def valid_sample_choices(form, fields):
    if set(form) - {"csrf_token"} != {field.name for field in fields}:
        return False
    return all(
        len(form.getlist(field.name)) == 1 and form[field.name] in dict(field.options)
        for field in fields
    )


@bp.post("/inbox/<int:campaign_id>/<string:action>")
@employee_only
def record_action(campaign_id, action):
    actions = {
        "accesare": SimulationResult.accessed_at,
        "raportare": SimulationResult.reported_at,
        "confirmare": SimulationResult.submitted_at,
    }
    if action not in actions:
        abort(404)
    result = own_result(campaign_id)
    statement = (
        db.update(SimulationResult)
        .filter_by(campaign_id=campaign_id, user_id=current_user.id, company_id=current_user.company_id)
        .where(SimulationResult.reported_at.is_(None), SimulationResult.submitted_at.is_(None))
    )
    destination = "employee.message"
    if action == "accesare":
        destination = "employee.simulation"
        statement = statement.where(SimulationResult.accessed_at.is_(None))
    elif action == "confirmare":
        mail = MAIL_PROFILES[result.campaign.scenario.theme]
        if not valid_sample_choices(request.form, mail.fields):
            return redirect(url_for("employee.simulation", campaign_id=campaign_id))
        statement = statement.where(SimulationResult.accessed_at.is_not(None))

    changed = db.session.execute(statement.values({actions[action]: utc_now()})).rowcount
    if changed:
        if action != "confirmare":
            update_risk(current_user.id, current_user.company_id)
        db.session.commit()
        if action == "raportare":
            flash("Mesajul a fost raportat în laborator.", "success")
    return redirect(url_for(destination, campaign_id=campaign_id))


@bp.get("/instruire")
@employee_only
def training():
    modules = db.session.scalars(active_training_modules()).all()
    scores = {
        result.module_id: result.score for result in db.session.scalars(
            db.select(TrainingResult).filter_by(user_id=current_user.id)
            .where(TrainingResult.module_id.in_(ACTIVE_MODULE_IDS))
        )
    }
    next_module = next((module for module in modules if module.id not in scores), None)
    return render_template("training.html", modules=modules, scores=scores, next_module=next_module)


def valid_quiz_answers(questions, answers):
    return bool(questions) and len(answers) == len(questions) and all(
        isinstance(answer, int) and 0 <= answer < len(question["options"])
        for answer, question in zip(answers, questions)
    )


def quiz_score(questions, answers):
    correct = sum(answer == question["answer"] for answer, question in zip(answers, questions))
    return round(100 * correct / len(questions))


@bp.get("/instruire/<int:module_id>")
@employee_only
def lesson(module_id):
    module = db.first_or_404(active_training_modules().where(TrainingModule.id == module_id))
    return render_template("lesson.html", module=module)


@bp.route("/instruire/<int:module_id>/quiz", methods=("GET", "POST"))
@employee_only
def lesson_quiz(module_id):
    module = db.first_or_404(active_training_modules().where(TrainingModule.id == module_id))
    if request.method == "POST":
        answers = [request.form.get(f"q{index}", type=int) for index in range(len(module.questions))]
        if not valid_quiz_answers(module.questions, answers):
            flash("Răspunde la fiecare întrebare folosind una dintre opțiuni.", "danger")
            return render_template("lesson_quiz.html", module=module, answers=answers), 422
        save_training_attempt(
            current_user.id, current_user.company_id, module.id, quiz_score(module.questions, answers),
            utc_now(),
        )
        db.session.commit()
        session["training_answers"] = {**session.get("training_answers", {}), str(module_id): answers}
        return redirect(url_for("employee.lesson_feedback", module_id=module_id))
    return render_template("lesson_quiz.html", module=module, answers=[])


@bp.get("/instruire/<int:module_id>/feedback")
@employee_only
def lesson_feedback(module_id):
    module = db.first_or_404(active_training_modules().where(TrainingModule.id == module_id))
    answers = session.get("training_answers", {}).get(str(module_id), [])
    if not valid_quiz_answers(module.questions, answers):
        return redirect(url_for("employee.lesson_quiz", module_id=module_id))
    score = quiz_score(module.questions, answers)
    return render_template("lesson_feedback.html", module=module, score=score, review=zip(module.questions, answers))


@bp.get("/rezultate")
@employee_only
def results():
    lessons = db.session.execute(
        db.select(TrainingResult, TrainingModule.title).join(TrainingModule)
        .where(TrainingResult.user_id == current_user.id).order_by(TrainingModule.id)
    ).all()
    count, accessed, reported = db.session.execute(
        db.select(
            db.func.count(SimulationResult.campaign_id),
            db.func.count(SimulationResult.accessed_at),
            db.func.count(SimulationResult.reported_at),
        ).filter_by(user_id=current_user.id, company_id=current_user.company_id)
    ).one()
    risk = db.session.get(RiskScore, current_user.id)
    return render_template(
        "results.html", lessons=lessons, count=count, accessed=accessed, reported=reported, risk=risk,
    )
