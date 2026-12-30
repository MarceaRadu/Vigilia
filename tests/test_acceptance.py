import io
import json
import os
import re

import pytest
from sqlalchemy.exc import IntegrityError

from phishing_lab.extensions import db
from phishing_lab.mail_content import MAIL_PROFILES
from phishing_lab.models import Campaign, RiskScore, Scenario, SimulationResult, TrainingAttempt, TrainingResult, User
from phishing_lab.reporting import company_report
from phishing_lab.risk import MODEL_VERSION, evaluate_model
from phishing_lab.scenarios import CUSTOM_THEME, THEMES, ScenarioError, generate_scenario, validate_scenario
from conftest import login, post

TRAINING_ANSWERS = {
    5: (1, 0, 2, 1, 2, 0, 1, 2, 0, 1),
    6: (0, 2, 0, 1, 2, 0, 1, 2, 0, 1),
    7: (1, 2, 0, 1, 0, 2, 1, 1, 2, 0),
    8: (1, 0, 2, 0, 1, 2, 0, 1, 0, 2),
    9: (2, 0, 1, 0, 1, 0, 2, 1, 0, 2),
}


def user_by_email(email):
    return db.session.scalar(db.select(User).filter_by(email=email))


def create_draft(app, client, scenario_id, title):
    assert post(client, "/admin/campanii/noua", {"title": title, "scenario_id": scenario_id}).status_code == 200
    with app.app_context():
        draft = db.session.scalar(db.select(Campaign).filter_by(title=title))
        assert draft.status == "draft"
        return draft.id


def test_01_valid_login_logout_and_session(app):
    client = app.test_client()
    response = login(client)
    assert response.status_code == 200 and b"Panou de control" in response.data
    headers = response.headers
    assert headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    response = post(client, "/logout")
    assert "Intră în cont" in response.text
    assert client.get("/admin/").status_code == 302


def test_02_invalid_login_and_csrf(app):
    client = app.test_client()
    invalid = login(client, password="invalid password")
    assert invalid.status_code == 401
    assert b"parola este incorect" in invalid.data
    assert client.post("/login", data={"email": "admin@aurora.test", "password": "DemoAdmin!2026"}).status_code == 400
    assert client.get("/admin/").status_code == 302


def test_03_manage_employees(app, admin):
    with app.app_context():
        user = user_by_email("ioana@aurora.test")
        user_id = user.id
        password_hash = user.password_hash
    assert "Ioana Șerban" in admin.get("/admin/utilizatori").text
    assert post(admin, "/admin/utilizatori/nou").status_code == 404
    assert post(admin, f"/admin/utilizatori/{user_id}/editare", {"password": "Noua-Parola-2026"}).status_code == 404
    assert post(admin, "/angajat/cont", {"action": "password"}).status_code == 403
    old_session = app.test_client()
    assert login(old_session, "ioana@aurora.test").status_code == 200
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "no"}).status_code == 200
    assert old_session.get("/angajat/inbox").status_code == 302
    assert login(app.test_client(), "ioana@aurora.test").status_code == 401
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "yes"}).status_code == 200
    assert login(app.test_client(), "ioana@aurora.test").status_code == 200
    with app.app_context():
        assert db.session.get(User, user_id).password_hash == password_hash


def test_04_role_restrictions(employee, admin):
    for path in ("/admin/", "/admin/campanii", "/admin/utilizatori"):
        assert employee.get(path).status_code == 403
    assert post(employee, "/admin/scenarii/generare", {"theme": "hr"}).status_code == 403
    assert admin.get("/angajat/inbox").status_code == 403
    assert admin.get("/angajat/rezultate").status_code == 403


