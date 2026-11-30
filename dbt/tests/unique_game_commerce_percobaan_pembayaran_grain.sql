SELECT sistem_sumber, id_percobaan_pembayaran
FROM {{ ref('game_commerce_percobaan_pembayaran') }}
GROUP BY sistem_sumber, id_percobaan_pembayaran
HAVING count() > 1
