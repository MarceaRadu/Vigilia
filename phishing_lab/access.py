from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from .extensions import db


def requires_role(role):
    def decorate(view):
        @login_required
        @wraps(view)
        def allowed(*args, **kwargs):
            if current_user.role != role:
                abort(403)
            return view(*args, **kwargs)

        return allowed

    return decorate


def company_record(model, record_id):
    return db.first_or_404(
        db.select(model).filter_by(id=record_id, company_id=current_user.company_id)
    )
