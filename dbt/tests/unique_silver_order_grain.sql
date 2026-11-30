SELECT sistem_sumber, id_pesanan
FROM {{ ref('pesanan_terkonformasi') }}
GROUP BY sistem_sumber, id_pesanan
HAVING count() > 1
