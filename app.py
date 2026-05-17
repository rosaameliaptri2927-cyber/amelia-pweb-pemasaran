import io  # Buffer in-memory untuk membuat PDF invoice
import os  # Akses environment variable dan path file
from datetime import datetime  # Timestamp untuk nomor invoice dan tanggal
from flask import (  # Komponen Flask untuk routing, session, dan response
    Flask,  # Instance aplikasi Flask
    flash,  # Notifikasi status di halaman admin
    jsonify,  # Response JSON untuk API
    redirect,  # Redirect antar route
    render_template,  # Render HTML template
    request,  # Akses data request (form/JSON)
    send_file,  # Kirim file (PDF invoice) ke browser
    session,  # Simpan sesi login admin
    url_for,  # Helper membuat URL route
)
import mysql.connector  # Koneksi database MariaDB/MySQL
from reportlab.pdfgen import canvas  # Generator PDF invoice
from werkzeug.utils import secure_filename  # Sanitasi nama file upload


def get_db_connection():  # Fungsi helper untuk koneksi DB
    return mysql.connector.connect(  # Buat koneksi baru ke database
        host=os.getenv("DB_HOST", "localhost"),  # Host DB dari env
        port=int(os.getenv("DB_PORT", "3306")),  # Port DB dari env
        user=os.getenv("DB_USER", "root"),  # Username DB
        password=os.getenv("DB_PASSWORD", "password123"),  # Password DB
        database=os.getenv("DB_NAME", "web_pemasaran"),  # Nama database
    )


app = Flask(__name__)  # Inisialisasi aplikasi Flask
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key")  # Kunci session

UPLOAD_FOLDER = os.path.join(app.root_path, "static", "img", "gambar_web")  # Folder upload gambar produk
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}  # Ekstensi gambar yang diizinkan


def is_allowed_image(filename):  # Validasi ekstensi file gambar
    if not filename or "." not in filename:  # Cegah nama file kosong/tanpa ekstensi
        return False
    ext = filename.rsplit(".", 1)[1].lower()  # Ambil ekstensi file
    return ext in ALLOWED_IMAGE_EXTENSIONS  # Cek apakah ekstensi diizinkan


def is_admin_logged_in():  # Cek status login admin
    return session.get("admin_id") is not None  # Admin login jika ada session id


def require_admin():  # Guard untuk proteksi route admin
    if not is_admin_logged_in():  # Jika belum login
        flash("Silakan login sebagai admin.", "error")  # Tampilkan pesan
        return redirect(url_for("admin_login"))  # Redirect ke login admin
    return None  # Lanjut jika sudah login


@app.route("/")  # Route homepage user
def index():  # Controller homepage
    return render_template("index.html")  # Render halaman index


@app.route("/products")  # Route halaman daftar produk
def products():  # Controller halaman produk
    return render_template("products.html")  # Render halaman produk user


@app.route("/product-detail")  # Route halaman detail produk
def product_detail():  # Controller halaman detail
    return render_template("product-detail.html")  # Render halaman detail produk


@app.route("/cart")  # Route halaman keranjang
def cart():  # Controller keranjang
    return render_template("cart.html")  # Render halaman cart


@app.route("/payment")  # Route halaman pembayaran
def payment():  # Controller pembayaran
    return render_template("payment.html")  # Render form pembayaran


