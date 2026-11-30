WITH expected AS
(
    SELECT 'mysql' AS sistem_sumber, toUInt64(4) AS pesanan,
        toUInt64(5) AS rincian, toUInt64(5) AS pembayaran,
        toUInt64(4) AS pembayaran_sukses, toUInt64(1) AS pembayaran_gagal,
        toUInt64(5) AS permintaan_pemenuhan
    UNION ALL
    SELECT 'postgresql' AS sistem_sumber, toUInt64(4), toUInt64(5), toUInt64(5),
        toUInt64(4), toUInt64(1), toUInt64(5)
), kode_demo AS
(
    SELECT sistem_sumber, id_pesanan
    FROM {{ ref('pesanan_terkonformasi') }}
    WHERE startsWith(
        kode_pesanan,
        concat('sim-', if(sistem_sumber = 'postgresql', 'postgres', sistem_sumber), '-demo-001-')
    )
), actual AS
(
    SELECT e.sistem_sumber AS sistem_sumber,
        uniqExactIf(o.id_pesanan, isNotNull(o.id_pesanan)) AS pesanan,
        uniqExactIf(i.id_rincian_pesanan, isNotNull(i.id_rincian_pesanan)) AS rincian,
        uniqExactIf(p.id_percobaan_pembayaran, isNotNull(p.id_percobaan_pembayaran)) AS pembayaran,
        uniqExactIf(p.id_percobaan_pembayaran, p.status_pembayaran = 'succeeded') AS pembayaran_sukses,
        uniqExactIf(p.id_percobaan_pembayaran, p.status_pembayaran = 'failed') AS pembayaran_gagal,
        uniqExactIf(f.id_permintaan_pemenuhan, isNotNull(f.id_permintaan_pemenuhan)) AS permintaan_pemenuhan
    FROM expected AS e
    LEFT JOIN kode_demo AS o USING (sistem_sumber)
    LEFT JOIN {{ ref('rincian_pesanan_terkonformasi') }} AS i
      ON i.sistem_sumber = e.sistem_sumber AND i.id_pesanan = o.id_pesanan
    LEFT JOIN {{ ref('percobaan_pembayaran_terkonformasi') }} AS p
      ON p.sistem_sumber = e.sistem_sumber AND p.id_pesanan = o.id_pesanan
    LEFT JOIN {{ ref('pemenuhan_item_terkonformasi') }} AS f
      ON f.sistem_sumber = i.sistem_sumber AND f.id_rincian_pesanan = i.id_rincian_pesanan
    GROUP BY e.sistem_sumber
)
SELECT e.sistem_sumber
FROM expected AS e
LEFT JOIN actual AS a USING (sistem_sumber)
WHERE a.pesanan != e.pesanan
   OR a.rincian != e.rincian
   OR a.pembayaran != e.pembayaran
   OR a.pembayaran_sukses != e.pembayaran_sukses
   OR a.pembayaran_gagal != e.pembayaran_gagal
   OR a.permintaan_pemenuhan != e.permintaan_pemenuhan
