{{ config(order_by=['sistem_sumber', 'id_unit_voucher']) }}

WITH peristiwa_transport AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'unit_voucher') }}
    WHERE jenis_pesan = 'event'
      AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, topik, partisi, offset_kafka, id_sumber
), keadaan_terkini AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM peristiwa_transport
    GROUP BY sistem_sumber, id_sumber
), payload AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
        JSONExtractRaw(amplop_json, 'payload', 'after') AS baris
    FROM keadaan_terkini
)
SELECT
    sistem_sumber,
    assumeNotNull(id_sumber) AS id_unit_voucher,
    toUUID(JSONExtractString(baris, 'id_permintaan_pemenuhan')) AS id_permintaan_pemenuhan,
    toInt32(JSONExtractString(baris, 'nomor_unit')) AS nomor_unit,
    JSONExtractString(baris, 'kunci_idempotensi') AS kunci_idempotensi,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_gagal_final'), 6, 'Asia/Jakarta') AS waktu_gagal_final
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
