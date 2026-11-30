SELECT sistem_sumber, id_percobaan_pembayaran
FROM {{ ref('percobaan_pembayaran_terkonformasi') }}
GROUP BY sistem_sumber, id_percobaan_pembayaran
HAVING count() > 1
