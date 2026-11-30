# Scope B — Voucher Digital dan Voucher Promo



**Status:** B-5a offline dan B-5b MySQL/PostgreSQL LULUS TEKNIS (D-B36–D-B38). CDC A/B/C, Bronze, dbt, immutable release dan dashboard gabungan telah dipakai pada E2E sintetis lokal. Release terbaru `3b970ab707f413bb7ef645d7`; dashboard analitik ID 4 dan monitoring ID 3 diverifikasi 29 Oktober. B-6 lulus teknis dalam batas fixture lokal; bukan writer/provider produksi. Forced power-loss, retensi jangka panjang, cutoff saldo C dan penerimaan pengguna tetap terbuka. Detail di [C-6f](../../technical/11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026).



**Acuan:** [PRD — kontrak domain](../../non-technical/06-prd.md#16-usulan-kontrak-domain-mvp-scope-b), [rasional MVP](../../non-technical/06-prd.md#15-rasional-pemilihan-mvp-per-scope), [Scope A](../scope-a-topup-game/README.md), [status tahap](../../technical/11-technical-stage-plan.md), dan [penamaan](../../technical/13-data-naming-standard.md).



## 1. Keputusan domain dan batas desain



- B1: kode dummy diperoleh dari simulator penyedia sesudah pembayaran, satu kode per unit, tanpa stok prabayar lokal. Pengiriman email disimulasikan lokal; kode yang sama dipakai kembali saat retry. Redeem di luar sistem dan tidak diamati.

- B2: pelanggan terdaftar mengklaim promo nominal tetap; satu klaim per pelanggan/program promo dan satu pemakaian sukses per klaim. Satu promo per order, hanya untuk order yang seluruh itemnya top-up. Guest tetap bisa berbelanja tanpa promo; B1/campuran tidak mendapat promo pada MVP.

- Klaim ditahan saat checkout, dikonsumsi ketika pembayaran berhasil, dan tidak otomatis kembali ketika fulfillment gagal. Payment retry tidak menciptakan penggunaan baru. Pembayaran ambigu wajib direkonsiliasi sebelum melepas promo.

- Subtotal dikurangi potongan sama dengan total tagihan; potongan harus lebih kecil dari subtotal. Nominal/minimum/masa program promo belum diisi dengan nilai asumsi. KPI Scope A tidak berubah melalui dokumen ini.

- Nama entitas dan atribut berikut adalah kandidat logis, bukan perintah pembuatan tabel. Semua entitas memakai PK UUID `id`; FK bernama `id_<entitas_induk>`. Key dan keunikan berlaku dalam masing-masing OLTP; analitik selalu menyertakan `sistem_sumber`.



## 2. ERD B1 — kode dan pengiriman per unit



```mermaid

erDiagram

    layanan_digital ||--o{ produk_digital : menyediakan

    produk_digital ||--o{ rincian_pesanan : dibeli

    pesanan ||--|{ rincian_pesanan : berisi

    pesanan ||--o{ percobaan_pembayaran : dibayar

    rincian_pesanan ||--o| permintaan_pemenuhan : meminta

    permintaan_pemenuhan ||--o{ percobaan_pemenuhan : mencoba

    permintaan_pemenuhan ||--o{ unit_voucher : membutuhkan

    unit_voucher ||--o{ percobaan_penerbitan_voucher : menerbitkan

    unit_voucher ||--o| kode_voucher : menghasilkan

    kode_voucher ||--o{ percobaan_pengiriman_voucher : mengirim

```



`pesanan`, `rincian_pesanan`, `produk_digital`, `permintaan_pemenuhan`, `percobaan_pembayaran`, dan `percobaan_pemenuhan` adalah reuse Scope A. Diagram menampilkan nol attempt untuk request yang baru dibuat sebelum dispatch; penyesuaian cardinality terhadap diagram Scope A harus ditinjau, tanpa mengubah baris lama.



| Entitas kandidat | Grain dan key | Relasi dan isi minimum |

|---|---|---|

| `unit_voucher` | Satu slot unit voucher yang harus dipenuhi; unik (`id_permintaan_pemenuhan`, `nomor_unit`) | FK request; nomor unit; kunci idempotensi penerbitan yang stabil dan unik; waktu dibuat. Jumlah slot harus sama dengan `rincian_pesanan.jumlah`. |

| `percobaan_penerbitan_voucher` | Satu attempt memperoleh kode untuk satu unit; unik (`id_unit_voucher`, `nomor_percobaan`) | FK unit; status/hasil; waktu mulai/selesai; alasan gagal dan referensi penyedia bila tersedia. Riwayat attempt terpisah dari identitas operasi unit. |

| `kode_voucher` | Satu kode yang berhasil diperoleh untuk satu unit; FK unit unik | Kode dummy unik per sumber; waktu diperoleh. Kode bukan PK dan tidak direplikasi ke Silver/Gold. Satu unit tidak boleh diganti kode karena retry. |

| `percobaan_pengiriman_voucher` | Satu attempt pengiriman kode; unik (`id_kode_voucher`, `nomor_percobaan`) | FK kode; status; waktu mulai/selesai; alasan gagal. Tujuan adalah email snapshot `pesanan.email_kontak_saat_pesan`, wajib untuk order B1. Tidak mengirim email nyata. |



**Mengapa perlu empat konsep:** slot unit dapat ada sebelum kode diperoleh; kode dapat sudah ada sebelum email berhasil; kedua proses memiliki retry/failure sendiri. Menggabungkannya dalam satu status item menghilangkan bukti partial success. Tidak menambah entitas stok, gudang kode, atau provider master karena belum ada lifecycle yang memerlukannya.



**Lifecycle:** pembayaran sukses → slot unit dibuat → penerbitan dicoba → kode tersimpan → pengiriman dicoba → unit selesai. Kegagalan sementara menambah attempt pada unit/kode yang sama. Hasil ambigu menahan retry sampai rekonsiliasi. Status operasional dapat memakai domain attempt Scope A (`pending`, `succeeded`, `failed`, `unknown`), tetapi agregasi request harus ditinjau: request baru selesai jika semua unit terkirim. Attempt request tidak menjadi sumber kedua yang dapat bertentangan dengan hasil unit; aturan sinkronisasi dan kompatibilitas writer masuk desain fisik/implementasi.



**Ketetapan integritas yang harus dibuktikan:** penerbitan hanya setelah pembayaran sukses; unit tidak melebihi jumlah order; kode tidak dipakai dua unit; pengiriman tidak ada sebelum kode; rerun tidak menambah slot/kode logis; item top-up tidak mempunyai unit voucher. Tujuan game top-up tidak diwajibkan untuk B1. Tidak membuat subtype produk baru hanya untuk menandai jenis yang sudah tersedia pada `produk_digital.jenis_produk`.



## 3. ERD B2 — program promo, klaim, dan penggunaan



```mermaid

erDiagram

    program_promo ||--o{ klaim_promo : diklaim

    pelanggan ||--o{ klaim_promo : memiliki

    klaim_promo ||--o{ penggunaan_promo : digunakan

    pesanan ||--o| penggunaan_promo : memakai

    pesanan ||--o{ percobaan_pembayaran : dibayar

    pelanggan o|--o{ pesanan : membuat

```



| Entitas kandidat | Grain dan key | Relasi dan isi minimum |

|---|---|---|

| `program_promo` | Satu program promo; kode program promo unik | Nama, nominal potongan IDR, minimum subtotal, waktu mulai/akhir, metadata audit. Eligibility seluruh item top-up merupakan aturan MVP; tidak menambah tabel eligibility generik. |

| `klaim_promo` | Satu hak pelanggan atas program promo; unik (`id_pelanggan`, `id_program_promo`) | FK pelanggan/program promo; waktu klaim. Identitas kepemilikan tetap, tidak dipindahkan ke pelanggan lain. |

| `penggunaan_promo` | Satu penerapan klaim pada satu order; `id_pesanan` unik | FK klaim/order; snapshot nominal, minimum dan periode aturan saat checkout; lifecycle ditahan/dikonsumsi/dilepas; waktu masing-masing transisi; metadata audit. Nama kode status final ditinjau pada schema fisik. |



Satu klaim memiliki banyak riwayat penggunaan karena penahanan order lama dapat dilepas lalu dipakai di order baru, tetapi **maksimal satu penggunaan ditahan atau dikonsumsi** untuk klaim yang sama pada satu saat. Setelah dikonsumsi tidak ada pemakaian berikutnya. Keunikan FK klaim secara permanen pada tabel penggunaan akan keliru karena menghalangi pemakaian ulang setelah pelepasan. Cara menjamin eksklusivitas atomik setara pada MySQL/PostgreSQL merupakan kewajiban desain fisik, belum dipilih di sini.



**Snapshot order:** kandidat menambah `subtotal` dan `total_potongan` pada `pesanan`, mempertahankan `total_tagihan` sebagai jumlah yang dibayar. Potongan nol untuk order tanpa promo; subtotal sama dengan jumlah snapshot harga item kali jumlah. Order dengan promo harus memiliki nilai potongan yang sama dengan snapshot penggunaan promo. Sesuai keputusan kerangka analitik D-B33, diskon dialokasikan proporsional ke item/unit eligible pada analytics untuk analisis nilai dan estimasi laba; batas lama yang meniadakan alokasi analitik digantikan. Ini tidak mengubah eligibility promo, nominal tagihan operasional, atau query KPI lama secara otomatis. Backfill order Scope A harus mempertahankan total yang sudah ada; rancangan migration dibuat pada tahap terpisah.



**Transisi logis:**



1. Klaim dibuat sekali selama program promo aktif; klaim berulang mengembalikan hak yang sama.

2. Checkout memvalidasi pemilik, jenis seluruh item, minimum, periode `[mulai, akhir)`, potongan positif di bawah subtotal, serta eksklusivitas klaim. Penahanan dan snapshot order harus atomik.

3. Pembayaran sukses mengonsumsi penggunaan tepat satu kali. Attempt gagal dapat diulang pada order yang sama; klaim tetap ditahan. Hasil ambigu tidak mengizinkan pelepasan.

4. Order ditutup setelah batas bayar hanya jika rekonsiliasi memastikan tidak ada pembayaran berhasil atau berpotensi berhasil. Penggunaan dilepas; histori tidak dihapus. Klaim hanya bisa ditahan lagi bila program promo masih berlaku.

5. Kampanye berakhir tidak membatalkan snapshot order yang sudah menahan promo; order boleh dibayar sampai batas bayarnya. Fulfillment gagal tidak mengembalikan klaim secara otomatis.



**DISETUJUI D-29 — kontrak simulator penutupan pembayaran:** pada batas bayar, hentikan attempt baru. Attempt aktif/unknown tetap menahan promo sampai rekonsiliasi terminal. Pelepasan hanya dilakukan setelah pembayaran lama dijamin tidak dapat berhasil lagi; callback duplikat memakai hasil terminal tersimpan. Ini kontrak simulator lokal, bukan jaminan payment gateway nyata. Nilai durasi masih terbuka; schema/implementasi kelak wajib membuktikan terminalisasi atomik dan penanganan callback terlambat sebelum klaim dapat ditahan order lain. Tidak menambah refund/ledger sebagai solusi asumtif.



## 4. Skenario validasi desain



Ini pemeriksaan logis terhadap kontrak, belum tes runtime:



| Skenario | Hasil yang harus diwakili model |

|---|---|

| B1 tiga unit, dua terkirim, satu gagal | Tiga slot, maksimal tiga kode; hanya unit belum selesai dicoba ulang. |

| Restart setelah kode terbit sebelum pengiriman | Unit dan kode yang sama dilanjutkan; tidak menerbitkan pengganti. |

| Penerbitan timeout | Attempt ambigu terlihat; rekonsiliasi mendahului retry. |

| Pembayaran gagal | Belum ada penerbitan kode. |

| Klaim promo berulang | Tetap satu hak pelanggan/program promo. |

| Dua checkout memakai satu klaim | Hanya satu penahanan diterima; enforcement fisik wajib dibuktikan kemudian. |

| Payment retry lalu sukses | Satu penggunaan, satu konsumsi; riwayat attempt tetap tersedia. |

| Order kedaluwarsa dengan hasil payment unknown | Klaim tetap ditahan hingga hasil definitif; tidak otomatis dilepas. |

| Klaim dilepas lalu checkout baru | Dua riwayat penggunaan; maksimal satu aktif. |

| Guest, B1 atau campuran menggunakan promo | Ditolak untuk promo; pembelian tanpa promo tetap diperbolehkan. |

| Order Scope A lama | Potongan nol; nilai tagihan dan hubungan historis terjaga. |



## 5. Roadmap dan checkpoint Scope B



| Tahap | Deliverable | Status |

|---|---|---|

| B-0 — domain | Dua konsep, rasional MVP, aturan minimum | Paket domain D-28 dan kontrak penutupan D-29 disetujui; nilai konfigurasi belum ditetapkan. |

| B-1 — ERD logis | Entitas, grain, relasi, identity, lifecycle dan skenario | Selesai sebagai baseline desain; pengguna mengizinkan lanjut setelah D-29. |

| B-2 — schema fisik | Kontrak setara MySQL/PostgreSQL, dictionary, constraint, migration | Diterapkan dan diverifikasi pada MySQL/PostgreSQL dalam D-B37/D-B38; catatan tahap desain sebelumnya di bawah bersifat historis. |

| B-3 — KPI | Pertanyaan, formula, grain, populasi, contoh dan dampak diskon | Kerangka dan kontrak pengukuran disepakati D-B33/D-B34 dalam batas yang dijelaskan di chat. |

| B-4 — desain analytics/CDC | Lineage dan perubahan kontrak lintas komponen | Desain diterima D-B35/ADR-006 dan pipeline/analytics terpadu lulus teknis lokal pada C-6f; batas produksi dan keputusan terbuka ada di rencana teknis. |

| B-5 — implementasi bertahap | Persiapan offline, lalu penerapan MySQL/PostgreSQL, CDC, ingestion, dbt, Airflow dan dashboard melalui checkpoint komponen | B-5a offline, B-5b kedua OLTP, dan integrasi bersama sampai release/dashboard lulus teknis lokal (D-B36–D-B38, D-C18, C-6f). |

| B-6 — E2E dan penerimaan | Dua sumber, skenario gagal, rekonsiliasi, latency, rerun/restart, dashboard dan regresi A | Jalur fixture lokal A/B/C sampai release/dashboard lulus teknis pada dua sumber; B/C writer fixture lulus konkurensi dua proses, rerun, dan rollback sebelum commit. Latency sampel B/C 2,4–10,5 detik; release `3b970ab707f413bb7ef645d7` dan kedua dashboard diverifikasi pada 29 Oktober. Forced power-loss recovery, retensi jangka panjang, cutoff/kartu rekonsiliasi saldo C dan penerimaan bisnis tetap terbuka. Bukan kesiapan produksi. Detail di [C-6e](../../technical/11-technical-stage-plan.md#c-6e--ketahanan-writer-fixture-oltp-lokal-bc-29-oktober-2026) dan [C-6f](../../technical/11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026). |



**Checkpoint:** izin lanjut pengguna sesudah D-29 membuka B-2. Kontrak pembayaran telah disetujui; nilai durasi ditetapkan pada konfigurasi simulasi sebelum implementasi dependen.



**Kontrak penutupan disetujui D-29:** pembayaran memiliki batas waktu order; saat batas tercapai simulator menghentikan attempt baru. Order dengan attempt aktif/unknown tetap menahan promo sampai rekonsiliasi terminal; penutupan menjamin attempt lama tidak bisa berhasil sesudah pelepasan. Callback duplikat hanya mengulang hasil terminal tersimpan. Ini kontrak simulator yang disetujui, bukan jaminan payment gateway nyata. Nilai durasi ditetapkan saat konfigurasi simulasi; mekanisme terminalisasi/reconciliation wajib dibuktikan sebelum penerapan B2.



**Terbuka untuk tahap berikutnya:** nilai diskon/minimum/periode dan batas bayar; katalog voucher; taxonomy kegagalan; constraint fisik dan concurrency; KPI dan makna penjualan sesudah diskon; retensi serta resource. Seluruhnya masih bagian Scope B, bukan dipindah ke Scope C.



**Pemeriksaan tahap ini:** pencocokan terhadap PRD Bagian 16, kontrak 12 entitas Scope A, dan standar penamaan; penelusuran skenario pada tabel di atas. Belum ada rendering Mermaid, pengujian SQL, database, CDC atau dashboard. Bukti implementasi tidak diklaim dari diagram.



## 6. Rancangan fisik MySQL dan PostgreSQL



**Artefak:** [MySQL](ddl/mysql.sql), [PostgreSQL](ddl/postgresql.sql). Keduanya adalah perluasan schema Scope A yang sudah ada, bukan fresh schema mandiri. Tujuh tabel baru dan empat kolom tambahan pada `pesanan`; tidak menggandakan tabel inti, tidak membuat database baru. Target desain mengikuti versi tercatat Scope A: MySQL 8.4.11/InnoDB dan PostgreSQL 18.6; runtime aktual belum diperiksa ulang.



| Kontrak | MySQL | PostgreSQL | Kesetaraan |

|---|---|---|---|

| PK/FK/idempotensi | `CHAR(36)` ASCII binary | `UUID` | UUID lowercase dari aplikasi; FK tetap ke PK yang sama. |

| Uang | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Exact fixed-point IDR; tidak ada floating point. |

| Instant | `DATETIME(6)` berisi UTC | `TIMESTAMPTZ(6)` | Writer mengirim instant sama; sesi/reporting WIB. Tidak ada default wall-clock. |

| Kode/identifier bisnis | `VARCHAR` ASCII binary | `VARCHAR COLLATE "C"` | Perbandingan case-sensitive; collation PostgreSQL tidak membatasi karakter ke ASCII. Kesetaraan domain input belum dibuktikan. |

| Nama program | `VARCHAR(160)` utf8mb4 | `VARCHAR(160)` | Teks manusia; batas panjang teknis, bukan aturan produk baru. |

| Eksklusivitas klaim | `klaim_aktif` virtual + UNIQUE | Partial UNIQUE pada FK klaim | Hanya `held`/`consumed` mengambil hak eksklusif; `released` tetap tersimpan. |



PostgreSQL mendukung UNIQUE dengan predicate WHERE pada [CREATE INDEX versi 18](https://www.postgresql.org/docs/18/sql-createindex.html). MySQL InnoDB mendukung unique secondary index pada [virtual generated column versi 8.4](https://dev.mysql.com/doc/refman/8.4/en/create-table-secondary-indexes.html). Pemilihan dua bentuk tersebut merupakan rekomendasi teknis untuk kontrak bisnis setara, bukan bukti concurrency sudah diuji. Kolom `klaim_aktif` hanya detail fisik MySQL: tidak menjadi field domain baru atau wajib disamakan pada PostgreSQL/analytics. Mapping CDC harus mengecualikan/menormalisasikannya saat tahap B-4.



Semua FK memakai RESTRICT; tidak ada cascade yang menghapus histori. PK dan UNIQUE tidak diberi indeks duplikat; FK yang belum tertutup prefix UNIQUE memiliki indeks sendiri. Tidak menambah indeks waktu/status tanpa query dan bukti workload.



### 6.1 Perluasan pesanan dan kompatibilitas



| Kolom | Tipe logis | Nullable pada fase expand | Arti |

|---|---|---|---|

| `subtotal` | MONEY | Ya | Jumlah snapshot harga satuan dikali jumlah; wajib ditulis writer B. |

| `total_potongan` | MONEY | Ya | Potongan order; nol tanpa promo; wajib ditulis writer B. |

| `waktu_batas_bayar` | INSTANT | Ya | Batas membuat attempt baru untuk order promo; nilai durasi belum ditentukan. |

| `waktu_pembayaran_ditutup` | INSTANT | Ya | Waktu terminalisasi pembayaran ketika order ditutup sesuai D-29; bukan waktu pembayaran sukses. |



Writer Scope A saat ini (`scripts/generate_scope_a.py`) memakai daftar kolom INSERT eksplisit dan belum menulis empat kolom ini. Fase expand mengizinkan pasangan subtotal/potongan sama-sama NULL sehingga writer lama tetap kompatibel. Satu saja NULL ditolak CHECK. Untuk pasangan terisi, CHECK memastikan nominal non-negatif dan `total_tagihan = subtotal - total_potongan`. Nilai total nol yang sudah diizinkan schema lama tidak dilarang secara retroaktif; penggunaan promo baru harus ditolak aplikasi bila diskon mencapai subtotal agar payment amount tetap positif.



Kolom batas bayar harus sesudah waktu order; waktu ditutup membutuhkan batas bayar dan tidak boleh mendahuluinya. CHECK waktu tidak membuktikan payment sudah terminal: itu invariant transaksi aplikasi. Dua kolom lifecycle ini hanya dipakai order promo pada MVP; tidak memaksakan expiry untuk seluruh order Scope A.



### 6.2 Kamus kolom tabel baru



**Revisi 27 Oktober:** kedua DDL menambah `rincian_pesanan.jenis_produk_saat_pesan VARCHAR(24) NULL`, domain `topup`/`voucher`. Nullable mempertahankan writer/data A lama; tidak ada backfill otomatis dari master terkini. MySQL sudah diterapkan dan diuji pada B-5b; PostgreSQL masih artefak review. Writer B mengisi snapshot dalam fixture; runner database persisten belum tersedia.



Notasi: UUID, MONEY, INSTANT mengikuti tabel mapping. Seluruh PK `id` wajib; semua FK wajib. Nilai UUID/idempotensi dan timestamp disediakan writer, tanpa default/trigger. `waktu_dibuat` adalah audit penciptaan baris; `waktu_diperbarui` hanya untuk program/penggunaan/attempt mutable. Histori slot, kode dan klaim tidak diberi timestamp update yang tidak bermakna.



#### `unit_voucher`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_permintaan_pemenuhan` | `CHAR(36)` | `UUID` | Tidak | FK ke `permintaan_pemenuhan`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `nomor_unit` | `INTEGER` | `INTEGER` | Tidak | Urutan unit dalam request, positif; unik bersama FK request. |

| `kunci_idempotensi` | `CHAR(36)` | `UUID` | Tidak | Identitas operasi penerbitan unit; unik dan dipakai ulang saat retry. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |



#### `percobaan_penerbitan_voucher`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_unit_voucher` | `CHAR(36)` | `UUID` | Tidak | FK ke `unit_voucher`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `nomor_percobaan` | `INTEGER` | `INTEGER` | Tidak | Urutan attempt positif, unik bersama FK parent. |

| `status_percobaan` | `VARCHAR(16)` | `VARCHAR(16)` | Tidak | pending/succeeded/failed/unknown; terminal membutuhkan waktu selesai. |

| `waktu_dimulai` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant attempt dimulai. |

| `waktu_selesai` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Ya | Instant hasil attempt terminal; boleh NULL untuk pending/unknown. |

| `kode_alasan_gagal` | `VARCHAR(64)` | `VARCHAR(64)` | Ya | Kode alasan opsional; taxonomy belum ditetapkan. |

| `referensi_penyedia` | `VARCHAR(128)` | `VARCHAR(128)` | Ya | Referensi dummy simulator; bukan kunci unik tanpa kontrak provider. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |

| `waktu_diperbarui` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant perubahan terakhir baris mutable. |



#### `kode_voucher`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_unit_voucher` | `CHAR(36)` | `UUID` | Tidak | FK ke `unit_voucher`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `kode_voucher` | `VARCHAR(128)` | `VARCHAR(128)` | Tidak | Kode dummy nonblank, unik per sumber; tidak ke Silver/Gold. |

| `waktu_diperoleh` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant kode berhasil diperoleh. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |



#### `percobaan_pengiriman_voucher`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_kode_voucher` | `CHAR(36)` | `UUID` | Tidak | FK ke `kode_voucher`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `nomor_percobaan` | `INTEGER` | `INTEGER` | Tidak | Urutan attempt positif, unik bersama FK parent. |

| `status_percobaan` | `VARCHAR(16)` | `VARCHAR(16)` | Tidak | pending/succeeded/failed/unknown; terminal membutuhkan waktu selesai. |

| `waktu_dimulai` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant attempt dimulai. |

| `waktu_selesai` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Ya | Instant hasil attempt terminal; boleh NULL untuk pending/unknown. |

| `kode_alasan_gagal` | `VARCHAR(64)` | `VARCHAR(64)` | Ya | Kode alasan opsional; taxonomy belum ditetapkan. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |

| `waktu_diperbarui` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant perubahan terakhir baris mutable. |



#### `program_promo`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `kode_program` | `VARCHAR(64)` | `VARCHAR(64)` | Tidak | Kode bisnis program promo, unik/nonblank. |

| `nama_program` | `VARCHAR(160)` | `VARCHAR(160)` | Tidak | Label program promo, nonblank. |

| `nominal_potongan` | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Tidak | Nominal tetap positif dalam IDR. |

| `minimum_subtotal` | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Tidak | Minimum subtotal non-negatif. |

| `waktu_mulai` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Awal program inklusif. |

| `waktu_akhir` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Akhir program eksklusif; sesudah awal. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |

| `waktu_diperbarui` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant perubahan terakhir baris mutable. |



#### `klaim_promo`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_pelanggan` | `CHAR(36)` | `UUID` | Tidak | FK ke `pelanggan`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `id_program_promo` | `CHAR(36)` | `UUID` | Tidak | FK ke `program_promo`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `waktu_diklaim` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant hak promo diklaim selama program aktif. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |



#### `penggunaan_promo`



| Kolom | MySQL | PostgreSQL | NULL | Arti |

|---|---|---|---|---|

| `id` | `CHAR(36)` | `UUID` | Tidak | PK UUID. |

| `id_klaim_promo` | `CHAR(36)` | `UUID` | Tidak | FK ke `klaim_promo`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `id_pesanan` | `CHAR(36)` | `UUID` | Tidak | FK ke `pesanan`; cardinality/UNIQUE mengikuti Bagian 2–3. |

| `status_penggunaan` | `VARCHAR(16)` | `VARCHAR(16)` | Tidak | held/consumed/released; transisi dijaga transaksi writer. |

| `nominal_potongan_saat_pesan` | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Tidak | Snapshot nominal tetap positif saat checkout. |

| `minimum_subtotal_saat_pesan` | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Tidak | Snapshot minimum subtotal saat checkout. |

| `waktu_mulai_program_saat_pesan` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Snapshot awal periode aturan saat checkout. |

| `waktu_akhir_program_saat_pesan` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Snapshot akhir periode aturan saat checkout. |

| `waktu_ditahan` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant promo ditahan; harus dalam periode snapshot. |

| `waktu_dikonsumsi` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Ya | Waktu pembayaran sukses mengonsumsi promo; hanya untuk consumed. |

| `waktu_dilepas` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Ya | Waktu penutupan order melepas promo; hanya untuk released. |

| `waktu_dibuat` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant penciptaan baris. |

| `waktu_diperbarui` | `DATETIME(6)` | `TIMESTAMPTZ(6)` | Tidak | Instant perubahan terakhir baris mutable. |



`klaim_aktif` MySQL adalah kolom generated nullable, tidak ditulis aplikasi. Nilainya FK klaim untuk status held/consumed dan NULL untuk released. Tidak ada kolom ekuivalen pada PostgreSQL karena predicate index langsung memenuhi kontrak. DDL menjaga snapshot periode, state/timestamp penggunaan, keunikan order dan klaim aktif. Larangan mengubah `consumed` menjadi `released` membutuhkan writer yang tervalidasi; CHECK membatasi bentuk row, bukan riwayat transisi.



## 7. Invariant transaksi dan urutan penguncian



Tidak ada klaim bahwa seluruh aturan dapat ditegakkan CHECK lintas tabel. Desain writer berikut harus diturunkan ke kode dan tes pada tahap implementasi:



1. **Urutan lock B2:** program promo, klaim, order, payment attempts, lalu penggunaan promo; lewati parent yang tidak terkait. Semua jalur checkout/payment/penutupan mengikuti urutan sama dengan `SELECT ... FOR UPDATE`. Update program juga harus mengikuti protokol ini; transaksi pendek, tanpa I/O eksternal saat memegang lock.

2. **Checkout:** kunci program/klaim, validasi pemilik/periode/eligibility/minimum; buat order beserta snapshot nominal dan penggunaan held dalam satu transaksi. UNIQUE klaim aktif menjadi pengaman tambahan. Duplicate request mengembalikan order/usage dengan identitas sama; konflik order berbeda ditolak, bukan menimpa penggunaan lama.

3. **Pembayaran:** writer memeriksa `waktu_pembayaran_ditutup` dan batas waktu sebelum membuat attempt. Payment retry tidak membuat order/usage baru. Sukses terminal dan konsumsi promo dilakukan atomik. Hasil terminal yang sudah tersimpan tidak diubah oleh callback duplikat atau event lama; terminalisasi D-29 harus mencegah sukses baru sesudah pelepasan.

4. **Penutupan:** batas waktu hanya menghentikan attempt baru. Attempt aktif/unknown direkonsiliasi dahulu. Setelah hasil definitif memastikan pembayaran tidak bisa berhasil, set waktu ditutup dan usage released dalam satu transaksi. Jika sudah sukses, konsumsi dan jangan lepas. Durasi masih konfigurasi terbuka; callback simulator nyata belum dibuat.

5. **Penerbitan B1:** kunci order/request/unit, pastikan pembayaran sukses dan jenis voucher; buat slot tepat sesuai jumlah. Retry memakai kunci unit sama. Simulasi memperoleh kode harus dapat direkonsiliasi ketika crash sebelum hasil disimpan; UNIQUE hanya mencegah duplikasi lokal, bukan otomatis mengamankan operasi penyedia.

6. **Pengiriman B1:** kunci kode/parent, skip unit yang sudah terkirim; tambah attempt hanya untuk unit belum selesai. Tidak menulis kode atau email ke log/evidence. Request selesai hanya setelah semua unit selesai; attempt tingkat request adalah ringkasan satu siklus dispatch, bukan penerbitan kode kedua. Pada restart yang masih dalam siklus sama, lanjutkan attempt request yang sama, bukan membuat sukses palsu.



Penguncian tidak menggantikan pengujian dua koneksi concurrent. Belum ada implementasi writer atau tes concurrency; perilaku deadlock/rollback/retry harus dibuktikan saat tahapnya. Batas retry simulator tidak dinaikkan diam-diam.



## 8. Rencana transisi dan pemulihan



**Sebelum penerapan:** inventaris runtime read-only, verifikasi target dedicated proyek, backup schema/data/offset lokal dengan lokasi yang ditinjau, periksa kapasitas disk/RAM, dan catat writer/consumer aktif. MySQL dan PostgreSQL diterapkan melalui dua checkpoint terpisah. Tidak menjalankan prosedur ini dari tahap desain.



1. Expand dengan DDL vendor terkait setelah persetujuan target. Tidak ada backfill/seed di file DDL. MySQL memiliki implicit commit DDL sehingga kegagalan dapat meninggalkan sebagian objek; periksa metadata tiap statement sebelum melanjutkan. PostgreSQL dibungkus transaksi; kegagalan sebelum COMMIT dibatalkan. Tidak memakai IF NOT EXISTS untuk menyembunyikan schema drift.

2. Writer Scope A lama tetap bisa menulis pasangan NULL; writer B baru wajib mengisi subtotal/potongan dan snapshot. B2 tetap nonaktif sampai KPI/CDC/consumer serta pemeriksaan disepakati.

3. Rancang backfill terbatas: isi hanya order yang pasangan nominalnya NULL, tidak memiliki usage promo dan terverifikasi total sama dengan jumlah item; subtotal diisi total lama, potongan nol. Jika tidak cocok, hentikan dan rekonsiliasi. Hindari menebak order promo. Saat writer lama masih hidup, baris NULL baru mungkin muncul; hentikan writer secara terkendali sebelum pemeriksaan akhir atau lakukan catch-up terukur.

4. Verifikasi hitungan, identitas, relasi dan total lama; kunci idempotensi/keadaan connector tetap. Setelah writer diperbarui dan backfill tuntas, penguatan NOT NULL/contract menjadi perubahan tersendiri, tidak dijalankan implisit.

5. Rollback sebelum B2 aktif: hentikan writer baru dan kembali ke writer Scope A tanpa menghapus tabel/kolom tambahan. Setelah B2 menulis transaksi diskon, writer/consumer lama tidak boleh mengambil alih transaksi promo karena mengasumsikan total = harga × jumlah. Hentikan aktivitas B, pertahankan data dan lakukan perbaikan maju atau restore backup yang telah direview; tidak ada DROP atau penghapusan order sebagai rollback otomatis.



**Pembaca/penulis terdampak yang ditemukan:** generator `scripts/generate_scope_a.py` menulis daftar kolom order eksplisit; Silver `pesanan_terkonformasi.sql` membaca total tagihan; Silver `pemenuhan_item_terkonformasi.sql` membaca request/attempt. Gold dan dashboard harus dipetakan pada tahap KPI/analytics sebelum B2 aktif. Daftar ini titik dampak yang terverifikasi, bukan klaim seluruh caller sudah selesai diaudit. Kode Python/dbt tidak diubah di tahap ini; Graphify tidak dijalankan untuk perubahan artefak SQL/desain ini.



## 9. Pemeriksaan B-2 dan keputusan berikutnya



**Bukti statis:** tujuh tabel pada kedua DDL memiliki inventaris kolom domain, nullability, FK, UNIQUE dan CHECK setara; hanya implementasi eksklusivitas klaim berbeda. Nama identifier diperiksa maksimal 63 byte; semua FK merujuk entitas Scope A atau tabel B yang didefinisikan lebih dahulu; dictionary diturunkan dari DDL aktual. Tidak ada DROP/DELETE/TRUNCATE atau perintah pemutaran data. Tautan lokal diperiksa.



**Batas:** parser SQL/server lokal belum dijalankan; modul parser SQL tidak tersedia pada Python yang digunakan dan tidak dipasang. Pemeriksaan teks bukan bukti sintaks diterima server, constraint ditegakkan, atau concurrency aman. Tidak ada klaim B-2 lulus penerapan. File DDL adalah artefak review, bukan perintah siap dijalankan tanpa gate runtime.



**Status B-2:** rancangan fisik dan artefak review diterima pengguna D-31; lanjut B-3 KPI. Penerimaan tetap dalam batas desain/statik, bukan validasi server atau izin menjalankan DDL.



**Keputusan B-2:** rancangan termasuk perbedaan indeks klaim dan pasangan nominal nullable selama expand diterima melalui D-31. Pembuktian server/concurrency masih wajib pada tahap penerapan.



**Tahap berikutnya:** definisi KPI B1/B2 dan makna subtotal/potongan/tagihan untuk analytics; nilai diskon/minimum/periode, katalog, durasi batas bayar dan taxonomy kegagalan sebelum generator; retensi/resource sebelum operasi dependen. KPI Scope A tetap tidak berubah tanpa persetujuan eksplisit.



## 10. Kerangka analitik yang disepakati — D-B33



Dashboard analitik terpadu mewakili produk top-up A, voucher digital dan promo B, serta kanal reseller C. Penjualan dan estimasi laba menjadi dasar keputusan produk/kanal/promo; status operasional menjelaskan hambatan hasil bisnis. Diskon dialokasikan proporsional pada item/unit eligible di analytics, tanpa otomatis mengubah harga/eligibility operasional. Harga, cost, dan jumlah memakai snapshot transaksi.



Pembayaran berhasil dipisahkan dari penjualan yang sudah terpenuhi. Estimasi laba kotor bagian terpenuhi = nilai bagian terpenuhi setelah potongan dikurangi cost snapshot bagian yang sama; margin dihitung dari total nominal. Biaya belum diketahui tidak dianggap nol dan hasil tidak dinamai laba bersih. Deposit reseller terpisah dari penjualan; pembelian reseller memakai harga snapshot aktual. Pembandingan promo bukan klaim dampak kausal.



Keputusan arah ini tidak mengubah query baseline A, tidak mengaktifkan runtime B/C, dan tidak menyetujui otomatis seluruh metrik rinci. Pencatatan hasil pilihan mengikuti [D-B33](../../project/00-discovery-and-open-decisions.md#d-b33--kerangka-analitik-penjualan-dan-profitabilitas-terpadu-23-oktober-2026); eksplorasi berikutnya tetap di chat. Kecukupan field untuk hasil parsial, presisi alokasi, klasifikasi historis, dan periodisasi masih dibahas sebelum mengunci desain analytics.



## 11. Kontrak pengukuran yang disepakati — D-B34



| Kebutuhan | Grain/populasi dan dasar nilai | Anchor waktu |

|---|---|---|

| Permintaan | Order distinct, nilai order dibuat, hasil pembayaran dipisah | Waktu order |

| Pembayaran berhasil | Satu order berbayar dan tagihan snapshot, tidak berganda akibat retry | Sukses pembayaran pertama |

| Penjualan terpenuhi | Bagian berhasil setelah alokasi diskon; top-up seluruh rincian yang sukses, voucher unit yang terkirim | Sukses pemenuhan/pengiriman pertama |

| Estimasi laba dan margin | Nilai bagian terpenuhi setelah diskon dikurangi cost snapshot bagian sama; margin total laba/total nilai | Sukses pemenuhan/pengiriman |

| Backlog | Bagian berbayar belum terpenuhi dengan status dan umur | Posisi pada cutoff pengamatan |

| Promo | Klaim, pemakaian, potongan dan hasil transaksi promo pada grain masing-masing | Cohort klaim atau waktu transaksi dengan label berbeda |

| Reseller | Harga transaksi reseller snapshot; deposit/pengembalian/saldo terpisah | Waktu kejadian masing-masing |



Analisis arus periode dibedakan dari cohort order; jangan mengurangkan pembayaran periode dengan pemenuhan periode untuk menghitung backlog. Semua nominal menggunakan snapshot dan sumber yang sama. Presisi alokasi empat desimal; tidak memakai Float, hasil deterministik dan total harus sama dengan potongan order. Alokasi analitik tidak membutuhkan otomatis tabel OLTP baru. Tidak mengubah eligibility promo atau mengarang partial success dalam satu rincian top-up. Detail cutoff, publikasi hasil build, klasifikasi historis dan penanganan event terlambat dibahas di B-4 sebelum implementasi.



**Pembaruan D-B35/B-5a:** keputusan detail B-4 mengikuti [ADR-006](../../technical/adr/ADR-006-validated-analytics-releases.md). Alokasi tetap dihitung dari snapshot nominal; snapshot jenis produk memiliki tujuan terpisah untuk klasifikasi historis dan sudah ditambahkan pada artefak DDL. Konfigurasi sintetis D-B36 tersedia di simulator; penerapan database dan retensi/resource masih memerlukan gate masing-masing.



## 12. Persiapan implementasi offline — D-B36



**Cakupan:** [simulator B](../../../scripts/generate_scope_b.py) dan [tes](../../../scripts/test_generate_scope_b.py) memakai Python standard library serta helper SQL/kumpulan nama sintetis A. Tidak ada dependency baru, koneksi database/API, email nyata, mode service, atau runner eksekusi SQL. Lock simulator hanya melindungi state satu proses; bukan bukti concurrency database. Implementasi rilis analytics ADR-006 tidak termasuk checkpoint offline ini.



### Konfigurasi sintetis



Pilihan berikut mengikuti paket yang dijelaskan di chat dan delegasi pengguna agar implementasi minimum segera berjalan. Bukan harga pasar atau kebijakan internal VocaGame:



| Parameter | Nilai |

|---|---|

| Voucher 50.000 | Harga Rp50.000; cost Rp45.000 |

| Voucher 100.000 | Harga Rp100.000; cost Rp88.000 |

| Promo pertama | Potongan Rp1.000; minimum subtotal Rp15.000 |

| Promo kedua | Potongan Rp3.000; minimum subtotal Rp25.000 |

| Periode promo | 24 jam dari instant awal run yang eksplisit dan tetap |

| Batas bayar promo | 15 menit sejak checkout |

| Attempt pemenuhan | Maksimum tiga per tahap penerbitan/pengiriman pada fixture |

| Mode awal | Batch deterministik; jam uji eksplisit, bukan distribusi transaksi bisnis nyata |



Katalog top-up fixture memakai harga/cost A yang sama tetapi key katalog B terpisah agar artefak tidak menimpa master A. Promo tetap hanya order seluruhnya top-up; guest/reseller/B1/campuran tidak otomatis menjadi eligible. Flag reseller pada API simulator hanya memeriksa pengecualian promo, bukan implementasi harga/saldo Scope C.



### Perilaku yang tersedia



- Identitas source/run stabil dan terpisah dari namespace A; mengulang fixture dengan run/start sama menghasilkan SQL dan ringkasan sama.

- Klaim satu kali per pelanggan/program; eksklusivitas held/consumed, minimum, periode awal inklusif/akhir eksklusif, dan tagihan positif diperiksa. Snapshot checkout dibekukan dan pembacaan state menghasilkan salinan.

- Retry payment tetap pada order/penggunaan sama; hasil terminal tidak ditimpa callback lama/berulang. Unknown memerlukan rekonsiliasi sebelum penutupan/retry. Klaim hanya dilepas setelah batas bayar dan seluruh attempt definitif gagal atau tidak ada attempt.

- Retry tidak boleh mendahului hasil attempt sebelumnya. Penggunaan kembali klaim tidak boleh mendahului waktu pelepasan. Batas bayar mencegah attempt baru, tetapi attempt yang sudah berjalan masih bisa direkonsiliasi sebelum order ditutup.

- Unit voucher hanya dibuat setelah pembayaran sukses; satu kode per unit. Pengiriman gagal/unknown tidak menerbitkan kode baru. Pengiriman parsial terlihat per unit; tidak mengarang hasil parsial di dalam satu rincian top-up.

- Ringkasan tidak memuat kode/email. Kode dummy hanya tersedia pada state pengujian atau keluaran SQL yang diminta eksplisit. Semua kontak fixture memakai `example.invalid`.



### Menjalankan pemeriksaan offline



```powershell

python -B scripts/generate_scope_b.py --source both --run-id scope-b-offline --start-at 2026-10-27T09:00:00+07:00 --dry-run

python -B -m unittest discover -s scripts -p 'test_generate_scope*.py'

```



`--start-at` harus ber-offset dan tetap saat mengulang run; tanggal di atas adalah anchor fixture, bukan jadwal otomatis. Default CLI hanya ringkasan; `--sql` mencetak DRAFT untuk review dan tidak mengeksekusinya. Draf memasukkan event perubahan dalam satu transaksi bounded, bukan simulasi commit waktu nyata. Jangan menjalankan ulang SQL pada database yang sudah berisi fixture: idempotensi SQL database/restart persisten belum diimplementasikan.



Fixture tiap sumber: tiga order, tiga unit/kode voucher, dua terkirim dan satu pengiriman unknown; satu klaim memiliki penggunaan lama yang dilepas dan penggunaan baru yang dikonsumsi. Top-up pada fixture B2 menguji pembayaran/promo; pemenuhan top-up end-to-end belum dibuktikan oleh fixture ini.



### Bukti dan batas checkpoint



**Riwayat B-5a offline, 27 Oktober — digantikan checkpoint runtime berikutnya:** 35 tes B dan 18 regresi A lulus; AST valid. SQL fixture kedua vendor juga diperiksa pada schema relasional portable SQLite in-memory dengan PK/FK/UNIQUE dan CHECK yang didukung. Pemeriksaan portable bukan validasi sintaks/perilaku server MySQL/PostgreSQL; regex PostgreSQL yang tidak didukung SQLite tidak diuji di sana. Graphify code-only diperbarui untuk `scripts` tanpa backend hosted; source aktual dan tes tetap bukti utama.



Status pada checkpoint offline tersebut kemudian diperbarui: penerapan kedua OLTP, CDC, release, dashboard gabungan, dan E2E lokal dicatat pada B-5/B-6 serta C-6f. Batas yang masih terbuka sekarang tercantum pada checkpoint C-6f, termasuk power-loss recovery, retensi jangka panjang, review bisnis, dan cutoff rekonsiliasi saldo C.



**Langkah berikut pada checkpoint offline tersebut:** inventaris/readiness target dedicated, kemudian penerapan MySQL dan PostgreSQL. Langkah itu telah dilaksanakan dan digantikan checkpoint E2E terpadu C-6f; runbook aktif ada di [panduan E2E](../../technical/24-e2e-review-and-testing-guide.md).



## 13. Penerapan MySQL — D-B37, 27 Oktober 2026



**Status: LULUS TEKNIS dalam batas tahap MySQL; menunggu penilaian pengguna sebelum PostgreSQL.** Target terverifikasi `porto-dwh-mysql-scope-a-1`, database `oltp_topup_game`, MySQL 8.4.11/server ID 5401/binlog ROW, volume `porto-dwh_mysql_scope_a_data`. Container/volume lama proyek digunakan kembali; tidak membuat database/container tambahan atau menyentuh stack pengguna lain.



- Semua container awalnya berhenti. Hanya MySQL proyek dinyalakan; sesudah verifikasi dihentikan normal. PostgreSQL/Kafka/Connect/ClickHouse/Airflow/Metabase tidak dinyalakan.

- Backup schema/data sebelum migrasi: `.secrets/scope-b-mysql-2026-10-27.sql`, 183.355 byte, SHA-256 `efd072e627e1ea6a925153e1605775affb0fd4770368ae9fd9530e798388ae51`. Isi tidak ditampilkan; file dipertahankan untuk pemulihan. Dump selesai sukses dan checksum file cocok sebelum DDL.

- DDL MySQL diterapkan satu kali: 12 menjadi 19 tabel, empat kolom nullable pada pesanan dan satu snapshot jenis pada rincian. Seluruh 53 constraint bernama non-PK dan tujuh PRIMARY KEY yang diturunkan dari artefak ditemukan; kelima kolom tambahan memiliki tipe/nullability sesuai kontrak. MySQL memakai nama metadata `PRIMARY` meskipun DDL memberi alias PK.

- Fingerprint SHA-256 JSON seluruh kolom lama pada masing-masing 12 tabel A identik sebelum/sesudah DDL dan probe. Baseline 87 pesanan, 112 rincian, 27 pelanggan tetap; tidak ada backfill atau seed B yang di-commit.

- Fixture SQL B diterima server asli dalam transaksi: tiga unit/kode, satu penggunaan consumed, satu released, dan persamaan subtotal-potongan=tagihan cocok; kemudian ROLLBACK.

- Lima negative checks ditolak server: dua penggunaan held/consumed atas klaim sama (1062), jenis snapshot di luar domain (3819), nominal tidak cocok (3819), nomor unit nol (3819), serta FK request tidak ada (1452). Masing-masing koneksi ditutup tanpa COMMIT; seluruh tujuh tabel B kosong setelah pengujian, fingerprint A tetap.

- Resource sesaat: sebelum start RAM host bebas 1,87 GiB dan disk C bebas 42,05 GiB; container MySQL terukur 489 MiB/1 GiB. RAM host sempat bebas 0,70 GiB saat aktif; setelah stop 1,07 GiB. Angka berubah mengikuti aktivitas host dan bukan bukti kapasitas seluruh stack. Tidak menaikkan batas RAM atau membersihkan storage.



**Batas bukti:** belum menguji PostgreSQL, concurrency dua koneksi writer B, restart persisten, CDC B atau E2E dashboard. Runner B saat ini hanya offline; fixture rollback bukan pengaktifan generator kontinu. Perubahan schema dapat dibaca connector kelak, tetapi filter/publication/landing B belum diubah pada tahap ini.



**Keputusan terbuka:** tahap MySQL tidak membutuhkan keputusan bisnis tambahan untuk hasil yang diuji. Berikutnya penilaian pengguna/izin PostgreSQL; retensi/resource dan pengukuran beban tetap dibutuhkan sebelum aktivasi pipeline dependen. Jika pemulihan diperlukan, periksa keadaan objek lalu gunakan perbaikan maju/backup melalui checkpoint; jangan rerun DDL, DROP objek, atau mereset offset secara otomatis.



**Riwayat sinkronisasi C, 27 Oktober — D-C10:** artefak perluasan C menambah `unit_voucher.waktu_gagal_final` dan field setara pada request top-up untuk bukti gagal final/refund. Pada checkpoint itu DDL C belum diterapkan; penerapan kedua vendor kemudian dicatat pada D-C14/D-C15. Kode yang sudah terbit tidak dianggap gagal tanpa produk hanya karena pengiriman gagal. Writer B/C wajib menggunakan pemeriksaan penutupan yang sama; status attempt bukan keputusan final bisnis.



**Sinkronisasi C — D-C12, 27 Oktober:** katalog fixture C kini menggunakan kode produk `c-` agar dapat berdampingan dengan katalog B `b-` pada unique key database. Test namespace B+C ditambahkan di `scripts/test_generate_scope_c.py`; regresi A/B/C 75 tes lulus. Runtime MySQL masih 19 tabel A/B; migrasi C ditolak review persetujuan otomatis dan belum dijalankan. Kontrak/implementasi B tidak diubah.





## 14. Penerapan PostgreSQL — D-B38, 27 Oktober 2026



**LULUS TEKNIS.** Target `porto-dwh-postgres-scope-a-1`, image/server PostgreSQL 18.6, database `oltp_topup_game`, volume `porto-dwh_postgres_scope_a_data`; tidak memakai database stack lain.



- Backup custom sebelum migrasi: `.secrets/scope-b-postgres-2026-10-27.dump`, 88.160 byte, SHA-256 `b2950dce5c0ba788ca3a71950c80a5ea9d0f4ff322a85e30781a58c87f2c8d2a`. Archive diperiksa dengan `pg_restore --list`; belum melakukan restore.

- DDL dibungkus transaksi dan diterapkan sekali: 12 menjadi 19 tabel. Sebanyak 51 constraint bernama serta partial unique index klaim aktif terverifikasi. Lima kolom tambahan nullable mempertahankan kompatibilitas writer A.

- Fingerprint SHA-256 atas seluruh kolom lama pada 12 tabel identik sebelum/sesudah DDL dan semua probe. Baseline 87 pesanan, 112 rincian, 27 pelanggan tetap.

- Fixture server menghasilkan tiga unit/kode, satu penggunaan consumed, satu released, nol ketidaksesuaian nominal; seluruh transaksi di-rollback.

- Lima negative checks ditolak: klaim aktif ganda (`23505`), jenis snapshot invalid (`23514`), nominal tidak cocok (`23514`), nomor unit nol (`23514`), FK request tidak ada (`23503`). Semua koneksi tanpa COMMIT; tujuh tabel B kosong sesudah uji.

- PostgreSQL terukur sekitar 60,52 MiB. RAM host sempat bebas 714.096 KiB ketika stack lain aktif; bukan bukti kapasitas pipeline. Pengguna kemudian menyatakan sudah menutup service yang tidak dibutuhkan; kapasitas wajib diperiksa ulang sebelum CDC.



**Batas:** belum membuktikan concurrency writer, restart persisten simulator, CDC atau dashboard B. Tidak ada seed B di-commit. Backup dan volume dipertahankan. Tahap berikutnya perluasan CDC mengikuti instruksi sampai selesai, dengan gate teknis berurutan dan tanpa perubahan definisi KPI.

**Sinkronisasi C — D-C13:** percobaan migrasi C MySQL pertama ditolak oleh FK karena charset/collation UUID C tidak cocok dengan A/B. DDL C telah disamakan ke `ascii/ascii_bin`; 23 tes C + 53 regresi A/B lulus. Retry tertahan batas penggunaan approval reviewer; schema C belum diverifikasi terpasang. Backup MySQL C tersedia di `.secrets/scope-c-mysql-2026-10-27.sql`. Tidak ada perubahan kontrak B.

**Sinkronisasi C — D-C14, 27 Oktober:** schema C diterapkan pada MySQL portofolio dengan UUID `ascii/ascii_bin` konsisten A/B. Fixture gabungan B+C ter-rollback; tiga audit saldo/refund/final failure kosong dan fingerprint 19 tabel awal identik. MySQL dihentikan. Tidak ada perubahan kode/kontrak B. Bukti/batas di rencana teknis.

**Sinkronisasi C — D-C15, 27 Oktober:** DDL C PostgreSQL diterapkan pada target dedicated; fixture B+C bersama di-rollback dan A tetap (27 pelanggan, 87 pesanan, 112 rincian). Field baru historis NULL, tidak ada fixture tertinggal. Backup custom disimpan di `.secrets/scope-c-postgres-2026-10-27.dump`. Kontrak dan generator B tidak berubah. CDC/analytics/dashboard terpadu masih tahap lanjutan.

**Sinkronisasi CDC B/C — D-C16, 27 Oktober:** B dan C kini masuk dua connector Debezium bersama A. Filter aktif/template 25 tabel, metadata transaksi aktif; publication PostgreSQL dan SELECT role diperluas. Transaksi fixture gabungan 78 event dan cleanup 66 per source memiliki END metadata; baris uji dibersihkan. 13 tabel domain khusus B/C kembali kosong. Topic B muncul per source; dashboard/ingestion warehouse B/C belum dibuat. Metadata lama tidak retroaktif.
