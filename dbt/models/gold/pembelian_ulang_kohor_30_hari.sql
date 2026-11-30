{{ config(order_by=['bulan_kohor_wib', 'sistem_sumber']) }}

WITH paid_orders AS
(
    SELECT DISTINCT o.sistem_sumber, o.id_pelanggan, o.id_pesanan,
        p.waktu_hasil_diketahui AS waktu_berbayar
    FROM {{ ref('pesanan_terkonformasi') }} AS o
    INNER JOIN {{ ref('percobaan_pembayaran_terkonformasi') }} AS p
        USING (sistem_sumber, id_pesanan)
    WHERE p.status_pembayaran = 'succeeded'
      AND o.id_pelanggan IS NOT NULL
      AND p.waktu_hasil_diketahui IS NOT NULL
), first_paid AS
(
    SELECT sistem_sumber, id_pelanggan,
        argMin(waktu_berbayar, tuple(waktu_berbayar, id_pesanan)) AS waktu_pertama,
        argMin(id_pesanan, tuple(waktu_berbayar, id_pesanan)) AS id_pesanan_pertama
    FROM paid_orders GROUP BY sistem_sumber, id_pelanggan
), customers AS
(
    SELECT f.sistem_sumber, f.id_pelanggan, f.waktu_pertama,
        countIf(p.waktu_berbayar >= f.waktu_pertama
            AND p.waktu_berbayar < f.waktu_pertama + INTERVAL 30 DAY
            AND p.id_pesanan != f.id_pesanan_pertama) > 0 AS repeat_30_hari
    FROM first_paid AS f
    INNER JOIN paid_orders AS p USING (sistem_sumber, id_pelanggan)
    GROUP BY f.sistem_sumber, f.id_pelanggan, f.waktu_pertama, f.id_pesanan_pertama
)
SELECT toStartOfMonth(assumeNotNull(waktu_pertama), 'Asia/Jakarta') AS bulan_kohor_wib,
    sistem_sumber AS sistem_sumber, count() AS pelanggan_kohor,
    countIf(repeat_30_hari) AS pelanggan_repeat_30_hari,
    max(waktu_pertama) + INTERVAL 30 DAY <= now('Asia/Jakarta') AS kohor_matang,
    if(kohor_matang, pelanggan_repeat_30_hari / pelanggan_kohor, NULL) AS tingkat_repeat_30_hari
FROM customers
GROUP BY bulan_kohor_wib, sistem_sumber
