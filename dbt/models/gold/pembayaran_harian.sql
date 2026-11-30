{{ config(order_by=['tanggal_wib', 'sistem_sumber', 'zona_asal']) }}

WITH percobaan AS
(
    SELECT p.*, o.zona_asal, m.kode_metode_pembayaran, m.nama_metode_pembayaran,
        count() OVER (
            PARTITION BY p.sistem_sumber, p.id_pesanan, p.id_metode_pembayaran
        ) AS jumlah_percobaan_per_order_metode
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }} AS p
    INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o USING (sistem_sumber, id_pesanan)
    LEFT JOIN {{ ref('metode_pembayaran_terkonformasi') }} AS m
      ON m.sistem_sumber = p.sistem_sumber
     AND m.id_metode_pembayaran = p.id_metode_pembayaran
)
SELECT toDate(p.waktu_dibuat, 'Asia/Jakarta') AS tanggal_wib,
    p.sistem_sumber AS sistem_sumber, p.zona_asal, p.kode_metode_pembayaran, p.nama_metode_pembayaran,
    countIf(p.status_pembayaran = 'succeeded') AS percobaan_sukses,
    countIf(p.status_pembayaran = 'failed') AS percobaan_gagal,
    countIf(p.status_pembayaran = 'pending') AS percobaan_pending,
    countIf(p.status_pembayaran = 'unknown') AS percobaan_unknown,
    countIf(p.status_pembayaran IN ('succeeded', 'failed')) AS percobaan_terminal,
    if(percobaan_terminal = 0, NULL, percobaan_sukses / percobaan_terminal) AS tingkat_sukses_percobaan,
    if(percobaan_terminal = 0, NULL, percobaan_gagal / percobaan_terminal) AS tingkat_gagal_percobaan,
    uniqExactIf(p.id_pesanan, p.status_pembayaran = 'succeeded') AS pesanan_terbayar,
    uniqExact(p.id_pesanan) AS pesanan_dicoba,
    uniqExactIf(p.id_pesanan, p.jumlah_percobaan_per_order_metode >= 2) AS pesanan_retry,
    if(pesanan_dicoba = 0, NULL, pesanan_terbayar / pesanan_dicoba) AS konversi_pembayaran_per_pesanan,
    if(pesanan_dicoba = 0, NULL, pesanan_retry / pesanan_dicoba) AS rasio_pesanan_retry
FROM percobaan AS p
GROUP BY tanggal_wib, p.sistem_sumber, p.zona_asal,
    p.kode_metode_pembayaran, p.nama_metode_pembayaran
