{{ config(order_by=['sistem_sumber', 'id_pesanan', 'id_rincian_pesanan']) }}

-- Grain: one paid order line with a recognized fulfillment-required product type.
-- Voucher completion requires every purchased unit to be delivered.
WITH bagian AS
(
    SELECT sistem_sumber, id_pesanan, id_rincian_pesanan,
        countIf(waktu_terpenuhi IS NOT NULL) AS jumlah_unit_selesai
    FROM {{ ref('kandidat_bagian_penjualan') }}
    GROUP BY sistem_sumber, id_pesanan, id_rincian_pesanan
), status_request AS
(
    SELECT sistem_sumber, id_rincian_pesanan,
        argMax(status_akhir, tuple(waktu_diminta, id_permintaan_pemenuhan)) AS status_request_terakhir,
        max(waktu_diminta) AS waktu_permintaan_terakhir
    FROM {{ ref('pemenuhan_item_terkonformasi') }}
    GROUP BY sistem_sumber, id_rincian_pesanan
), item AS
(
    SELECT f.sistem_sumber AS sistem_sumber,
        f.id_pesanan AS id_pesanan,
        f.id_rincian_pesanan AS id_rincian_pesanan,
        f.waktu_bayar AS waktu_bayar,
        f.id_metode_pembayaran AS id_metode_pembayaran,
        f.kode_metode_pembayaran AS kode_metode_pembayaran,
        f.nama_metode_pembayaran AS nama_metode_pembayaran,
        f.nama_layanan AS nama_layanan,
        f.nama_produk_saat_pesan AS nama_produk,
        f.denominasi_saat_pesan AS denominasi,
        f.jenis_produk AS jenis_produk,
        f.jumlah AS jumlah,
        if(f.jenis_produk = 'voucher', f.jumlah, 1) AS jumlah_unit_diharapkan,
        if(f.jenis_produk = 'topup', least(coalesce(b.jumlah_unit_selesai, 0), 1),
            coalesce(b.jumlah_unit_selesai, 0)) AS jumlah_unit_selesai,
        s.status_request_terakhir AS status_request_terakhir,
        s.waktu_permintaan_terakhir AS waktu_permintaan_terakhir
    FROM {{ ref('game_commerce_item_terbayar') }} AS f
    LEFT JOIN bagian AS b USING (sistem_sumber, id_pesanan, id_rincian_pesanan)
    LEFT JOIN status_request AS s USING (sistem_sumber, id_rincian_pesanan)
    WHERE f.jenis_produk IN ('topup', 'voucher')
)
SELECT *,
    if(jumlah_unit_selesai >= jumlah_unit_diharapkan, 'succeeded',
        if(jenis_produk = 'topup' AND status_request_terakhir = 'failed', 'failed', 'unresolved'))
        AS status_pemenuhan,
    jumlah_unit_selesai >= jumlah_unit_diharapkan AS terpenuhi
FROM item
