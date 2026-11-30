{{ config(order_by=['sistem_sumber', 'id_unit_voucher']) }}

WITH kode_event AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM {{ source('bronze', 'kode_voucher') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, id_sumber
), kode AS
(
    SELECT sistem_sumber, assumeNotNull(id_sumber) AS id_kode_voucher,
        toUUID(JSONExtractString(amplop_json, 'payload', 'after', 'id_unit_voucher')) AS id_unit_voucher
    FROM kode_event
    WHERE JSONExtractString(amplop_json, 'payload', 'op') != 'd'
), kirim_event AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(amplop_json, tuple(partisi, offset_kafka)) AS amplop_json
    FROM {{ source('bronze', 'percobaan_pengiriman_voucher') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, id_sumber
), kirim AS
(
    SELECT sistem_sumber,
        toUUID(JSONExtractString(amplop_json, 'payload', 'after', 'id_kode_voucher')) AS id_kode_voucher,
        JSONExtractString(amplop_json, 'payload', 'after', 'status_percobaan') AS status_percobaan,
        parseDateTime64BestEffortOrNull(
            JSONExtractString(amplop_json, 'payload', 'after', 'waktu_selesai'), 6, 'Asia/Jakarta') AS waktu_selesai
    FROM kirim_event
    WHERE JSONExtractString(amplop_json, 'payload', 'op') != 'd'
)
SELECT k.sistem_sumber, k.id_unit_voucher,
    countIf(p.status_percobaan = 'succeeded') > 0 AS terkirim,
    minOrNullIf(p.waktu_selesai, p.status_percobaan = 'succeeded') AS waktu_kirim_pertama,
    count(p.id_kode_voucher) AS jumlah_percobaan
FROM kode AS k
LEFT JOIN kirim AS p USING (sistem_sumber, id_kode_voucher)
GROUP BY k.sistem_sumber, k.id_unit_voucher
