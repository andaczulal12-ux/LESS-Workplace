import secrets

from backend import database
from backend.seed import seed_database
from backend.organization import get_organization_chart


def test_automatic_organization_seed(tmp_path, monkeypatch):

    test_db = tmp_path / "test_seed.db"

    monkeypatch.setattr(database, "DB_PATH", test_db)

    monkeypatch.setenv(
        "DEMO_USER_PASSWORD",
        secrets.token_urlsafe(24)
    )

    seed_database()

    employees = get_organization_chart()

    assert len(employees) == 8

    employee_map = {
        employee["full_name"]: employee
        for employee in employees
    }

    ceo = employee_map["Alexander Weber"]
    manager = employee_map["Zeynep Yılmaz"]
    developer = employee_map["Aiko Tanaka"]

    assert ceo["manager_id"] is None
    assert manager["manager_id"] == ceo["id"]
    assert developer["manager_id"] == manager["id"]

    seed_database()

    assert len(get_organization_chart()) == 8