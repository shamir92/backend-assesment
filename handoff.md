# Handoff

This project is a backend technical assessment for a customer data pipeline.

## Current Status

Implemented services:

- `mock-server`: Flask API that serves customer data from `mock-server/data/customers.json`
- `pipeline-service`: FastAPI API that ingests customer data into PostgreSQL and exposes DB-backed reads
- `postgres`: PostgreSQL 15 database from Docker Compose

Documentation added:

- Root overview: `README.md`
- Mock service docs: `mock-server/README.md`
- Mock service API docs: `mock-server/API.md`
- Pipeline service docs: `pipeline-service/README.md`
- Pipeline service API docs: `pipeline-service/API.md`

Tests added:

- `mock-server/test_app.py`
- `pipeline-service/test_main.py`

## Architecture

```text
mock-server JSON data -> pipeline-service ingestion -> PostgreSQL customers table -> pipeline-service API response
```

Services and ports:

| Service            | Port | Purpose                              |
| ------------------ | ---- | ------------------------------------ |
| `mock-server`      | 5000 | Serves paginated mock customer data  |
| `pipeline-service` | 8000 | Ingests data and exposes customer API |
| `postgres`         | 5432 | Stores ingested customers            |

## Important Files

```text
backend-assessment/
├── Makefile
├── docker-compose.yml
├── README.md
├── handoff.md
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

## How To Run

From `backend-assessment`:

```bash
export API_KEY=change-me
make up
```

Then verify the mock server:

```bash
curl "http://localhost:5000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
```

Run ingestion:

```bash
make ingest
```

Then verify the pipeline API:

```bash
curl "http://localhost:8000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/CUST001"
```

Or run the spec-style API smoke test:

```bash
make secure-flow
```

Protected endpoints require the header:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" -X POST "http://localhost:8000/api/ingest"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
```

FastAPI interactive docs:

```text
http://localhost:8000/docs
```

## Make Commands

```bash
make help            # show commands
make build           # build Docker images
make up              # build and start services
make down            # stop and remove containers
make restart         # restart services
make ps              # show container status
make logs            # tail all logs
make logs-mock       # tail mock-server logs
make logs-pipeline   # tail pipeline-service logs
make ingest          # POST /api/ingest
make smoke-test      # run API smoke test flow
make secure-flow     # start services, ingest, and smoke test with API_KEY
make test            # run both unit test suites in Docker
make test-mock       # run mock-server tests
make test-pipeline   # run pipeline-service tests
make clean           # stop services and remove database volume
```

## API Summary

Mock server:

| Method | Endpoint              | Description                 |
| ------ | --------------------- | --------------------------- |
| GET    | `/api/health`         | Health check                |
| GET    | `/api/customers`      | Paginated customers         |
| GET    | `/api/customers/{id}` | Single customer from JSON   |

Pipeline service:

| Method | Endpoint              | Description                         |
| ------ | --------------------- | ----------------------------------- |
| GET    | `/api/health`         | Health check                        |
| POST   | `/api/ingest`         | Fetch from Flask and upsert to DB   |
| GET    | `/api/customers`      | Paginated customers from PostgreSQL |
| GET    | `/api/customers/{id}` | Single customer from PostgreSQL     |

## Database Notes

The `customers` table is created automatically by SQLAlchemy startup code in `pipeline-service/main.py`.

Primary key:

```text
customer_id
```

Ingestion behavior:

- Fetches all pages from the mock server.
- Defaults to a `dlt` pipeline with merge behavior on `customer_id`.
- Supports a SQLAlchemy fallback path when `USE_DLT=false`.

Pipeline environment variables:

| Name               | Default                                                   |
| ------------------ | --------------------------------------------------------- |
| `DATABASE_URL`     | `postgresql://postgres:password@postgres:5432/customer_db` |
| `FLASK_BASE_URL`   | `http://mock-server:5000`                                 |
| `FLASK_PAGE_LIMIT` | `10`                                                      |
| `USE_DLT`          | `true`                                                    |
| `API_KEY`          | unset                                                     |
| `MOCK_SERVER_API_KEY` | unset                                                  |

Security hardening now included:

- API key protection for ingestion and customer endpoints with `X-API-Key`; if `API_KEY` is unset, protected endpoints return `401`.
- Flask pagination limit cap through `MAX_PAGE_LIMIT`, default `100`.
- PostgreSQL host binding defaults to `127.0.0.1` through `POSTGRES_BIND`.
- Docker containers run as a non-root `app` user.
- `.env.example` documents production-style environment overrides.

## Verification Already Performed

Verified previously in a temporary Python virtualenv:

```text
mock-server: 5 tests passed
pipeline-service: 5 tests passed
```

Also verified:

```bash
docker compose config --quiet
make help
```

Latest Docker test attempt:

```text
make test could not complete because Docker could not resolve PyPI while installing dependencies.
The failure happened during pip install with: Temporary failure in name resolution.
```

## Known Notes

- This folder is not currently inside a Git repository, so `git status` and `git diff` are unavailable here.
- `.pytest_cache/` and `__pycache__/` directories may exist from local test runs and are ignored by `.gitignore`.
- `pipeline-service/requirements.txt` includes `setuptools<81` because `dlt==0.4.10` can require `pkg_resources`.
- `pipeline-service` defaults to `dlt` ingestion. The SQLAlchemy fallback is available with `USE_DLT=false`.

## Suggested Next Steps

- Re-run `make test` inside Docker when PyPI/Docker DNS is available.
- Export `API_KEY`, run `make up`, then `make ingest`, then call the customer endpoints with `X-API-Key`.
- Optionally add API response examples with real records from `customers.json`.
