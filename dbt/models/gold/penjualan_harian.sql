{{ config(order_by=['tanggal_wib', 'sistem_sumber', 'zona_asal', 'kode_mata_uang']) }}

WITH dibayar AS
(
    SELECT DISTINCT sistem_sumber, id_pesanan
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
    WHERE status_pembayaran = 'succeeded'
)
SELECT toDate(o.waktu_dibuat, 'Asia/Jakarta') AS tanggal_wib,
    o.sistem_sumber AS sistem_sumber, o.zona_asal, o.kode_mata_uang,
    count() AS jumlah_pesanan_dibayar,
    sum(o.subtotal_produk) AS subtotal_produk_idr,
    sum(o.total_potongan) AS total_potongan_idr,
    sum(o.total_tagihan) AS nilai_pesanan_dibayar_idr,
    avg(o.total_tagihan) AS aov_idr
FROM {{ ref('pesanan_terkonformasi') }} AS o
INNER JOIN dibayar AS p USING (sistem_sumber, id_pesanan)
GROUP BY tanggal_wib, o.sistem_sumber, o.zona_asal, o.kode_mata_uang