def test_05_company_isolation_and_database_constraints(app, admin, employee):
    with app.app_context():
        company_id = user_by_email("dan@orizont.test").company_id
        aurora_id = user_by_email("ana@aurora.test").company_id
        user_id = user_by_email("dan@orizont.test").id
        scenario_id = db.session.scalar(db.select(Scenario.id).filter_by(company_id=company_id))
        campaign_id = db.session.scalar(db.select(Campaign.id).filter_by(company_id=company_id))
        db.session.add(Campaign(company_id=aurora_id, scenario_id=scenario_id, title="Inconsistent"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "no"}).status_code == 404
    assert admin.get(f"/admin/scenarii/{scenario_id}").status_code == 404
    assert post(admin, f"/admin/scenarii/{scenario_id}/aprobare", {"reviewed": "yes"}).status_code == 404
    assert post(admin, "/admin/campanii/noua", {"title": "Acces străin", "scenario_id": scenario_id}).status_code == 404
    assert post(admin, f"/admin/campanii/{campaign_id}/pornire").status_code == 404
    assert employee.get(f"/angajat/inbox/{campaign_id}").status_code == 404
    assert employee.get(f"/angajat/inbox/{campaign_id}/simulare").status_code == 404
    assert post(employee, f"/angajat/inbox/{campaign_id}/raportare").status_code == 404
    with app.app_context():
        result = db.session.scalar(db.select(SimulationResult).filter_by(company_id=aurora_id))
        private_campaign = result.campaign_id
        ioana_id = user_by_email("ioana@aurora.test").id
        db.session.delete(db.session.get(SimulationResult, (private_campaign, ioana_id)))
        db.session.commit()
    assert employee.get(f"/angajat/inbox/{private_campaign}").status_code == 404


def test_06_three_scenarios_launch_in_internal_inbox(app, admin, employee):
    with app.app_context():
        company_id = user_by_email("admin@aurora.test").company_id
        scenarios = db.session.scalars(db.select(Scenario).filter_by(company_id=company_id)).all()
        assert {scenario.theme for scenario in scenarios} == set(THEMES)
        scenario_ids = [scenario.id for scenario in scenarios]
        vlad_id = user_by_email("vlad@aurora.test").id
    assert post(admin, f"/admin/utilizatori/{vlad_id}/stare", {"active": "no"}).status_code == 200
    for scenario_id in scenario_ids:
        campaign_id = create_draft(app, admin, scenario_id, f"Verificare {scenario_id}")
        assert "4 angajați" in post(admin, f"/admin/campanii/{campaign_id}/pornire").text
        assert employee.get(f"/angajat/inbox/{campaign_id}").status_code == 200
        assert "deja pornită" in post(admin, f"/admin/campanii/{campaign_id}/pornire").text
        with app.app_context():
            recipients = db.session.scalars(db.select(SimulationResult).filter_by(campaign_id=campaign_id)).all()
            assert len(recipients) == 4 and {item.company_id for item in recipients} == {company_id}
            assert vlad_id not in {item.user_id for item in recipients}


def test_07_launch_requires_review_and_active_recipients(app, admin):
    with app.app_context():
        company_id = user_by_email("admin@aurora.test").company_id
        scenario = db.session.scalar(db.select(Scenario).filter_by(company_id=company_id))
        scenario.status = "pending"
        scenario_id = scenario.id
        db.session.commit()
    campaign_id = create_draft(app, admin, scenario_id, "Aprobare necesară")
    assert "Aprobă scenariul" in post(admin, f"/admin/campanii/{campaign_id}/pornire").text
    assert post(admin, f"/admin/scenarii/{scenario_id}/aprobare").status_code == 400
    assert "Scenariul a fost aprobat" in post(admin, f"/admin/scenarii/{scenario_id}/aprobare", {"reviewed": "yes"}).text
    with app.app_context():
        db.session.execute(db.update(User).filter_by(company_id=company_id, role="employee").values(active=False))
        db.session.commit()
    assert "cel puțin" in post(admin, f"/admin/campanii/{campaign_id}/pornire").text
    with app.app_context():
        assert db.session.get(Campaign, campaign_id).status == "draft"
        assert db.session.get(Scenario, scenario_id).status == "approved"
        assert not db.session.scalars(db.select(SimulationResult).filter_by(campaign_id=campaign_id)).all()


