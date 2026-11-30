{{ config(order_by=['sistem_sumber', 'id_penggunaan_promo']) }}

WITH peristiwa_transport AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'penggunaan_promo') }}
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
    assumeNotNull(id_sumber) AS id_penggunaan_promo,
    toUUID(JSONExtractString(baris, 'id_klaim_promo')) AS id_klaim_promo,
    toUUID(JSONExtractString(baris, 'id_pesanan')) AS id_pesanan,
    JSONExtractString(baris, 'status_penggunaan') AS status_penggunaan,
    {{ debezium_decimal('baris', 'nominal_potongan_saat_pesan', 4) }} AS nominal_potongan_saat_pesan,
    {{ debezium_decimal('baris', 'minimum_subtotal_saat_pesan', 4) }} AS minimum_subtotal_saat_pesan,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_ditahan'), 6, 'Asia/Jakarta') AS waktu_ditahan,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_dikonsumsi'), 6, 'Asia/Jakarta') AS waktu_dikonsumsi,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_dilepas'), 6, 'Asia/Jakarta') AS waktu_dilepas,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
