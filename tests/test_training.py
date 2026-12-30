import json
import shutil
import sqlite3

from phishing_lab import create_app
from conftest import login, post


def test_training_content_update_preserves_existing_scores(tmp_path, demo_database):
    path = tmp_path / "legacy-training.sqlite3"
    shutil.copyfile(demo_database, path)
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE training_attempts")
        connection.execute(
            "INSERT INTO training_modules (id, title, summary, content, questions) VALUES (1, ?, ?, ?, ?)",
            ("Verificarea expeditorului", "Lecție anterioară", '[]', '[]'),
        )
        connection.execute("UPDATE training_results SET module_id = 1 WHERE module_id = 5")
        connection.execute("DELETE FROM training_modules WHERE id = 5")
        scores = connection.execute("SELECT * FROM training_results ORDER BY user_id, module_id").fetchall()

    config = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"}
    for _ in range(2):
        app = create_app(config)
        with sqlite3.connect(path) as connection:
            attempts = connection.execute(
                "SELECT user_id, module_id, score, completed_at FROM training_attempts ORDER BY user_id, module_id"
            ).fetchall()
            assert attempts == scores

    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT * FROM training_results ORDER BY user_id, module_id").fetchall() == scores
        items = connection.execute("SELECT id, content, questions FROM training_modules ORDER BY id").fetchall()
        assert [(key, len(json.loads(chapters)), len(json.loads(questions))) for key, chapters, questions in items] == [
            (1, 0, 0), (5, 7, 10), (6, 6, 10), (7, 7, 10), (8, 6, 10), (9, 6, 10),
        ]

    client = app.test_client()
    assert login(client, "ana@aurora.test").status_code == 200
    results = client.get("/angajat/rezultate").text
    assert results.count("100%") == 3 and "Verificarea expeditorului" in results
    assert "2 din 5 capitole finalizate" in client.get("/angajat/instruire").text
    assert client.get("/angajat/instruire/1").status_code == 404
    assert "Spear Phishing și frauda CEO" in client.get("/angajat/instruire/5").text


def test_training_feedback_requires_own_attempt_in_current_session(app, employee, admin):
    path = "/angajat/instruire/5"
    quiz = f"{path}/quiz"
    assert employee.get(f"{path}/feedback").location.endswith(quiz)
    assert admin.get(f"{path}/feedback").status_code == 403
    assert admin.get(quiz).status_code == 403
    response = post(employee, quiz, {f"q{index}": 0 for index in range(10)})
    assert "Punctaj salvat 30%" in response.text
    assert "Verificarea printr-un canal independent" in response.text
    refreshed = employee.get(f"{path}/feedback")
    assert refreshed.status_code == 200 and "Punctaj salvat 30%" in refreshed.text

    second = app.test_client()
    assert login(second, "ana@aurora.test").status_code == 200
    assert second.get(f"{path}/feedback").location.endswith(quiz)
    post(employee, "/logout")
    assert employee.get(f"{path}/feedback").status_code == 302
