{{ config(order_by=['sistem_sumber', 'id_pesanan']) }}

WITH peristiwa_transport AS
(
    SELECT
        sistem_sumber,
        id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'pesanan') }}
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
    assumeNotNull(id_sumber) AS id_pesanan,
    JSONExtractString(baris, 'kode_pesanan') AS kode_pesanan,
    toUUIDOrNull(JSONExtractString(baris, 'id_pelanggan')) AS id_pelanggan,
    toUUIDOrNull(JSONExtractString(baris, 'id_reseller')) AS id_reseller,
    parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_dibuat'), 6, 'Asia/Jakarta') AS waktu_dibuat,
    JSONExtractString(baris, 'zona_asal') AS zona_asal,
    JSONExtractString(baris, 'kode_mata_uang') AS kode_mata_uang,
    {{ debezium_decimal('baris', 'total_tagihan', 4) }} AS total_tagihan,
    if(JSONHas(baris, 'subtotal') AND JSONType(baris, 'subtotal') != 'Null', {{ debezium_decimal('baris', 'subtotal', 4) }},
       if(JSONHas(baris, 'subtotal_produk') AND JSONType(baris, 'subtotal_produk') != 'Null', {{ debezium_decimal('baris', 'subtotal_produk', 4) }},
          {{ debezium_decimal('baris', 'total_tagihan', 4) }})) AS subtotal_produk,
    if(JSONHas(baris, 'total_potongan') AND JSONType(baris, 'total_potongan') != 'Null', {{ debezium_decimal('baris', 'total_potongan', 4) }}, CAST(0 AS Decimal(19, 4))) AS total_potongan,
    parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_batas_pembayaran'), 6, 'Asia/Jakarta') AS waktu_batas_pembayaran
FROM payload
WHERE operasi != 'd' AND baris != '' AND baris != 'null'
