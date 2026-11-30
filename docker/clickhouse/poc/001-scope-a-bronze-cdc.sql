-- Stage 14 POC only: source-table-aligned raw CDC envelope landing, all values synthetic.
-- Create target before each Kafka queue/MV pair so no unhandled topic is consumed.

CREATE TABLE IF NOT EXISTS bronze.layanan_digital
(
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

CREATE TABLE IF NOT EXISTS bronze.produk_digital
(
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

CREATE TABLE IF NOT EXISTS bronze.detail_produk_isi_ulang
(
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

CREATE TABLE IF NOT EXISTS bronze.pelanggan
(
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

CREATE TABLE IF NOT EXISTS bronze.metode_pembayaran
(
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

CREATE TABLE IF NOT EXISTS bronze.pesanan
(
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

CREATE TABLE IF NOT EXISTS bronze.rincian_pesanan
(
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

CREATE TABLE IF NOT EXISTS bronze.percobaan_pembayaran
(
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

CREATE TABLE IF NOT EXISTS bronze.permintaan_pemenuhan
(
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

CREATE TABLE IF NOT EXISTS bronze.percobaan_pemenuhan
(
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

CREATE TABLE IF NOT EXISTS bronze.tujuan_pemenuhan
(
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

CREATE TABLE IF NOT EXISTS bronze.detail_tujuan_isi_ulang
(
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

CREATE TABLE IF NOT EXISTS bronze.antrean_layanan_digital
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.layanan_digital,porto.postgres.scope_a.public.layanan_digital',
    kafka_group_name = 'porto-bronze-scope-a-poc-layanan_digital-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_layanan_digital
TO bronze.layanan_digital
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
FROM bronze.antrean_layanan_digital;

CREATE TABLE IF NOT EXISTS bronze.antrean_produk_digital
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.produk_digital,porto.postgres.scope_a.public.produk_digital',
    kafka_group_name = 'porto-bronze-scope-a-poc-produk_digital-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_produk_digital
TO bronze.produk_digital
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
FROM bronze.antrean_produk_digital;

CREATE TABLE IF NOT EXISTS bronze.antrean_detail_produk_isi_ulang
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.detail_produk_isi_ulang,porto.postgres.scope_a.public.detail_produk_isi_ulang',
    kafka_group_name = 'porto-bronze-scope-a-poc-detail_produk_isi_ulang-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_detail_produk_isi_ulang
TO bronze.detail_produk_isi_ulang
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
FROM bronze.antrean_detail_produk_isi_ulang;

CREATE TABLE IF NOT EXISTS bronze.antrean_pelanggan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.pelanggan,porto.postgres.scope_a.public.pelanggan',
    kafka_group_name = 'porto-bronze-scope-a-poc-pelanggan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_pelanggan
TO bronze.pelanggan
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
FROM bronze.antrean_pelanggan;

CREATE TABLE IF NOT EXISTS bronze.antrean_metode_pembayaran
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.metode_pembayaran,porto.postgres.scope_a.public.metode_pembayaran',
    kafka_group_name = 'porto-bronze-scope-a-poc-metode_pembayaran-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_metode_pembayaran
TO bronze.metode_pembayaran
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
FROM bronze.antrean_metode_pembayaran;

CREATE TABLE IF NOT EXISTS bronze.antrean_pesanan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.pesanan,porto.postgres.scope_a.public.pesanan',
    kafka_group_name = 'porto-bronze-scope-a-poc-pesanan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_pesanan
TO bronze.pesanan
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
FROM bronze.antrean_pesanan;

CREATE TABLE IF NOT EXISTS bronze.antrean_rincian_pesanan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.rincian_pesanan,porto.postgres.scope_a.public.rincian_pesanan',
    kafka_group_name = 'porto-bronze-scope-a-poc-rincian_pesanan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_rincian_pesanan
TO bronze.rincian_pesanan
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
FROM bronze.antrean_rincian_pesanan;

CREATE TABLE IF NOT EXISTS bronze.antrean_percobaan_pembayaran
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.percobaan_pembayaran,porto.postgres.scope_a.public.percobaan_pembayaran',
    kafka_group_name = 'porto-bronze-scope-a-poc-percobaan_pembayaran-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_percobaan_pembayaran
TO bronze.percobaan_pembayaran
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
FROM bronze.antrean_percobaan_pembayaran;

CREATE TABLE IF NOT EXISTS bronze.antrean_permintaan_pemenuhan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.permintaan_pemenuhan,porto.postgres.scope_a.public.permintaan_pemenuhan',
    kafka_group_name = 'porto-bronze-scope-a-poc-permintaan_pemenuhan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_permintaan_pemenuhan
TO bronze.permintaan_pemenuhan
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
FROM bronze.antrean_permintaan_pemenuhan;

CREATE TABLE IF NOT EXISTS bronze.antrean_percobaan_pemenuhan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.percobaan_pemenuhan,porto.postgres.scope_a.public.percobaan_pemenuhan',
    kafka_group_name = 'porto-bronze-scope-a-poc-percobaan_pemenuhan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_percobaan_pemenuhan
TO bronze.percobaan_pemenuhan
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
FROM bronze.antrean_percobaan_pemenuhan;

CREATE TABLE IF NOT EXISTS bronze.antrean_tujuan_pemenuhan
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.tujuan_pemenuhan,porto.postgres.scope_a.public.tujuan_pemenuhan',
    kafka_group_name = 'porto-bronze-scope-a-poc-tujuan_pemenuhan-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_tujuan_pemenuhan
TO bronze.tujuan_pemenuhan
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
FROM bronze.antrean_tujuan_pemenuhan;

CREATE TABLE IF NOT EXISTS bronze.antrean_detail_tujuan_isi_ulang
(
    amplop_json String
)
ENGINE = Kafka
SETTINGS
    kafka_broker_list = 'kafka:9092',
    kafka_topic_list = 'porto.mysql.scope_a.oltp_topup_game.detail_tujuan_isi_ulang,porto.postgres.scope_a.public.detail_tujuan_isi_ulang',
    kafka_group_name = 'porto-bronze-scope-a-poc-detail_tujuan_isi_ulang-v1',
    kafka_format = 'JSONAsString',
    kafka_num_consumers = 1,
    kafka_handle_error_mode = 'stream',
    kafka_skip_broken_messages = 0;

CREATE MATERIALIZED VIEW IF NOT EXISTS bronze.alirkan_detail_tujuan_isi_ulang
TO bronze.detail_tujuan_isi_ulang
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
FROM bronze.antrean_detail_tujuan_isi_ulang;

