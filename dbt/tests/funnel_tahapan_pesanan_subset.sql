SELECT tanggal_wib, sistem_sumber
FROM {{ ref('funnel_tahapan_pesanan') }}
WHERE total_dibayar > total_dibuat
   OR total_terpenuhi > total_dibayar
   OR persen_bayar > 100
   OR persen_penuh > 100
