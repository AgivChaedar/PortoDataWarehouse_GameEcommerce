WITH per_order AS
(
    SELECT sistem_sumber, id_pesanan,
        count() AS bagian,
        uniqExact(id_bagian) AS id_unik,
        sum(potongan) AS potongan,
        sum(nilai_setelah_potongan) AS nilai
    FROM {{ ref('kandidat_bagian_penjualan') }}
    GROUP BY sistem_sumber, id_pesanan
)
SELECT b.sistem_sumber, b.id_pesanan
FROM per_order AS b
INNER JOIN {{ ref('pesanan_terkonformasi') }} AS o
    USING (sistem_sumber, id_pesanan)
WHERE b.bagian != b.id_unik
   OR b.potongan != o.total_potongan
   OR b.nilai != o.total_tagihan
   OR b.bagian = 0
