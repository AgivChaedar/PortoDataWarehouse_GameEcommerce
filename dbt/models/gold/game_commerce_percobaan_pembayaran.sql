{{ config(order_by=['sistem_sumber', 'waktu_percobaan', 'id_percobaan_pembayaran']) }}

-- Grain: one payment attempt. Product/game filtering is applied by order membership
-- against game_commerce_item_terbayar, avoiding attempt duplication for multi-item orders.
SELECT p.sistem_sumber AS sistem_sumber,
    p.id_pesanan AS id_pesanan,
    p.id_percobaan_pembayaran AS id_percobaan_pembayaran,
    p.nomor_percobaan AS nomor_percobaan,
    p.id_metode_pembayaran AS id_metode_pembayaran,
    m.kode_metode_pembayaran AS kode_metode_pembayaran,
    m.nama_metode_pembayaran AS nama_metode_pembayaran,
    p.status_pembayaran AS status_pembayaran,
    p.kode_alasan_gagal AS kode_alasan_gagal,
    p.waktu_dibuat AS waktu_percobaan,
    p.waktu_hasil_diketahui AS waktu_hasil_diketahui,
    o.zona_asal AS zona_asal,
    o.kode_mata_uang AS kode_mata_uang
FROM {{ ref('percobaan_pembayaran_terkonformasi') }} AS p
INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o USING (sistem_sumber, id_pesanan)
LEFT JOIN {{ ref('metode_pembayaran_terkonformasi') }} AS m
    ON m.sistem_sumber = p.sistem_sumber
   AND m.id_metode_pembayaran = p.id_metode_pembayaran
