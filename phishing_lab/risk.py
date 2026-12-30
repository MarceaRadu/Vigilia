from functools import lru_cache

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score

from .extensions import db
from .models import RiskScore, SimulationResult, TrainingResult, utc_now

MODEL_VERSION = "logreg-demo-v1"


def synthetic_samples(seed, size):
    rng = np.random.default_rng(seed)
    attention = rng.beta(2.4, 2.4, size)
    prior_count = rng.integers(2, 15, size)
    access = rng.binomial(prior_count, 0.09 + 0.76 * (1 - attention)) / prior_count
    report = rng.binomial(prior_count, 0.05 + 0.81 * attention) / prior_count
    training = np.clip(0.13 + 0.83 * attention + rng.normal(0, 0.15, size), 0, 1)
    no_training = rng.random(size) < 0.2
    training[no_training] = 0.5
    future_probability = np.clip(
        0.08 + 0.86 * (1 - attention) + rng.normal(0, 0.08, size), 0, 1
    )
    future_access = rng.binomial(1, future_probability)
    return np.column_stack((access, report, training)), future_access


@lru_cache(maxsize=1)
def train_model():
    features, targets = synthetic_samples(seed=192, size=2400)
    return LogisticRegression(random_state=192, max_iter=500).fit(features, targets)


def evaluate_model():
    features, targets = synthetic_samples(seed=824, size=600)
    model = train_model()
    probabilities = model.predict_proba(features)[:, 1]
    return {
        "size": len(targets),
        "accuracy": float(accuracy_score(targets, model.predict(features))),
        "auc": float(roc_auc_score(targets, probabilities)),
    }


def update_risk(user_id, company_id):
    observations = db.session.scalars(
        db.select(SimulationResult).filter_by(user_id=user_id, company_id=company_id)
        .where(db.or_(SimulationResult.accessed_at.is_not(None), SimulationResult.reported_at.is_not(None)))
    ).all()
    if not observations:
        return None
    scores = db.session.scalars(
        db.select(TrainingResult.score).filter_by(user_id=user_id)
    ).all()
    features = [
        sum(item.accessed_at is not None for item in observations) / len(observations),
        sum(item.reported_at is not None for item in observations) / len(observations),
        sum(scores) / (100 * len(scores)) if scores else 0.5,
    ]
    probability = train_model().predict_proba([features])[0, 1]
    row = db.session.get(RiskScore, user_id)
    if row is None:
        row = RiskScore(user_id=user_id)
        db.session.add(row)
    row.score = round(probability * 100)
    row.calculated_at = utc_now()
    row.model_version = MODEL_VERSION
    return row
