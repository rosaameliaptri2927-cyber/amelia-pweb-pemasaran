# Alur Aplikasi (Bahasa Gampang)

## 1) Masuk Website
- User buka halaman utama.
- Ada menu produk, keranjang, dan pembayaran.

## 2) Lihat Produk
- User buka halaman produk.
- Sistem ambil data produk dari database.
- User bisa lihat nama, harga, dan stok.

## 3) Detail Produk
- User klik “Lihat Detail”.
- Sistem ambil detail produk dari database.
- Muncul gambar, deskripsi, harga, dan stok.

## 4) Masukkan Keranjang
- User klik “Tambah ke Keranjang”.
- Produk masuk ke keranjang (disimpan di browser).
- Kalau stok 0, tombolnya mati.

## 5) Checkout / Beli
- User klik “Beli”.
- Isi form pembelian (nama, telepon, email).
- Pilih metode pembayaran.

## 6) Cek Stok & Kurangi Stok
- Saat user klik “Beli” di form:
  - Sistem cek stok ke database.
  - Kalau stok cukup, stok dikurangi.
  - Kalau stok habis, muncul pesan error.

## 7) Invoice PDF
- Setelah stok berkurang:
  - Sistem buat invoice PDF.
  - Browser otomatis download PDF.

## 8) Kirim Notifikasi
- Setelah invoice dibuat:
  - Sistem buka WhatsApp dan Email admin.
  - Isi pesan otomatis dari data pembeli.

---

# Alur Admin (Bahasa Gampang)

## 1) Login Admin
- Admin buka halaman login.
- Masukkan username dan password.
- Kalau benar, masuk dashboard.

## 2) Dashboard
- Admin lihat tabel semua produk.
- Ada tombol edit dan hapus.

## 3) Tambah Produk
- Admin isi form:
  - Nama produk
  - Harga
  - Deskripsi
  - Stok
  - Upload gambar
- Produk langsung masuk database.

## 4) Edit Produk
- Admin bisa ubah data produk.
- Gambar bisa diganti.

## 5) Hapus Produk
- Admin klik hapus.
- Produk hilang dari database.

---

# Ringkas Banget (Mode Bayi)
- User lihat barang.
- User pilih barang.
- User masukin keranjang.
- User bayar.
- Stok turun.
- PDF keluar.
- Admin dapat info.
- Selesai.
