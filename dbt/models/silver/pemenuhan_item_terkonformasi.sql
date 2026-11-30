{{ config(order_by=['sistem_sumber', 'id_permintaan_pemenuhan']) }}

WITH permintaan AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'permintaan_pemenuhan') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, topik, partisi, offset_kafka, id_sumber
), keadaan_permintaan AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM permintaan GROUP BY sistem_sumber, id_sumber
), percobaan AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json,
        partisi, offset_kafka
    FROM {{ source('bronze', 'percobaan_pemenuhan') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, topik, partisi, offset_kafka, id_sumber
), keadaan_percobaan AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM percobaan GROUP BY sistem_sumber, id_sumber
), payload_permintaan AS
(
    SELECT sistem_sumber, id_sumber AS id_permintaan_pemenuhan,
        JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
        JSONExtractRaw(amplop_json, 'payload', 'after') AS baris
    FROM keadaan_permintaan
), hasil_permintaan AS
(
    SELECT sistem_sumber, id_permintaan_pemenuhan,
        toUUID(JSONExtractString(baris, 'id_rincian_pesanan')) AS id_rincian_pesanan,
        parseDateTime64BestEffort(JSONExtractString(baris, 'waktu_diminta'), 6, 'Asia/Jakarta') AS waktu_diminta
    FROM payload_permintaan
    WHERE operasi != 'd' AND baris != '' AND baris != 'null'
), payload_percobaan AS
(
    SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_percobaan_pemenuhan,
        JSONExtractString(amplop_json, 'payload', 'op') AS operasi,
        JSONExtractRaw(amplop_json, 'payload', 'after') AS baris
    FROM keadaan_percobaan
), hasil_percobaan AS
(
    SELECT sistem_sumber,
        toUUID(JSONExtractString(baris, 'id_permintaan_pemenuhan')) AS id_permintaan_pemenuhan,
        toUInt32OrNull(JSONExtractString(baris, 'nomor_percobaan')) AS nomor_percobaan,
        JSONExtractString(baris, 'status_percobaan') AS status_percobaan,
        parseDateTime64BestEffortOrNull(JSONExtractString(baris, 'waktu_selesai'), 6, 'Asia/Jakarta') AS waktu_selesai
    FROM payload_percobaan
    WHERE operasi != 'd' AND baris != '' AND baris != 'null'
), ringkasan_percobaan AS
(
    SELECT sistem_sumber, id_permintaan_pemenuhan,
        count() AS jumlah_percobaan,
        countIf(status_percobaan = 'succeeded') > 0 AS berhasil,
        argMax(status_percobaan, nomor_percobaan) AS status_percobaan_terakhir,
    minOrNullIf(waktu_selesai, status_percobaan = 'succeeded') AS waktu_sukses_pertama
    FROM hasil_percobaan
    GROUP BY sistem_sumber, id_permintaan_pemenuhan
)
SELECT p.sistem_sumber, assumeNotNull(p.id_permintaan_pemenuhan) AS id_permintaan_pemenuhan, p.id_rincian_pesanan,
    p.waktu_diminta, coalesce(r.jumlah_percobaan, 0) AS jumlah_percobaan,
    multiIf(r.berhasil, 'succeeded', r.status_percobaan_terakhir = 'failed', 'failed', 'unresolved') AS status_akhir,
    r.waktu_sukses_pertama,
    dateDiff('millisecond', p.waktu_diminta, r.waktu_sukses_pertama) AS durasi_sukses_ms
FROM hasil_permintaan AS p
LEFT JOIN ringkasan_percobaan AS r USING (sistem_sumber, id_permintaan_pemenuhan)