@app.route("/admin/login", methods=["GET", "POST"])  # Route login admin
def admin_login():  # Controller login admin
    if is_admin_logged_in():  # Jika sudah login
        return redirect(url_for("admin_dashboard"))  # Redirect ke dashboard

    if request.method == "POST":  # Proses form login
        username = request.form.get("username", "").strip()  # Ambil username
        password = request.form.get("password", "").strip()  # Ambil password

        if not username or not password:  # Validasi input kosong
            flash("Username dan password wajib diisi.", "error")  # Pesan error
            return render_template("admin-login.html")  # Render ulang login

        conn = None  # Placeholder koneksi
        cursor = None  # Placeholder cursor
        try:  # Coba query login admin
            conn = get_db_connection()  # Buka koneksi DB
            cursor = conn.cursor(dictionary=True)  # Cursor dict
            cursor.execute(  # Query admin
                "SELECT id, username FROM admin WHERE username = %s AND password = %s",
                (username, password),
            )
            admin = cursor.fetchone()  # Ambil data admin
        except mysql.connector.Error as exc:  # Tangkap error DB
            flash(f"Gagal login: {exc}", "error")  # Pesan error
            return render_template("admin-login.html")  # Render ulang
        finally:  # Pastikan koneksi tertutup
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

        if not admin:  # Jika admin tidak ditemukan
            flash("Username atau password salah.", "error")  # Pesan error
            return render_template("admin-login.html")  # Render ulang login

        session["admin_id"] = admin["id"]  # Simpan sesi admin
        session["admin_username"] = admin["username"]  # Simpan username
        flash("Login berhasil.", "success")  # Pesan sukses
        return redirect(url_for("admin_dashboard"))  # Masuk dashboard

    return render_template("admin-login.html")  # Render halaman login


@app.route("/admin/logout")  # Route logout admin
def admin_logout():  # Controller logout
    session.pop("admin_id", None)  # Hapus session admin
    session.pop("admin_username", None)  # Hapus username admin
    flash("Logout berhasil.", "success")  # Pesan sukses
    return redirect(url_for("admin_login"))  # Redirect ke login


@app.route("/admin/dashboard")  # Route dashboard admin
def admin_dashboard():  # Controller dashboard
    guard = require_admin()  # Proteksi admin
    if guard:
        return guard

    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    products = []  # Daftar produk untuk tabel admin
    try:  # Ambil data produk
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        cursor.execute("SELECT * FROM products ORDER BY id DESC")  # Query produk
        products = cursor.fetchall()  # Ambil semua produk
    except mysql.connector.Error as exc:  # Tangkap error DB
        flash(f"Gagal memuat produk: {exc}", "error")  # Pesan error
    finally:  # Tutup koneksi DB
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return render_template("admin-dashboard.html", products=products)  # Render dashboard


@app.route("/admin/add-product", methods=["GET", "POST"])  # Route tambah produk
def admin_add_product():  # Controller tambah produk
    guard = require_admin()  # Proteksi admin
    if guard:
        return guard

    if request.method == "POST":  # Proses form tambah produk
        name = request.form.get("name", "").strip()  # Nama produk
        price = request.form.get("price", "").strip()  # Harga produk
        description = request.form.get("description", "").strip()  # Deskripsi
        stock = request.form.get("stock", "").strip()  # Stok awal
        image_file = request.files.get("image")  # File gambar

        if not name or not price or not description or not stock:  # Validasi input
            flash("Semua field wajib diisi.", "error")  # Pesan error
            return render_template("admin-add-product.html")  # Render ulang form

        if not image_file or image_file.filename == "":  # Validasi gambar
            flash("Gambar produk wajib diupload.", "error")  # Pesan error
            return render_template("admin-add-product.html")  # Render ulang form

        if not is_allowed_image(image_file.filename):  # Validasi ekstensi
            flash("Format gambar tidak didukung.", "error")  # Pesan error
            return render_template("admin-add-product.html")  # Render ulang

        os.makedirs(UPLOAD_FOLDER, exist_ok=True)  # Pastikan folder upload ada
        filename = secure_filename(image_file.filename)  # Sanitasi nama file
        save_path = os.path.join(UPLOAD_FOLDER, filename)  # Lokasi simpan
        image_file.save(save_path)  # Simpan file gambar

        conn = None  # Placeholder koneksi
        cursor = None  # Placeholder cursor
        try:  # Simpan produk ke DB
            conn = get_db_connection()  # Buka koneksi DB
            cursor = conn.cursor()  # Cursor SQL
            cursor.execute(  # Insert data produk
                "INSERT INTO products (name, price, description, stock, image) VALUES (%s, %s, %s, %s, %s)",
                (name, price, description, stock, filename),
            )
            conn.commit()  # Simpan perubahan
            flash("Produk berhasil ditambah.", "success")  # Pesan sukses
            return redirect(url_for("admin_dashboard"))  # Kembali dashboard
        except mysql.connector.Error as exc:  # Tangkap error DB
            flash(f"Gagal menambah produk: {exc}", "error")  # Pesan error
        finally:  # Tutup koneksi
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    return render_template("admin-add-product.html")  # Render form tambah produk


