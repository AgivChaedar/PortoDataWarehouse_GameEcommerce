{{ config(order_by=['sistem_sumber', 'id_pesanan', 'id_bagian']) }}

-- Grain: one paid top-up item or one paid voucher unit. This is a candidate,
-- never a published dashboard release until reconciliation and CDC checks pass.
WITH pembayaran AS
(
    SELECT sistem_sumber, id_pesanan,
        min(waktu_hasil_diketahui) AS waktu_bayar_pertama
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
    WHERE status_pembayaran = 'succeeded' AND waktu_hasil_diketahui IS NOT NULL
    GROUP BY sistem_sumber, id_pesanan
), dasar AS
(
    SELECT i.sistem_sumber AS sistem_sumber, i.id_pesanan AS id_pesanan,
        i.id_rincian_pesanan AS id_rincian_pesanan,
        i.nama_produk_saat_pesan, i.jenis_produk_saat_pesan,
        i.jumlah, i.harga_jual_satuan_saat_pesan, i.biaya_satuan_saat_pesan,
        o.id_reseller, o.subtotal_produk, o.total_potongan,
        p.waktu_bayar_pertama,
        i.harga_jual_satuan_saat_pesan * i.jumlah AS bruto_item
    FROM {{ ref('rincian_pesanan_terkonformasi') }} AS i
    INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o
        ON o.sistem_sumber = i.sistem_sumber AND o.id_pesanan = i.id_pesanan
    INNER JOIN pembayaran AS p
        ON p.sistem_sumber = i.sistem_sumber AND p.id_pesanan = i.id_pesanan
), kumulatif AS
(
    SELECT d.*, sum(d.bruto_item) OVER (
        PARTITION BY d.sistem_sumber, d.id_pesanan ORDER BY d.id_rincian_pesanan
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS bruto_kumulatif
    FROM dasar AS d
), alokasi AS
(
    SELECT *,
        CAST(
            round(total_potongan * bruto_kumulatif / subtotal_produk, 4)
            - round(total_potongan * (bruto_kumulatif - bruto_item) / subtotal_produk, 4)
            AS Decimal(19, 4)
        ) AS potongan_item
    FROM kumulatif
), dengan_request AS
(
    SELECT a.sistem_sumber AS sistem_sumber, a.id_pesanan AS id_pesanan,
        a.id_rincian_pesanan AS id_rincian_pesanan,
        a.nama_produk_saat_pesan AS nama_produk_saat_pesan,
        a.jenis_produk_saat_pesan AS jenis_produk_saat_pesan,
        a.jumlah AS jumlah,
        a.harga_jual_satuan_saat_pesan AS harga_jual_satuan_saat_pesan,
        a.biaya_satuan_saat_pesan AS biaya_satuan_saat_pesan,
        a.id_reseller AS id_reseller,
        a.total_potongan AS total_potongan,
        a.waktu_bayar_pertama AS waktu_bayar_pertama,
        a.bruto_item AS bruto_item, a.potongan_item AS potongan_item,
        f.id_permintaan_pemenuhan AS id_permintaan_pemenuhan,
        f.waktu_sukses_pertama AS waktu_sukses_pertama,
        u.id_unit_voucher AS id_unit_voucher,
        d.waktu_kirim_pertama AS waktu_kirim_pertama
    FROM alokasi AS a
    LEFT JOIN {{ ref('pemenuhan_item_terkonformasi') }} AS f
        ON f.sistem_sumber = a.sistem_sumber
       AND f.id_rincian_pesanan = a.id_rincian_pesanan
    LEFT JOIN {{ ref('unit_voucher_terkonformasi') }} AS u
        ON u.sistem_sumber = f.sistem_sumber
       AND u.id_permintaan_pemenuhan = f.id_permintaan_pemenuhan
    LEFT JOIN {{ ref('pengiriman_voucher_terkonformasi') }} AS d
        ON d.sistem_sumber = u.sistem_sumber
       AND d.id_unit_voucher = u.id_unit_voucher
), bagian AS
(
    SELECT sistem_sumber, id_pesanan, id_rincian_pesanan,
        assumeNotNull(if(id_unit_voucher IS NULL, id_rincian_pesanan, id_unit_voucher)) AS id_bagian,
        nama_produk_saat_pesan,
        if(jenis_produk_saat_pesan IN ('topup', 'voucher'), jenis_produk_saat_pesan,
           if(id_unit_voucher IS NOT NULL, 'voucher', 'topup')) AS jenis_produk,
        if(id_reseller IS NULL, 'langsung', 'reseller') AS kanal,
        total_potongan > 0 AS memakai_promo,
        waktu_bayar_pertama,
        if(id_unit_voucher IS NULL, waktu_sukses_pertama, waktu_kirim_pertama) AS waktu_terpenuhi,
        if(id_unit_voucher IS NULL, jumlah, 1) AS jumlah_unit,
        if(id_unit_voucher IS NULL, bruto_item, harga_jual_satuan_saat_pesan) AS nilai_bruto,
        if(id_unit_voucher IS NULL, potongan_item, CAST(0 AS Decimal(19, 4))) AS potongan,
        if(id_unit_voucher IS NULL, bruto_item - potongan_item, harga_jual_satuan_saat_pesan)
            AS nilai_setelah_potongan,
        if(id_unit_voucher IS NULL, biaya_satuan_saat_pesan * jumlah,
           biaya_satuan_saat_pesan) AS biaya_snapshot
    FROM dengan_request
    WHERE id_unit_voucher IS NOT NULL OR coalesce(jenis_produk_saat_pesan, '') != 'voucher'
)
SELECT *,
    if(waktu_terpenuhi IS NULL, CAST(0 AS Decimal(19, 4)), nilai_setelah_potongan)
        AS nilai_terpenuhi,
    if(waktu_terpenuhi IS NULL, CAST(0 AS Decimal(19, 4)), biaya_snapshot)
        AS biaya_terpenuhi,
    if(waktu_terpenuhi IS NULL OR biaya_snapshot IS NULL,
       CAST(NULL AS Nullable(Decimal(19, 4))), nilai_setelah_potongan - biaya_snapshot)
        AS estimasi_laba_kotor
FROM bagian
SETTINGS join_use_nulls = 1
