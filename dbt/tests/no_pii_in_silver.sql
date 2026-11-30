SELECT table, name
FROM system.columns
WHERE database = 'silver'
  AND table IN (
      'pesanan_terkonformasi', 'rincian_pesanan_terkonformasi',
      'percobaan_pembayaran_terkonformasi', 'pemenuhan_item_terkonformasi',
      'produk_layanan_terkonformasi', 'layanan_terkonformasi',
      'metode_pembayaran_terkonformasi'
  )
  AND lower(name) LIKE '%email%'
