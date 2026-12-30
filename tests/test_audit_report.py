from datetime import timedelta, timezone

from phishing_lab.extensions import db
from phishing_lab.models import User, utc_now
from phishing_lab.reporting import REPORT_ZONE


def test_training_evidence_filters_dates_and_is_scoped_to_company(app, admin, employee):
    with app.app_context():
        ana = db.session.scalar(db.select(User).filter_by(email="ana@aurora.test"))
        ana.name = "=Nume demonstrativ"
        db.session.commit()
        activity_date = (utc_now() - timedelta(days=2)).replace(tzinfo=timezone.utc).astimezone(REPORT_ZONE).date()
    path = "/admin/raport-instruire"
    assert employee.get(path).status_code == 403
    page = admin.get(path)
    assert page.status_code == 200 and "Evidența participării" in page.text
    assert "ISO/IEC 27001" in page.text and "NIS2" in page.text
    assert "Elena Stan" not in page.text
    assert admin.get(path, query_string={"de-la": "2026-03-07", "pana-la": "2026-03-01"}).status_code == 400
    empty = admin.get(path, query_string={"de-la": "2100-01-01"})
    assert "Nu există rezultate în perioada selectată." in empty.text
    export = admin.get(path, query_string={
        "format": "csv", "de-la": activity_date.isoformat(), "pana-la": activity_date.isoformat(),
    })
    assert export.status_code == 200 and "attachment" in export.headers["Content-Disposition"]
    assert "'=Nume demonstrativ" in export.text and "Elena Stan" not in export.text
    assert "Europe/Bucharest" in export.text
