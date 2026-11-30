{{ config(order_by=['sistem_sumber', 'id_metode_pembayaran']) }}

WITH events AS
(
    SELECT sistem_sumber, id_sumber, partisi, offset_kafka, amplop_json
    FROM {{ source('bronze', 'metode_pembayaran') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
), current_state AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM events GROUP BY sistem_sumber, id_sumber
), payload AS
(
    SELECT sistem_sumber, id_sumber,
        JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
        JSONExtractRaw(amplop_json, 'payload', 'after') AS baris
    FROM current_state
)
SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_metode_pembayaran,
    JSONExtractString(baris, 'kode_metode_pembayaran') AS kode_metode_pembayaran,
    JSONExtractString(baris, 'nama_tampilan') AS nama_metode_pembayaran
FROM payload WHERE operasi != 'd' AND baris != '' AND baris != 'null'