def test_08_simulation_confirmation_and_report_are_mutually_exclusive(app, employee):
    with app.app_context():
        employee_id = user_by_email("ioana@aurora.test").id
        campaign_id, other_id = db.session.scalars(
            db.select(SimulationResult.campaign_id).filter_by(user_id=employee_id)
            .order_by(SimulationResult.campaign_id)
        ).all()
    message = f"/angajat/inbox/{campaign_id}"
    sample = {"sample_recipient": "a", "sample_address": "b"}
    assert employee.get(f"{message}/simulare", follow_redirects=True).request.path == message
    assert post(employee, f"{message}/confirmare", sample).request.path == message
    landing = post(employee, f"{message}/accesare")
    assert landing.request.path == f"{message}/simulare"
    assert "Alina Dobre" in landing.text and "Adresă de livrare" in landing.text
    assert "Exercițiu Vigilia · date fictive" in landing.text
    assert 'class="workspace-shell"' not in landing.text
    assert '<textarea' not in landing.text and 'type="text"' not in landing.text
    invalid_samples = (
        {},
        {"sample_recipient": "a"},
        {**sample, "sample_address": "arbitrar"},
        {**sample, "extra": "arbitrar"},
    )
    for invalid in invalid_samples:
        assert post(employee, f"{message}/confirmare", invalid).request.path == f"{message}/simulare"
    page = post(employee, f"{message}/confirmare", sample)
    assert page.request.path == message and "Ai confirmat trimiterea datelor de test" in page.text
    assert "Raportează" not in page.text
    with app.app_context():
        result = db.session.get(SimulationResult, (campaign_id, employee_id))
        times = (result.accessed_at, result.submitted_at)
        assert all(times) and result.reported_at is None
    assert post(employee, f"{message}/raportare").request.path == message
    assert post(employee, f"{message}/confirmare", sample).request.path == message
    assert post(employee, f"{message}/accesare").request.path == message
    with app.app_context():
        result = db.session.get(SimulationResult, (campaign_id, employee_id))
        assert (result.accessed_at, result.submitted_at) == times and result.reported_at is None

    other_message = f"/angajat/inbox/{other_id}"
    assert "a fost raportat" in post(employee, f"{other_message}/raportare").text
    with app.app_context():
        reported_at = db.session.get(SimulationResult, (other_id, employee_id)).reported_at
        assert reported_at is not None
    assert post(employee, f"{other_message}/accesare").request.path == other_message
    hr_sample = {"sample_employee": "a", "sample_team": "a"}
    assert post(employee, f"{other_message}/confirmare", hr_sample).request.path == other_message
    assert post(employee, f"{other_message}/raportare").request.path == other_message
    with app.app_context():
        result = db.session.get(SimulationResult, (other_id, employee_id))
        assert result.reported_at == reported_at and result.accessed_at is None and result.submitted_at is None


def test_09_llm_http_contract_validation_and_approval(app, admin, monkeypatch):
    draft = {
        "title": "O notificare pentru o livrare",
        "content": "Curierul Lumin anunță o modificare neașteptată. Referința coletului lipsește din mesaj.",
        "signals": ["Context neclar", "Referință lipsă"],
    }
    requests = []

    class LocalModel:
        def open(self, request, timeout):
            requests.append((request, timeout))
            return io.BytesIO(json.dumps({"done": True, "response": json.dumps(draft)}).encode())

    monkeypatch.setattr("phishing_lab.scenarios.build_opener", lambda *_: LocalModel())
    assert post(admin, "/admin/scenarii/generare", {"theme": "necunoscuta"}).status_code == 400
    response = post(admin, "/admin/scenarii/generare", {"theme": "curier"})
    assert response.status_code == 200 and "De verificat" in response.text
    request, timeout = requests[0]
    assert request.full_url == f"http://127.0.0.1:{app.config['OLLAMA_PORT']}/api/generate"
    assert timeout == 90
    payload = json.loads(request.data)
    assert payload["stream"] is False and "Curierul Lumin" in payload["prompt"] and payload["format"]["type"] == "object"
    for blocked in (
        "Consultă acest site la https://exemplu.test.",
        "Introdu parola în formular pentru a confirma solicitarea.",
        "Mesajul apare pe portal.example.com fără alte date.",
    ):
        draft["content"] = blocked
        assert "nu a trecut verificarea" in post(admin, "/admin/scenarii/generare", {"theme": "hr"}).text
    with app.app_context():
        ai = db.session.scalars(db.select(Scenario).filter_by(source="ai")).all()
        assert len(ai) == 1 and ai[0].status == "pending"