@app.route("/admin/edit-product/<int:product_id>", methods=["GET", "POST"])  # Route edit produk
def admin_edit_product(product_id):  # Controller edit produk
    guard = require_admin()  # Proteksi admin
    if guard:
        return guard

    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Ambil data produk
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))  # Query produk
        product = cursor.fetchone()  # Ambil produk
    except mysql.connector.Error as exc:  # Tangkap error DB
        flash(f"Gagal memuat produk: {exc}", "error")  # Pesan error
        return redirect(url_for("admin_dashboard"))  # Kembali dashboard
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if not product:  # Jika produk tidak ditemukan
        flash("Produk tidak ditemukan.", "error")  # Pesan error
        return redirect(url_for("admin_dashboard"))  # Kembali dashboard

    if request.method == "POST":  # Proses form edit
        name = request.form.get("name", "").strip()  # Nama produk
        price = request.form.get("price", "").strip()  # Harga
        description = request.form.get("description", "").strip()  # Deskripsi
        stock = request.form.get("stock", "").strip()  # Stok
        image_file = request.files.get("image")  # File gambar baru
        filename = product.get("image")  # Nama gambar lama

        if not name or not price or not description or not stock:  # Validasi input
            flash("Semua field wajib diisi.", "error")  # Pesan error
            return render_template("admin-edit-product.html", product=product)  # Render ulang

        if image_file and image_file.filename:  # Jika upload gambar baru
            if not is_allowed_image(image_file.filename):  # Validasi ekstensi
                flash("Format gambar tidak didukung.", "error")  # Pesan error
                return render_template("admin-edit-product.html", product=product)  # Render ulang

            os.makedirs(UPLOAD_FOLDER, exist_ok=True)  # Pastikan folder upload
            filename = secure_filename(image_file.filename)  # Sanitasi nama file
            image_file.save(os.path.join(UPLOAD_FOLDER, filename))  # Simpan file baru

        conn = None  # Placeholder koneksi
        cursor = None  # Placeholder cursor
        try:  # Update produk di DB
            conn = get_db_connection()  # Buka koneksi DB
            cursor = conn.cursor()  # Cursor SQL
            cursor.execute(  # Update data produk
                "UPDATE products SET name = %s, price = %s, description = %s, stock = %s, image = %s WHERE id = %s",
                (name, price, description, stock, filename, product_id),
            )
            conn.commit()  # Simpan perubahan
            flash("Produk berhasil diedit.", "success")  # Pesan sukses
            return redirect(url_for("admin_dashboard"))  # Kembali dashboard
        except mysql.connector.Error as exc:  # Tangkap error DB
            flash(f"Gagal mengedit produk: {exc}", "error")  # Pesan error
        finally:  # Tutup koneksi
            if cursor is not None:
                cursor.close()
            if conn is not None:
                conn.close()

    return render_template("admin-edit-product.html", product=product)  # Render form edit


@app.route("/admin/delete-product/<int:product_id>", methods=["POST"])  # Route hapus produk
def admin_delete_product(product_id):  # Controller hapus produk
    guard = require_admin()  # Proteksi admin
    if guard:
        return guard

    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Hapus produk
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor()  # Cursor SQL
        cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))  # Delete produk
        conn.commit()  # Simpan perubahan
        flash("Produk berhasil dihapus.", "success")  # Pesan sukses
    except mysql.connector.Error as exc:  # Tangkap error DB
        flash(f"Gagal menghapus produk: {exc}", "error")  # Pesan error
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    return redirect(url_for("admin_dashboard"))  # Kembali dashboard


