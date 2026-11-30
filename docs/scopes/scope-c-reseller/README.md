# Scope C: Reseller Prabayar dan Saldo

**Status:** Kontrak domain (C-0), rancangan logis (C-1), dan rancangan fisik (C-2) disetujui serta diterapkan pada MySQL dan PostgreSQL (D-C14/D-C15). CDC A/B/C, Bronze, dbt, immutable release, dan dashboard gabungan lulus teknis dalam batas E2E sintetis lokal pada rilis `3b970ab707f413bb7ef645d7` (C-6f, 29 Oktober 2026). Cutoff rekonsiliasi saldo, kebijakan produksi, dan penerimaan bisnis tetap terbuka.

**Acuan:** [PRD Bagian 17](../../non-technical/06-prd.md#17-scope-c--reseller-prabayar-dan-sinkronisasi), [Scope A](../scope-a-topup-game/README.md), [Scope B](../scope-b-voucher/README.md), [rencana teknis dan C-6f](../../technical/03-stage-plan-and-checkpoints.md), [arsitektur dan standar](../../technical/02-architecture-and-standards.md).

## 1. Keputusan domain dan batas desain

- **Reseller:** pelanggan terdaftar dengan profil mitra (`reseller`). Pesanan milik reseller; pembeli akhir tidak wajib terdaftar dan penjualan akhir atau margin reseller tidak diamati pada MVP.
- **Cakupan produk dan promo:** mencakup top-up game (Scope A) dan voucher digital (Scope B1) melalui tabel `pesanan` bersama. Pesanan reseller tidak memakai promo B2.
- **Harga reseller:** satu tingkat harga per produk (`harga_reseller`) yang disimpan sebagai snapshot pada `rincian_pesanan.harga_jual_satuan_saat_pesan` saat checkout. Tidak ada harga per mitra, tingkatan volume, atau fallback diam-diam.
- **Deposit dan debit atomik:** deposit baru menambah saldo setelah pembayaran sukses terkonfirmasi (tepat satu kali). Pembelian mengecek kecukupan saldo dan melakukan debit secara atomik saat pembayaran pesanan sukses; saldo kurang menolak pembayaran tanpa memulai fulfillment.
- **Pengembalian dana (refund):** pending, timeout, atau hasil ambigu tidak memicu refund. Setelah kegagalan final dipastikan tanpa produk (`waktu_gagal_final`), nilai bagian gagal dikembalikan tepat satu kali sebagai `mutasi_saldo` baru yang merujuk debit asal. Kode voucher yang sudah terbit tetapi gagal kirim tidak mendapat refund.
- **Di luar MVP:** kredit pascabayar, komisi, pencairan saldo ke rekening bank, dan pencatatan penjualan akhir reseller.

## 2. Entitas dan ERD logis

Scope C menambah enam entitas baru dan tiga kolom nullable pada tabel yang ada (`pesanan.id_reseller`, `permintaan_pemenuhan.waktu_gagal_final`, `unit_voucher.waktu_gagal_final`). Semua PK memakai UUID `id` dan seluruh pergerakan dana bersifat append-only.

```mermaid
erDiagram
    pelanggan ||--o| reseller : memiliki
    produk_digital ||--o| harga_reseller : tarif_mitra
    reseller ||--o{ pesanan : memesan
    reseller ||--|| rekening_saldo : memiliki
    rekening_saldo ||--o{ deposit_saldo : topup_saldo
    deposit_saldo ||--o{ percobaan_pembayaran_deposit : dibayar
    rekening_saldo ||--o{ mutasi_saldo : mencatat
    deposit_saldo ||--o| mutasi_saldo : kredit
    pesanan ||--o| mutasi_saldo : debit
    mutasi_saldo ||--o{ mutasi_saldo : asal_refund
```

| Entitas | Grain | Tanggung jawab utama |
|---|---|---|
| `reseller` | Satu profil mitra per pelanggan | Menghubungkan `pelanggan` terdaftar sebagai mitra (`status_aktif`). |
| `harga_reseller` | Satu harga mitra per produk | Tarif jual khusus reseller per `produk_digital`. |
| `rekening_saldo` | Satu rekening IDR per reseller | Menyimpan `jumlah_saldo` operasional terkini (`>= 0`). |
| `deposit_saldo` | Satu permintaan isi saldo | Permintaan deposit dengan `kunci_idempotensi`, terpisah dari pesanan produk. |
| `percobaan_pembayaran_deposit` | Satu upaya bayar deposit | Mencatat attempt pembayaran deposit (`pending`, `unknown`, `succeeded`, `failed`). |
| `mutasi_saldo` | Satu pergerakan dana terbukukan | Mencatat `deposit`, `pembelian`, atau `pengembalian` yang merujuk debit asal serta rincian/unit gagal. |

## 3. Artefak DDL dan pemeriksaan integritas

- **DDL MySQL:** [mysql.sql](ddl/mysql.sql)
- **DDL PostgreSQL:** [postgresql.sql](ddl/postgresql.sql)

Kedua file DDL memuat enam tabel baru, penambahan kolom nullable pada `pesanan`, `permintaan_pemenuhan`, dan `unit_voucher`, serta query pemeriksaan read-only untuk memverifikasi:
1. Saldo pada `rekening_saldo` sama dengan agregasi kredit dikurangi debit pada `mutasi_saldo`.
2. Total `pengembalian` tidak melebihi `pembelian` asal dan berada pada rekening yang sama.
3. Penutupan gagal final (`waktu_gagal_final`) tidak berkonflik dengan attempt sukses/aktif atau kode voucher yang sudah terbit.

Rincian kamus kolom lengkap, protokol penguncian transaksi, dan alur callback tetap mengacu pada [PRD Bagian 17](../../non-technical/06-prd.md#17-scope-c--reseller-prabayar-dan-sinkronisasi).
