SELECT sistem_sumber, id_metode_pembayaran
FROM {{ ref('metode_pembayaran_terkonformasi') }}
GROUP BY sistem_sumber, id_metode_pembayaran
HAVING count() > 1