def test_custom_scenario_uses_description_and_reuses_review(app, admin, monkeypatch):
    description = "Un anunț formal despre mutarea ședinței săptămânale."
    generated = {
        "title": "Reprogramarea ședinței săptămânale",
        "content": "Vă scriem în legătură cu ședința săptămânală. Ora întâlnirii a fost actualizată.",
        "signals": ["Context neclar", "Referință lipsă"],
    }
    prompts = []

    class LocalModel:
        def open(self, request, timeout):
            prompts.append(json.loads(request.data)["prompt"])
            return io.BytesIO(json.dumps({"done": True, "response": json.dumps(generated)}).encode())

    monkeypatch.setattr("phishing_lab.scenarios.build_opener", lambda *_: LocalModel())
    path = "/admin/scenarii/generare"
    for invalid_description in ("   ", "x" * 601):
        response = post(admin, path, {"theme": CUSTOM_THEME, "description": invalid_description})
        assert response.status_code == 422 and "15–600 de caractere" in response.text
        assert '<details class="custom-scenario" open>' in response.text
    assert not prompts

    response = post(admin, path, {"theme": CUSTOM_THEME, "description": description})
    assert response.status_code == 200 and description in prompts[0]
    assert generated["title"] in response.text and "De verificat" in response.text
    assert "daria.marin@biroul-noria.test" in response.text
    assert "Personalizat" in admin.get("/admin/campanii").text

    generated["content"] = "Introdu parola în formular pentru a confirma solicitarea."
    response = post(admin, path, {"theme": CUSTOM_THEME, "description": description})
    assert response.status_code == 422 and "nu a trecut verificarea" in response.text
    assert description in response.text
    with app.app_context():
        scenario, = db.session.scalars(db.select(Scenario).filter_by(source="ai")).all()
        assert scenario.theme == CUSTOM_THEME and scenario.status == "pending"
        assert scenario.company_id == user_by_email("admin@aurora.test").company_id


def test_10_ml_real_model_validation_and_missing_history(app, employee):
    assert "Istoric insuficient" in employee.get("/angajat/rezultate").text
    metrics = evaluate_model()
    assert metrics["size"] == 600 and metrics["auc"] > 0.60
    with app.app_context():
        user = user_by_email("ioana@aurora.test")
        assert db.session.get(RiskScore, user.id) is None
        user_id = user.id
        campaign_id = db.session.scalar(db.select(SimulationResult.campaign_id).filter_by(user_id=user_id))
    post(employee, f"/angajat/inbox/{campaign_id}/accesare")
    with app.app_context():
        risk = db.session.get(RiskScore, user_id)
        assert 0 < risk.score < 100 and risk.model_version == MODEL_VERSION


def test_11_each_training_module_has_story_cards_and_separate_quiz(employee):
    for (module_id, answers), card_count in zip(TRAINING_ANSWERS.items(), (7, 6, 7, 6, 6), strict=True):
        path = f"/angajat/instruire/{module_id}"
        lesson = employee.get(path)
        assert lesson.status_code == 200
        assert lesson.text.count('class="panel story-card" id="capitol-') == card_count
        assert 'id="chestionar"' not in lesson.text
        assert f'href="{path}/quiz"' in lesson.text and "Începe quiz-ul" in lesson.text
        quiz = employee.get(f"{path}/quiz")
        assert quiz.status_code == 200 and 'id="chestionar"' in quiz.text
        assert 'id="capitol-' not in quiz.text
        assert quiz.text.count('<fieldset class="panel story-card story-question"') == 10
        response = post(employee, f"{path}/quiz", {f"q{index}": value for index, value in enumerate(answers)})
        assert response.request.path == f"{path}/feedback"
        assert "Punctaj salvat 100%" in response.text and response.text.count("Răspuns corect") == len(answers)
    assert employee.get("/angajat/rezultate").text.count("100%") == 5


def test_12_training_rejects_bad_answers_and_stores_latest_score(app, employee):
    path = "/angajat/instruire/5/quiz"
    valid = {f"q{index}": value for index, value in enumerate(TRAINING_ANSWERS[5])}
    assert post(employee, path, {**valid, "q9": -1}).status_code == 422
    assert post(employee, path, {"q0": 1, "q1": 0}).status_code == 422
    with app.app_context():
        user_id = user_by_email("ioana@aurora.test").id
        assert db.session.get(TrainingResult, (user_id, 5)) is None
    mixed_answers = {**valid, **{f"q{index}": (valid[f"q{index}"] + 1) % 3 for index in range(5)}}
    mixed = post(employee, path, mixed_answers).text
    assert "Punctaj salvat 50%" in mixed and mixed.count("De revăzut") == 5
    wrong = {question: (value + 1) % 3 for question, value in valid.items()}
    assert "Punctaj salvat 0%" in post(employee, path, wrong).text
    with app.app_context():
        result = db.session.get(TrainingResult, (user_id, 5))
        assert result.score == 0 and result.completed_at is not None


