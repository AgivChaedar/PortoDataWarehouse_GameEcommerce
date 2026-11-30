{{ config(order_by=['sistem_sumber', 'id_rekening_saldo']) }}

-- Current active account per source and OLTP UUID. Do not combine source balances.
-- ponytail: latest by Kafka offset assumes one partition per source topic; use source positions before repartitioning.
WITH keadaan_terkini AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(tuple(operasi, id_reseller, kode_mata_uang, jumlah_saldo,
                     waktu_dibuat, waktu_diperbarui), tuple(partisi, offset_kafka)) AS baris
    FROM {{ source('bronze', 'rekening_saldo') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, id_sumber
)
SELECT sistem_sumber,
    assumeNotNull(id_sumber) AS id_rekening_saldo,
    tupleElement(baris, 2) AS id_reseller,
    tupleElement(baris, 3) AS kode_mata_uang,
    tupleElement(baris, 4) AS jumlah_saldo,
    tupleElement(baris, 5) AS waktu_dibuat,
    tupleElement(baris, 6) AS waktu_diperbarui
FROM keadaan_terkini
WHERE tupleElement(baris, 1) != 'd'
