import re
import shutil
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from phishing_lab import accounts, create_app
from phishing_lab.extensions import db
from phishing_lab.models import CompanyEnrollment, EmployeeRecovery, SimulationResult, TrainingResult, User, utc_now
from conftest import login, post

ENROLLMENT_URL = "/admin/utilizatori/cod-inscriere"
REGISTER_URL = "/inscriere"
ACCOUNT_URL = "/angajat/cont"
RECOVERY_URL = "/recuperare-parola"
PASSWORD = "Parola-Test-2026"


def issued_code(response):
    match = re.search(r'id="issued-code" value="([A-Za-z0-9_-]{32})"', response.text)
    assert response.status_code == 200 and match, re.findall(r'role="alert">(.*?)<', response.text)
    assert response.headers["Cache-Control"] == "no-store"
    assert all(match[1] not in cookie for cookie in response.headers.getlist("Set-Cookie"))
    return match[1]


def registration(code, email="nou@aurora.test"):
    return {"name": "Nume Demonstrativ", "email": email, "code": code, "password": PASSWORD,
            "confirm_password": PASSWORD}


def recovery(code, email="ioana@aurora.test", password=PASSWORD):
    return {"email": email, "code": code, "password": password, "confirm_password": password}


def test_employee_self_registration_and_reusable_scoped_code(app, admin):
    assert "Generează cod de înscriere" in admin.get("/admin/utilizatori").text
    code = issued_code(post(admin, ENROLLMENT_URL, {"action": "issue"}))
    assert code not in admin.get("/admin/utilizatori").text
    client = app.test_client()
    assert "Creează cont de angajat" in client.get("/login").text
    response = post(client, REGISTER_URL, {**registration(code, "NOU@aurora.test"), "role": "admin", "company_id": 2})
    personal = issued_code(response)
    assert "Deschide inboxul" in response.text
    assert client.get("/angajat/inbox").status_code == 200
    assert client.get("/admin/").status_code == 403
    assert personal not in client.get(ACCOUNT_URL).text
    assert "Nume Demonstrativ" in admin.get("/admin/utilizatori").text
    second = app.test_client()
    assert issued_code(post(second, REGISTER_URL, registration(code, "altul@aurora.test"))) != personal
    assert second.get("/angajat/inbox").status_code == 200

    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="nou@aurora.test"))
        enrollment = db.session.get(CompanyEnrollment, user.company_id)
        stored_recovery = db.session.get(EmployeeRecovery, user.id)
        assert user.role == "employee" and user.company.name == "Atelier Aurora"
        assert user.password_hash != PASSWORD and user.accepts_password(PASSWORD)
        assert enrollment.code_digest == accounts.code_digest(code)
        assert enrollment.expires_at > utc_now() + timedelta(hours=23)
        assert stored_recovery.code_digest == accounts.code_digest(personal)


def test_signup_validation_and_code_lifecycle(app, admin, employee):
    orizont = app.test_client()
    assert login(orizont, "admin@orizont.test").status_code == 200
    orizont_code = issued_code(post(orizont, ENROLLMENT_URL, {"action": "issue", "company_id": 1}))
    code = issued_code(post(admin, ENROLLMENT_URL, {"action": "issue"}))
    client = app.test_client()

    assert post(employee, ENROLLMENT_URL, {"action": "issue"}).status_code == 403
    assert admin.post(ENROLLMENT_URL, data={"action": "revoke"}).status_code == 400
    assert client.post(REGISTER_URL, data=registration(code)).status_code == 400
    for email in ("nou@orizont.test", "nou@sub.aurora.test", "nou@example.org", "ioana@aurora.test", "admin@aurora.test"):
        assert post(client, REGISTER_URL, registration(code, email)).status_code == 422
    assert post(client, REGISTER_URL, registration(orizont_code)).status_code == 422
    assert post(client, REGISTER_URL, {**registration(code), "confirm_password": "different"}).status_code == 422

    rotated = issued_code(post(admin, ENROLLMENT_URL, {"action": "issue"}))
    assert rotated != code
    assert post(client, REGISTER_URL, registration(code)).status_code == 422
    assert "Codul de înscriere a fost revocat" in post(admin, ENROLLMENT_URL, {"action": "revoke"}).text
    assert post(client, REGISTER_URL, registration(rotated)).status_code == 422

    expiring = issued_code(post(admin, ENROLLMENT_URL, {"action": "issue"}))
    with app.app_context():
        row = db.session.scalar(db.select(CompanyEnrollment).filter_by(email_domain="aurora.test"))
        row.expires_at = utc_now() - timedelta(seconds=1)
        db.session.commit()
    assert post(client, REGISTER_URL, registration(expiring)).status_code == 422
    assert "Cod activ" not in admin.get("/admin/utilizatori").text
    assert issued_code(post(client, REGISTER_URL, registration(orizont_code, "nou@orizont.test")))


