SELECT sistem_sumber, toString(id_rekening_saldo) AS id_sumber
FROM {{ ref('rekening_saldo_terkonformasi') }}
GROUP BY sistem_sumber, id_rekening_saldo
HAVING count() > 1

UNION ALL

SELECT sistem_sumber, toString(id_mutasi_saldo) AS id_sumber
FROM {{ ref('mutasi_saldo_terkonformasi') }}
GROUP BY sistem_sumber, id_mutasi_saldo
HAVING count() > 1