def test_13_report_rates_and_training_baseline(app, admin):
    with app.app_context():
        report = company_report(user_by_email("admin@aurora.test").company_id)
        assert (report["delivered"], report["accesses"], report["reports"]) == (10, 4, 5)
        assert (report["access_rate"], report["report_rate"], report["training_rate"]) == (40, 50, 28)
        assert (report["completed"], report["training_slots"]) == (7, 25)
    page = admin.get("/admin/").text
    assert "40%" in page and "50%" in page and "28%" in page
    assert "Raport de instruire" in page and "Tipărește raportul" not in page


def test_admin_employee_history_shows_activity_and_all_attempts(app, admin, employee):
    with app.app_context():
        user_id = user_by_email("ioana@aurora.test").id
        foreign_id = user_by_email("dan@orizont.test").id
        admin_id = user_by_email("admin@aurora.test").id
        courier_id, hr_id = db.session.scalars(
            db.select(SimulationResult.campaign_id).filter_by(user_id=user_id)
            .order_by(SimulationResult.campaign_id)
        ).all()
    path = f"/admin/utilizatori/{user_id}/istoric"
    assert f'href="{path}"' in admin.get("/admin/utilizatori").text
    assert employee.get(path).status_code == 403
    assert admin.get(f"/admin/utilizatori/{foreign_id}/istoric").status_code == 404
    assert admin.get(f"/admin/utilizatori/{admin_id}/istoric").status_code == 404
    empty_training = admin.get(path).text
    assert "0 din 5 capitole finalizate" in empty_training and "nu a trimis încă niciun chestionar" in empty_training

    post(employee, f"/angajat/inbox/{courier_id}/accesare")
    post(employee, f"/angajat/inbox/{courier_id}/confirmare", {"sample_recipient": "a", "sample_address": "b"})
    post(employee, f"/angajat/inbox/{hr_id}/raportare")
    quiz = "/angajat/instruire/5/quiz"
    post(employee, quiz, {f"q{index}": value for index, value in enumerate(TRAINING_ANSWERS[5])})
    post(employee, quiz, {f"q{index}": (value + 1) % 3 for index, value in enumerate(TRAINING_ANSWERS[5])})
    assert post(employee, quiz, {"q0": 1}).status_code == 422
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "no"}).status_code == 200

    response = admin.get(path)
    assert response.status_code == 200
    page = response.text
    assert "Ioana Șerban" in page and "Cont inactiv" in page
    assert "Expeditor și livrare" in page and "Notificare internă HR" in page
    assert "Document financiar Orizont" not in page
    assert "1 din 5 capitole finalizate" in page and "Fără punctaj" in page
    assert page.count('class="number">100%</td>') == 1
    assert page.count('class="number">0%</td>') == 1
    assert page.index('class="number">0%</td>') < page.index('class="number">100%</td>')

    with app.app_context():
        courier = db.session.get(SimulationResult, (courier_id, user_id))
        hr = db.session.get(SimulationResult, (hr_id, user_id))
        for value in (courier.received_at, courier.accessed_at, courier.submitted_at, hr.reported_at):
            assert f'datetime="{value.isoformat()}Z"' in page
        attempts = db.session.scalars(db.select(TrainingAttempt).filter_by(user_id=user_id)).all()
        assert sorted(attempt.score for attempt in attempts) == [0, 100]
        assert db.session.get(TrainingResult, (user_id, 5)).score == 0


def test_14_report_respects_company(app, admin):
    aurora = admin.get("/admin/").text
    assert "Ana Ionescu" in aurora and "Dan Toma" not in aurora
    assert "Document financiar Orizont" not in aurora
    other = app.test_client()
    assert login(other, "admin@orizont.test").status_code == 200
    orizont = other.get("/admin/").text
    assert "Dan Toma" in orizont and "Ana Ionescu" not in orizont
    assert "Document financiar Orizont" in orizont and "Expeditor și livrare" not in orizont