@app.route("/api/products", methods=["GET"])  # API list produk untuk frontend
def api_products():  # Controller API list produk
    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Ambil data produk
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        cursor.execute("SELECT * FROM products")  # Query list produk
        rows = cursor.fetchall()  # Ambil semua data
        return jsonify(rows)  # Return JSON
    except mysql.connector.Error as exc:  # Tangkap error DB
        return jsonify({"error": str(exc)}), 500  # Return error
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


@app.route("/api/products/<int:product_id>", methods=["GET"])  # API detail produk
def api_product_detail(product_id):  # Controller API detail
    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Ambil data produk berdasarkan ID
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))  # Query detail
        product = cursor.fetchone()  # Ambil produk
        if not product:  # Jika tidak ditemukan
            return jsonify({"error": "Produk tidak ditemukan"}), 404  # Return 404
        return jsonify(product)  # Return JSON
    except mysql.connector.Error as exc:  # Tangkap error DB
        return jsonify({"error": str(exc)}), 500  # Return error
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


@app.route("/api/buy", methods=["POST"])  # API transaksi pembelian
def buy_products():  # Controller pembelian dan pengurangan stok
    payload = request.get_json(silent=True) or {}  # Ambil payload JSON
    items = payload.get("items", [])  # Item pesanan

    if not items:  # Validasi item kosong
        return jsonify({"error": "Item pesanan tidak ditemukan"}), 400  # Return error

    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Transaksi pengurangan stok
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        conn.start_transaction()  # Mulai transaksi

        for item in items:  # Validasi dan cek stok
            product_id = item.get("id")  # ID produk
            qty = int(item.get("quantity", 1))  # Kuantitas
            if not product_id or qty <= 0:  # Cek data item
                conn.rollback()  # Batalkan transaksi
                return jsonify({"error": "Item pesanan tidak valid"}), 400  # Return error

            cursor.execute(  # Lock row produk
                "SELECT stock FROM products WHERE id = %s FOR UPDATE",
                (product_id,),
            )
            product = cursor.fetchone()  # Ambil stok
            if not product:  # Jika produk tidak ada
                conn.rollback()  # Batalkan
                return jsonify({"error": "Produk tidak ditemukan"}), 404  # Return error
            if product["stock"] is None or product["stock"] < qty:  # Cek stok
                conn.rollback()  # Batalkan
                return jsonify({"error": "Stok habis"}), 400  # Return error

        for item in items:  # Kurangi stok
            product_id = item.get("id")  # ID produk
            qty = int(item.get("quantity", 1))  # Kuantitas
            cursor.execute(  # Update stok
                "UPDATE products SET stock = stock - %s WHERE id = %s",
                (qty, product_id),
            )

        conn.commit()  # Commit transaksi
        return jsonify({"message": "Pembelian berhasil"})  # Response sukses
    except mysql.connector.Error as exc:  # Tangkap error DB
        if conn is not None:
            conn.rollback()  # Batalkan transaksi
        return jsonify({"error": str(exc)}), 500  # Return error
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


@app.route("/download-invoice/<int:product_id>")  # Endpoint invoice untuk 1 produk
def download_invoice(product_id):  # Controller download invoice single
    conn = None  # Placeholder koneksi
    cursor = None  # Placeholder cursor
    try:  # Ambil data produk
        conn = get_db_connection()  # Buka koneksi DB
        cursor = conn.cursor(dictionary=True)  # Cursor dict
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))  # Query produk
        product = cursor.fetchone()  # Ambil produk
    except mysql.connector.Error as exc:  # Tangkap error DB
        return jsonify({"error": str(exc)}), 500  # Return error
    finally:  # Tutup koneksi
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

    if not product:  # Jika produk tidak ada
        return "Produk tidak ditemukan", 404  # Return 404

    buffer = io.BytesIO()  # Buffer PDF di memory
    pdf = canvas.Canvas(buffer)  # Inisialisasi PDF

    pdf.setFont("Helvetica-Bold", 18)  # Font judul
    pdf.drawString(100, 800, "INVOICE PEMBELIAN")  # Judul invoice

    pdf.setFont("Helvetica", 12)  # Font isi
    pdf.drawString(100, 760, f"Produk : {product['name']}")  # Nama produk
    pdf.drawString(100, 740, f"Harga  : Rp {product['price']:,}")  # Harga produk
    pdf.drawString(100, 720, f"Deskripsi : {product['description']}")  # Deskripsi
    pdf.drawString(100, 680, "Terima kasih telah berbelanja.")  # Footer

    pdf.save()  # Simpan PDF ke buffer
    buffer.seek(0)  # Kembali ke awal buffer

    return send_file(  # Kirim file PDF ke browser
        buffer,  # Buffer PDF
        as_attachment=True,  # Force download
        download_name="invoice.pdf",  # Nama file
        mimetype="application/pdf",  # Mime type PDF
    )


