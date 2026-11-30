-- Stage B-6a: Scope B Bronze CDC ingestion objects (7 target tables, 7 Kafka queues, 7 MVs)
-- Plus additive typed columns for Scope B on pesanan and rincian_pesanan.

-- 1. Additive columns on existing bronze.pesanan
ALTER TABLE bronze.pesanan
    ADD COLUMN IF NOT EXISTS `subtotal_produk` Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'subtotal_produk'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))') AFTER `total_tagihan`,
    ADD COLUMN IF NOT EXISTS `total_potongan` Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'total_potongan'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))') AFTER `subtotal_produk`,
    ADD COLUMN IF NOT EXISTS `waktu_batas_pembayaran` Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_batas_pembayaran') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_batas_pembayaran') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_batas_pembayaran')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_batas_pembayaran'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))') AFTER `email_kontak_saat_pesan`;

-- 2. Additive columns on existing bronze.rincian_pesanan
ALTER TABLE bronze.rincian_pesanan
    ADD COLUMN IF NOT EXISTS `jenis_produk_saat_pesan` Nullable(String) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'jenis_produk_saat_pesan') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'jenis_produk_saat_pesan') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'jenis_produk_saat_pesan'), NULL), 'Nullable(String)') AFTER `id_produk_digital`;

-- 3. Scope B Target Tables (MergeTree)
CREATE TABLE IF NOT EXISTS bronze.unit_voucher
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_permintaan_pemenuhan Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_permintaan_pemenuhan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_permintaan_pemenuhan')), NULL), 'Nullable(UUID)'),
    nomor_unit Nullable(Int32) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_unit') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toInt32OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_unit')), NULL), 'Nullable(Int32)'),
    kunci_idempotensi Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kunci_idempotensi') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kunci_idempotensi'), NULL), 'Nullable(String)'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_gagal_final Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_gagal_final') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_gagal_final')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_gagal_final'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.percobaan_penerbitan_voucher
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_unit_voucher Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_unit_voucher') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_unit_voucher')), NULL), 'Nullable(UUID)'),
    nomor_percobaan Nullable(Int32) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_percobaan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toInt32OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_percobaan')), NULL), 'Nullable(Int32)'),
    status_percobaan Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_percobaan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_percobaan'), NULL), 'Nullable(String)'),
    referensi_penyedia Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'referensi_penyedia') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'referensi_penyedia'), NULL), 'Nullable(String)'),
    alasan_gagal Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'alasan_gagal') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'alasan_gagal'), NULL), 'Nullable(String)'),
    waktu_mulai Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_selesai Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.kode_voucher
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_unit_voucher Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_unit_voucher') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_unit_voucher')), NULL), 'Nullable(UUID)'),
    kode_voucher Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kode_voucher') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kode_voucher'), NULL), 'Nullable(String)'),
    waktu_diperoleh Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperoleh') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperoleh')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperoleh'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.percobaan_pengiriman_voucher
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_kode_voucher Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_kode_voucher') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_kode_voucher')), NULL), 'Nullable(UUID)'),
    nomor_percobaan Nullable(Int32) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_percobaan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toInt32OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nomor_percobaan')), NULL), 'Nullable(Int32)'),
    status_pengiriman Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_pengiriman') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_pengiriman'), NULL), 'Nullable(String)'),
    tujuan_pengiriman Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'tujuan_pengiriman') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'tujuan_pengiriman'), NULL), 'Nullable(String)'),
    alasan_gagal Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'alasan_gagal') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'alasan_gagal'), NULL), 'Nullable(String)'),
    waktu_mulai Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_selesai Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_selesai'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.program_promo
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    kode_program Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kode_program') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'kode_program'), NULL), 'Nullable(String)'),
    nama_program Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nama_program') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nama_program'), NULL), 'Nullable(String)'),
    nominal_potongan Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))'),
    minimum_subtotal Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))'),
    waktu_mulai Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_akhir Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_diperbarui Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.klaim_promo
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_pelanggan Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_pelanggan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_pelanggan')), NULL), 'Nullable(UUID)'),
    id_program_promo Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_program_promo') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_program_promo')), NULL), 'Nullable(UUID)'),
    waktu_diklaim Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diklaim') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diklaim')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diklaim'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

