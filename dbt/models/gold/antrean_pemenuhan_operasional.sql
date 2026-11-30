{{ config(order_by=['sistem_sumber', 'waktu_bayar_wib', 'id_pesanan', 'id_rincian_pesanan']) }}

-- Grain: one paid eligible order line still requiring fulfillment at query time.
-- Order totals must count distinct id_pesanan because an order can have many lines.
SELECT f.sistem_sumber AS sistem_sumber,
    f.id_pesanan AS id_pesanan,
    o.kode_pesanan AS kode_pesanan,
    f.id_rincian_pesanan AS id_rincian_pesanan,
    f.nama_layanan AS nama_layanan,
    f.nama_produk AS nama_produk,
    f.denominasi AS denominasi,
    f.jumlah AS jumlah,
    f.jenis_produk AS jenis_produk,
    toDateTime(f.waktu_bayar, 'Asia/Jakarta') AS waktu_bayar_wib,
    round(dateDiff('second', f.waktu_bayar, now()) / 60.0, 1) AS waktu_tunggu_menit,
    f.id_metode_pembayaran AS id_metode_pembayaran,
    f.kode_metode_pembayaran AS kode_metode_pembayaran,
    f.nama_metode_pembayaran AS nama_metode_pembayaran,
    'succeeded' AS status_pembayaran,
    f.status_pemenuhan AS status_pemenuhan,
    f.jumlah_unit_selesai AS jumlah_unit_terpenuhi,
    f.jumlah_unit_diharapkan AS jumlah_unit_diharapkan,
    f.waktu_permintaan_terakhir AS waktu_permintaan_terakhir,
    toDateTime(now(), 'Asia/Jakarta') AS waktu_snapshot_wib
FROM {{ ref('game_commerce_item_pemenuhan') }} AS f
INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o USING (sistem_sumber, id_pesanan)
WHERE NOT f.terpenuhi
