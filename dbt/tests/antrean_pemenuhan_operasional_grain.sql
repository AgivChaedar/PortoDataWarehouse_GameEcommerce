SELECT sistem_sumber, id_pesanan, id_rincian_pesanan
FROM {{ ref('antrean_pemenuhan_operasional') }}
GROUP BY sistem_sumber, id_pesanan, id_rincian_pesanan
HAVING count() > 1
