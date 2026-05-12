#!/usr/bin/env bash
set -euo pipefail

MOCK_BASE_URL="${MOCK_BASE_URL:-http://localhost:5000}"
PIPELINE_BASE_URL="${PIPELINE_BASE_URL:-http://localhost:8000}"
CUSTOMER_ID="${CUSTOMER_ID:-CUST001}"

auth_args=()
if [ -z "${API_KEY:-}" ]; then
  printf "API_KEY is required for protected API calls. Example: API_KEY=change-me make smoke-test\n" >&2
  exit 1
fi
auth_args=(-H "X-API-Key: ${API_KEY}")

call_api() {
  local label="$1"
  local method="$2"
  local url="$3"
  local expected_status="$4"
  shift 4

  printf "\n==> %s\n" "$label"
  printf "%s %s\n" "$method" "$url"

  local response
  response="$(curl -sS -w '\n%{http_code}' -X "$method" "${auth_args[@]}" "$url" "$@")"
  local status
  status="$(printf "%s" "$response" | tail -n 1)"
  local body
  body="$(printf "%s" "$response" | sed '$d')"

  printf "%s\n" "$body"

  if [ "$status" != "$expected_status" ]; then
    printf "Expected HTTP %s but got HTTP %s\n" "$expected_status" "$status" >&2
    exit 1
  fi

  API_BODY="$body"
}

assert_contains() {
  local label="$1"
  local expected="$2"

  if [[ "$API_BODY" != *"$expected"* ]]; then
    printf "%s: expected response to contain %s\n" "$label" "$expected" >&2
    exit 1
  fi
}

call_api "Mock health check" "GET" "${MOCK_BASE_URL}/api/health" "200"
assert_contains "Mock health check" '"status":"healthy"'

call_api "Mock paginated customers" "GET" "${MOCK_BASE_URL}/api/customers?page=1&limit=5" "200"
assert_contains "Mock paginated customers" '"page":1'
assert_contains "Mock paginated customers" '"limit":5'
assert_contains "Mock paginated customers" '"customer_id"'

call_api "Mock single customer" "GET" "${MOCK_BASE_URL}/api/customers/${CUSTOMER_ID}" "200"
assert_contains "Mock single customer" "\"customer_id\":\"${CUSTOMER_ID}\""

call_api "Pipeline health check" "GET" "${PIPELINE_BASE_URL}/api/health" "200"
assert_contains "Pipeline health check" '"status":"healthy"'

call_api "Pipeline ingestion" "POST" "${PIPELINE_BASE_URL}/api/ingest" "200"
assert_contains "Pipeline ingestion" '"status":"success"'
assert_contains "Pipeline ingestion" '"records_processed"'

call_api "Pipeline paginated customers" "GET" "${PIPELINE_BASE_URL}/api/customers?page=1&limit=5" "200"
assert_contains "Pipeline paginated customers" '"page":1'
assert_contains "Pipeline paginated customers" '"limit":5'
assert_contains "Pipeline paginated customers" '"customer_id"'

call_api "Pipeline single customer" "GET" "${PIPELINE_BASE_URL}/api/customers/${CUSTOMER_ID}" "200"
assert_contains "Pipeline single customer" "\"customer_id\":\"${CUSTOMER_ID}\""

call_api "Pipeline missing customer returns 404" "GET" "${PIPELINE_BASE_URL}/api/customers/UNKNOWN" "404"

printf "\nSmoke test passed.\n"
