from datetime import timedelta

import click

from .extensions import db
from .models import Campaign, Company, Scenario, SimulationResult, TrainingAttempt, TrainingResult, User, utc_now
from .risk import MODEL_VERSION, evaluate_model, update_risk
from .scenarios import validate_scenario
from .training_content import ACTIVE_MODULE_IDS

DEMO_SCENARIOS = (
    (
        "curier", "O livrare în așteptare",
        "Vă scriu în legătură cu o livrare programată pe numele dumneavoastră. "
        "Intervalul de livrare a fost actualizat.",
        ["Expeditor neobișnuit", "Referință lipsă"],
    ),
    (
        "hr", "O actualizare din echipa de personal",
        "Am actualizat programul intern pentru săptămâna viitoare. "
        "Noua versiune a programului este disponibilă pentru consultare.",
        ["Canal neobișnuit", "Context neclar"],
    ),
    (
        "finante", "O notificare despre un document",
        "Vă scriu în legătură cu un document din dosarul dumneavoastră. "
        "Versiunea actualizată este disponibilă pentru consultare.",
        ["Context neclar", "Referință lipsă"],
    ),
)

PREVIOUS_DEMO_CONTENT = {
    "curier": "Curierul Lumin anunță o schimbare neașteptată în programul de livrare. "
    "Mesajul nu menționează ce colet este vizat.",
    "hr": "Atelierul Nordal anunță o modificare a programului intern. "
    "Mesajul apare pe un canal neobișnuit și nu oferă context.",
    "finante": "Cooperativa Meridian anunță că un document va fi revizuit în curând. "
    "Mesajul nu precizează la ce document se referă.",
}


def sync_demo_messages():
    for theme, title, content, _ in DEMO_SCENARIOS:
        db.session.execute(
            db.update(Scenario)
            .filter_by(source="demo", theme=theme, title=title, content=PREVIOUS_DEMO_CONTENT[theme])
            .values(content=content)
        )
    db.session.commit()


def create_accounts(company, domain, admin_name, employees):
    admin = User(company_id=company.id, role="admin", name=admin_name, email=f"admin@{domain}")
    admin.set_password("DemoAdmin!2026")
    accounts = []
    for local_part, name in employees:
        user = User(company_id=company.id, role="employee", name=name, email=f"{local_part}@{domain}")
        user.set_password("DemoAngajat!2026")
        accounts.append(user)
    db.session.add_all([admin, *accounts])
    db.session.flush()
    return accounts


def create_scenarios(company, date):
    scenarios = []
    for theme, title, content, signals in DEMO_SCENARIOS:
        data = validate_scenario({"title": title, "content": content, "signals": signals})
        scenarios.append(Scenario(
            company_id=company.id, theme=theme, status="approved", source="demo", approved_at=date, **data
        ))
    db.session.add_all(scenarios)
    db.session.flush()
    return scenarios


def previous_campaign(company, scenario, title, date, events):
    campaign = Campaign(
        company_id=company.id, scenario_id=scenario.id, title=title,
        created_at=date, launched_at=date, status="launched",
    )
    db.session.add(campaign)
    db.session.flush()
    for user, accessed, reported in events:
        db.session.add(SimulationResult(
            campaign_id=campaign.id, user_id=user.id, company_id=company.id, received_at=date,
            accessed_at=date + timedelta(minutes=10) if accessed else None,
            reported_at=date + timedelta(minutes=20) if reported else None,
        ))


def seed_demo():
    if db.session.scalar(db.select(db.func.count(Company.id))):
        return False

    now = utc_now()
    aurora = Company(name="Atelier Aurora")
    orizont = Company(name="Studio Orizont")
    db.session.add_all([aurora, orizont])
    db.session.flush()

    ana, andrei, mara, vlad, ioana = create_accounts(
        aurora, "aurora.test", "Irina Matei",
        [("ana", "Ana Ionescu"), ("andrei", "Andrei Luca"), ("mara", "Mara Dumitru"),
         ("vlad", "Vlad Pavel"), ("ioana", "Ioana Șerban")],
    )
    dan, elena = create_accounts(
        orizont, "orizont.test", "Radu Marin", [("dan", "Dan Toma"), ("elena", "Elena Stan")]
    )
    aurora_scenarios = create_scenarios(aurora, now - timedelta(days=16))
    orizont_scenarios = create_scenarios(orizont, now - timedelta(days=16))

    previous_campaign(aurora, aurora_scenarios[0], "Expeditor și livrare", now - timedelta(days=4), [
        (ana, False, True), (andrei, True, False), (mara, True, True), (vlad, False, True), (ioana, False, False),
    ])
    previous_campaign(aurora, aurora_scenarios[1], "Notificare internă HR", now - timedelta(days=12), [
        (ana, False, True), (andrei, True, False), (mara, False, True), (vlad, True, False), (ioana, False, False),
    ])
    previous_campaign(orizont, orizont_scenarios[2], "Document financiar Orizont", now - timedelta(days=7), [
        (dan, True, False), (elena, False, True),
    ])
    for user, scores in [
        (ana, [100, 100, 100]), (andrei, [50]), (mara, [100, 50]), (vlad, [100]), (elena, [100]),
    ]:
        for module_id, score in zip(ACTIVE_MODULE_IDS, scores):
            values = {"user_id": user.id, "module_id": module_id, "score": score, "completed_at": now - timedelta(days=2)}
            db.session.add_all([TrainingResult(**values), TrainingAttempt(**values)])
    db.session.flush()
    for user in (ana, andrei, mara, vlad, dan, elena):
        update_risk(user.id, user.company_id)
    db.session.commit()
    return True


def register_commands(app):
    @app.cli.command("init-demo")
    def init_demo():
        """Initialize the local database with two demonstration companies."""
        click.echo("Date demonstrative inițializate." if seed_demo() else "Baza demonstrativă există deja.")

    @app.cli.command("eval-risk")
    def eval_risk():
        """Evaluate the logistic regression on independent synthetic data."""
        metrics = evaluate_model()
        click.echo(
            f"{MODEL_VERSION} · {metrics['size']} exemple de test · "
            f"acuratețe {metrics['accuracy']:.3f} · ROC AUC {metrics['auc']:.3f}"
        )
