function addToCart(product) {

    const cart =
        JSON.parse(localStorage.getItem('cart') || '[]');

    const existingItem =
        cart.find(item => item.id === product.id);

    if (existingItem) {
        existingItem.quantity += 1;
    } else {
        cart.push({
            ...product,
            quantity: 1
        });
    }

    localStorage.setItem('cart', JSON.stringify(cart));

    alert('Produk berhasil ditambahkan ke keranjang!');
}

document.addEventListener('DOMContentLoaded', function () {

    const productList =
        document.getElementById('productList');

    fetch('/api/products')

        .then(response => response.json())

        .then(products => {

            productList.innerHTML = '';

            products.forEach(product => {

                const productItem =
                    document.createElement('div');

                productItem.className = 'product-item';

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
                `;

                productList.appendChild(productItem);

            });

        })

        .catch(error => {

            console.error(error);

            productList.innerHTML = `
                <p>Gagal mengambil data produk.</p>
            `;
        });

});