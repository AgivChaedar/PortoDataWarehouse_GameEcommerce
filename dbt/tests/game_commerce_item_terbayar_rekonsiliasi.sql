WITH order_discounts AS
(
    SELECT o.sistem_sumber, o.id_pesanan,
        o.total_potongan AS potongan_order,
        sum(i.harga_jual_satuan_saat_pesan * i.jumlah) AS bruto_order
    FROM {{ ref('pesanan_terkonformasi') }} AS o
    INNER JOIN {{ ref('rincian_pesanan_terkonformasi') }} AS i
        ON i.sistem_sumber = o.sistem_sumber AND i.id_pesanan = o.id_pesanan
    WHERE (o.sistem_sumber, o.id_pesanan) IN
    (
        SELECT sistem_sumber, id_pesanan
        FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
        WHERE status_pembayaran = 'succeeded'
    )
    GROUP BY o.sistem_sumber, o.id_pesanan, o.total_potongan
), allocated AS
(
    SELECT sistem_sumber, id_pesanan, sum(potongan_item) AS potongan_teralokasi,
        sum(nilai_bruto_item) AS bruto_termodel,
        sum(nilai_setelah_potongan) AS net_termodel
    FROM {{ ref('game_commerce_item_terbayar') }}
    GROUP BY sistem_sumber, id_pesanan
)
SELECT coalesce(o.sistem_sumber, a.sistem_sumber) AS sistem_sumber,
    coalesce(o.id_pesanan, a.id_pesanan) AS id_pesanan
FROM order_discounts AS o
FULL OUTER JOIN allocated AS a USING (sistem_sumber, id_pesanan)
WHERE o.id_pesanan IS NULL OR a.id_pesanan IS NULL
   OR o.potongan_order != a.potongan_teralokasi
   OR o.bruto_order != a.bruto_termodel
   OR o.bruto_order - o.potongan_order != a.net_termodel
