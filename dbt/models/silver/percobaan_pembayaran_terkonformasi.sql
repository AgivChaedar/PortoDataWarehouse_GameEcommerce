{{ config(order_by=['sistem_sumber', 'id_percobaan_pembayaran']) }}

WITH peristiwa_transport AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'percobaan_pembayaran') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, topik, partisi, offset_kafka, id_sumber
), keadaan_terkini AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM peristiwa_transport GROUP BY sistem_sumber, id_sumber
), payload AS
(
    SELECT sistem_sumber, id_sumber,
        JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
        JSONExtractRaw(amplop_json, 'payload', 'after') AS baris
    FROM keadaan_terkini
)
SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_percobaan_pembayaran,
    toUUID(JSONExtractString(baris, 'id_pesanan')) AS id_pesanan,
    toUInt32OrNull(JSONExtractString(baris, 'nomor_percobaan')) AS nomor_percobaan,
    toUUID(JSONExtractString(baris, 'id_metode_pembayaran')) AS id_metode_pembayaran,
    {{ debezium_decimal('baris', 'jumlah_pembayaran', 4) }} AS jumlah_pembayaran,
    JSONExtractString(baris, 'status_pembayaran') AS status_pembayaran,
    nullIf(JSONExtractString(baris, 'kode_alasan_gagal'), '') AS kode_alasan_gagal,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_hasil_diketahui'), 6, 'Asia/Jakarta') AS waktu_hasil_diketahui
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
