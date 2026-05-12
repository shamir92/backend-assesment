# Pipeline Service API

Base URL:

```text
http://localhost:8000
```

The pipeline service ingests customer data from the Flask mock server into PostgreSQL, then exposes database-backed customer APIs.

Ingestion and customer read endpoints require this header. If the service does not have `API_KEY` configured, those endpoints return `401`.

```text
X-API-Key: <api-key>
```

Interactive OpenAPI docs are available when the service is running:

```text
http://localhost:8000/docs
```

## Health Check

### `GET /api/health`

Returns the service status. This endpoint does not require `X-API-Key`.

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

## Ingest Customers

### `POST /api/ingest`

Fetches all customer pages from the mock server and upserts them into PostgreSQL.

Example:

```bash
curl -H "X-API-Key: $API_KEY" -X POST "http://localhost:8000/api/ingest"
```

Success response:

```json
{
  "status": "success",
  "records_processed": 25
}
```

Failure response:

```json
{
  "detail": "Ingestion failed: <error message>"
}
```

Unauthorized response:

```json
{
  "detail": "Unauthorized"
}
```

## List Customers

### `GET /api/customers`

Returns a paginated list of customers from PostgreSQL.

Query parameters:

| Name    | Type | Default | Rules                    |
| ------- | ---- | ------- | ------------------------ |
| `page`  | int  | `1`     | Must be greater than `0` |
| `limit` | int  | `10`    | Must be between `1-100`  |

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers?page=1&limit=5"
```

Success response:

```json
{
  "data": [
    {
      "customer_id": "CUST001",
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@example.com",
      "phone": "+1-555-0101",
      "address": "123 Main Street",
      "date_of_birth": "1990-01-15",
      "account_balance": 1200.5,
      "created_at": "2024-01-01T10:00:00"
    }
  ],
  "total": 25,
  "page": 1,
  "limit": 5
}
```

Invalid query parameters return FastAPI validation errors with status `422`.

## Get Customer By ID

### `GET /api/customers/{customer_id}`

Returns one customer from PostgreSQL.

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:8000/api/customers/CUST001"
```

Success response:

```json
{
  "customer_id": "CUST001",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@example.com",
  "phone": "+1-555-0101",
  "address": "123 Main Street",
  "date_of_birth": "1990-01-15",
  "account_balance": 1200.5,
  "created_at": "2024-01-01T10:00:00"
}
```

Not found response:

```json
{
  "detail": "Customer CUST999 not found"
}
```
