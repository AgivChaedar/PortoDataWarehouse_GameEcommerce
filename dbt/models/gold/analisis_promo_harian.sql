{{ config(order_by=['tanggal_wib', 'sistem_sumber']) }}

-- Daily item-value summary by promotion and item dimensions.
-- `jumlah_pesanan` is distinct within this row, not additive across products/denominations.
WITH per_item AS
(
    SELECT toDate(waktu_bayar, 'Asia/Jakarta') AS tanggal_wib,
        sistem_sumber, id_pesanan, nama_layanan,
        nama_produk_saat_pesan AS nama_produk, denominasi_saat_pesan,
        kelompok_promo, nama_promo, kode_promo, penanggung_diskon,
        potongan_item, nilai_setelah_potongan, biaya_snapshot, estimasi_laba_kotor
    FROM {{ ref('game_commerce_item_terbayar') }}
)
SELECT tanggal_wib, sistem_sumber, nama_layanan, nama_produk, denominasi_saat_pesan,
    kelompok_promo, nama_promo, kode_promo, any(penanggung_diskon) AS penanggung_diskon,
    uniqExact(id_pesanan) AS jumlah_pesanan,
    sum(potongan_item) AS total_diskon_idr,
    sum(nilai_setelah_potongan) AS total_penjualan_idr,
    sumIf(biaya_snapshot, biaya_snapshot IS NOT NULL) AS biaya_dengan_snapshot_idr,
    sumIf(nilai_setelah_potongan, biaya_snapshot IS NOT NULL) AS nilai_dengan_biaya_idr,
    if(countIf(biaya_snapshot IS NULL) = 0,
        sum(estimasi_laba_kotor), CAST(NULL AS Nullable(Decimal(38, 4)))) AS estimasi_laba_kotor_idr,
    if(sum(nilai_setelah_potongan) = 0, NULL,
        round(sumIf(nilai_setelah_potongan, biaya_snapshot IS NOT NULL)
              * 100.0 / sum(nilai_setelah_potongan), 2)) AS cakupan_biaya_persen,
    if(countIf(biaya_snapshot IS NULL) > 0 OR sum(nilai_setelah_potongan) = 0,
        NULL, round(sum(estimasi_laba_kotor) * 100.0 / sum(nilai_setelah_potongan), 2))
        AS estimasi_margin_kotor_persen
FROM per_item
GROUP BY tanggal_wib, sistem_sumber, nama_layanan, nama_produk, denominasi_saat_pesan,
    kelompok_promo, nama_promo, kode_promo
