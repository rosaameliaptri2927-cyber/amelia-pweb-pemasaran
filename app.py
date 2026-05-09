import io
import os
from datetime import datetime
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
import mysql.connector
from reportlab.pdfgen import canvas
from werkzeug.utils import secure_filename


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", "password123"),
        database=os.getenv("DB_NAME", "web_pemasaran"),
    )


app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "img", "gambar_web")
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}


def is_allowed_image(filename):
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_IMAGE_EXTENSIONS


def is_admin_logged_in():
    return session.get("admin_id") is not None


def require_admin():
    if not is_admin_logged_in():
        flash("Silakan login sebagai admin.", "error")
        return redirect(url_for("admin_login"))
    return None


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


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if is_admin_logged_in():
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Username dan password wajib diisi.", "error")
            return render_template("admin-login.html")

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, username FROM admin WHERE username = %s AND password = %s",
                (username, password),
            )
            admin = cursor.fetchone()
        except mysql.connector.Error as exc:
            flash(f"Gagal login: {exc}", "error")
            return render_template("admin-login.html")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

        if not admin:
            flash("Username atau password salah.", "error")
            return render_template("admin-login.html")

        session["admin_id"] = admin["id"]
        session["admin_username"] = admin["username"]
        flash("Login berhasil.", "success")
        return redirect(url_for("admin_dashboard"))

    return render_template("admin-login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_username", None)
    flash("Logout berhasil.", "success")
    return redirect(url_for("admin_login"))


@app.route("/admin/dashboard")
def admin_dashboard():
    guard = require_admin()
    if guard:
        return guard

    conn = None
    cursor = None
    products = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products ORDER BY id DESC")
        products = cursor.fetchall()
    except mysql.connector.Error as exc:
        flash(f"Gagal memuat produk: {exc}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return render_template("admin-dashboard.html", products=products)


@app.route("/admin/add-product", methods=["GET", "POST"])
def admin_add_product():
    guard = require_admin()
    if guard:
        return guard

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        description = request.form.get("description", "").strip()
        stock = request.form.get("stock", "").strip()
        image_file = request.files.get("image")

        if not name or not price or not description or not stock:
            flash("Semua field wajib diisi.", "error")
            return render_template("admin-add-product.html")

        if not image_file or image_file.filename == "":
            flash("Gambar produk wajib diupload.", "error")
            return render_template("admin-add-product.html")

        if not is_allowed_image(image_file.filename):
            flash("Format gambar tidak didukung.", "error")
            return render_template("admin-add-product.html")

        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        filename = secure_filename(image_file.filename)
        save_path = os.path.join(UPLOAD_FOLDER, filename)
        image_file.save(save_path)

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO products (name, price, description, stock, image) VALUES (%s, %s, %s, %s, %s)",
                (name, price, description, stock, filename),
            )
            conn.commit()
            flash("Produk berhasil ditambah.", "success")
            return redirect(url_for("admin_dashboard"))
        except mysql.connector.Error as exc:
            flash(f"Gagal menambah produk: {exc}", "error")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    return render_template("admin-add-product.html")


@app.route("/admin/edit-product/<int:product_id>", methods=["GET", "POST"])
def admin_edit_product(product_id):
    guard = require_admin()
    if guard:
        return guard

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
    except mysql.connector.Error as exc:
        flash(f"Gagal memuat produk: {exc}", "error")
        return redirect(url_for("admin_dashboard"))
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if not product:
        flash("Produk tidak ditemukan.", "error")
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        price = request.form.get("price", "").strip()
        description = request.form.get("description", "").strip()
        stock = request.form.get("stock", "").strip()
        image_file = request.files.get("image")
        filename = product.get("image")

        if not name or not price or not description or not stock:
            flash("Semua field wajib diisi.", "error")
            return render_template("admin-edit-product.html", product=product)

        if image_file and image_file.filename:
            if not is_allowed_image(image_file.filename):
                flash("Format gambar tidak didukung.", "error")
                return render_template("admin-edit-product.html", product=product)

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            filename = secure_filename(image_file.filename)
            image_file.save(os.path.join(UPLOAD_FOLDER, filename))

        conn = None
        cursor = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE products SET name = %s, price = %s, description = %s, stock = %s, image = %s WHERE id = %s",
                (name, price, description, stock, filename, product_id),
            )
            conn.commit()
            flash("Produk berhasil diedit.", "success")
            return redirect(url_for("admin_dashboard"))
        except mysql.connector.Error as exc:
            flash(f"Gagal mengedit produk: {exc}", "error")
        finally:
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    return render_template("admin-edit-product.html", product=product)


@app.route("/admin/delete-product/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):
    guard = require_admin()
    if guard:
        return guard

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
        conn.commit()
        flash("Produk berhasil dihapus.", "success")
    except mysql.connector.Error as exc:
        flash(f"Gagal menghapus produk: {exc}", "error")
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return redirect(url_for("admin_dashboard"))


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
