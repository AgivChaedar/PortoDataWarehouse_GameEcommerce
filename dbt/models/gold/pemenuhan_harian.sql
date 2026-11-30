{{ config(order_by=['tanggal_wib', 'sistem_sumber']) }}

SELECT toDate(waktu_diminta, 'Asia/Jakarta') AS tanggal_wib, sistem_sumber AS sistem_sumber,
    count() AS jumlah_item_diminta,
    countIf(status_akhir = 'succeeded') AS jumlah_item_sukses,
    countIf(status_akhir = 'failed') AS jumlah_item_gagal_akhir,
    countIf(status_akhir = 'unresolved') AS jumlah_item_belum_selesai,
    countIf(status_akhir IN ('succeeded', 'failed')) AS jumlah_item_terminal,
    if(jumlah_item_terminal = 0, NULL, jumlah_item_sukses / jumlah_item_terminal) AS tingkat_sukses_item,
    avgIf(durasi_sukses_ms, status_akhir = 'succeeded') AS rata_durasi_sukses_ms,
    quantileTDigestIf(0.5)(durasi_sukses_ms, status_akhir = 'succeeded') AS median_durasi_sukses_ms,
    sum(jumlah_percobaan) AS jumlah_percobaan
FROM {{ ref('pemenuhan_item_terkonformasi') }}
GROUP BY tanggal_wib, sistem_sumber
