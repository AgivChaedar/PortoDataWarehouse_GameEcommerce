{{ config(order_by=['sistem_sumber', 'id_rincian_pesanan']) }}

WITH peristiwa_transport AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'rincian_pesanan') }}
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
SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_rincian_pesanan,
    toUUID(JSONExtractString(baris, 'id_pesanan')) AS id_pesanan,
    toUUID(JSONExtractString(baris, 'id_produk_digital')) AS id_produk_digital,
    JSONExtractString(baris, 'nama_produk_saat_pesan') AS nama_produk_saat_pesan,
    nullIf(JSONExtractString(baris, 'denominasi_saat_pesan'), '') AS denominasi_saat_pesan,
    nullIf(JSONExtractString(baris, 'jenis_produk_saat_pesan'), '') AS jenis_produk_saat_pesan,
    {{ debezium_decimal('baris', 'harga_jual_satuan_saat_pesan', 4) }} AS harga_jual_satuan_saat_pesan,
    if(JSONHas(baris, 'biaya_satuan_saat_pesan') AND JSONType(baris, 'biaya_satuan_saat_pesan') != 'Null', {{ debezium_decimal('baris', 'biaya_satuan_saat_pesan', 4) }}, CAST(NULL AS Nullable(Decimal(19, 4)))) AS biaya_satuan_saat_pesan,
    toUInt32OrNull(JSONExtractString(baris, 'jumlah')) AS jumlah,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
