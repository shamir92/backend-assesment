# Mock Server API

Base URL:

```text
http://localhost:5000
```

The mock server reads customer data from `data/customers.json` and returns JSON responses.

Customer endpoints require this header. If the service does not have `API_KEY` configured, customer endpoints return `401`.

```text
X-API-Key: <api-key>
```

## Health Check

### `GET /api/health`

Returns the service status. This endpoint does not require `X-API-Key`.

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

## List Customers

### `GET /api/customers`

Returns a paginated list of customers.

Query parameters:

| Name    | Type | Default | Rules                       |
| ------- | ---- | ------- | --------------------------- |
| `page`  | int  | `1`     | Must be greater than `0`    |
| `limit` | int  | `10`    | Must be greater than `0` and less than or equal to `MAX_PAGE_LIMIT` |

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers?page=1&limit=5"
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

Invalid pagination response:

```json
{
  "error": "page and limit must be positive"
}
```

Unauthorized response:

```json
{
  "error": "Unauthorized"
}
```

## Get Customer By ID

### `GET /api/customers/{customer_id}`

Returns one customer from the JSON data source.

Example:

```bash
curl -H "X-API-Key: $API_KEY" "http://localhost:5000/api/customers/CUST001"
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
  "error": "Customer CUST999 not found"
}
```
