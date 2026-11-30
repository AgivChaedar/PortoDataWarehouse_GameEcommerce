# Scope A — Top-up Game

**Status:** desain OLTP dan profil pelanggan diterapkan pada MySQL/PostgreSQL; KPI-01–06 disetujui; generator Tahap 10 lulus; Tahap 18 lulus teknis, menunggu penilaian akhir pengguna. Status dan acceptance tiap tahap tetap di [rencana teknis](../../technical/11-technical-stage-plan.md) dan [catatan E2E](../../technical/22-scope-a-end-to-end.md).
**Cakupan:** satu acuan Scope A untuk domain, ERD, schema fisik, profil pelanggan, KPI, dan generator. Penggabungan dokumen tidak menggabungkan gerbang persetujuan tahap.
**DDL:** [MySQL](ddl/mysql.sql), [PostgreSQL](ddl/postgresql.sql), [koreksi audit PostgreSQL](ddl/migrations/001_postgresql_audit_timestamps.sql). Revisi signup existing database: [migration MySQL](ddl/migrations/003_mysql_customer_signup.sql), [migration PostgreSQL](ddl/migrations/003_postgresql_customer_signup.sql); keduanya diterapkan serta diverifikasi pada 19 Oktober 2026. Aturan nama mengikuti [standar penamaan](../../technical/13-data-naming-standard.md).

## 1. Alur dan keputusan domain

Pembeli membuat pesanan dengan satu atau lebih item top-up, termasuk lintas game. Pembayaran `pending` berakhir `succeeded` atau `failed`; retry menjadi attempt baru. Pembayaran sukses memicu pemenuhan per item melalui satu request dan beberapa attempt. Timeout ambigu berstatus `unknown` dan memerlukan rekonsiliasi sebelum retry. Default simulator maksimal tiga attempt, configurable; ini batas demo, bukan constraint permanen.

