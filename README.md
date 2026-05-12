# Customer Data Pipeline

A 3-service data pipeline that moves customer data from a mock Flask API into PostgreSQL through a FastAPI ingestion service.

```text
Flask mock-server -> FastAPI pipeline-service -> PostgreSQL -> API response
```

## Services

| Service            | Port | Description                                |
| ------------------ | ---- | ------------------------------------------ |
| `mock-server`      | 5000 | Flask API serving 25 mock customers        |
| `pipeline-service` | 8000 | FastAPI ingestion + read API               |
| `postgres`         | 5432 | PostgreSQL 15 storage                      |

## Documentation

- [Tester Guide](./TESTER.md)
- [Mock Server](./mock-server/README.md)
- [Mock Server API](./mock-server/API.md)
- [Pipeline Service](./pipeline-service/README.md)
- [Pipeline Service API](./pipeline-service/API.md)

## Project Structure

```text
backend-assessment/
├── Makefile
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── API.md
│   ├── README.md
│   ├── app.py
│   ├── data/customers.json
│   ├── Dockerfile
│   ├── requirements.txt
│   └── test_app.py
└── pipeline-service/
    ├── API.md
    ├── README.md
    ├── main.py
    ├── database.py
    ├── models/customer.py
    ├── services/ingestion.py
    ├── Dockerfile
    ├── requirements.txt
    └── test_main.py
```

## Quick Start

The easiest way to run and verify the project is:

```bash
make secure-flow
```

This starts Docker Compose, runs ingestion, and executes the API smoke test. It uses `change-me` as the default API key. Override it when needed:

```bash
API_KEY=your-key make secure-flow
```

To run the same flow manually:

```bash
export API_KEY=change-me
make up

# Wait a few seconds for Postgres to be ready, then:

# 1) Check Flask mock server
curl "http://localhost:5000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers/CUST001"

# 2) Run ingestion (Flask → Postgres)
make ingest
# {"status":"success","records_processed":25}

# 3) Read from Postgres via FastAPI
curl "http://localhost:8000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/CUST001"
```

Protected endpoints require `API_KEY` to be set in the service environment and sent as `X-API-Key`.

Protected endpoint examples:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" -X POST "http://localhost:8000/api/ingest"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
```

Interactive FastAPI docs: <http://localhost:8000/docs>

## Production Hardening Knobs

The project supports production-style settings through environment variables:

```bash
cp .env.example .env
```

Set strong values before starting services:

```text
POSTGRES_PASSWORD=<strong-password>
API_KEY=<strong-api-key>
POSTGRES_BIND=127.0.0.1
MAX_PAGE_LIMIT=100
```

When `API_KEY` is set, ingest and customer endpoints require:
Health endpoints remain public.

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" -X POST "http://localhost:8000/api/ingest"
```

PostgreSQL is bound to localhost by default through `POSTGRES_BIND=127.0.0.1`; remove the port mapping entirely for deployments that do not need host database access.

## Make Commands

The project includes a `Makefile` for common Docker and test commands:

```bash
make help            # show available commands
make up              # build and start all services
make down            # stop services
make restart         # restart services
make ps              # show service status
make logs            # tail all logs
make logs-mock       # tail mock-server logs
make logs-pipeline   # tail pipeline-service logs
make ingest          # call POST /api/ingest
make smoke-test      # run spec-style API smoke test
make secure-flow     # start services, ingest, and smoke test with API_KEY
make test            # run unit tests for both services in Docker
make clean           # stop services and remove volumes
```

You can still use Docker Compose directly:

```bash
docker compose up -d --build
docker compose down
```

## API Reference

### Flask Mock Server (port 5000)

| Method | Path                       | Description                          |
| ------ | -------------------------- | ------------------------------------ |
| GET    | `/api/health`              | Health check                         |
| GET    | `/api/customers`           | Paginated list (`page`, `limit`)     |
| GET    | `/api/customers/{id}`      | Single customer (404 if missing)     |

### FastAPI Pipeline (port 8000)

| Method | Path                       | Description                          |
| ------ | -------------------------- | ------------------------------------ |
| GET    | `/api/health`              | Health check                         |
| POST   | `/api/ingest`              | Fetch from Flask, upsert to Postgres |
| GET    | `/api/customers`           | Paginated list (`page`, `limit`)     |
| GET    | `/api/customers/{id}`      | Single customer (404 if missing)     |

### Response Format

```json
{
  "data": [],
  "total": 25,
  "page": 1,
  "limit": 10
}
```

## Database Schema

```sql
CREATE TABLE customers (
    customer_id     VARCHAR(50)   PRIMARY KEY,
    first_name      VARCHAR(100)  NOT NULL,
    last_name       VARCHAR(100)  NOT NULL,
    email           VARCHAR(255)  NOT NULL,
    phone           VARCHAR(20),
    address         TEXT,
    date_of_birth   DATE,
    account_balance DECIMAL(15,2),
    created_at      TIMESTAMP
);
```

Created automatically on FastAPI startup via SQLAlchemy `Base.metadata.create_all`.

## Ingestion Behavior

- Auto-paginates the Flask source until `total` is reached.
- Upsert on `customer_id`, so running `/api/ingest` again refreshes existing rows instead of creating duplicates.
- Default path uses a `dlt` pipeline with merge behavior on `customer_id`.
- Setting `USE_DLT=false` switches to a SQLAlchemy fallback that uses PostgreSQL `INSERT ... ON CONFLICT DO UPDATE`.

## Unit Tests

Run all tests in Docker:

```bash
make test
```

Run service-specific tests:

```bash
make test-mock
make test-pipeline
```

## Inspecting Postgres directly

```bash
docker exec -it customer_postgres psql -U postgres -d customer_db -c "SELECT COUNT(*) FROM customers;"
docker exec -it customer_postgres psql -U postgres -d customer_db -c "SELECT customer_id, email, account_balance FROM customers LIMIT 5;"
```

## Troubleshooting

- `pipeline-service` cannot reach Postgres at start: `depends_on` uses a health check, but if you rebuild aggressively, retry `make up`.
- Port already in use: change the left side of `"5000:5000"`, `"8000:8000"`, or `"5432:5432"` in `docker-compose.yml`.
- Stale data: re-run `make ingest`; the upsert refreshes existing rows.
- `401 Unauthorized`: set the `X-API-Key` header when `API_KEY` is configured.

## Tear Down

```bash
make down     # stop and remove containers
make clean    # stop services and remove the Postgres volume
```
