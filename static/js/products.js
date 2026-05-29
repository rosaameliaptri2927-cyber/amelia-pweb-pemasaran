function addToCart(product) { // Tambahkan produk ke keranjang

    const cart = // Ambil data keranjang
        JSON.parse(localStorage.getItem('cart') || '[]'); // Parse localStorage

    const existingItem = // Cari item yang sama
        cart.find(item => item.id === product.id); // Cocokkan ID

    if (existingItem) { // Jika sudah ada
        existingItem.quantity += 1; // Tambah qty
    } else { // Jika belum ada
        cart.push({ // Simpan produk baru
            ...product, // Salin data produk
            quantity: 1 // Qty awal
        }); // End push
    } // End if

    localStorage.setItem('cart', JSON.stringify(cart)); // Simpan ke localStorage

    alert('Produk berhasil ditambahkan ke keranjang!'); // Notifikasi
} // End addToCart

document.addEventListener('DOMContentLoaded', function () { // Jalankan setelah DOM siap

    const productList = // Target list produk
        document.getElementById('productList'); // Ambil elemen

    fetch('/api/products') // Ambil produk dari backend

        .then(response => response.json()) // Parse JSON

        .then(products => { // Data produk dari DB

            productList.innerHTML = ''; // Kosongkan list

            products.forEach(product => { // Loop produk

                const productItem = // Buat container item
                    document.createElement('div'); // Element div

                productItem.className = 'product-item'; // Class untuk styling

                productItem.innerHTML = `

                    <img
                        src="/static/img/gambar_web/${product.image}"
                        alt="${product.name}"
                        class="product-img"
                    >

                    <div class="product-info">

                        <h3>${product.name}</h3>

                        <p>${product.description}</p>
                        <p class="stock-text">
                            ${product.stock > 0 ? `Stok: ${product.stock}` : '<span class="stock-text--out">Stok Habis</span>'}
                        </p>

                    </div>

                    <div class="product-actions">

                        <div class="product-price">

                            Rp.
                            ${product.price.toLocaleString('id-ID')}

                        </div>

                        <div class="product-buttons">

                            <a
                                href="/product-detail?id=${product.id}"
                                class="btn btn-primary btn-small"
                            >
                                Lihat Detail
                            </a>

                            ${product.stock > 0
                                ? `
                            <button
                                class="btn btn-secondary btn-small"
                                onclick='addToCart(${JSON.stringify(product)})'
                            >
                                Tambah ke Keranjang
                            </button>

                            <a
                                href="/payment?id=${product.id}"
                                class="btn btn-primary btn-small"
                            >
                                Beli
                            </a>
                                `
                                : `
                            <button
                                class="btn btn-secondary btn-small"
                                disabled
                            >
                                Stok Habis
                            </button>

                            <button
                                class="btn btn-primary btn-small"
                                disabled
                            >
                                Tidak Tersedia
                            </button>
                                `
                            }

                        </div>

                    </div>
                `; // End template

                productList.appendChild(productItem); // Masukkan ke list

            }); // End loop produk

        }) // End render produk

        .catch(error => { // Tangani error fetch

            console.error(error); // Log error

            productList.innerHTML = ` // Tampilkan error UI
                <p>Gagal mengambil data produk.</p> // Pesan error
            `; // End error UI
        }); // End catch

}); // End DOMContentLoaded