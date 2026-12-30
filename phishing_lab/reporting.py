import csv
import io
from collections import defaultdict
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo

from .extensions import db
from .models import Campaign, RiskScore, SimulationResult, TrainingAttempt, TrainingModule, TrainingResult, User
from .training_content import ACTIVE_MODULE_IDS, active_training_modules

REPORT_ZONE = ZoneInfo("Europe/Bucharest")
TRAINING_CHANNELS = {"web": "Vigilia", "email": "E-mail"}


def rate(count, total):
    return round(100 * count / total, 1) if total else None


def training_evidence(company_id, start=None, end=None):
    query = (
        db.select(TrainingAttempt, User.name, User.email, TrainingModule.title)
        .join(User, User.id == TrainingAttempt.user_id)
        .join(TrainingModule, TrainingModule.id == TrainingAttempt.module_id)
        .where(User.company_id == company_id, User.role == "employee")
        .order_by(TrainingAttempt.completed_at.desc(), TrainingAttempt.id.desc())
    )
    if start:
        first = datetime.combine(start, time.min, REPORT_ZONE).astimezone(timezone.utc).replace(tzinfo=None)
        query = query.where(TrainingAttempt.completed_at >= first)
    if end:
        last = datetime.combine(end, time.max, REPORT_ZONE).astimezone(timezone.utc).replace(tzinfo=None)
        query = query.where(TrainingAttempt.completed_at <= last)
    return db.session.execute(query).all()


def csv_cell(text):
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r", "\n")):
        return "'" + text
    return text


def evidence_csv(company_name, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Companie", "Angajat", "Cont", "Modul", "Data și ora (Europe/Bucharest)", "Punctaj (%)", "Canal"])
    for attempt, name, email, title in rows:
        local_time = attempt.completed_at.replace(tzinfo=timezone.utc).astimezone(REPORT_ZONE)
        writer.writerow([
            csv_cell(company_name), csv_cell(name), csv_cell(email), csv_cell(title),
            local_time.isoformat(timespec="seconds"), attempt.score, TRAINING_CHANNELS[attempt.source],
        ])
    return "\ufeff" + output.getvalue()


def company_report(company_id):
    users = db.session.scalars(
        db.select(User).filter_by(company_id=company_id, role="employee").order_by(User.name)
    ).all()
    modules = db.session.scalars(active_training_modules()).all()
    training = defaultdict(dict)
    for result in db.session.scalars(
        db.select(TrainingResult).join(User).filter_by(company_id=company_id)
        .where(TrainingResult.module_id.in_(ACTIVE_MODULE_IDS))
    ):
        training[result.user_id][result.module_id] = result.score
    risks = {
        row.user_id: row for row in db.session.scalars(
            db.select(RiskScore).join(User).filter_by(company_id=company_id)
        )
    }

    delivered = accesses = reports = 0
    campaign_rows = []
    campaign_stats = db.session.execute(
        db.select(
            Campaign,
            db.func.count(SimulationResult.user_id),
            db.func.count(SimulationResult.accessed_at),
            db.func.count(SimulationResult.reported_at),
        )
        .outerjoin(SimulationResult, SimulationResult.campaign_id == Campaign.id)
        .where(Campaign.company_id == company_id, Campaign.status == "launched")
        .group_by(Campaign.id)
        .order_by(Campaign.launched_at.desc(), Campaign.id.desc())
    )
    for campaign, total, accessed, reported in campaign_stats:
        delivered += total
        accesses += accessed
        reports += reported
        campaign_rows.append({
            "title": campaign.title, "date": campaign.launched_at, "delivered": total,
            "access_rate": rate(accessed, total), "report_rate": rate(reported, total),
        })

    completed = sum(len(training[user.id]) for user in users)
    training_slots = len(users) * len(modules)
    rows = [{"user": user, "training": training[user.id], "risk": risks.get(user.id)} for user in users]
    return {
        "campaigns": campaign_rows, "participants": rows, "modules": modules,
        "delivered": delivered, "accesses": accesses, "reports": reports,
        "access_rate": rate(accesses, delivered), "report_rate": rate(reports, delivered),
        "completed": completed, "training_slots": training_slots, "training_rate": rate(completed, training_slots),
    }
