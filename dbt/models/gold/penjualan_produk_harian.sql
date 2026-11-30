{{ config(order_by=['tanggal_wib', 'sistem_sumber', 'zona_asal', 'nama_produk']) }}

WITH dibayar AS
(
    SELECT DISTINCT sistem_sumber, id_pesanan
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
    WHERE status_pembayaran = 'succeeded'
)
SELECT toDate(o.waktu_dibuat, 'Asia/Jakarta') AS tanggal_wib,
    o.sistem_sumber AS sistem_sumber, o.zona_asal, l.nama_layanan,
    i.nama_produk_saat_pesan AS nama_produk,
    i.denominasi_saat_pesan,
    any(coalesce(i.jenis_produk_saat_pesan, pr.jenis_produk, 'isi_ulang')) AS jenis_produk,
    sum(i.jumlah) AS jumlah_unit_terjual,
    sum(i.harga_jual_satuan_saat_pesan * i.jumlah) AS nilai_item_dibayar_idr,
    sum(i.biaya_satuan_saat_pesan * i.jumlah) AS total_biaya_item_idr,
    sum((i.harga_jual_satuan_saat_pesan - i.biaya_satuan_saat_pesan) * i.jumlah) AS estimasi_laba_kotor_idr,
    uniqExact(i.id_pesanan) AS jumlah_pesanan
FROM {{ ref('rincian_pesanan_terkonformasi') }} AS i
INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o USING (sistem_sumber, id_pesanan)
INNER JOIN dibayar AS p USING (sistem_sumber, id_pesanan)
LEFT JOIN {{ ref('produk_layanan_terkonformasi') }} AS pr
    ON pr.sistem_sumber = i.sistem_sumber AND pr.id_produk_digital = i.id_produk_digital
LEFT JOIN {{ ref('layanan_terkonformasi') }} AS l
    ON l.sistem_sumber = pr.sistem_sumber AND l.id_layanan_digital = pr.id_layanan_digital
GROUP BY tanggal_wib, o.sistem_sumber, o.zona_asal, l.nama_layanan, nama_produk, i.denominasi_saat_pesan
