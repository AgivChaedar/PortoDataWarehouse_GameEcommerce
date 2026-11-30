{{ config(order_by=['sistem_sumber', 'id_produk_digital']) }}

WITH events AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'produk_digital') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, topik, partisi, offset_kafka, id_sumber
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
SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_produk_digital,
    toUUID(JSONExtractString(baris, 'id_layanan_digital')) AS id_layanan_digital,
    JSONExtractString(baris, 'kode_produk') AS kode_produk,
    JSONExtractString(baris, 'jenis_produk') AS jenis_produk,
    JSONExtractString(baris, 'nama_tampilan') AS nama_produk,
    {{ debezium_decimal('baris', 'harga_jual_saat_ini', 4) }} AS harga_jual_saat_ini
FROM payload WHERE operasi != 'd' AND baris != '' AND baris != 'null'
