import io
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request, send_file
import mysql.connector
from reportlab.pdfgen import canvas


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


@app.route("/api/products/<int:product_id>", methods=["GET"])
def api_product_detail(product_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        if not product:
            return jsonify({"error": "Produk tidak ditemukan"}), 404
        return jsonify(product)
    except mysql.connector.Error as exc:
        return jsonify({"error": str(exc)}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


@app.route("/api/buy", methods=["POST"])
def buy_products():
    payload = request.get_json(silent=True) or {}
    items = payload.get("items", [])

    if not items:
        return jsonify({"error": "Item pesanan tidak ditemukan"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        conn.start_transaction()

        for item in items:
            product_id = item.get("id")
            qty = int(item.get("quantity", 1))
            if not product_id or qty <= 0:
                conn.rollback()
                return jsonify({"error": "Item pesanan tidak valid"}), 400

            cursor.execute(
                "SELECT stock FROM products WHERE id = %s FOR UPDATE",
                (product_id,),
            )
            product = cursor.fetchone()
            if not product:
                conn.rollback()
                return jsonify({"error": "Produk tidak ditemukan"}), 404
            if product["stock"] is None or product["stock"] < qty:
                conn.rollback()
                return jsonify({"error": "Stok habis"}), 400

        for item in items:
            product_id = item.get("id")
            qty = int(item.get("quantity", 1))
            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s",
                (qty, product_id),
            )

        conn.commit()
        return jsonify({"message": "Pembelian berhasil"})
    except mysql.connector.Error as exc:
        if conn is not None:
            conn.rollback()
        return jsonify({"error": str(exc)}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


@app.route("/download-invoice/<int:product_id>")
def download_invoice(product_id):
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
    except mysql.connector.Error as exc:
        return jsonify({"error": str(exc)}), 500
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if not product:
        return "Produk tidak ditemukan", 404

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(100, 800, "INVOICE PEMBELIAN")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(100, 760, f"Produk : {product['name']}")
    pdf.drawString(100, 740, f"Harga  : Rp {product['price']:,}")
    pdf.drawString(100, 720, f"Deskripsi : {product['description']}")
    pdf.drawString(100, 680, "Terima kasih telah berbelanja.")

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="invoice.pdf",
        mimetype="application/pdf",
    )


@app.route("/download-invoice", methods=["POST"])
def download_invoice_from_order():
    payload = request.get_json(silent=True) or {}
    customer = payload.get("customer", {})
    items = payload.get("items", [])
    total = payload.get("total", 0)
    payment_method = payload.get("payment_method", "-")

    if not items:
        return jsonify({"error": "Item pesanan tidak ditemukan"}), 400

    now = datetime.now()
    invoice_number = now.strftime("INV-%Y%m%d-%H%M%S")
    invoice_date = now.strftime("%d/%m/%Y %H:%M")

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(100, 800, "INVOICE PEMBELIAN")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(100, 780, f"No. Invoice: {invoice_number}")
    pdf.drawString(100, 765, f"Tanggal: {invoice_date}")
    pdf.drawString(100, 750, f"Nama: {customer.get('name', '-')}")
    pdf.drawString(100, 735, f"Telepon: {customer.get('phone', '-')}")
    pdf.drawString(100, 720, f"Email: {customer.get('email', '-')}")
    pdf.drawString(100, 705, f"Metode Bayar: {payment_method}")

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(100, 680, "Detail Pesanan")

    pdf.setFont("Helvetica", 11)
    y = 660
    for item in items:
        name = item.get("name", "-")
        qty = int(item.get("quantity", 1))
        price = float(item.get("price", 0))
        line_total = price * qty
        pdf.drawString(100, y, f"- {name} ({qty}x)  Rp {line_total:,.0f}")
        y -= 16
        if y < 120:
            pdf.showPage()
            y = 800

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(100, y - 10, f"Total: Rp {float(total):,.0f}")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(100, y - 40, "Terima kasih telah berbelanja.")

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"invoice_{invoice_number}.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