- `pesanan` adalah parent checkout; setiap payment attempt membayar total order penuh. Baseline IDR, QRIS, e-wallet, transfer bank. Tidak ada invoice formal atau refund pada Scope A.
- Master/katalog: layanan, produk, detail produk, pelanggan. Referensi: metode pembayaran. Transaksi: pesanan/item, payment attempt, fulfillment request/attempt, dan target akun.
- Nama produk, denominasi, harga, dan cost sintetis disimpan sebagai snapshot item. Status ringkasan order diturunkan di analytics, terpisah dari state operasional pembayaran/pemenuhan.
- Guest checkout memakai `pesanan.id_pelanggan = NULL`. Pelanggan memiliki UUID dan kode bisnis unik. Profil signup sintetis memakai `nama_pengguna` unik lowercase 3–64 `[a-z0-9_]`, `nama_tampilan` wajib nonblank/nonunique, serta email wajib lowercase dan unik per sumber. Ini bukan simulator autentikasi; password/OTP/login belum disimulasikan. Detail ada di [profil pelanggan](#8-profil-pelanggan).
- Seluruh data sintetis. Nama/email dan target game tidak dibawa ke analytics secara default; jangan menyimpan password/token game. Voucher dan reseller hanya memakai inti bersama; lifecycle, ledger, komisi, dan invoice kredit ditetapkan pada Scope B/C.
- Kedua OLTP menghasilkan transaksi independen dengan kontrak setara, bukan dual-write satu transaksi. Analytics memakai identitas `sistem_sumber + id` dan tidak menyajikan gabungan dua stream sebagai total bisnis kanonis.

### Rasional MVP Scope A

**Dicatat 22 Oktober 2026:** Scope A dipilih untuk membuktikan satu alur transaksi top-up dari checkout, pembayaran, dan pemenuhan hingga analitik pada dua OLTP independen. Skenario gagal/retry memungkinkan pemeriksaan lifecycle dan rekonsiliasi; refund, autentikasi, dan ledger reseller memerlukan kontrak tambahan di luar baseline. Rasional, trade-off, dan batas pembuktiannya dipelihara pada [PRD — rasional MVP](../../non-technical/06-prd.md#15-rasional-pemilihan-mvp-per-scope). Penjelasan ini tidak mengubah KPI atau menyatakan penerimaan akhir pengguna.

## 2. ERD logis

```mermaid
erDiagram
    layanan_digital ||--o{ produk_digital : offers
    produk_digital ||--o{ rincian_pesanan : selected_as
    pesanan ||--|{ rincian_pesanan : contains
    pesanan ||--o{ percobaan_pembayaran : has_attempts
    metode_pembayaran ||--o{ percobaan_pembayaran : used_by
    rincian_pesanan ||--o| permintaan_pemenuhan : fulfilled_by
    permintaan_pemenuhan ||--|{ percobaan_pemenuhan : may_retry
    pelanggan o|--o{ pesanan : places
    produk_digital ||--o| detail_produk_isi_ulang : typed_as
    rincian_pesanan ||--o| tujuan_pemenuhan : targets
    tujuan_pemenuhan ||--o| detail_tujuan_isi_ulang : topup_destination
```

## 3. Representasi fisik lintas sumber


Kedua sumber OLTP menyimpan model bisnis yang sama dengan transaksi sintetis independen. Nama tabel dan kolom, nullability, aturan keunikan, domain nilai, serta perilaku transaksi harus setara. Perbedaan di bawah hanya representasi tipe yang didukung engine.

| Kontrak | MySQL | PostgreSQL | Catatan |
|---|---|---|---|
| Versi server | `8.4.11` | `18.6` | Versi aktual instance Scope A yang telah diterapkan. |
| UUID PK/FK | `CHAR(36)` ASCII lowercase | `UUID` | Debezium memetakan MySQL `CHAR`/`VARCHAR` dan PostgreSQL `UUID` sebagai `STRING`. Ini menghindari binary UUID hanya pada MySQL dan memudahkan pembandingan payload CDC; biaya ruang MySQL lebih tinggi. |
| Jumlah uang | `DECIMAL(19,4)` | `NUMERIC(19,4)` | Fixed-point exact; empat pecahan mengakomodasi cost sintetis. Harga IDR generator tetap bilangan rupiah bulat; pembulatan harus eksplisit di aplikasi/model. |
| Waktu kejadian dan audit | `DATETIME(6)` | `TIMESTAMPTZ(6)` (`TIMESTAMP(6) WITH TIME ZONE`) | Semua kolom waktu membawa satu instant. Kontrak payload tulis MySQL `DATETIME` adalah UTC eksplisit (tipe ini sendiri tidak menyimpan zona); PostgreSQL memakai instant `TIMESTAMPTZ`. Sesi/log/jadwal teknis memakai `Asia/Jakarta` untuk waktu operasional dan tampilan. `zona_asal` di order menyimpan zona transaksi IANA. |
| Tanggal tanpa waktu | `DATE` | `DATE` | Belum ada kolom tanggal kalender khusus pada baseline ini. |
| Teks pendek | `VARCHAR(n)` | `VARCHAR(n)` | Batas `n` pada kamus adalah kandidat untuk direview, bukan batas bisnis yang sudah disetujui. |
| Flag boolean | `TINYINT` + constraint 0/1 | `BOOLEAN` | Pemetaan MySQL mengikuti representasi boolean sebagai integer. |
| Kode status/jenis | `VARCHAR(n)` + `CHECK` | `VARCHAR(n)` + `CHECK` | Hindari tipe `ENUM` vendor agar kontrak dan perubahan domain lebih mudah disamakan. Versi MySQL harus mendukung penegakan `CHECK`. |

## 4. Konvensi key dan integritas

Nama tabel dan kolom mengikuti [standar penamaan data](../../technical/13-data-naming-standard.md): Bahasa Indonesia, huruf kecil `snake_case` tanpa aksen, nama identifier maksimal 63 byte, PK `id`, dan FK `id_<tabel_induk>.`

`tujuan_pemenuhan` adalah akun penerima top-up; bukan credential login. Target berbeda memakai item terpisah. Detail voucher ditentukan pada Scope B.

- Setiap tabel memiliki `id` sebagai PK UUID. Setiap FK bernama `id_<nama_tabel_induk>` dan memakai tipe yang sesuai dengan PK yang dirujuk.
- Business key tetap terpisah dari UUID: `kode_layanan`, `kode_produk`, `kode_pelanggan`, dan `kode_pesanan` memiliki unique constraint pada tabel masing-masing. Nilainya unik dalam satu database sumber; kedua sumber menghasilkan alur independen.
- Untuk tabel detail satu-ke-satu (`detail_produk_isi_ulang` dan `detail_tujuan_isi_ulang`), usulan fisiknya memakai PK UUID sendiri pada `id` dan FK parent unik (`id_produk_digital` / `id_tujuan_pemenuhan`). Ini mempertahankan aturan nama PK/FK pengguna dan cardinality 1:1 tanpa memakai satu kolom dengan dua nama/fungsi. Nilai UUID child tidak harus sama dengan UUID parent.
- FK mempertahankan baris parent. Penghapusan berantai tidak diusulkan untuk order, pembayaran, atau fulfillment karena riwayat transaksi perlu dipertahankan; kebijakan delete/retensi final tetap perlu ditetapkan.
- Unique constraints berbasis bisnis diterapkan pada kode yang disebut di atas. Email customer lowercase dan unique per sumber; constraint revisi 19 Oktober sudah diterapkan pada kedua database. Aturan uniqueness `referensi_penyedia` belum ditetapkan karena cakupan keunikan provider belum diketahui.
- Semua nominal memakai constraint non-negatif; `jumlah` dan `nomor_percobaan` harus lebih dari nol. Status dibatasi oleh `CHECK`; metode pembayaran direlasikan ke `metode_pembayaran` dengan FK UUID.
- Indeks adalah struktur bantu untuk menemukan baris tanpa memindai seluruh tabel berulang kali. PK/UNIQUE biasanya membuat indeks otomatis; FK menjaga integritas dan tidak selalu membuat indeks child otomatis pada semua DB. Kandidat dan penjelasannya ada di bagian indeks.

### Kolom waktu audit yang berlaku pada semua tabel

Semua 12 tabel memiliki `waktu_dibuat` atau timestamp penciptaan/kejadian yang setara. `waktu_diperbarui` hanya ada pada row yang dapat berubah: master/katalog (`layanan_digital`, `produk_digital`, `detail_produk_isi_ulang`, `pelanggan`, `metode_pembayaran`) dan attempt yang statusnya berubah (`percobaan_pembayaran`, `percobaan_pemenuhan`). Snapshot checkout (`pesanan`, `rincian_pesanan`), permintaan pemenuhan, dan tujuan akun dibekukan saat dibuat; tabel-tabel tersebut tidak diberi `waktu_diperbarui`. Runtime aplikasi memakai `Asia/Jakarta`; saat menulis, aplikasi mengubah instant ke representasi engine: MySQL `DATETIME(6)` menerima tanggal-jam UTC tanpa zona, sedangkan PostgreSQL `TIMESTAMPTZ(6)` menerima instant dengan offset eksplisit dan sesi menampilkannya sebagai WIB. Contoh: transaksi pukul 12.00 WIT (UTC+09) adalah 03.00 UTC dan tampil 10.00 WIB. MySQL menyimpan `03:00` di `DATETIME`; PostgreSQL menerima instant setara, misalnya `12:00+09`, lalu sesi Jakarta menampilkannya `10:00+07`. `zona_asal` memungkinkan tampilan kembali sebagai 12.00 WIT. Aplikasi mengisi timestamp secara eksplisit; DDL tidak menambahkan trigger/default otomatis. Kolom kejadian khusus—misalnya `waktu_hasil_diketahui`, `waktu_dimulai`, dan `waktu_selesai`—tetap dipertahankan karena punya arti bisnis tersendiri.

## 5. Kamus kolom OLTP

Notasi: **UUID** = MySQL `CHAR(36)` / PostgreSQL `UUID`; **MONEY** = MySQL `DECIMAL(19,4)` / PostgreSQL `NUMERIC(19,4)`; **INSTANT_TS** = MySQL `DATETIME(6)` yang wajib berisi UTC menurut kontrak / PostgreSQL `TIMESTAMPTZ(6)`. Semua 12 tabel memiliki timestamp penciptaan row; `waktu_diperbarui` hanya ada pada entitas mutable yang disebut di bagian atas. Kolom common tersebut tidak diulang pada setiap kamus entitas di bawah. PK UUID `NOT NULL`; nullability FK mengikuti kamus (khusus `pesanan.id_pelanggan` boleh NULL untuk guest). Ukuran teks adalah kandidat awal.

### 5.1 `layanan_digital`

**Grain:** satu game/layanan digital. **Tujuan:** grouping katalog untuk produk.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `kode_layanan` | `VARCHAR(64)` | Tidak | UNIQUE; kode sintetis stabil |
| `nama_tampilan` | `VARCHAR(160)` | Tidak | Nama tampilan sintetis |
| `status_aktif` | boolean mapping | Tidak | CHECK nilai 0/1 di MySQL; menentukan layanan masih ditawarkan |

### 5.2 `produk_digital`

**Grain:** satu denominasi/produk yang dapat dibeli. **Tujuan:** katalog dan harga jual terkini.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_layanan_digital` | UUID | Tidak | FK → `layanan_digital.id`; indeks FK |
| `kode_produk` | `VARCHAR(64)` | Tidak | UNIQUE |
| `jenis_produk` | `VARCHAR(24)` | Tidak | CHECK domain `topup`, `voucher`; Scope A memakai `topup` |
| `nama_tampilan` | `VARCHAR(160)` | Tidak | Snapshot katalog saat ini; order menyimpan nama saat checkout |
| `harga_jual_saat_ini` | MONEY | Tidak | CHECK `>= 0`; dalam IDR pada baseline Scope A |
| `status_aktif` | boolean mapping | Tidak | CHECK nilai 0/1 di MySQL |

### 5.3 `detail_produk_isi_ulang`

**Grain:** satu detail top-up untuk satu produk. **Tujuan:** atribut produk khusus top-up.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_produk_digital` | UUID | Tidak | FK → `produk_digital.id`; UNIQUE untuk 0..1 detail per produk |
| `nilai_denominasi` | `VARCHAR(64)` usulan | Tidak | Simpan label sintetis yang menyertakan unit, misalnya `660 UC`; bukan nilai untuk agregasi numerik lintas game |

### 5.4 `pelanggan`

**Grain:** satu customer sintetis stabil. **Tujuan:** memungkinkan analisis pembelian berulang; guest tidak memerlukan baris customer.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `kode_pelanggan` | `VARCHAR(64)` | Tidak | UNIQUE business key sintetis |
| `nama_pengguna` | `VARCHAR(64)` | Tidak | UNIQUE per sumber; lowercase ASCII `[a-z0-9_]`, panjang 3–64 |
| `nama_tampilan` | `VARCHAR(160)` | Tidak | Wajib terisi, nonunique; sintetis, tidak disalin ke analytics default |
| `alamat_email` | `VARCHAR(254)` | Tidak | Lowercase, UNIQUE per sumber; kontak sintetis, tidak disalin ke analytics default |
| `waktu_dibuat` | INSTANT_TS | Tidak | Waktu pembuatan customer sebagai instant UTC |

### 5.5 `pesanan`

**Grain:** satu checkout/transaksi. **Tujuan:** parent order yang ada sejak checkout, termasuk saat pembayaran belum selesai.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `kode_pesanan` | `VARCHAR(64)` | Tidak | UNIQUE business transaction identifier |
| `id_pelanggan` | UUID | Ya | FK → `pelanggan.id`; NULL untuk guest; indeks FK |
| `waktu_dibuat` | INSTANT_TS | Tidak | Waktu order dibuat sebagai instant UTC |
| `zona_asal` | `VARCHAR(64)` | Tidak | Nama zona waktu IANA asal simulasi; Scope A mencakup `Asia/Jakarta`, `Asia/Makassar`, `Asia/Jayapura` |
| `kode_mata_uang` | `CHAR(3)` | Tidak | ISO-style code; nilai Scope A `IDR` |
| `total_tagihan` | MONEY | Tidak | CHECK `>= 0`; snapshot total yang ditagihkan pada checkout |
| `email_kontak_saat_pesan` | `VARCHAR(254)` | Ya | Email sintetis untuk receipt; tidak dibawa ke analytics default |

Tidak ada `order_status` atau ringkasan payment/fulfillment pada OLTP baseline. Status ringkasan bisnis diturunkan di analytics. Konsistensi `total_tagihan` dengan item dicek dalam transaksi aplikasi dan direkonsiliasi; constraint row biasa tidak dapat menjumlahkan child rows.

### 5.6 `rincian_pesanan`

**Grain:** satu baris produk pada order. **Tujuan:** menyimpan snapshot harga/cost agar perubahan katalog tidak mengubah transaksi lama.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_pesanan` | UUID | Tidak | FK → `pesanan.id`; indeks FK |
| `id_produk_digital` | UUID | Tidak | FK → `produk_digital.id`; indeks FK |
| `nama_produk_saat_pesan` | `VARCHAR(160)` | Tidak | Nama saat checkout |
| `denominasi_saat_pesan` | `VARCHAR(64)` | Ya | Label/denominasi saat transaksi; format final mengikuti keputusan katalog |
| `harga_jual_satuan_saat_pesan` | MONEY | Tidak | CHECK `>= 0`; harga per unit dalam mata uang order |
| `biaya_satuan_saat_pesan` | MONEY | Tidak | CHECK `>= 0`; cost sintetis per unit |
| `jumlah` | `INTEGER` | Tidak | CHECK `> 0` |

**Semantik baris yang diusulkan:** produk dan target pemenuhan yang sama digabung sebagai satu baris melalui `jumlah`; jika target akun berbeda, gunakan order item terpisah meski product sama. Karena target berada pada child table, jangan menambah unique `(id_pesanan, id_produk_digital)`. Harga line, diskon, pajak, dan rounding di luar perkalian harga × jumlah belum masuk requirement.

### 5.7 `metode_pembayaran`

**Grain:** satu metode pembayaran yang dapat dipilih. **Kelompok:** data referensi/master, bukan transaksi.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `kode_metode_pembayaran` | `VARCHAR(32)` | Tidak | UNIQUE; baseline `qris`, `e_wallet`, `bank_transfer` |
| `nama_tampilan` | `VARCHAR(80)` | Tidak | Label tampilan; sintetis |

### 5.8 `percobaan_pembayaran`

**Grain:** satu upaya pembayaran order. **Tujuan:** menyimpan riwayat retry tanpa menimpa upaya sebelumnya.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_pesanan` | UUID | Tidak | FK → `pesanan.id`; indeks FK |
| `nomor_percobaan` | `INTEGER` | Tidak | CHECK `> 0`; UNIQUE gabungan dengan `id_pesanan` |
| `id_metode_pembayaran` | UUID | Tidak | FK → `metode_pembayaran.id`; metode disimpan pada tabel referensi |
| `jumlah_pembayaran` | MONEY | Tidak | CHECK `> 0`; total penuh order dalam IDR pada Scope A |
| `status_pembayaran` | `VARCHAR(16)` | Tidak | CHECK `pending`, `succeeded`, `failed`, `unknown` |
| `kode_alasan_gagal` | `VARCHAR(64)` | Ya | Kode terkontrol; detail reason catalog belum ditetapkan |
| `waktu_dibuat` | INSTANT_TS | Tidak | Waktu attempt dibuat; instant UTC |
| `waktu_hasil_diketahui` | INSTANT_TS | Ya | NULL selama belum terminal; instant UTC |
| `referensi_penyedia` | `VARCHAR(128)` | Ya | Referensi sintetis; keunikan provider belum diasumsikan |
| `kunci_idempotensi` | UUID | Tidak | UNIQUE dalam tabel; dipakai ulang pada transport retry dari operasi logis yang sama |

Aturan status terhadap `waktu_hasil_diketahui` harus konsisten: status `pending`/`unknown` boleh belum memiliki waktu resolved; terminal `succeeded`/`failed` memerlukan waktu resolved. Penegakan lintas dua kolom dilakukan CHECK bila versi mendukung ekspresi yang dibutuhkan, selain validasi aplikasi.

### 5.9 `permintaan_pemenuhan`

**Grain:** satu permintaan pemenuhan untuk satu order item. **Tujuan:** batas idempotensi proses pemenuhan logis.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_rincian_pesanan` | UUID | Tidak | FK → `rincian_pesanan.id`; UNIQUE (maksimal satu request per item pada baseline) |
| `kunci_idempotensi` | UUID | Tidak | UNIQUE; stabil untuk request logis ini |
| `waktu_diminta` | INSTANT_TS | Tidak | Waktu diminta; instant UTC. Aplikasi memastikan pembayaran order berhasil lebih dahulu |

### 5.10 `percobaan_pemenuhan`

**Grain:** satu percobaan teknis untuk fulfillment request. **Tujuan:** hasil, durasi, dan bounded retry.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_permintaan_pemenuhan` | UUID | Tidak | FK → `permintaan_pemenuhan.id`; indeks FK |
| `nomor_percobaan` | `INTEGER` | Tidak | CHECK `> 0`; UNIQUE gabungan dengan `id_permintaan_pemenuhan` |
| `status_percobaan` | `VARCHAR(16)` | Tidak | CHECK `pending`, `succeeded`, `failed`, `unknown` |
| `waktu_dimulai` | INSTANT_TS | Tidak | Waktu attempt mulai; instant UTC |
| `waktu_selesai` | INSTANT_TS | Ya | NULL saat masih berjalan/hasil belum diketahui; instant UTC |
| `kode_alasan_gagal` | `VARCHAR(64)` | Ya | Kode alasan; katalog reason belum ditetapkan |

Batas maksimum tiga attempt adalah konfigurasi simulator, bukan CHECK permanen pada schema. Kegagalan sementara dapat dicoba ulang; timeout yang hasilnya ambigu perlu rekonsiliasi sebelum retry.

### 5.11 `tujuan_pemenuhan`

**Grain:** tujuan pemenuhan untuk satu item yang memerlukannya. **Tujuan:** memisahkan target tujuan dari pembayaran dan order.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_rincian_pesanan` | UUID | Tidak | FK → `rincian_pesanan.id`; UNIQUE (maksimal satu target per item) |
| `jenis_tujuan` | `VARCHAR(32)` | Tidak | Baseline `game_account`; tipe perluasan ditinjau per scope |

### 5.12 `detail_tujuan_isi_ulang`

**Grain:** satu set atribut target game untuk satu fulfillment target. **Tujuan:** menyimpan identifier akun sintetis sesuai game.

| Kolom | Tipe kedua sumber | Null | Key / aturan |
|---|---|---:|---|
| `id` | UUID | Tidak | PK |
| `id_tujuan_pemenuhan` | UUID | Tidak | FK → `tujuan_pemenuhan.id`; UNIQUE (maksimal satu detail top-up per target) |
| `id_pemain_game` | `VARCHAR(128)` kandidat | Ya | Nilai sintetis; boleh wajib hanya untuk game yang memerlukannya |
| `id_server_game` | `VARCHAR(128)` kandidat | Ya | Nilai sintetis; atribut conditional per game |
| `id_riot` | `VARCHAR(128)` kandidat | Ya | Nilai sintetis; atribut conditional per game |
| `tag_riot` | `VARCHAR(64)` kandidat | Ya | Nilai sintetis; atribut conditional per game |

Kolom target tidak menyimpan password, token, atau credential login. Daftar game dan aturan kolom wajib per game belum ditetapkan; batas karakter di atas masih usulan.

## 6. Constraint dan indeks

- PK UUID untuk 12 tabel; FK `ON DELETE RESTRICT` menjaga riwayat. Kode bisnis unik dalam masing-masing sumber.
- Unique gabungan membatasi nomor payment attempt per order dan fulfillment attempt per request. FK unik membatasi detail subtype, satu request/target per item, dan kunci idempotensi per operasi.
- CHECK membatasi uang non-negatif, jumlah/nomor attempt positif, domain status/jenis, flag MySQL 0/1, serta pasangan status dan timestamp terminal.
- Kesesuaian subtype, total order terhadap item, dan fulfillment sesudah pembayaran sukses diperiksa pada transaksi aplikasi dan quality checks; bukan CHECK lintas tabel.
- PK/UNIQUE membuat indeks; jangan gandakan. FK child MySQL memerlukan indeks dan dapat membuatnya otomatis; PostgreSQL tidak otomatis membuat indeks child. DDL menyediakan indeks FK yang belum tertutup indeks lain. Indeks performa tambahan memerlukan query dan bukti `EXPLAIN`, bukan ditambah karena kolom tersedia.

## 7. Bukti penerapan dan batas

| Pemeriksaan | MySQL 8.4.11 | PostgreSQL 18.6 |
|---|---|---|
| Tabel / PK / UNIQUE / FK / CHECK | 12 / 12 / 13 / 11 / 37 | 12 / 12 / 13 / 11 / 21 |
| Audit | 12 tabel memiliki waktu penciptaan; 7 mutable memiliki waktu pembaruan | Sama; migration aditif diterapkan ketika seluruh tabel masih kosong |
| Waktu | Sesi/global `+07:00`; `08:00 UTC` tampil `15:00 WIB`; transaksi uji rollback | Sesi `Asia/Jakarta`; round-trip WIB/WITA/WIT mempertahankan instant |
| Akhir uji penerapan | Stop normal; volume dipertahankan | Stop normal; volume dipertahankan |

Angka di atas adalah bukti checkpoint penerapan, bukan pemeriksaan runtime terbaru. CDC/snapshot/restart tercatat di [Tahap 13](../../technical/17-scope-a-cdc-local-setup.md); status lintas tahap mengikuti [rencana teknis](../../technical/11-technical-stage-plan.md).

### Verifikasi revisi pelanggan — 19 Oktober 2026

MySQL 8.4.11 lalu PostgreSQL 18.6 diterapkan secara berurutan. Masing-masing memiliki dua profil lengkap dan lima constraint baru; 12 probe UPDATE tidak valid ditolak, sementara INSERT profil valid dengan nama tampilan sama berhasil lalu di-rollback. Seluruh hitungan 12 tabel, UUID/kode/waktu penciptaan pelanggan, serta FK pelanggan pada pesanan tetap; nol orphan dan tidak ada data uji tersisa. Backup dan checksum SHA diverifikasi pada folder lokal `.secrets/customer-migration-2026-10-19`; jangan menampilkan isinya.

Kedua OLTP sudah aktif pada pemeriksaan Docker yang berhasil dan dibiarkan sehat/aktif; Kafka, Connect, dan Airflow tetap berhenti. MySQL sempat dibuat ulang melalui Compose dengan volume/data dipertahankan; tidak ada migrasi ke instance lain. CDC/schema evolution dan alur end-to-end sesudah perubahan belum diuji pada checkpoint ini.

**TERBUKA:** katalog game/aturan target wajib, taxonomy alasan gagal, retensi operasional, dan cakupan uniqueness referensi provider belum dikunci. Kontrak profil pelanggan sudah diterapkan; CDC perubahan profil diuji pada Tahap 18.

## 8. Profil pelanggan

### Kontrak signup sintetis

| Field | Aturan |
|---|---|
| `id` | UUID PK; pesanan berelasi lewat ID ini. |
| `kode_pelanggan` | Kode bisnis unik, terpisah dari username. |
| `nama_pengguna` | Wajib unik per database sumber; lowercase ASCII, 3–64 karakter `[a-z0-9_]`. |
| `nama_tampilan` | Wajib nonblank, boleh sama dengan pelanggan lain, dan tidak dipakai sebagai label skenario. |
| `alamat_email` | Wajib lowercase dan unik per sumber; variasi huruf besar/kecil dianggap email yang sama. Tidak ada normalisasi provider `+`/`.`. |
| Audit | `waktu_dibuat`/`waktu_diperbarui`; MySQL menyimpan UTC eksplisit, PostgreSQL menyimpan instant. |

Nama dan email adalah data sintetis dan tidak dibawa ke Gold secara default. Generator membentuk nama manusia dari kombinasi komponen nama, bukan daftar dua profil tetap atau label teknis berisi UUID. Nama tampilan boleh sama; username berupa nama lowercase dengan underscore dan enam angka pembeda. Sebelum signup, generator memeriksa username dan email pada sumber, mencoba kandidat berikutnya bila bentrok (maksimal 1.000 kandidat); constraint database tetap menjaga keunikan. UUID pelanggan tetap deterministik dan pembelian ulang memakai akun tersimpan. Email menggunakan domain `.invalid`, bukan alamat pelanggan sungguhan. Guest checkout tetap didukung. Password, OTP, login, verifikasi email, nomor telepon, dan alamat tidak termasuk simulasi ini. Pola publik e-commerce membedakan nama tampilan, username, dan email; struktur produk lain hanya pembanding, bukan klaim tentang sistem VocaGame. Lihat [riset domain](../../non-technical/08-vocagame-public-domain-research.md), [WooCommerce Customer API](https://developer.woocommerce.com/docs/apis/rest-api/v3/customers/), dan [Shopify Customer](https://shopify.dev/docs/api/admin-graphql/latest/objects/Customer).

Generator menggunakan profil fiktif alami dan deterministik, berbeda per sumber; pengulangan pembelian ditentukan oleh relasi transaksi, bukan nama. Fixture pada database lama diperbarui dengan migrasi [MySQL 004](ddl/migrations/004_mysql_synthetic_customer_profiles.sql) dan [PostgreSQL 004](ddl/migrations/004_postgresql_synthetic_customer_profiles.sql). Kontrak schema signup untuk database lama ada pada [MySQL 003](ddl/migrations/003_mysql_customer_signup.sql) dan [PostgreSQL 003](ddl/migrations/003_postgresql_customer_signup.sql). DDL baru tersedia di [MySQL](ddl/mysql.sql) dan [PostgreSQL](ddl/postgresql.sql); jangan menjalankan ulang `CREATE TABLE` pada database berisi data.

Verifikasi checkpoint: dua profil lengkap per sumber; constraint menolak NULL/kosong, username tidak valid/duplikat, dan email uppercase/duplikat; signup valid dengan nama tampilan yang sama berhasil lalu di-rollback. Profil fixture diperbarui tanpa mengubah ID, kode, waktu pembuatan, pesanan, atau relasi; orphan pesanan 0. Pemeriksaan CDC dan nama tampilan tercatat di [Tahap 18](../../technical/22-scope-a-end-to-end.md). Pemeriksaan lokal dapat dijalankan dengan `python scripts/verify_customer_signup.py --source mysql` atau `--source postgres`.

## 9. KPI dan kebutuhan analitik

Semua metrik mempertahankan `sistem_sumber`; transaksi MySQL dan PostgreSQL adalah aliran independen dan tidak dijumlahkan sebagai total bisnis kanonis. Laporan kalender memakai WIB (`Asia/Jakarta`), sedangkan `zona_asal` dipakai sebagai dimensi wilayah. Hitung fakta pada grain asalnya untuk menghindari penggandaan saat join.

| KPI | Definisi / status | Pertanyaan atau batas |
|---|---|---|
| 01 — Order/nilai berbayar | Order dihitung distinct bila punya payment sukses; nilai order memakai `total_tagihan`. Nilai per produk dari harga item × jumlah masih kandidat. | Perlu rekonsiliasi total order vs item; aturan diskon/adjustment dan arti “penjualan berhasil” (dibayar atau terpenuhi) masih perlu keputusan. |
| 02 — Pembayaran | Rasio sukses/gagal attempt memakai attempt terminal; konversi order memakai order distinct. | `pending`/`unknown` dipisah. Rumus tingkat retry (order dengan 2+ attempt) masih kandidat. |
| 03 — Pemenuhan | Request item sukses bila ada attempt sukses; gagal akhir bila tidak ada sukses dan attempt terakhir gagal. | Pending/unknown belum selesai. Periode hasil akhir terbuka; median/persentil durasi adalah kandidat pelengkap rata-rata. |
| 04 — Nilai rata-rata order | `sum(total_tagihan order berbayar) ÷ count(distinct order berbayar)` pada populasi/periode yang sama. | Satu order dihitung sekali; hanya IDR dan sumber terpilih. Perlakuan partial fulfillment dan adjustment ke depan masih terbuka. |
| 05 — Produk/denominasi | Ukuran yang disetujui: jumlah unit `sum(jumlah)` dan nilai `sum(harga satuan × jumlah)` untuk item order berbayar. | Arti ranking “terlaris” masih perlu dipilih; rekomendasi adalah ranking jumlah dan nilai terpisah. |
| 06 — Pembelian ulang | Pelanggan teridentifikasi yang melakukan order berbayar distinct lagi dalam 30×24 jam sejak pembayaran pertama. | Dikelompokkan menurut bulan pembelian pertama WIB; hanya bulan dengan masa pengamatan 30 hari lengkap masuk denominator; guest dikecualikan. |
| 07 — Estimasi laba kotor | Ditunda; tidak dihitung atau ditampilkan pada Scope A. | Snapshot cost bukan persetujuan mengaktifkan KPI. |

Contoh rekonsiliasi: order Rp20.000 dengan dua item Rp12.000 dan Rp8.000 dihitung sebagai satu order/Rp20.000; nilai item tetap dibagi per produk. Payment retry dihitung per attempt untuk rasio attempt, tetapi order hanya sekali untuk konversi. Gap/kandidat di atas tidak berubah menjadi keputusan implementasi. Implementasi ada di [model dbt](../../technical/19-dbt-models-scope-a.md) dan [dashboard Metabase](../../technical/21-metabase-scope-a.md).

## 10. Generator transaksi sintetis

**Mode kontinu dan pelanggan dinamis diterapkan.** Interval awal 60 detik dapat diperlambat; Ctrl+C menghentikan generator setelah operasi database berjalan selesai. Jalankan ulang run ID yang sama untuk melanjutkan tanpa menggandakan pesanan yang sudah commit. Verifikasi generator lokal dan OLTP/CDC tercatat pada [catatan E2E](../../technical/22-scope-a-end-to-end.md). Kelulusan generator tidak otomatis membuktikan kapasitas seluruh stack menyala bersamaan.

Implementasi: [`scripts/generate_scope_a.py`](../../../scripts/generate_scope_a.py). Generator memiliki mode kontinu dan batch terbatas untuk pengujian; `both` memajukan dua stream independen per putaran, bukan satu transaksi terdistribusi. Data bukan distribusi atau transaksi VocaGame.

| Parameter | Fungsi |
|---|---|
| `--source` | Memilih `mysql`, `postgres`, atau `both` (dua stream independen). |
| `--run-id` | ID stabil untuk UUID deterministik dan pemulihan tanpa duplikasi. |
| `--orders` | Target nomor pesanan 1 sampai N per sumber, bukan N pesanan tambahan saat melanjutkan run ID yang sama. |
| `--continuous` | Terus membuat pesanan hingga dihentikan; tidak digabung dengan `--orders`. |
| `--interval-seconds` | Jeda setelah putaran pesanan kedua sumber; default 60 detik, ditambah waktu pemrosesan. Nilai 0 hanya untuk batch terbatas; bukan target freshness. |
| `--event-step-seconds` | Jarak waktu sintetis perubahan lifecycle; bukan SLA. |
| `--dry-run` | Menghitung skenario tanpa koneksi atau penulisan database. |
| `--refresh-analytics` | Untuk mode kontinu: membuka jadwal DAG yang sudah ada dan menjedanya kembali saat generator selesai/error/Ctrl+C. Airflow harus sudah siap; task aktif dapat selesai, tetapi task berikutnya menunggu sampai DAG dibuka lagi. |

Siklus empat order mencakup happy path multi-item, retry pembayaran, retry pemenuhan, dan gagal terminal. Jenis pembelian per siklus: (1) pembelian pertama pelanggan baru, (2) guest, (3) pembelian ulang pelanggan pada order pertama siklus yang sama, (4) pembelian pertama pelanggan baru lain. Siklus selanjutnya membuat identitas baru lagi; tidak ada batas dua pelanggan atau daftar profil pelanggan tetap. Ini pola cakupan uji, bukan asumsi persentase perilaku bisnis. UUID, kode, username dan email sintetis diturunkan dari sumber/run ID/urutan pelanggan; username dan email lowercase tetap unik per sumber. Profil baru dan pesanan pertama commit dalam transaksi yang sama. Pembelian ulang membaca ID pelanggan dari pesanan pertama yang tersimpan, termasuk ketika melanjutkan batch lama.

Satu order beserta anaknya commit atomik; retry batch memakai `run-id` yang sama. Empat order per sumber menghasilkan 4 order, 5 item, 5 payment attempts, 5 permintaan pemenuhan, 6 fulfillment attempts, dan 5 target top-up, ditambah 2 pelanggan baru. Katalog produk/layanan dan tiga metode pembayaran tetap fixture terbatas. Distribusi zona Jakarta/Makassar/Jayapura adalah cakupan uji, bukan pangsa bisnis. Pelanggan dan histori lama tidak diubah atau dihapus.

Menyalakan simulasi beserta refresh Gold: `python scripts/generate_scope_a.py --source both --run-id simulasi-a-01 --continuous --interval-seconds 60 --event-step-seconds 1 --refresh-analytics`. `python` menjalankan script; `--source both` memilih dua OLTP; `--run-id` menetapkan identitas untuk pemulihan; `--continuous` menghapus batas jumlah order; `--interval-seconds 60` menetapkan jeda putaran; `--event-step-seconds 1` mengatur jarak timestamp sintetis antarperistiwa, bukan waktu tunggu; `--refresh-analytics` mengontrol jadwal Airflow. Dampaknya adalah penulisan transaksi sintetis dan refresh Gold berkala sampai Ctrl+C; ulangi command yang sama untuk melanjutkan, atau ubah interval menjadi 120 untuk jeda dua menit. Interval generator dan interval refresh Airflow adalah dua pengaturan terpisah. `--dry-run` boleh ditambahkan untuk preview satu siklus tanpa koneksi/tulis database atau perubahan jadwal.

Generator berjalan di terminal AG atau terminal lokal selama proses hidup; bukan service latar belakang yang tetap hidup setelah terminal ditutup. Tidak membutuhkan venv/dependency tambahan. Ia tidak menyalakan service Docker; CDC otomatis memerlukan service/connector aktif. Dengan `--refresh-analytics`, Airflow harus sudah siap dan generator mengontrol jadwal DAG; tanpa opsi itu, jadwal dikelola terpisah di UI Airflow. Jika koneksi database gagal, generator keluar dengan error dan mencoba menjeda jadwal yang dibukanya; gunakan run ID yang sama setelah sumber pulih. Pakai Ctrl+C untuk mematikan dengan rapi: force kill/penutupan paksa terminal tidak menjamin cleanup, sehingga status DAG harus diperiksa di UI bila itu terjadi. Jangan memulai dua pengendali `--refresh-analytics` sekaligus, walaupun run ID berbeda, karena keduanya mengontrol DAG yang sama. Jangan memulai dua proses dengan run ID yang sama sekaligus; constraint database mencegah duplikasi, tetapi proses yang bertabrakan akan gagal.

Gold mengikuti snapshot run dbt, bukan setiap commit OLTP secara langsung. Jika generator dihentikan sebelum jadwal berikutnya, transaksi yang sudah tersimpan di OLTP/Bronze sesudah cutoff run terakhir baru masuk Gold pada refresh berikutnya; mematikan pengendali tidak memaksa build tambahan. Satu transaksi terakhir tertinggal saat uji stop, lalu snapshot validasi akhir dijalankan terpisah untuk rekonsiliasi. Ini tidak mengubah formula atau jendela pengamatan metrik.

Pemeriksaan tanpa tulis: `python scripts/generate_scope_a.py --source both --run-id cek-awal --orders 4 --interval-seconds 0 --event-step-seconds 1 --dry-run`. Batch contoh: `python scripts/generate_scope_a.py --source both --run-id demo-001 --orders 4 --interval-seconds 0 --event-step-seconds 1`. Tahap 10 lulus; rerun `demo-001` melewati empat order per sumber tanpa duplikasi. Generator tidak menyalakan service dan saat ini memakai akun admin lokal melalui container; penggunaan nonlokal memerlukan akun aplikasi least-privilege.

## 11. Dasar bukti

Halaman publik VocaGame mendukung katalog/denominasi dan input akun per game, tetapi tidak membuka schema internal atau membuktikan cart multi-item. Pola order + line item dan pembayaran dibandingkan dengan [Shopify Order](https://shopify.dev/docs/api/admin-graphql/latest/objects/Order), [LineItem](https://shopify.dev/docs/api/admin-graphql/latest/objects/LineItem), [OrderTransaction](https://shopify.dev/docs/api/admin-graphql/latest/objects/OrderTransaction), dan [Stripe PaymentIntent](https://docs.stripe.com/api/payment_intents). Pemisahan request/retry merujuk [idempotensi Stripe](https://docs.stripe.com/api/idempotent_requests). Ini mendukung konsep API, bukan membuktikan tabel internal pihak lain. Sumber analog publik dan keterbatasannya disimpan di [riset domain](../../non-technical/08-vocagame-public-domain-research.md).

Representasi fisik merujuk [tipe MySQL 8.4](https://dev.mysql.com/doc/refman/8.4/en/data-types.html), [CHECK MySQL](https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html), [FK MySQL](https://dev.mysql.com/doc/refman/8.4/en/create-table-foreign-keys.html), [UUID PostgreSQL](https://www.postgresql.org/docs/18/datatype-uuid.html), [numeric PostgreSQL](https://www.postgresql.org/docs/18/datatype-numeric.html), [waktu PostgreSQL](https://www.postgresql.org/docs/18/datatype-datetime.html), dan [constraint PostgreSQL](https://www.postgresql.org/docs/18/ddl-constraints.html). Semantik CDC tipe waktu harus dicocokkan dengan connector yang digunakan; bukti lokal ada di dokumen Tahap 13.

**Sinkronisasi C, 27 Oktober — D-C10:** artefak DDL perluasan C menambah `permintaan_pemenuhan.waktu_gagal_final` nullable sebagai bukti penutupan gagal, tanpa mengubah data/setup baseline A. Field belum diterapkan dan tidak boleh diturunkan dari jumlah attempt historis. Seluruh jalur writer/retry saat integrasi harus memeriksa penutupan yang sama. Tidak mengubah KPI atau penerimaan runtime A.
