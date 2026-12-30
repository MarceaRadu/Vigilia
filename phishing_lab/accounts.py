import hashlib
import re
import secrets
from datetime import timedelta

from sqlalchemy import literal
from sqlalchemy.dialects.sqlite import insert
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import CompanyEnrollment, EmployeeRecovery, User, utc_now

DEMO_EMAIL = re.compile(r"[a-z0-9]+(?:[._+-][a-z0-9]+)*@(?:[a-z0-9]+(?:-[a-z0-9]+)*\.)+test")
CODE_PATTERN = re.compile(r"[A-Za-z0-9_-]{32}")
ENROLLMENT_LIFETIME = timedelta(hours=24)


def valid_email(email):
    return len(email) <= 150 and DEMO_EMAIL.fullmatch(email) is not None


def code_digest(code):
    return hashlib.sha256(code.encode("ascii")).hexdigest()


def issue_enrollment(company_id, email_domain):
    code = secrets.token_urlsafe(24)
    expires_at = utc_now() + ENROLLMENT_LIFETIME
    values = {"email_domain": email_domain, "code_digest": code_digest(code), "expires_at": expires_at}
    statement = insert(CompanyEnrollment).values(company_id=company_id, **values)
    db.session.execute(statement.on_conflict_do_update(index_elements=["company_id"], set_=values))
    db.session.commit()
    return code, expires_at


def register_employee(name, email, password, code):
    if not CODE_PATTERN.fullmatch(code):
        return None

    enrollment = db.select(CompanyEnrollment.company_id).where(
        CompanyEnrollment.code_digest == code_digest(code),
        CompanyEnrollment.email_domain == email.rsplit("@", 1)[1],
    )
    if db.session.scalar(enrollment.where(CompanyEnrollment.expires_at > utc_now())) is None:
        return None

    password_hash = generate_password_hash(password)
    # Check the code again as part of the insert so rotation and expiry cannot race signup.
    registration_values = enrollment.where(CompanyEnrollment.expires_at > utc_now()).add_columns(
        literal(name), literal(email), literal(password_hash), literal("employee"), literal(True), literal(1)
    )
    statement = db.insert(User.__table__).from_select(
        ("company_id", "name", "email", "password_hash", "role", "active", "session_version"),
        registration_values,
    )
    user_id = db.session.scalar(statement.returning(User.id))
    if user_id is None:
        return None
    recovery_code = secrets.token_urlsafe(24)
    db.session.add(EmployeeRecovery(user_id=user_id, code_digest=code_digest(recovery_code)))
    db.session.commit()
    return db.session.get(User, user_id), recovery_code


def active_employee(user_id, session_version):
    return (
        User.id == user_id,
        User.role == "employee",
        User.active.is_(True),
        User.session_version == session_version,
    )


def change_password(user_id, session_version, password):
    updated = db.session.execute(
        db.update(User).where(*active_employee(user_id, session_version)).values(
            password_hash=generate_password_hash(password), session_version=User.session_version + 1
        )
    ).rowcount
    db.session.commit()
    return updated == 1


def issue_recovery(user_id, session_version):
    code = secrets.token_urlsafe(24)
    digest = code_digest(code)
    values = db.select(User.id, literal(digest)).where(*active_employee(user_id, session_version))
    statement = (
        insert(EmployeeRecovery).from_select(("user_id", "code_digest"), values)
        .on_conflict_do_update(index_elements=["user_id"], set_={"code_digest": digest})
    )
    updated = db.session.execute(statement).rowcount
    db.session.commit()
    return code if updated == 1 else None


def recover_password(email, code, password):
    if not valid_email(email) or not CODE_PATTERN.fullmatch(code):
        return None

    digest = code_digest(code)
    user_id = db.session.scalar(
        db.select(User.id).join(EmployeeRecovery).where(
            User.email == email, User.role == "employee", User.active.is_(True),
            EmployeeRecovery.code_digest == digest,
        )
    )
    if user_id is None:
        return None

    new_password_hash = generate_password_hash(password)
    replacement = secrets.token_urlsafe(24)
    consumed = db.session.execute(
        db.update(EmployeeRecovery).where(
            EmployeeRecovery.user_id == user_id, EmployeeRecovery.code_digest == digest
        ).values(code_digest=code_digest(replacement))
    ).rowcount
    if consumed != 1:
        db.session.rollback()
        return None

    updated = db.session.execute(
        db.update(User).where(User.id == user_id, User.active.is_(True), User.role == "employee").values(
            password_hash=new_password_hash, session_version=User.session_version + 1
        )
    ).rowcount
    if updated != 1:
        db.session.rollback()
        return None
    db.session.commit()
    return replacement
