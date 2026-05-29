document.addEventListener('DOMContentLoaded', function() { // Jalankan saat DOM siap
    const params = new URLSearchParams(window.location.search); // Ambil query string
    const productId = params.get('id'); // Ambil id produk

    if (!productId) { // Jika tidak ada id
        window.location.href = '/products'; // Redirect ke list produk
        return; // Stop eksekusi
    } // End if

    fetch(`/api/products/${productId}`) // Ambil detail produk dari backend
        .then(response => { // Cek response
            if (!response.ok) { // Jika gagal
                throw new Error('Produk tidak ditemukan'); // Lempar error
            } // End if
            return response.json(); // Parse JSON
        }) // End response handler
        .then(product => { // Data produk dari DB
            const detailContainer = document.getElementById('productDetail'); // Target container detail
            const imagePath = product.image // Tentukan path gambar
                ? `/static/img/gambar_web/${product.image}` // Jika ada gambar
                : '/static/img/gambar_web/tentang_toko.jpg'; // Fallback gambar

            detailContainer.innerHTML = `
                <div class="product-detail-card">
                    <img src="${imagePath}" alt="${product.name}" class="detail-image">
                    <div class="detail-info">
                        <h2>${product.name}</h2>
                        <p>${product.description}</p>
                        <p class="stock-text">
                            ${product.stock > 0 ? `Stok: ${product.stock}` : '<span class="stock-text--out">Stok Habis</span>'}
                        </p>
                        <h3>Rp. ${Number(product.price).toLocaleString('id-ID')}</h3>
                        <div class="detail-actions">
                            <a href="/products" class="btn btn-secondary">Kembali ke Produk</a>
                            ${product.stock > 0
                                ? `
                            <button class="btn btn-secondary" id="addToCartBtn">Masukkan Keranjang</button>
                            <a href="/payment?id=${product.id}" class="btn btn-primary">Beli Sekarang</a>
                                `
                                : `
                            <button class="btn btn-secondary" disabled>Stok Habis</button>
                            <button class="btn btn-primary" disabled>Tidak Tersedia</button>
                                `
                            }
                        </div>
                    </div>
                </div>
            `; // End template

            const addToCartBtn = document.getElementById('addToCartBtn'); // Ambil tombol add
            if (addToCartBtn) { // Jika tombol ada
                addToCartBtn.addEventListener('click', () => addToCart(product, imagePath)); // Tambah ke cart
            } // End if
        }) // End render detail
        .catch(error => { // Tangani error fetch
            console.error(error); // Log error
            const detailContainer = document.getElementById('productDetail'); // Target container
            detailContainer.innerHTML = '<p>Produk tidak ditemukan.</p>'; // Pesan error
        }); // End catch
}); // End DOMContentLoaded

function addToCart(product, imagePath) { // Tambah produk ke keranjang
    const cart = JSON.parse(localStorage.getItem('cart') || '[]'); // Ambil cart
    const existingItem = cart.find(item => item.id === product.id); // Cek item

    if (existingItem) { // Jika sudah ada
        existingItem.quantity += 1; // Tambah qty
    } else { // Jika belum ada
        cart.push({ // Tambah item baru
            id: product.id, // ID produk
            name: product.name, // Nama produk
            price: product.price, // Harga produk
            image: imagePath, // Gambar produk
            quantity: 1 // Qty awal
        }); // End push
    } // End if

    localStorage.setItem('cart', JSON.stringify(cart)); // Simpan cart
    alert('Produk berhasil ditambahkan ke keranjang!'); // Notifikasi
} // End addToCart
