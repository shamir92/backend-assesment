import os
from fastapi import FastAPI, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models.customer import Customer
from services.ingestion import run_ingestion_sqlalchemy, run_ingestion

app = FastAPI(title="Customer Ingestion Pipeline", version="1.0.0")


def require_api_key(x_api_key: str | None = Header(default=None)):
    expected_api_key = os.getenv("API_KEY")
    if not expected_api_key or x_api_key != expected_api_key:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "healthy", "service": "pipeline-service"}


@app.post("/api/ingest")
def ingest(db: Session = Depends(get_db), _: None = Depends(require_api_key)):
    use_dlt = os.getenv("USE_DLT", "true").lower() == "true"
    try:
        if use_dlt:
            count = run_ingestion()
        else:
            count = run_ingestion_sqlalchemy(db)
        return {"status": "success", "records_processed": count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")


@app.get("/api/customers")
def list_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    total = db.query(Customer).count()
    rows = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return {
        "data": [r.to_dict() for r in rows],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.get("/api/customers/{customer_id}")
def get_customer(
    customer_id: str,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
):
    row = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not row:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    return row.to_dict()
