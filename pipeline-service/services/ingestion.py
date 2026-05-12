import os
from datetime import datetime, date
from typing import Iterator, Dict, Any

import requests

FLASK_BASE_URL = os.getenv("FLASK_BASE_URL", "http://mock-server:5000")
PAGE_LIMIT = int(os.getenv("FLASK_PAGE_LIMIT", "10"))


def _source_headers() -> dict[str, str]:
    api_key = os.getenv("MOCK_SERVER_API_KEY") or os.getenv("API_KEY")
    if not api_key:
        return {}
    return {"X-API-Key": api_key}


def fetch_all_customers() -> list[Dict[str, Any]]:
    """Fetch every customer page from the Flask mock server."""
    page = 1
    all_records: list[Dict[str, Any]] = []

    while True:
        resp = requests.get(
            f"{FLASK_BASE_URL}/api/customers",
            params={"page": page, "limit": PAGE_LIMIT},
            headers=_source_headers(),
            timeout=15,
        )
        resp.raise_for_status()
        body = resp.json()

        data = body.get("data", [])
        if not data:
            break

        all_records.extend(data)

        total = body.get("total", 0)
        if len(all_records) >= total:
            break
        page += 1

    return all_records


def _customers_resource() -> Iterator[Dict[str, Any]]:
    for row in fetch_all_customers():
        yield row


def run_ingestion() -> int:
    """Run the dlt pipeline that upserts customers into Postgres."""
    import dlt

    records = fetch_all_customers()
    if not records:
        return 0

    database_url = os.getenv("DATABASE_URL")
    if database_url:
        os.environ.setdefault("DESTINATION__POSTGRES__CREDENTIALS", database_url)

    pipeline = dlt.pipeline(
        pipeline_name="customer_ingestion",
        destination="postgres",
        dataset_name="public",
    )

    customers = dlt.resource(
        records,
        name="customers",
        write_disposition="merge",
        primary_key="customer_id",
        columns={
            "customer_id": {"data_type": "text", "nullable": False},
            "first_name": {"data_type": "text", "nullable": False},
            "last_name": {"data_type": "text", "nullable": False},
            "email": {"data_type": "text", "nullable": False},
            "phone": {"data_type": "text"},
            "address": {"data_type": "text"},
            "date_of_birth": {"data_type": "date"},
            "account_balance": {"data_type": "decimal"},
            "created_at": {"data_type": "timestamp"},
        },
    )

    pipeline.run(customers)
    return len(records)


def run_ingestion_sqlalchemy(db) -> int:
    """Fallback ingestion path using SQLAlchemy upsert.

    Kept alongside the dlt pipeline so the service still works if dlt's
    Postgres destination is not configured at runtime.
    """
    from sqlalchemy.dialects.postgresql import insert
    from models.customer import Customer

    records = fetch_all_customers()
    if not records:
        return 0

    rows = []
    for r in records:
        rows.append({
            "customer_id": r["customer_id"],
            "first_name": r["first_name"],
            "last_name": r["last_name"],
            "email": r["email"],
            "phone": r.get("phone"),
            "address": r.get("address"),
            "date_of_birth": date.fromisoformat(r["date_of_birth"]) if r.get("date_of_birth") else None,
            "account_balance": r.get("account_balance"),
            "created_at": datetime.fromisoformat(r["created_at"]) if r.get("created_at") else None,
        })

    stmt = insert(Customer).values(rows)
    update_cols = {c.name: c for c in stmt.excluded if c.name != "customer_id"}
    stmt = stmt.on_conflict_do_update(index_elements=["customer_id"], set_=update_cols)

    db.execute(stmt)
    db.commit()
    return len(rows)
