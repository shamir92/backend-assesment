# Tester Guide

Use this guide to verify the assessment flow from `specs.md`.

## One Command

From the project root:

```bash
make secure-flow
```

This command:

- starts all Docker services
- sets the default API key to `change-me`
- runs ingestion
- runs the smoke test in `scripts/smoke-test.sh`

To use a different key:

```bash
API_KEY=your-key make secure-flow
```

## Manual Test Flow

Start services:

```bash
export API_KEY=change-me
make up
```

Check the mock server:

```bash
curl "http://localhost:5000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers/CUST001"
```

Run ingestion:

```bash
make ingest
```

Expected ingestion response:

```json
{"status":"success","records_processed":25}
```

Check the pipeline service:

```bash
curl "http://localhost:8000/api/health"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/CUST001"
```

Verify missing customer behavior:

```bash
curl -i -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/UNKNOWN"
```

Expected status:

```text
HTTP/1.1 404
```

## Auth Checks

Health checks are public:

```bash
curl "http://localhost:5000/api/health"
curl "http://localhost:8000/api/health"
```

Protected endpoints reject requests without `X-API-Key`:

```bash
curl -i "http://localhost:5000/api/customers?page=1&limit=5"
curl -i "http://localhost:8000/api/customers?page=1&limit=5"
```

Expected status:

```text
HTTP/1.1 401
```

## Useful Commands

```bash
make ps
make logs
make logs-mock
make logs-pipeline
make down
make clean
```

Use `make clean` when you want to remove the PostgreSQL volume and start with an empty database.
