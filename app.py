import os
from flask import Flask, jsonify, render_template
import mysql.connector


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "password123"),
        database=os.getenv("DB_NAME", "web_pemasaran"),
    )


app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/products")
def products():
    return render_template("products.html")


@app.route("/product-detail")
def product_detail():
    return render_template("product-detail.html")


@app.route("/cart")
def cart():
    return render_template("cart.html")


@app.route("/payment")
def payment():
    return render_template("payment.html")


@app.route("/api/products", methods=["GET"])
def api_products():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products")
        rows = cursor.fetchall()
        return jsonify(rows)
    except mysql.connector.Error as exc:
        return jsonify({"error": str(exc)}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