@app.route("/download-invoice", methods=["POST"])  # Endpoint invoice pesanan
def download_invoice_from_order():  # Controller invoice pesanan
    payload = request.get_json(silent=True) or {}  # Ambil payload JSON
    customer = payload.get("customer", {})  # Data pembeli
    items = payload.get("items", [])  # Item pesanan
    total = payload.get("total", 0)  # Total harga
    payment_method = payload.get("payment_method", "-")  # Metode bayar

    if not items:  # Validasi item kosong
        return jsonify({"error": "Item pesanan tidak ditemukan"}), 400  # Return error

    now = datetime.now()  # Timestamp sekarang
    invoice_number = now.strftime("INV-%Y%m%d-%H%M%S")  # Nomor invoice
    invoice_date = now.strftime("%d/%m/%Y %H:%M")  # Tanggal invoice

    buffer = io.BytesIO()  # Buffer PDF di memory
    pdf = canvas.Canvas(buffer)  # Inisialisasi PDF

    pdf.setFont("Helvetica-Bold", 18)  # Font judul
    pdf.drawString(100, 800, "INVOICE PEMBELIAN")  # Judul invoice

    pdf.setFont("Helvetica", 11)  # Font informasi pembeli
    pdf.drawString(100, 780, f"No. Invoice: {invoice_number}")  # Nomor invoice
    pdf.drawString(100, 765, f"Tanggal: {invoice_date}")  # Tanggal invoice
    pdf.drawString(100, 750, f"Nama: {customer.get('name', '-')}")  # Nama pembeli
    pdf.drawString(100, 735, f"Telepon: {customer.get('phone', '-')}")  # Telepon
    pdf.drawString(100, 720, f"Email: {customer.get('email', '-')}")  # Email
    pdf.drawString(100, 705, f"Metode Bayar: {payment_method}")  # Metode pembayaran

    pdf.setFont("Helvetica-Bold", 12)  # Font section detail
    pdf.drawString(100, 680, "Detail Pesanan")  # Judul detail

    pdf.setFont("Helvetica", 11)  # Font detail item
    y = 660  # Posisi awal list
    for item in items:  # Loop item pesanan
        name = item.get("name", "-")  # Nama produk
        qty = int(item.get("quantity", 1))  # Qty
        price = float(item.get("price", 0))  # Harga satuan
        line_total = price * qty  # Total per item
        pdf.drawString(100, y, f"- {name} ({qty}x)  Rp {line_total:,.0f}")  # Tulis item
        y -= 16  # Turunkan posisi
        if y < 120:  # Pindah halaman jika bawah
            pdf.showPage()  # Halaman baru
            y = 800  # Reset posisi

    pdf.setFont("Helvetica-Bold", 12)  # Font total
    pdf.drawString(100, y - 10, f"Total: Rp {float(total):,.0f}")  # Total belanja

    pdf.setFont("Helvetica", 11)  # Font footer
    pdf.drawString(100, y - 40, "Terima kasih telah berbelanja.")  # Pesan akhir

    pdf.save()  # Simpan PDF ke buffer
    buffer.seek(0)  # Kembali ke awal buffer

    return send_file(  # Kirim file PDF ke browser
        buffer,  # Buffer PDF
        as_attachment=True,  # Force download
        download_name=f"invoice_{invoice_number}.pdf",  # Nama file
        mimetype="application/pdf",  # Mime type PDF
    )


if __name__ == "__main__":  # Entry point aplikasi
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)  # Jalankan server
