# Pipeline Service

FastAPI service that ingests customer data from the Flask mock server and stores it in PostgreSQL on port `8000`.

This service exposes the ingestion endpoint and the read API for customer records stored in the database. It runs on port `8000`.

## Responsibilities

- Fetch all customer pages from the Flask mock server
- Insert or update customer rows in PostgreSQL by `customer_id`
- Expose paginated customer records from the database
- Expose a single customer lookup endpoint
- Create the `customers` table automatically on startup
- Support a `dlt` ingestion path by default and a SQLAlchemy fallback path

## Files

```text
pipeline-service/
├── API.md
├── README.md
├── main.py
├── database.py
├── models/
│   ├── __init__.py
│   └── customer.py
├── services/
│   ├── __init__.py
│   └── ingestion.py
├── Dockerfile
├── requirements.txt
└── test_main.py
```

## Environment Variables

| Name               | Default                                                   | Description                                      |
| ------------------ | --------------------------------------------------------- | ------------------------------------------------ |
| `DATABASE_URL`     | `postgresql://postgres:password@postgres:5432/customer_db` | PostgreSQL connection string                     |
| `FLASK_BASE_URL`   | `http://mock-server:5000`                                 | Base URL for the Flask mock server               |
| `FLASK_PAGE_LIMIT` | `10`                                                      | Page size used when fetching from Flask          |
| `USE_DLT`          | `true`                                                    | Use the `dlt` ingestion path unless set to `false` |
| `API_KEY`          | unset                                                     | Required API key for ingestion and customer reads |
| `MOCK_SERVER_API_KEY` | unset                                                  | API key forwarded to the Flask mock server; defaults to `API_KEY` in Docker Compose |

## Database Table

The service creates this table through SQLAlchemy on startup:

```sql
CREATE TABLE customers (
    customer_id     VARCHAR(50) PRIMARY KEY,
    first_name      VARCHAR(100) NOT NULL,
    last_name       VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    phone           VARCHAR(20),
    address         TEXT,
    date_of_birth   DATE,
    account_balance DECIMAL(15,2),
    created_at      TIMESTAMP
);
```

## Ingestion Flow

1. `POST /api/ingest` is called.
2. The service requests `/api/customers?page=1&limit=10` from the Flask mock server.
3. It continues requesting pages until all records have been fetched.
4. Records are upserted into PostgreSQL using `customer_id` as the primary key.
5. The endpoint returns the number of processed records.

The default ingestion implementation uses `dlt` merge behavior on `customer_id`. A SQLAlchemy fallback is available with `USE_DLT=false`; it uses PostgreSQL `INSERT ... ON CONFLICT DO UPDATE`.

## API Endpoints

Full API documentation is available in [API.md](./API.md).

| Method | Path                  | Description                          |
| ------ | --------------------- | ------------------------------------ |
| GET    | `/api/health`         | Health check                         |
| POST   | `/api/ingest`         | Fetch from Flask and upsert Postgres |
| GET    | `/api/customers`      | Paginated customer list from DB      |
| GET    | `/api/customers/{id}` | Single customer by `customer_id`     |

### `GET /api/health`

Checks that the FastAPI service is running.

Example:

```bash
curl "http://localhost:8000/api/health"
```

Response:

```json
{
  "status": "healthy",
  "service": "pipeline-service"
}
```

### `POST /api/ingest`

Fetches all customers from the mock server and upserts them into PostgreSQL.

Example:

```bash
curl -H "X-API-Key: $API_KEY" -X POST "http://localhost:8000/api/ingest"
```

Response:

```json
{
  "status": "success",
  "records_processed": 25
}
```

Ingestion and customer read endpoints require `X-API-Key`. If the service does not have `API_KEY` configured, they return `401`.

### `GET /api/customers`

Returns paginated customers from PostgreSQL.

Query parameters:

| Name    | Default | Description                         |
| ------- | ------- | ----------------------------------- |
| `page`  | `1`     | Page number, must be positive       |
| `limit` | `10`    | Records per page, from `1` to `100` |

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
```

Response:

```json
{
  "data": [],
  "total": 25,
  "page": 1,
  "limit": 5
}
```

### `GET /api/customers/{customer_id}`

Returns one customer from PostgreSQL.

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/CUST001"
```

If the customer does not exist, the API returns `404`.

## Interactive API Docs

FastAPI provides interactive API documentation at:

```text
http://localhost:8000/docs
```

## Run With Docker Compose

From the `backend-assessment` directory:

```bash
export API_KEY=change-me
make up
```

Run ingestion:

```bash
make ingest
```

Read ingested data:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
```

## Run Locally

The local service needs access to PostgreSQL and the Flask mock server.

From the `pipeline-service` directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql://postgres:password@localhost:5432/customer_db"
export FLASK_BASE_URL="http://localhost:5000"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Troubleshooting

- If `POST /api/ingest` fails, confirm the mock server is reachable at `FLASK_BASE_URL`.
- If ingestion returns `401` from the mock server, set `MOCK_SERVER_API_KEY` to the same value used by the mock server.
- If database connection fails locally, confirm PostgreSQL is running and `DATABASE_URL` points to the correct host.
- If the customer list is empty, run `POST /api/ingest` before calling `GET /api/customers`.
- If using the default `dlt` path locally, make sure `DATABASE_URL` is set; the service maps it to the `dlt` PostgreSQL destination credentials.
- If `dlt` raises a `pkg_resources` error, keep `setuptools<81` installed from `requirements.txt`.

## Unit Tests

From the project root, run the Docker-based test target:

```bash
make test-pipeline
```

From the `pipeline-service` directory:

```bash
pip install -r requirements.txt
python3 -m pytest
```

The tests cover:

- Health check response
- Successful ingestion response
- Paginated database-backed customer list
- Single-customer lookup
- Missing-customer `404` response
