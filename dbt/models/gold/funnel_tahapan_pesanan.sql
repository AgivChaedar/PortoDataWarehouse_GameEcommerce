{{ config(order_by=['tanggal_wib', 'sistem_sumber']) }}

-- Funnel cohort is order creation date. Fulfillment is order-level and requires
-- every recognized paid top-up/voucher line to be complete.
WITH semua_order AS
(
    SELECT sistem_sumber, id_pesanan,
        toDate(waktu_dibuat, 'Asia/Jakarta') AS tanggal_wib
    FROM {{ ref('pesanan_terkonformasi') }}
), dibayar AS
(
    SELECT sistem_sumber, id_pesanan
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
    WHERE status_pembayaran = 'succeeded'
    GROUP BY sistem_sumber, id_pesanan
), status_order AS
(
    SELECT sistem_sumber, id_pesanan,
        countIf(terpenuhi) = count() AS seluruh_item_terpenuhi
    FROM {{ ref('game_commerce_item_pemenuhan') }}
    GROUP BY sistem_sumber, id_pesanan
)
SELECT o.tanggal_wib AS tanggal_wib,
    o.sistem_sumber AS sistem_sumber,
    count() AS total_dibuat,
    countIf(p.id_pesanan IS NOT NULL) AS total_dibayar,
    countIf(p.id_pesanan IS NOT NULL AND f.seluruh_item_terpenuhi) AS total_terpenuhi,
    round(total_dibayar * 100.0 / total_dibuat, 2) AS persen_bayar,
    round(total_terpenuhi * 100.0 / total_dibuat, 2) AS persen_penuh
FROM semua_order AS o
LEFT JOIN dibayar AS p USING (sistem_sumber, id_pesanan)
LEFT JOIN status_order AS f USING (sistem_sumber, id_pesanan)
GROUP BY o.tanggal_wib, o.sistem_sumber
