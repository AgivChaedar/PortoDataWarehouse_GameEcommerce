{{ config(order_by=['sistem_sumber', 'id_mutasi_saldo']) }}

-- One current booked ledger entry per source and OLTP UUID; amount stays unsigned.
-- ponytail: latest by Kafka offset assumes one partition per source topic; use source positions before repartitioning.
WITH keadaan_terkini AS
(
    SELECT sistem_sumber, id_sumber,
        argMax(tuple(operasi, id_rekening_saldo, jenis_mutasi, jumlah_mutasi,
                     id_deposit_saldo, id_pesanan, id_mutasi_saldo_asal,
                     id_rincian_pesanan, id_unit_voucher, waktu_dibuat),
               tuple(partisi, offset_kafka)) AS baris
    FROM {{ source('bronze', 'mutasi_saldo') }}
    WHERE jenis_pesan = 'event' AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber, id_sumber
)
SELECT sistem_sumber,
    assumeNotNull(id_sumber) AS id_mutasi_saldo,
    tupleElement(baris, 2) AS id_rekening_saldo,
    tupleElement(baris, 3) AS jenis_mutasi,
    tupleElement(baris, 4) AS jumlah_mutasi,
    tupleElement(baris, 5) AS id_deposit_saldo,
    tupleElement(baris, 6) AS id_pesanan,
    tupleElement(baris, 7) AS id_mutasi_saldo_asal,
    tupleElement(baris, 8) AS id_rincian_pesanan,
    tupleElement(baris, 9) AS id_unit_voucher,
    tupleElement(baris, 10) AS waktu_dibuat
FROM keadaan_terkini
WHERE tupleElement(baris, 1) != 'd'
