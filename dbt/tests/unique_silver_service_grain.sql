SELECT sistem_sumber, id_layanan_digital
FROM {{ ref('layanan_terkonformasi') }}
GROUP BY sistem_sumber, id_layanan_digital
HAVING count() > 1
