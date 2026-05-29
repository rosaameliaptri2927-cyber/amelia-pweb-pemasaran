let orderData = []; // Data pesanan untuk payment

document.addEventListener('DOMContentLoaded', function() { // Jalankan saat DOM siap
    const urlParams = new URLSearchParams(window.location.search); // Ambil query string
    const cartData = urlParams.get('cart'); // Ambil data cart dari URL
    const productId = parseInt(urlParams.get('id')); // Ambil id produk
    
    if (cartData) { // Jika checkout dari cart
        orderData = JSON.parse(decodeURIComponent(cartData)); // Decode cart
        displayCartSummary(orderData); // Tampilkan ringkasan cart
    } else if (productId) { // Jika checkout langsung
        fetch(`/api/products/${productId}`) // Ambil produk dari backend
            .then(response => { // Cek response
                if (!response.ok) { // Jika gagal
                    throw new Error('Produk tidak ditemukan'); // Lempar error
                } // End if
                return response.json(); // Parse JSON
            }) // End response handler
            .then(product => { // Data produk dari DB
                orderData = [{ ...product, quantity: 1 }]; // Buat 1 item pesanan
                displaySingleProduct(product); // Tampilkan ringkasan produk
            }) // End then
            .catch(error => { // Tangani error fetch
                console.error(error); // Log error
                alert('Produk tidak ditemukan.'); // Notifikasi
                window.location.href = '/products'; // Redirect ke produk
            }); // End catch
    } // End if
    
    const paymentMethods = document.querySelectorAll('.payment-method'); // Ambil tombol metode bayar
    paymentMethods.forEach(method => { // Loop metode bayar
        method.addEventListener('click', function() { // Event klik metode
            paymentMethods.forEach(m => m.classList.remove('active')); // Hapus active
            this.classList.add('active'); // Set active
        }); // End event
    }); // End loop
    
    const form = document.getElementById('paymentForm'); // Ambil form pembayaran
    form.addEventListener('submit', handleSubmit); // Submit bayar
}); // End DOMContentLoaded

function displaySingleProduct(product) { // Render ringkasan 1 produk
    const summary = document.getElementById('productSummary'); // Target ringkasan
    summary.innerHTML = `
        <p><strong>Produk:</strong> ${product.name}</p>
        <p><strong>Harga:</strong> Rp. ${product.price.toLocaleString('id-ID')}</p>
    `;
} // End displaySingleProduct

function displayCartSummary(cart) { // Render ringkasan cart
    const summary = document.getElementById('productSummary'); // Target ringkasan
    const totalPrice = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0); // Hitung total
    
    summary.innerHTML = `
        <p><strong>Total Item:</strong> ${cart.reduce((sum, item) => sum + item.quantity, 0)}</p>
        <p><strong>Total Harga:</strong> Rp. ${totalPrice.toLocaleString('id-ID')}</p>
    `;
} // End displayCartSummary

