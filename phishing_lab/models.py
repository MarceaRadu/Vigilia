from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Company(db.Model):
    __tablename__ = "companies"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("company_id", "id"),
        CheckConstraint("role IN ('admin', 'employee')"),
    )

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.ForeignKey("companies.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(150), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(12), nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    session_version = db.Column(db.Integer, nullable=False, default=0)

    company = db.relationship(Company)

    @property
    def is_active(self):
        return self.active

    def get_id(self):
        return f"{self.id}:{self.session_version}"

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.session_version = (self.session_version or 0) + 1

    def accepts_password(self, password):
        return check_password_hash(self.password_hash, password)


class CompanyEnrollment(db.Model):
    __tablename__ = "company_enrollments"

    company_id = db.Column(db.ForeignKey("companies.id"), primary_key=True)
    email_domain = db.Column(db.String(150), nullable=False)
    code_digest = db.Column(db.String(64), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)


class EmployeeRecovery(db.Model):
    __tablename__ = "employee_recovery"

    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)
    code_digest = db.Column(db.String(64), nullable=False)


class Scenario(db.Model):
    __tablename__ = "scenarios"
    __table_args__ = (
        UniqueConstraint("company_id", "id"),
        CheckConstraint("status IN ('pending', 'approved')"),
        CheckConstraint("source IN ('demo', 'ai')"),
    )

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.ForeignKey("companies.id"), nullable=False, index=True)
    theme = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    signals = db.Column(db.JSON, nullable=False)
    status = db.Column(db.String(12), nullable=False, default="pending")
    source = db.Column(db.String(8), nullable=False)
    approved_at = db.Column(db.DateTime)


class Campaign(db.Model):
    __tablename__ = "campaigns"
    __table_args__ = (
        UniqueConstraint("company_id", "id"),
        ForeignKeyConstraint(("company_id", "scenario_id"), ("scenarios.company_id", "scenarios.id")),
        CheckConstraint("status IN ('draft', 'launched')"),
    )

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.ForeignKey("companies.id"), nullable=False, index=True)
    scenario_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    launched_at = db.Column(db.DateTime)
    status = db.Column(db.String(12), nullable=False, default="draft")

    scenario = db.relationship(Scenario)


class SimulationResult(db.Model):
    __tablename__ = "simulation_results"
    __table_args__ = (
        ForeignKeyConstraint(("company_id", "campaign_id"), ("campaigns.company_id", "campaigns.id")),
        ForeignKeyConstraint(("company_id", "user_id"), ("users.company_id", "users.id")),
    )

    campaign_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, primary_key=True, index=True)
    company_id = db.Column(db.Integer, nullable=False, index=True)
    received_at = db.Column(db.DateTime, nullable=False)
    accessed_at = db.Column(db.DateTime)
    reported_at = db.Column(db.DateTime)
    submitted_at = db.Column(db.DateTime)

    campaign = db.relationship(Campaign)


class TrainingModule(db.Model):
    __tablename__ = "training_modules"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    summary = db.Column(db.String(180), nullable=False)
    content = db.Column(db.JSON, nullable=False)
    questions = db.Column(db.JSON, nullable=False)


class TrainingResult(db.Model):
    __tablename__ = "training_results"
    __table_args__ = (CheckConstraint("score BETWEEN 0 AND 100"),)

    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)
    module_id = db.Column(db.ForeignKey("training_modules.id"), primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=False)


class TrainingAttempt(db.Model):
    __tablename__ = "training_attempts"
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND 100"),
        CheckConstraint("source IN ('web', 'email')"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    module_id = db.Column(db.ForeignKey("training_modules.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=False)
    source = db.Column(db.String(12), nullable=False, server_default="web")


class RiskScore(db.Model):
    __tablename__ = "risk_scores"
    __table_args__ = (CheckConstraint("score BETWEEN 0 AND 100"),)

    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)
    score = db.Column(db.Integer, nullable=False)
    calculated_at = db.Column(db.DateTime, nullable=False)
    model_version = db.Column(db.String(20), nullable=False)
