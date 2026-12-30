import re
import shutil

import pytest

from phishing_lab import create_app
from phishing_lab.seed import seed_demo


@pytest.fixture(scope="session")
def demo_database(tmp_path_factory):
    path = tmp_path_factory.mktemp("demo") / "source.sqlite3"
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"})
    with app.app_context():
        assert seed_demo() is True
        assert seed_demo() is False
    return path


@pytest.fixture
def app(tmp_path, demo_database):
    path = tmp_path / "test.sqlite3"
    shutil.copyfile(demo_database, path)
    return create_app({"TESTING": True, "SECRET_KEY": "test-key", "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"})


def csrf(client, path="/"):
    response = client.get(path, follow_redirects=True)
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match, response.status_code
    return match[1].decode()


def post(client, path, data=None, follow=True):
    return client.post(path, data={"csrf_token": csrf(client), **(data or {})}, follow_redirects=follow)


def login(client, email="admin@aurora.test", password=None):
    if password is None:
        password = "DemoAdmin!2026" if email.startswith("admin@") else "DemoAngajat!2026"
    return post(client, "/login", {"email": email, "password": password})


@pytest.fixture
def admin(app):
    client = app.test_client()
    assert login(client).status_code == 200
    return client


@pytest.fixture
def employee(app):
    client = app.test_client()
    assert login(client, "ioana@aurora.test").status_code == 200
    return client
