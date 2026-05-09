document.addEventListener('DOMContentLoaded', function() {
    const params = new URLSearchParams(window.location.search);
    const productId = params.get('id');

    if (!productId) {
        window.location.href = '/products';
        return;
    }

    fetch(`/api/products/${productId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Produk tidak ditemukan');
            }
            return response.json();
        })
        .then(product => {
            const detailContainer = document.getElementById('productDetail');
            const imagePath = product.image
                ? `/static/img/gambar_web/${product.image}`
                : '/static/img/gambar_web/tentang_toko.jpg';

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
            `;

            const addToCartBtn = document.getElementById('addToCartBtn');
            if (addToCartBtn) {
                addToCartBtn.addEventListener('click', () => addToCart(product, imagePath));
            }
        })
        .catch(error => {
            console.error(error);
            const detailContainer = document.getElementById('productDetail');
            detailContainer.innerHTML = '<p>Produk tidak ditemukan.</p>';
        });
});

function addToCart(product, imagePath) {
    const cart = JSON.parse(localStorage.getItem('cart') || '[]');
    const existingItem = cart.find(item => item.id === product.id);

    if (existingItem) {
        existingItem.quantity += 1;
    } else {
        cart.push({
            id: product.id,
            name: product.name,
            price: product.price,
            image: imagePath,
            quantity: 1
        });
    }

    localStorage.setItem('cart', JSON.stringify(cart));
    alert('Produk berhasil ditambahkan ke keranjang!');
}