def test_15_complete_workflow_updates_report(app, admin, employee):
    with app.app_context():
        user = user_by_email("ioana@aurora.test")
        scenario_id = db.session.scalar(db.select(Scenario.id).filter_by(company_id=user.company_id))
        company_id, user_id = user.company_id, user.id
    campaign_id = create_draft(app, admin, scenario_id, "Flux demonstrativ")
    post(admin, f"/admin/campanii/{campaign_id}/pornire")
    message = employee.get(f"/angajat/inbox/{campaign_id}")
    assert "Vezi detaliile livrării" in message.text and "Intervalele sunt orientative" in message.text
    landing = post(employee, f"/angajat/inbox/{campaign_id}/accesare")
    assert "Confirmă detaliile" in landing.text and "Ce puteai observa" not in landing.text
    reported = post(employee, f"/angajat/inbox/{campaign_id}/raportare")
    assert "a fost raportat" in reported.text and "Ce puteai observa" in reported.text
    assert "Acest mesaj a făcut parte dintr-un exercițiu de instruire." in reported.text
    sample = {"sample_recipient": "a", "sample_address": "a"}
    assert post(employee, f"/angajat/inbox/{campaign_id}/confirmare", sample).request.path == message.request.path
    answers = {f"q{index}": value for index, value in enumerate(TRAINING_ANSWERS[6])}
    assert "100%" in post(employee, "/angajat/instruire/6/quiz", answers).text
    with app.app_context():
        report = company_report(company_id)
        assert (report["delivered"], report["accesses"], report["reports"], report["completed"]) == (15, 5, 6, 8)
        result = db.session.get(SimulationResult, (campaign_id, user_id))
        assert result.accessed_at and result.reported_at and result.submitted_at is None
        row = next(item for item in report["participants"] if item["user"].id == user_id)
        assert row["risk"] and row["training"] == {6: 100}
    assert "Flux demonstrativ" in admin.get("/admin/").text


def test_16_llm_failure_does_not_save_unverified_scenario(app, admin, monkeypatch):
    class Unavailable:
        def open(self, *_args, **_kwargs):
            raise TimeoutError()

    monkeypatch.setattr("phishing_lab.scenarios.build_opener", lambda *_: Unavailable())
    assert "nu a returnat un răspuns complet" in post(admin, "/admin/scenarii/generare", {"theme": "hr"}).text
    with app.app_context():
        assert not db.session.scalars(db.select(Scenario).filter_by(source="ai")).all()
    with pytest.raises(ScenarioError):
        validate_scenario({"title": "", "content": "", "signals": ["Expeditor neobișnuit"] * 2})


@pytest.mark.skipif(os.getenv("RUN_LIVE_LLM") != "1", reason="Cere modelul Ollama pornit local")
@pytest.mark.parametrize("theme", (*THEMES, CUSTOM_THEME))
def test_17_live_llm(app, admin, employee, theme):
    form = {"theme": theme}
    if theme == CUSTOM_THEME:
        form["description"] = "Un anunț despre mutarea ședinței săptămânale. Ton formal și motiv vag."
    response = post(admin, "/admin/scenarii/generare", form)
    assert response.status_code == 200 and "De verificat" in response.text, re.findall(
        r'role="alert">([^<]+)', response.text
    )
    with app.app_context():
        scenario = db.session.scalar(db.select(Scenario).filter_by(source="ai", theme=theme))
        assert scenario and scenario.status == "pending"
        parsed = validate_scenario({"title": scenario.title, "content": scenario.content, "signals": scenario.signals})
        assert parsed["content"]
        if theme == CUSTOM_THEME:
            assert any(word in parsed["content"].lower() for word in ("ședinț", "întâlnir"))
        scenario_id = scenario.id
    assert "Scenariul a fost aprobat" in post(
        admin, f"/admin/scenarii/{scenario_id}/aprobare", {"reviewed": "yes"}
    ).text
    campaign_id = create_draft(app, admin, scenario_id, "Exercițiu cu scenariu AI")
    assert "5 angajați" in post(admin, f"/admin/campanii/{campaign_id}/pornire").text
    message = employee.get(f"/angajat/inbox/{campaign_id}").text
    mail = MAIL_PROFILES[theme]
    assert parsed["title"] in message and mail.paragraphs[0] in message
    landing = post(employee, f"/angajat/inbox/{campaign_id}/accesare")
    assert mail.form_title in landing.text
    for field in mail.fields:
        assert f'name="{field.name}"' in landing.text and field.options[0][1] in landing.text
