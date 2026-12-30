from phishing_lab.extensions import db
from phishing_lab.models import Campaign, Scenario, SimulationResult, User
from conftest import post


def test_campaign_status_filters_respect_company_and_follow_launch(app, admin):
    with app.app_context():
        company_id = db.session.scalar(db.select(User.company_id).filter_by(email="admin@aurora.test"))
        scenario_id = db.session.scalar(db.select(Scenario.id).filter_by(company_id=company_id))
    post(admin, "/admin/campanii/noua", {"title": "Campanie în filtrul de stare", "scenario_id": scenario_id})

    drafts = admin.get("/admin/campanii?stare=draft").text
    launched = admin.get("/admin/campanii?stare=launched").text
    assert "Campanie în filtrul de stare" in drafts
    assert "Expeditor și livrare" not in drafts
    assert "Campanie în filtrul de stare" not in launched
    assert "Expeditor și livrare" in launched and "Document financiar Orizont" not in launched

    with app.app_context():
        draft = db.session.scalar(db.select(Campaign).filter_by(title="Campanie în filtrul de stare"))
        campaign_id = draft.id
    post(admin, f"/admin/campanii/{campaign_id}/pornire")
    assert "Campanie în filtrul de stare" in admin.get("/admin/campanii?stare=launched").text
    assert "Nu există campanii în această stare." in admin.get("/admin/campanii?stare=draft").text
    assert "Campanie în filtrul de stare" in admin.get("/admin/campanii?stare=invalid").text


def test_inbox_detail_keeps_own_messages_and_preview_does_not_log_access(app, employee):
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="ioana@aurora.test"))
        user_id = user.id
        messages = db.session.scalars(
            db.select(SimulationResult).filter_by(user_id=user_id).order_by(SimulationResult.received_at.desc())
        ).all()
        newest, older = [item.campaign_id for item in messages]
        foreign = db.session.scalar(db.select(Campaign.id).where(Campaign.company_id != user.company_id))

    preview = employee.get("/angajat/inbox").text
    assert 'id="selected-message-title">O livrare în așteptare' in preview
    assert "Bianca Tudor" in preview and "bianca.tudor@colete-lumin.test" in preview
    assert "Către ioana@aurora.test" in preview
    assert "Mediu de test" not in preview and "exercițiu de instruire" not in preview
    detail = employee.get(f"/angajat/inbox/{older}").text
    assert 'id="selected-message-title">O actualizare din echipa de personal' in detail
    assert "Mediu de test" not in detail and "exercițiu de instruire" not in detail
    assert f'href="/angajat/inbox/{newest}"' in detail
    assert employee.get(f"/angajat/inbox/{foreign}").status_code == 404
    with app.app_context():
        for campaign_id in (newest, older):
            result = db.session.get(SimulationResult, (campaign_id, user_id))
            assert result.accessed_at is None and result.reported_at is None and result.submitted_at is None


def test_training_path_advances_after_saving_a_module(employee):
    training_url = "/angajat/instruire"
    page = employee.get(training_url).text
    assert "0 din 5 capitole finalizate" in page and "Începe instruirea" in page
    assert page.count('class="path-step upcoming"') == 1

    correct_answers = (1, 0, 2, 1, 2, 0, 1, 2, 0, 1)
    result = post(employee, f"{training_url}/5/quiz", {f"q{idx}": value for idx, value in enumerate(correct_answers)})
    assert "Punctaj salvat 100%" in result.text
    page = employee.get(training_url).text
    assert "1 din 5 capitole finalizate" in page
    assert 'href="/angajat/instruire/6">Continuă instruirea' in page
    assert 'href="/angajat/instruire/5">Reia capitolul' in page
