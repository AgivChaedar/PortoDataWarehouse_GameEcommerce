SELECT tanggal_wib, sistem_sumber, zona_asal, kode_metode_pembayaran
FROM {{ ref('pembayaran_harian') }}
GROUP BY tanggal_wib, sistem_sumber, zona_asal, kode_metode_pembayaran
HAVING count() > 1