CREATE TABLE IF NOT EXISTS bronze.penggunaan_promo
(
    id Nullable(UUID) DEFAULT CAST(coalesce(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id')), NULL), if(jenis_pesan = 'event', id_sumber, NULL)), 'Nullable(UUID)'),
    id_klaim_promo Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_klaim_promo') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_klaim_promo')), NULL), 'Nullable(UUID)'),
    id_pesanan Nullable(UUID) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_pesanan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), toUUIDOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'id_pesanan')), NULL), 'Nullable(UUID)'),
    status_penggunaan Nullable(String) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_penggunaan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'status_penggunaan'), NULL), 'Nullable(String)'),
    nominal_potongan_saat_pesan Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'nominal_potongan_saat_pesan'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))'),
    minimum_subtotal_saat_pesan Nullable(Decimal(19, 4)) DEFAULT CAST(if((jenis_pesan = 'event') AND (operasi IN ('r', 'c', 'u', 'd')) AND (JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan') AND (JSONType(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan') != 'Null')) AND (NOT ((sistem_sumber = 'postgresql') AND (operasi = 'd'))), if((length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan'))) >= 1) AND (length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan'))) <= 16), toDecimal128(reinterpretAsInt128(reverse(concat(repeat(if(bitAnd(reinterpretAsUInt8(substring(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan')), 1, 1)), 128) = 0, unhex('00'), unhex('FF')), greatest(0, 16 - toInt64(length(tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan')))))), tryBase64Decode(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'minimum_subtotal_saat_pesan'))))), 4) / 10000, NULL), NULL), 'Nullable(Decimal(19,4))'),
    waktu_mulai_program_saat_pesan Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai_program_saat_pesan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai_program_saat_pesan')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_mulai_program_saat_pesan'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_akhir_program_saat_pesan Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir_program_saat_pesan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir_program_saat_pesan')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_akhir_program_saat_pesan'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_ditahan Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_ditahan') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_ditahan')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_ditahan'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dikonsumsi Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dikonsumsi') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dikonsumsi')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dikonsumsi'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dilepas Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dilepas') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dilepas')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dilepas'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_dibuat Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_dibuat'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    waktu_diperbarui Nullable(DateTime64(6, 'Asia/Jakarta')) DEFAULT CAST(if(jenis_pesan = 'event' AND operasi IN ('r', 'c', 'u', 'd') AND JSONHas(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui') AND NOT (sistem_sumber = 'postgresql' AND operasi = 'd'), if(sistem_sumber = 'mysql', fromUnixTimestamp64Micro(toInt64OrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui')), 'Asia/Jakarta'), parseDateTime64BestEffortOrNull(JSONExtractString(amplop_json, 'payload', if(operasi = 'd', 'before', 'after'), 'waktu_diperbarui'), 6, 'Asia/Jakarta')), NULL), 'Nullable(DateTime64(6, \'Asia/Jakarta\'))'),
    sistem_sumber LowCardinality(String),
    topik LowCardinality(String),
    partisi UInt64,
    offset_kafka UInt64,
    waktu_kafka Nullable(DateTime64(3, 'Asia/Jakarta')),
    waktu_diterima DateTime64(6, 'Asia/Jakarta'),
    kunci_json String,
    id_sumber Nullable(UUID),
    operasi LowCardinality(String),
    jenis_pesan LowCardinality(String),
    waktu_sumber_ms Nullable(UInt64),
    metadata_sumber String,
    amplop_json String,
    pesan_error String,
    pesan_raw_gagal String
)
ENGINE = MergeTree
ORDER BY (topik, partisi, offset_kafka)
SETTINGS fsync_after_insert = 1, fsync_part_directory = 1;

-- 4. Scope B Kafka Queues and Materialized Views

