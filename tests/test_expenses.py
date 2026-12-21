import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db

# Separate in-memory database so tests never touch your real data
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def make_expense(title="Lunch", amount=150.0, category="Food", date="2026-12-10"):
    return {"title": title, "amount": amount, "category": category, "date": date}


def test_root():
    response = client.get("/")
    assert response.status_code == 200


def test_create_expense():
    response = client.post("/expenses", json=make_expense())
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["title"] == "Lunch"


def test_invalid_amount_rejected():
    response = client.post("/expenses", json=make_expense(amount=-5))
    assert response.status_code == 422


def test_list_and_filter_by_category():
    client.post("/expenses", json=make_expense(category="Food"))
    client.post("/expenses", json=make_expense(title="Bus", category="Travel"))
    response = client.get("/expenses", params={"category": "Travel"})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Bus"


def test_filter_by_month():
    client.post("/expenses", json=make_expense(date="2026-12-10"))
    client.post("/expenses", json=make_expense(date="2026-11-10"))
    response = client.get("/expenses", params={"month": "2026-12"})
    assert len(response.json()) == 1


def test_get_single_expense_and_404():
    client.post("/expenses", json=make_expense())
    assert client.get("/expenses/1").status_code == 200
    assert client.get("/expenses/999").status_code == 404


def test_update_expense():
    client.post("/expenses", json=make_expense())
    response = client.put("/expenses/1", json=make_expense(title="Dinner", amount=300))
    assert response.status_code == 200
    assert response.json()["title"] == "Dinner"


def test_delete_expense():
    client.post("/expenses", json=make_expense())
    assert client.delete("/expenses/1").status_code == 204
    assert client.get("/expenses/1").status_code == 404


def test_monthly_summary():
    client.post("/expenses", json=make_expense(amount=100, category="Food"))
    client.post("/expenses", json=make_expense(amount=50, category="Food"))
    client.post("/expenses", json=make_expense(amount=200, category="Travel"))
    response = client.get("/summary", params={"month": "2026-12"})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 350.0
    assert len(data["by_category"]) == 2


def test_invalid_month_format():
    response = client.get("/summary", params={"month": "December"})
    assert response.status_code == 422