SELECT tanggal_wib, sistem_sumber, zona_asal, kode_mata_uang
FROM {{ ref('penjualan_harian') }}
GROUP BY tanggal_wib, sistem_sumber, zona_asal, kode_mata_uang
HAVING count() > 1