-- unit_voucher
CREATE TABLE IF NOT EXISTS bronze.antrean_unit_voucher
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.unit_voucher,porto.postgres.scope_a.public.unit_voucher',
    kafka_group_name = 'porto-bronze-scope-b-unit_voucher-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_unit_voucher
TO bronze.unit_voucher
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_unit_voucher;

-- percobaan_penerbitan_voucher
CREATE TABLE IF NOT EXISTS bronze.antrean_percobaan_penerbitan_voucher
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.percobaan_penerbitan_voucher,porto.postgres.scope_a.public.percobaan_penerbitan_voucher',
    kafka_group_name = 'porto-bronze-scope-b-percobaan_penerbitan_voucher-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_percobaan_penerbitan_voucher
TO bronze.percobaan_penerbitan_voucher
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_percobaan_penerbitan_voucher;

-- kode_voucher
CREATE TABLE IF NOT EXISTS bronze.antrean_kode_voucher
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.kode_voucher,porto.postgres.scope_a.public.kode_voucher',
    kafka_group_name = 'porto-bronze-scope-b-kode_voucher-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_kode_voucher
TO bronze.kode_voucher
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_kode_voucher;

-- percobaan_pengiriman_voucher
CREATE TABLE IF NOT EXISTS bronze.antrean_percobaan_pengiriman_voucher
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.percobaan_pengiriman_voucher,porto.postgres.scope_a.public.percobaan_pengiriman_voucher',
    kafka_group_name = 'porto-bronze-scope-b-percobaan_pengiriman_voucher-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_percobaan_pengiriman_voucher
TO bronze.percobaan_pengiriman_voucher
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_percobaan_pengiriman_voucher;

-- program_promo
CREATE TABLE IF NOT EXISTS bronze.antrean_program_promo
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.program_promo,porto.postgres.scope_a.public.program_promo',
    kafka_group_name = 'porto-bronze-scope-b-program_promo-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_program_promo
TO bronze.program_promo
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_program_promo;

-- klaim_promo
CREATE TABLE IF NOT EXISTS bronze.antrean_klaim_promo
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.klaim_promo,porto.postgres.scope_a.public.klaim_promo',
    kafka_group_name = 'porto-bronze-scope-b-klaim_promo-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_klaim_promo
TO bronze.klaim_promo
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_klaim_promo;

-- penggunaan_promo
CREATE TABLE IF NOT EXISTS bronze.antrean_penggunaan_promo
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.penggunaan_promo,porto.postgres.scope_a.public.penggunaan_promo',
    kafka_group_name = 'porto-bronze-scope-b-penggunaan_promo-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_penggunaan_promo
TO bronze.penggunaan_promo
AS SELECT
    multiIf(startsWith(_topic, 'porto.mysql.'), 'mysql', startsWith(_topic, 'porto.postgres.'), 'postgresql', 'unknown') AS sistem_sumber,
    _topic AS topik,
    _partition AS partisi,
    _offset AS offset_kafka,
    toTimeZone(_timestamp_ms, 'Asia/Jakarta') AS waktu_kafka,
    now64(6, 'Asia/Jakarta') AS waktu_diterima,
    _key AS kunci_json,
    toUUIDOrNull(JSONExtractString(_key, 'payload', 'id')) AS id_sumber,
    JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
    multiIf(_error != '' AND (_raw_message = '' OR _raw_message = 'null'), 'tombstone', _error != '', 'gagal_parse', amplop_json = '' OR amplop_json = 'null', 'tombstone', 'event') AS jenis_pesan,
    nullIf(JSONExtractUInt(amplop_json, 'payload', 'source', 'ts_ms'), 0) AS waktu_sumber_ms,
    if(amplop_json = '' OR amplop_json = 'null', '', JSONExtractRaw(amplop_json, 'payload', 'source')) AS metadata_sumber,
    amplop_json,
    _error AS pesan_error,
    _raw_message AS pesan_raw_gagal
FROM bronze.antrean_penggunaan_promo;
