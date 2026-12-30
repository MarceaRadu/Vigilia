from sqlalchemy.dialects.sqlite import insert

from .extensions import db
from .models import TrainingAttempt, TrainingResult
from .risk import update_risk


def save_training_attempt(user_id, company_id, module_id, score, completed_at):
    key = {"user_id": user_id, "module_id": module_id}
    values = {"score": score, "completed_at": completed_at}
    statement = insert(TrainingResult).values(**key, **values)
    db.session.execute(statement.on_conflict_do_update(
        index_elements=["user_id", "module_id"], set_=values,
        where=TrainingResult.completed_at <= statement.excluded.completed_at,
    ))
    db.session.add(TrainingAttempt(**key, **values))
    update_risk(user_id, company_id)
