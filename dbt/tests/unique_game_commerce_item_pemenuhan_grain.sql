SELECT sistem_sumber, id_pesanan, id_rincian_pesanan
FROM {{ ref('game_commerce_item_pemenuhan') }}
GROUP BY sistem_sumber, id_pesanan, id_rincian_pesanan
HAVING count() > 1
