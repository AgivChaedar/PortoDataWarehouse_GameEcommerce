WITH silver AS
(
    SELECT o.sistem_sumber, count() AS jumlah_pesanan, sum(o.total_tagihan) AS nilai_idr
    FROM {{ ref('pesanan_terkonformasi') }} AS o
    WHERE (o.sistem_sumber, o.id_pesanan) IN
    (
        SELECT sistem_sumber, id_pesanan
        FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
        WHERE status_pembayaran = 'succeeded'
    )
    GROUP BY o.sistem_sumber
), gold AS
(
    SELECT sistem_sumber, sum(jumlah_pesanan_dibayar) AS jumlah_pesanan,
        sum(nilai_pesanan_dibayar_idr) AS nilai_idr
    FROM {{ ref('penjualan_harian') }}
    GROUP BY sistem_sumber
)
SELECT s.sistem_sumber
FROM silver AS s
FULL OUTER JOIN gold AS g USING (sistem_sumber)
WHERE s.jumlah_pesanan != g.jumlah_pesanan OR s.nilai_idr != g.nilai_idr
