import os
from datetime import date, datetime

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import main
from database import Base
from models.customer import Customer


def build_session_factory(tmp_path):
    database_url = f"sqlite:///{tmp_path}/test.db"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    return TestingSessionLocal


def seed_customer(session_factory, customer_id="CUST001"):
    db = session_factory()
    try:
        db.add(
            Customer(
                customer_id=customer_id,
                first_name="John",
                last_name="Doe",
                email="john.doe@example.com",
                phone="+1-555-0101",
                address="123 Main Street",
                date_of_birth=date(1990, 1, 15),
                account_balance=1200.50,
                created_at=datetime(2024, 1, 1, 10, 0, 0),
            )
        )
        db.commit()
    finally:
        db.close()


def test_health(tmp_path):
    assert main.health() == {"status": "healthy", "service": "pipeline-service"}


def test_api_key_rejects_when_unset(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)

    with pytest.raises(HTTPException) as exc_info:
        main.require_api_key()

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Unauthorized"


def test_api_key_rejects_invalid_key(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")

    with pytest.raises(HTTPException) as exc_info:
        main.require_api_key("wrong")

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Unauthorized"


def test_api_key_accepts_valid_key(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")

    assert main.require_api_key("secret") is None


def test_ingest_returns_processed_count(tmp_path, monkeypatch):
    session_factory = build_session_factory(tmp_path)
    db = session_factory()

    monkeypatch.delenv("USE_DLT", raising=False)
    monkeypatch.setattr(main, "run_ingestion", lambda: 25)

    try:
        assert main.ingest(db) == {"status": "success", "records_processed": 25}
    finally:
        db.close()


def test_ingest_can_use_sqlalchemy_fallback(tmp_path, monkeypatch):
    session_factory = build_session_factory(tmp_path)
    db = session_factory()

    monkeypatch.setenv("USE_DLT", "false")
    monkeypatch.setattr(main, "run_ingestion_sqlalchemy", lambda db: 25)

    try:
        assert main.ingest(db) == {"status": "success", "records_processed": 25}
    finally:
        db.close()


def test_list_customers_returns_paginated_database_rows(tmp_path):
    session_factory = build_session_factory(tmp_path)
    seed_customer(session_factory)
    db = session_factory()

    try:
        body = main.list_customers(page=1, limit=5, db=db)
    finally:
        db.close()

    assert body["total"] == 1
    assert body["page"] == 1
    assert body["limit"] == 5
    assert body["data"][0]["customer_id"] == "CUST001"


def test_get_customer_by_id(tmp_path):
    session_factory = build_session_factory(tmp_path)
    seed_customer(session_factory)
    db = session_factory()

    try:
        body = main.get_customer("CUST001", db=db)
    finally:
        db.close()

    assert body["customer_id"] == "CUST001"


def test_get_customer_by_id_returns_404(tmp_path):
    session_factory = build_session_factory(tmp_path)
    db = session_factory()

    with pytest.raises(HTTPException) as exc_info:
        main.get_customer("UNKNOWN", db=db)
    db.close()

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Customer UNKNOWN not found"
