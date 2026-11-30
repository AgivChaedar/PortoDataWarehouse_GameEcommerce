SELECT tanggal_wib, sistem_sumber, zona_asal, nama_layanan, nama_produk, denominasi_saat_pesan
FROM {{ ref('penjualan_produk_harian') }}
GROUP BY tanggal_wib, sistem_sumber, zona_asal, nama_layanan, nama_produk, denominasi_saat_pesan
HAVING count() > 1
