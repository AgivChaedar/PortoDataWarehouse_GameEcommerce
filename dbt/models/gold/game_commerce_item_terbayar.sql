{{ config(order_by=['sistem_sumber', 'id_pesanan', 'id_rincian_pesanan']) }}

-- Grain: one order line with a successful payment; voucher lines remain present
-- even when voucher issuance/delivery is not complete.
WITH pembayaran AS
(
    SELECT sistem_sumber, id_pesanan,
        min(waktu_hasil_diketahui) AS waktu_bayar,
        argMin(id_metode_pembayaran,
            tuple(waktu_hasil_diketahui, nomor_percobaan, id_percobaan_pembayaran)) AS id_metode_pembayaran
    FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
    WHERE status_pembayaran = 'succeeded' AND waktu_hasil_diketahui IS NOT NULL
    GROUP BY sistem_sumber, id_pesanan
), klaim_terkini AS
(
    SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_klaim_promo,
        toUUIDOrNull(JSONExtractString(
            argMax(amplop_json, tuple(partisi, offset_kafka)),
            'payload', 'after', 'id_program_promo'
        )) AS id_program_promo
    FROM {{ source('bronze', 'klaim_promo') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, id_sumber
), promo_per_pesanan AS
(
    SELECT sistem_sumber, id_pesanan,
        countIf(status_penggunaan = 'consumed') AS penggunaan_terkonsumsi,
        sumIf(nominal_potongan_saat_pesan, status_penggunaan = 'consumed') AS potongan_promo,
        anyIf(id_klaim_promo, status_penggunaan = 'consumed') AS id_klaim_promo
    FROM {{ ref('penggunaan_promo_terkonformasi') }}
    GROUP BY sistem_sumber, id_pesanan
), promo AS
(
    SELECT p.sistem_sumber AS sistem_sumber,
        p.id_pesanan AS id_pesanan,
        p.penggunaan_terkonsumsi AS penggunaan_terkonsumsi,
        p.potongan_promo AS potongan_promo,
        pp.nama_program AS nama_promo,
        pp.kode_program AS kode_promo
    FROM promo_per_pesanan AS p
    LEFT JOIN klaim_terkini AS k
        ON k.sistem_sumber = p.sistem_sumber AND k.id_klaim_promo = p.id_klaim_promo
    LEFT JOIN {{ ref('program_promo_terkonformasi') }} AS pp
        ON pp.sistem_sumber = k.sistem_sumber AND pp.id_program_promo = k.id_program_promo
), dasar AS
(
    SELECT i.sistem_sumber AS sistem_sumber,
        i.id_pesanan AS id_pesanan,
        i.id_rincian_pesanan AS id_rincian_pesanan,
        i.id_produk_digital AS id_produk_digital,
        i.nama_produk_saat_pesan AS nama_produk_saat_pesan,
        i.denominasi_saat_pesan AS denominasi_saat_pesan,
        coalesce(nullIf(i.jenis_produk_saat_pesan, ''), pr.jenis_produk) AS jenis_produk,
        l.nama_layanan AS nama_layanan,
        assumeNotNull(i.jumlah) AS jumlah,
        assumeNotNull(i.harga_jual_satuan_saat_pesan) AS harga_jual_satuan,
        i.biaya_satuan_saat_pesan AS biaya_satuan,
        o.zona_asal AS zona_asal,
        o.kode_mata_uang AS kode_mata_uang,
        o.subtotal_produk AS subtotal_produk,
        o.total_potongan AS total_potongan,
        assumeNotNull(p.waktu_bayar) AS waktu_bayar,
        p.id_metode_pembayaran AS id_metode_pembayaran,
        m.kode_metode_pembayaran AS kode_metode_pembayaran,
        m.nama_metode_pembayaran AS nama_metode_pembayaran,
        coalesce(promo_order.penggunaan_terkonsumsi, 0) AS penggunaan_promo_terkonsumsi,
        coalesce(promo_order.potongan_promo, 0) AS total_potongan_promo,
        promo_order.nama_promo AS nama_promo_sumber,
        promo_order.kode_promo AS kode_promo_sumber,
        assumeNotNull(i.harga_jual_satuan_saat_pesan) * assumeNotNull(i.jumlah) AS nilai_bruto_item
    FROM {{ ref('rincian_pesanan_terkonformasi') }} AS i
    INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o
        ON o.sistem_sumber = i.sistem_sumber AND o.id_pesanan = i.id_pesanan
    INNER JOIN pembayaran AS p
        ON p.sistem_sumber = i.sistem_sumber AND p.id_pesanan = i.id_pesanan
    LEFT JOIN {{ ref('produk_layanan_terkonformasi') }} AS pr
        ON pr.sistem_sumber = i.sistem_sumber AND pr.id_produk_digital = i.id_produk_digital
    LEFT JOIN {{ ref('layanan_terkonformasi') }} AS l
        ON l.sistem_sumber = pr.sistem_sumber AND l.id_layanan_digital = pr.id_layanan_digital
    LEFT JOIN {{ ref('metode_pembayaran_terkonformasi') }} AS m
        ON m.sistem_sumber = p.sistem_sumber AND m.id_metode_pembayaran = p.id_metode_pembayaran
    LEFT JOIN promo AS promo_order
        ON promo_order.sistem_sumber = i.sistem_sumber
       AND promo_order.id_pesanan = i.id_pesanan
), kumulatif AS
(
    SELECT d.*,
        sum(d.nilai_bruto_item) OVER (
            PARTITION BY d.sistem_sumber, d.id_pesanan
            ORDER BY d.id_rincian_pesanan
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS nilai_bruto_kumulatif
    FROM dasar AS d
), alokasi AS
(
    SELECT *,
        CAST(
            if(subtotal_produk = 0, 0,
                round(total_potongan * nilai_bruto_kumulatif / subtotal_produk, 4)
                - round(total_potongan * (nilai_bruto_kumulatif - nilai_bruto_item) / subtotal_produk, 4)
            ) AS Decimal(19, 4)
        ) AS potongan_item
    FROM kumulatif
), berlabel AS
(
    SELECT *,
        multiIf(
            penggunaan_promo_terkonsumsi > 0 AND nama_promo_sumber IS NOT NULL AND nama_promo_sumber != '', 'Dengan Promo',
            penggunaan_promo_terkonsumsi = 0 AND total_potongan = 0, 'Tanpa Promo',
            'Status Promo Tidak Diketahui'
        ) AS kelompok_promo
    FROM alokasi
)
SELECT sistem_sumber, id_pesanan, id_rincian_pesanan, id_produk_digital,
    nama_layanan, nama_produk_saat_pesan, denominasi_saat_pesan, jenis_produk,
    jumlah, waktu_bayar, id_metode_pembayaran, kode_metode_pembayaran,
    nama_metode_pembayaran, zona_asal, kode_mata_uang,
    kelompok_promo,
    if(kelompok_promo = 'Dengan Promo', nama_promo_sumber,
        if(kelompok_promo = 'Tanpa Promo', 'Tanpa Promo', 'Tidak diketahui')) AS nama_promo,
    kode_promo_sumber AS kode_promo,
    if(kelompok_promo = 'Dengan Promo', 'Belum diketahui', CAST(NULL AS Nullable(String))) AS penanggung_diskon,
    total_potongan_promo AS nominal_potongan_promo_order,
    nilai_bruto_item, potongan_item,
    nilai_bruto_item - potongan_item AS nilai_setelah_potongan,
    if(biaya_satuan IS NULL,
        CAST(NULL AS Nullable(Decimal(19, 4))),
        CAST(biaya_satuan * jumlah AS Nullable(Decimal(19, 4)))
    ) AS biaya_snapshot,
    if(biaya_satuan IS NULL,
        CAST(NULL AS Nullable(Decimal(19, 4))),
        CAST(nilai_bruto_item - potongan_item - biaya_satuan * jumlah AS Nullable(Decimal(19, 4)))
    ) AS estimasi_laba_kotor
FROM berlabel
