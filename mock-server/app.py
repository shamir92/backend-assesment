import json
import os
from pathlib import Path
from flask import Flask, jsonify, request

app = Flask(__name__)

DATA_FILE = Path(__file__).parent / "data" / "customers.json"
MAX_PAGE_LIMIT = int(os.getenv("MAX_PAGE_LIMIT", "100"))


def load_customers():
    with open(DATA_FILE, "r") as f:
        return json.load(f)


@app.before_request
def require_api_key():
    if request.path == "/api/health":
        return None
    expected_api_key = os.getenv("API_KEY")
    if not expected_api_key or request.headers.get("X-API-Key") != expected_api_key:
        return jsonify({"error": "Unauthorized"}), 401
    return None


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "service": "mock-server"}), 200


@app.route("/api/customers", methods=["GET"])
def list_customers():
    try:
        page = int(request.args.get("page", 1))
        limit = int(request.args.get("limit", 10))
    except ValueError:
        return jsonify({"error": "page and limit must be integers"}), 400

    if page < 1 or limit < 1:
        return jsonify({"error": "page and limit must be positive"}), 400
    if limit > MAX_PAGE_LIMIT:
        return jsonify({"error": f"limit must be less than or equal to {MAX_PAGE_LIMIT}"}), 400

    customers = load_customers()
    total = len(customers)
    start = (page - 1) * limit
    end = start + limit
    page_data = customers[start:end]

    return jsonify({
        "data": page_data,
        "total": total,
        "page": page,
        "limit": limit,
    }), 200


@app.route("/api/customers/<customer_id>", methods=["GET"])
def get_customer(customer_id):
    customers = load_customers()
    for c in customers:
        if c["customer_id"] == customer_id:
            return jsonify(c), 200
    return jsonify({"error": f"Customer {customer_id} not found"}), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
