{{ config(order_by=['sistem_sumber', 'id_program_promo']) }}

WITH peristiwa_transport AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'program_promo') }}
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
    assumeNotNull(id_sumber) AS id_program_promo,
    JSONExtractString(baris, 'kode_program') AS kode_program,
    JSONExtractString(baris, 'nama_program') AS nama_program,
    {{ debezium_decimal('baris', 'nominal_potongan', 4) }} AS nominal_potongan,
    {{ debezium_decimal('baris', 'minimum_subtotal', 4) }} AS minimum_subtotal,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_mulai'), 6, 'Asia/Jakarta') AS waktu_mulai,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_akhir'), 6, 'Asia/Jakarta') AS waktu_akhir,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