def test_employee_changes_password_and_invalidates_other_sessions(app, employee):
    second = app.test_client()
    assert login(second, "ioana@aurora.test").status_code == 200
    form = {"action": "password", "current_password": "DemoAngajat!2026",
            "password": PASSWORD, "confirm_password": PASSWORD}
    assert employee.post(ACCOUNT_URL, data=form).status_code == 400
    assert post(employee, ACCOUNT_URL, {**form, "current_password": "invalid"}).status_code == 422
    assert post(employee, ACCOUNT_URL, {**form, "confirm_password": ""}).status_code == 422
    assert "Parola a fost schimbată" in post(employee, ACCOUNT_URL, form).text
    assert employee.get("/angajat/inbox").status_code == 200
    assert second.get("/angajat/inbox").status_code == 302
    assert login(app.test_client(), "ioana@aurora.test").status_code == 401
    assert login(app.test_client(), "ioana@aurora.test", PASSWORD).status_code == 200


def test_legacy_recovery_setup_rotation_and_one_time_reset(app, employee, admin):
    assert "Generează cod de recuperare" in employee.get(ACCOUNT_URL).text
    form = {"action": "recovery", "current_password": "DemoAngajat!2026"}
    assert post(employee, ACCOUNT_URL, {**form, "current_password": "invalid"}).status_code == 422
    first = issued_code(post(employee, ACCOUNT_URL, form))
    second = issued_code(post(employee, ACCOUNT_URL, form))
    assert first != second

    client = app.test_client()
    assert client.post(RECOVERY_URL, data=recovery(second)).status_code == 400
    for form in (recovery(first), recovery(second, "ana@aurora.test"), recovery(second, "admin@aurora.test")):
        response = post(client, RECOVERY_URL, form)
        assert response.status_code == 422 and "Adresa sau codul de recuperare nu este valid." in response.text

    replacement = issued_code(post(client, RECOVERY_URL, recovery(second)))
    assert replacement != second and client.get("/angajat/inbox").status_code == 302
    assert employee.get("/angajat/inbox").status_code == 302
    assert login(app.test_client(), "ioana@aurora.test").status_code == 401
    assert post(client, RECOVERY_URL, recovery(second)).status_code == 422
    assert login(app.test_client(), "ioana@aurora.test", PASSWORD).status_code == 200

    with app.app_context():
        user_id = db.session.scalar(db.select(User.id).filter_by(email="ioana@aurora.test"))
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "no"}).status_code == 200
    assert post(client, RECOVERY_URL, recovery(replacement)).status_code == 422
    assert post(admin, f"/admin/utilizatori/{user_id}/stare", {"active": "yes"}).status_code == 200
    assert issued_code(post(client, RECOVERY_URL, recovery(replacement, password="Alta-Parola-2026")))


def test_concurrent_reset_cannot_reuse_recovery_code(app, employee, monkeypatch):
    code = issued_code(post(employee, ACCOUNT_URL, {"action": "recovery", "current_password": "DemoAngajat!2026"}))
    original_hash = accounts.generate_password_hash
    ready_to_consume = Barrier(2, timeout=10)

    def synchronized_hash(password):
        result = original_hash(password)
        ready_to_consume.wait()
        return result

    monkeypatch.setattr(accounts, "generate_password_hash", synchronized_hash)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(
            lambda password: post(app.test_client(), RECOVERY_URL, recovery(code, password=password)),
            (PASSWORD, "Alta-Parola-2026"),
        ))
    assert sorted(response.status_code for response in responses) == [200, 422]
    assert issued_code(next(response for response in responses if response.status_code == 200)) != code


def test_existing_database_upgrade_preserves_demo_data(tmp_path, demo_database):
    path = tmp_path / "existing.sqlite3"
    shutil.copyfile(demo_database, path)
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE company_enrollments")
        connection.execute("DROP TABLE employee_recovery")

    config = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"}
    for _ in range(2):
        app = create_app(config)
        with app.app_context():
            assert db.session.scalar(db.select(db.func.count(User.id))) == 9
            assert db.session.scalar(db.select(db.func.count(SimulationResult.user_id))) == 12
            assert db.session.scalar(db.select(db.func.count(TrainingResult.user_id))) == 8
            assert db.session.scalar(db.select(db.func.count(CompanyEnrollment.company_id))) == 0
            assert db.session.scalar(db.select(db.func.count(EmployeeRecovery.user_id))) == 0
    assert login(app.test_client(), "ioana@aurora.test").status_code == 200
