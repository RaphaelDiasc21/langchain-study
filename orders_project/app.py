import os
import time

import pymysql
from flask import Flask, g, jsonify, request

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "orders"),
    "password": os.getenv("DB_PASSWORD", "orders"),
    "database": os.getenv("DB_NAME", "orders"),
}
VALID_STATUSES = {"pending", "processing", "shipped", "delivered", "cancelled"}

app = Flask(__name__)


def get_db():
    if "db" not in g:
        g.db = pymysql.connect(**DB_CONFIG, cursorclass=pymysql.cursors.DictCursor)
    return g.db


def query(sql, params=(), one=False):
    with get_db().cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone() if one else cursor.fetchall()


def execute(sql, params=()):
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute(sql, params)
        lastrowid = cursor.lastrowid
    db.commit()
    return lastrowid


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(retries=30, delay=2):
    """Cria a tabela, aguardando o MySQL ficar disponível."""
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                execute(
                    """
                    CREATE TABLE IF NOT EXISTS orders (
                        id INT PRIMARY KEY AUTO_INCREMENT,
                        product_id INT NOT NULL,
                        status VARCHAR(20) NOT NULL DEFAULT 'pending'
                    )
                    """
                )
            return
        except pymysql.err.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


def row_to_dict(row):
    return {"id": row["id"], "product_id": row["product_id"], "status": row["status"]}


def validate(data, partial=False):
    """Retorna uma mensagem de erro ou None se o payload for válido."""
    if not isinstance(data, dict):
        return "Corpo da requisição deve ser um JSON"

    if "product_id" in data:
        if not isinstance(data["product_id"], int) or isinstance(data["product_id"], bool):
            return "product_id deve ser um inteiro"
    elif not partial:
        return "product_id é obrigatório"

    if "status" in data and data["status"] not in VALID_STATUSES:
        return f"status inválido. Valores aceitos: {sorted(VALID_STATUSES)}"

    if partial and not ({"product_id", "status"} & data.keys()):
        return "Informe ao menos product_id ou status"

    return None


@app.post("/pp/orders")
def create_order():
    data = request.get_json(silent=True)
    error = validate(data)
    if error:
        return jsonify({"error": error}), 400

    order_id = execute(
        "INSERT INTO orders (product_id, status) VALUES (%s, %s)",
        (data["product_id"], data.get("status", "pending")),
    )
    row = query("SELECT * FROM orders WHERE id = %s", (order_id,), one=True)
    return jsonify(row_to_dict(row)), 201


@app.route("/pp/orders/<int:order_id>", methods=["PUT", "PATCH"])
def update_order(order_id):
    data = request.get_json(silent=True)
    error = validate(data, partial=request.method == "PATCH")
    if error:
        return jsonify({"error": error}), 400

    row = query("SELECT * FROM orders WHERE id = %s", (order_id,), one=True)
    if row is None:
        return jsonify({"error": "Order não encontrada"}), 404

    product_id = data.get("product_id", row["product_id"])
    status = data.get("status", row["status"] if request.method == "PATCH" else "pending")
    execute(
        "UPDATE orders SET product_id = %s, status = %s WHERE id = %s",
        (product_id, status, order_id),
    )
    return jsonify({"id": order_id, "product_id": product_id, "status": status})


@app.get("/pp/orders/<int:order_id>")
def get_order(order_id):
    row = query("SELECT * FROM orders WHERE id = %s", (order_id,), one=True)
    if row is None:
        return jsonify({"error": "Order não encontrada"}), 404
    return jsonify(row_to_dict(row))


@app.get("/pp/orders")
def list_orders():
    rows = query("SELECT * FROM orders ORDER BY id")
    return jsonify([row_to_dict(r) for r in rows])


init_db()

if __name__ == "__main__":
    app.run(debug=True)
