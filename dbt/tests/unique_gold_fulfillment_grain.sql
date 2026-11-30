SELECT tanggal_wib, sistem_sumber
FROM {{ ref('pemenuhan_harian') }}
GROUP BY tanggal_wib, sistem_sumber
HAVING count() > 1