function handleSubmit(e) { // Handler submit pembayaran
    e.preventDefault(); // Cegah reload form

    const name = e.target.querySelector('input[type="text"]').value; // Nama pembeli
    const phone = e.target.querySelector('input[type="tel"]').value; // Telepon pembeli
    const email = e.target.querySelector('input[type="email"]').value; // Email pembeli
    const paymentMethod = document.querySelector('.payment-method.active').textContent; // Metode bayar

    const totalPrice = orderData.reduce((sum, item) => sum + (item.price * item.quantity), 0); // Total harga

    const productList = orderData.map(item => // Daftar produk untuk pesan
        `${item.name} (${item.quantity}x) - Rp. ${(item.price * item.quantity).toLocaleString('id-ID')}` // Format item
    ).join('%0A'); // Gabungkan dengan line break

    const invoicePayload = { // Payload untuk invoice
        customer: { // Data pembeli
            name, // Nama
            phone, // Telepon
            email // Email
        }, // End customer
        payment_method: paymentMethod, // Metode bayar
        items: orderData, // Item pesanan
        total: totalPrice // Total harga
    }; // End payload

    fetch('/api/buy', { // Panggil API kurangi stok
        method: 'POST', // Method POST
        headers: { // Header JSON
            'Content-Type': 'application/json' // Content type
        }, // End headers
        body: JSON.stringify({ items: orderData }) // Body item pesanan
    }) // End fetch
        .then(response => // Tangani response stok
            response.json().then(data => ({ ok: response.ok, data })) // Bungkus status
        ) // End then
        .then(result => { // Cek hasil stok
            if (!result.ok) { // Jika gagal
                const message = result.data && result.data.error // Ambil pesan
                    ? result.data.error // Jika ada error
                    : 'Stok gagal diperbarui.'; // Default error
                throw new Error(message); // Lempar error
            } // End if

            return fetch('/download-invoice', { // Buat invoice PDF
                method: 'POST', // Method POST
                headers: { // Header JSON
                    'Content-Type': 'application/json' // Content type
                }, // End headers
                body: JSON.stringify(invoicePayload) // Kirim payload invoice
            }); // End fetch invoice
        }) // End then
        .then(response => { // Cek response invoice
            if (!response.ok) { // Jika gagal
                throw new Error('Gagal membuat invoice'); // Lempar error
            } // End if
            return response.blob(); // Ambil blob PDF
        }) // End then
        .then(blob => { // Download PDF
            const url = window.URL.createObjectURL(blob); // Buat URL file
            const link = document.createElement('a'); // Buat link
            link.href = url; // Set URL
            link.download = 'invoice.pdf'; // Nama file
            document.body.appendChild(link); // Tempel link
            link.click(); // Trigger download
            link.remove(); // Hapus link
            window.URL.revokeObjectURL(url); // Bersihkan URL

            // ⚠️ PENTING: Ganti nomor WhatsApp dan email di bawah ini dengan nomor dan email admin Anda
            // Format nomor WA: 62 (kode negara) + nomor tanpa 0 di depan
            // Contoh: 089563986225 menjadi 6289563986225
            const adminWhatsApp = '+6281336206262'; // 👈 GANTI DENGAN NOMOR ADMIN ANDA
            const adminEmail = 'info@musicajaya.com'; // 👈 GANTI DENGAN EMAIL ADMIN ANDA

            const waMessage = `Halo, saya ingin melakukan pemesanan:%0A%0A` + // Template WA
                `*Detail Pembeli:*%0ANama: ${name}%0ATelepon: ${phone}%0AEmail: ${email}%0A%0A` + // Data pembeli
                `*Detail Pesanan:*%0A${productList}%0A%0A` + // Data pesanan
                `*Total: Rp. ${totalPrice.toLocaleString('id-ID')}*%0A%0A` + // Total harga
                `Metode Pembayaran: ${paymentMethod}`; // Metode bayar

            const emailSubject = 'Pemesanan Produk - MUSICA JAYA ELEKTRONIK'; // Subject email
            const emailBody = `Halo,%0A%0ASaya ingin melakukan pemesanan dengan detail sebagai berikut:%0A%0A` + // Body email
                `Detail Pembeli:%0ANama: ${name}%0ATelepon: ${phone}%0AEmail: ${email}%0A%0A` + // Data pembeli
                `Detail Pesanan:%0A${productList.replace(/%0A/g, '%0A')}%0A%0A` + // Data pesanan
                `Total: Rp. ${totalPrice.toLocaleString('id-ID')}%0A%0A` + // Total harga
                `Metode Pembayaran: ${paymentMethod}%0A%0A` + // Metode bayar
                `Mohon konfirmasi pemesanan ini. Terima kasih.`; // Penutup email

            // Kirim ke WhatsApp dan Email
            window.open(`https://wa.me/${adminWhatsApp}?text=${waMessage}`, '_blank'); // Buka WA
            window.open(`mailto:${adminEmail}?subject=${emailSubject}&body=${emailBody}`, '_blank'); // Buka email

            // Hapus cart jika pembelian dari keranjang
            if (orderData.length > 1) { // Jika order dari cart
                localStorage.removeItem('cart'); // Hapus cart
            } // End if

            setTimeout(() => { // Delay sebelum redirect
                alert('Terima kasih! Pesanan Anda telah dikirim via WhatsApp dan Email. Kami akan segera menghubungi Anda.'); // Notifikasi
                window.location.href = '/'; // Kembali ke homepage
            }, 1000); // Delay 1 detik
        }) // End then download
        .catch(error => { // Tangani error akhir
            console.error(error); // Log error
            alert(error.message || 'Terjadi kesalahan. Silakan coba lagi.'); // Notifikasi
        }); // End catch
} // End handleSubmit
