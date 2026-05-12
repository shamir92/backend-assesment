# Mock Server

Flask service that serves mock customer records from a local JSON file on port `5000`.

This service is the source system for the assessment pipeline. It exposes a small REST API on port `5000` and returns paginated customer data that the FastAPI pipeline later ingests into PostgreSQL.

## Responsibilities

- Load customer records from `data/customers.json`
- Return customer lists with `page` and `limit` pagination
- Cap the maximum pagination limit
- Require an API key for customer endpoints when `API_KEY` is configured
- Return a single customer by `customer_id`
- Return a health check response
- Return `404` when a requested customer does not exist
- Return `400` when pagination parameters are invalid

## Files

```text
mock-server/
├── API.md
├── README.md
├── app.py
├── data/customers.json
├── Dockerfile
├── requirements.txt
└── test_app.py
```

## Data Source

Customer data is stored in:

```text
data/customers.json
```

Each customer record includes:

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

## API Endpoints

Full API documentation is available in [API.md](./API.md).

| Method | Path                  | Description                      |
| ------ | --------------------- | -------------------------------- |
| GET    | `/api/health`         | Health check                     |
| GET    | `/api/customers`      | Paginated customer list          |
| GET    | `/api/customers/{id}` | Single customer by `customer_id` |

### `GET /api/health`

Checks that the Flask service is running.

Example:

```bash
curl "http://localhost:5000/api/health"
```

Response:

```json
{
  "status": "healthy",
  "service": "mock-server"
}
```

### `GET /api/customers`

Returns a paginated list of customers.

Query parameters:

| Name    | Default | Description                    |
| ------- | ------- | ------------------------------ |
| `page`  | `1`     | Page number, must be positive  |
| `limit` | `10`    | Records per page, from `1` to `MAX_PAGE_LIMIT` |

Customer endpoints require `X-API-Key`. If the service does not have `API_KEY` configured, they return `401`.

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
```

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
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

Returns one customer by ID.

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers/CUST001"
```

If the customer does not exist, the API returns:

```json
{
  "error": "Customer CUST999 not found"
}
```

## Run With Docker Compose

From the `backend-assessment` directory:

```bash
export API_KEY=change-me
make up
```

The service will be available at:

```text
http://localhost:5000
```

To start only this service with Docker Compose:

```bash
docker compose up -d --build mock-server
```

## Run Locally

From the `mock-server` directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then test:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
```

## Notes

- Customer records are loaded from the JSON file on each request.
- Data is not hardcoded in the Flask route handlers.
- The service does not write to PostgreSQL; it only serves source data.
- `MAX_PAGE_LIMIT` defaults to `100`.
- `/api/health` remains public so orchestration health checks can run without credentials.

## Unit Tests

From the project root, run the Docker-based test target:

```bash
make test-mock
```

From the `mock-server` directory:

```bash
pip install -r requirements.txt
python3 -m pytest
```

The tests cover:

- Health check response
- Customer list pagination
- Invalid pagination handling
- Single-customer lookup
- Missing-customer `404` response
