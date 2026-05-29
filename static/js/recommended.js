function displayRecommendedProducts() { // Render rekomendasi produk di homepage
    const container = document.getElementById('recommendedProducts'); // Target container rekomendasi
    if (!container) return; // Stop jika elemen tidak ada

    fetch('/api/products') // Ambil data produk dari backend
        .then(response => response.json()) // Parse response JSON
        .then(products => { // Data produk dari database
            const recommendedProducts = products.slice(0, 3); // Pilih 3 produk pertama

            container.innerHTML = recommendedProducts.map(product => ` // Render kartu rekomendasi
                <div class="recommended-card">
                    <img src="/static/img/gambar_web/${product.image}" alt="${product.name}">
                    <h3>${product.name}</h3>
                    <p class="recommended-price">Rp ${product.price.toLocaleString('id-ID')}</p>
                    <a href="/product-detail?id=${product.id}" class="btn btn-primary btn-small">Lihat Detail</a>
                </div>
            `).join(''); // Gabungkan semua kartu
        }) // Akhir render data
        .catch(error => { // Tangani error fetch
            console.error(error); // Log error ke console
            container.innerHTML = '<p>Gagal memuat rekomendasi produk.</p>'; // Pesan gagal
        }); // Akhir fetch
} // Akhir fungsi

document.addEventListener('DOMContentLoaded', displayRecommendedProducts); // Jalankan saat DOM siap