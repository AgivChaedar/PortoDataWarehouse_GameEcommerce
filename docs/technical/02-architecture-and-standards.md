# Arsitektur Teknis Scope A — Top-up Game

**Jenis dokumen:** rancangan teknis lintas komponen.  
**Batas:** dokumen ini menjelaskan rancangan lintas komponen. POC Bronze Tahap 14 awalnya memakai envelope JSON dan metadata transport; implementasi source-aligned berikutnya dicatat di [catatan E2E](22-scope-a-end-to-end.md). Desain ini tidak mengklaim exactly-once end-to-end atau durability power-loss. Tombstone null dikecualikan sebagai marker transport dan dihitung dalam rekonsiliasi, sementara event `op=d` dipertahankan. Keputusan arsitektur rinci ada pada [ADR](adr/ADR-001-bronze-source-shaped-cdc-history.md) dan [catatan POC](18-clickhouse-ingestion-scope-a-poc.md). Prosedur serta status tahap dikelola di [rencana teknis](11-technical-stage-plan.md).
**Prasyarat:** [Tahap 5 lulus](10-candidate-clickhouse-analytics-design.md), [ADR-001 Bronze](adr/ADR-001-bronze-source-shaped-cdc-history.md), [ERD Scope A](../scopes/scope-a-topup-game/README.md), dan [KPI Scope A](../scopes/scope-a-topup-game/README.md#9-kpi-dan-kebutuhan-analitik).

## Keputusan tahap sebelumnya

- Seluruh data portofolio sintetis dan lokal.
- MySQL dan PostgreSQL adalah dua sumber transaksi independen dengan kontrak bisnis yang dirancang setara.
- Bronze menyimpan histori CDC source-aligned per entitas logis; bila schema dan semantik setara, satu tabel Bronze memakai `sistem_sumber`. Engine yang disetujui: `MergeTree`.
- Silver melakukan validasi/konformasi per konteks dan grain. Gold adalah serving layer denormalisasi per KPI/grain, tanpa star schema atau flat table universal.
- Runtime teknis dan kalender analitik memakai WIB (`Asia/Jakarta`), sambil mempertahankan instant transaksi dan `zona_asal`.
- ETL-sevima adalah referensi pola; batch pull `ENGINE = PostgreSQL(...)` tidak menggantikan CDC.

## Arsitektur aliran yang diusulkan

```mermaid
flowchart LR
  M[(MySQL OLTP)] -->|binlog| DM[Debezium MySQL]
  P[(PostgreSQL OLTP)] -->|WAL logical replication| DP[Debezium PostgreSQL]
  DM --> KC[Kafka Connect]
  DP --> KC
  KC -->|event CDC per tabel/sumber| K[(Kafka topics)]
  K -->|Kafka Engine + materialized view| B[(ClickHouse bronze)]
  B -->|dbt: validasi/konformasi| S[(ClickHouse silver)]
  S -->|dbt: serving per KPI/grain| G[(ClickHouse gold)]
  AF[Airflow: pekerjaan bounded] -.->|dbt, tes, rekonsiliasi, backfill| S
  AF -.-> G
  G --> MB[Metabase read-only]
```

Debezium membaca log transaksi sumber; Kafka menjadi buffer/replay antara OLTP dan ClickHouse. CDC kontinu tidak dijalankan oleh Airflow. Airflow mengorkestrasi pekerjaan bounded: model dbt, kualitas, rekonsiliasi, backfill dan maintenance. Metabase hanya membaca Gold. Debezium MySQL menggunakan binlog; PostgreSQL menggunakan logical decoding/WAL. Snapshot awal membentuk baseline keadaan saat snapshot, **bukan** histori transaksi sebelum snapshot. Generator Scope A perlu menghasilkan perubahan yang hendak dianalisis setelah CDC aktif, kecuali fixture historis memang disiapkan.

## Kafka → Bronze: evaluasi dan rekomendasi

| Pilihan | Kesesuaian | Biaya/risiko | Penilaian |
|---|---|---|---|
| Kafka Engine + materialized view ClickHouse | Consumer native tanpa service tambahan; membaca topic pasangan sumber untuk entitas setara, memakai metadata topic untuk `sistem_sumber`, menyimpan envelope JSON, dan menulis ke Bronze `MergeTree`. | DDL konsumen/view perlu dirawat; retry, lag, dan durability tetap perlu pemantauan. Tahap 14 membuktikan local route/replay; null tombstone tidak menjadi baris landing, sedangkan event bisnis `op=d` tersimpan. | **POC lokal Scope A diterima pengguna.** Kebijakan tombstone disetujui. Tidak ada klaim exactly-once end-to-end atau power-loss safety; retensi dan pemantauan operasional diselesaikan di tahap terkait. |
| ClickHouse Kafka Connect Sink resmi | Berjalan dalam Kafka Connect yang sama; opsi retry, DLQ, metrik, dan `exactlyOnce` tersedia. | Docs menyatakan tiap topic butuh target table ClickHouse yang sesuai nama topic. Routing dua topic sumber ke satu tabel dan pemeliharaan envelope Debezium perlu dibuktikan; exactly-once sink bukan exactly-once dari OLTP sampai dashboard. | **Alternatif** bila POC membuktikan routing serta penyimpanan event penuh tanpa kehilangan informasi. |

ClickHouse merekomendasikan Kafka Engine sebagai stream dengan materialized view untuk menyimpan/mentransformasikan batch masuk. Dokumentasinya juga mencatat risiko kehilangan data saat offset dikomit sebelum part durable dan menyebut `fsync_after_insert`/`fsync_part_directory` untuk seluruh target `MergeTree` sebagai mitigasi. Dampak I/O perlu diukur di laptop. [Kafka Engine + MV](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka), [Kafka Connect Sink resmi](https://clickhouse.com/docs/integrations/data-ingestion/kafka/kafka-clickhouse-connect-sink).

**Representasi Bronze yang disetujui (belum seluruhnya fisik di POC):** kolom domain yang mengikuti tabel sumber, `sistem_sumber`, operasi/metadata posisi CDC, waktu event sumber, waktu ingest, penanda snapshot, dan payload envelope CDC lengkap dalam kolom JSON/String. Kolom `before`/`after`, waktu, decimal, dan key final ditetapkan setelah event Debezium aktual dari kedua sumber diperiksa. Delete harus mempertahankan pre-image yang tersedia; tombstone null bukan perubahan bisnis tambahan. Mapping envelope ke kolom source-aligned merupakan landing/transport, bukan transformasi bisnis; validasi, masking, pemetaan semantik, dan model analitik tetap di Silver.

**Contoh objek teknis dalam database ClickHouse `bronze`:**

| Nama contoh | Jenis objek | Fungsi | Menyimpan histori CDC permanen? |
|---|---|---|---|
| `bronze.antrean_pesanan` | Tabel dengan `ENGINE = Kafka` | Membaca topic Kafka untuk event pesanan. Pesan tetap berada di Kafka sampai kebijakan retention Kafka menghapusnya. | Tidak. Ini consumer/stream. |
| `bronze.alirkan_pesanan` | Definisi `MATERIALIZED VIEW` | Otomatis mengambil batch event dari antrean, lalu menulisnya ke target. Definisi view disimpan sebagai metadata di ClickHouse. | Tidak, jika dibuat dengan target `TO bronze.pesanan`; hasil langsung ditulis ke target. |
| `bronze.pesanan` | Tabel penyimpanan `MergeTree` | Menerima tiap event sebagai baris histori append-only. | Ya. Inilah tabel Bronze pesanan yang menyimpan histori. |

Nama tersebut ilustrasi. Jika diperlukan pola yang sama untuk entitas lain, tabel antrean dan definisi view juga dapat dibuat untuk entitas itu; jumlah objek bantu bukan jumlah tabel histori Bronze.

Event yang gagal diparse tidak boleh di-skip diam-diam: simpan/quarantine dengan identitas sumber dan alasan, lalu tandai rekonsiliasi/kualitas gagal. Penyimpanan payload mentah membuat event dapat diperiksa dan membantu menghadapi perubahan schema.

## Topik, key, schema, dan retensi

| Area | Rancangan awal | Masih harus dibuktikan |
|---|---|---|
| Topic | Pisahkan topic per source/table; gabungkan ke tabel Bronze hanya bila kontrak entitas setara. | Nama stabil, benturan nama, jumlah partisi, dan mapping source identity. |
| Key/urutan | Primary key UUID menjadi message key; identitas row analitik `(sistem_sumber, id)`. | Event satu row harus terus masuk ke partisi yang sama; uji urutan update/delete/tombstone dan jangan klaim urutan global lintas sumber. |
| Schema | Usulan awal: JSON Debezium dengan envelope/schema tersedia; tidak menambah Schema Registry untuk demo awal. | Uji kompatibilitas saat add/change kolom. Jika self-contained schema dan consumer tidak cukup menjaga evolusi, evaluasi registry sebelum setup. |
| Kafka retention | Buffer untuk outage/replay yang direncanakan, bukan arsip CDC permanen. | Durasi/ukuran belum dipilih karena volume dan disk belum diukur. |
| Bronze retention | Histori analytics kanonis. | Durasi/TTL setelah pengukuran pertumbuhan data sintetis dan ruang disk lokal. |
| Snapshot/schema evolution | Snapshot menjadi baseline; perubahan schema dikoordinasi dengan consumer dan kontrak. | Prosedur invalid event, recovery snapshot, replay/offset, dan schema evolution. |

Debezium mencatat operasi, key, metadata sumber, dan delete/tombstone; detail `before` bergantung sumber/configuration. PostgreSQL `REPLICA IDENTITY` dapat memengaruhi pre-image. Karena itu contoh event kedua connector harus dibandingkan, tidak diseragamkan berdasarkan asumsi. [Debezium MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html), [Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html).

## Evaluasi adaptasi ETL-sevima

| Komponen/pola | Keputusan rancangan | Batas adaptasi |
|---|---|---|
| Airflow, dbt, quality gates, run bookkeeping, runbook, konfigurasi/secret hygiene | **Adaptasi** pola dari ETL-sevima. | DAG, helper, koneksi, dan SQL domain Siakad tidak disalin. Quality parity batch diubah menjadi rekonsiliasi per source/watermark/grain. |
| Airflow | **Adopsi** hanya untuk bounded work: dbt build/test, rekonsiliasi, backfill, maintenance. | Bukan consumer CDC. Jadwal tidak dianggap memenuhi freshness 60 detik sebelum benchmark. |
| dbt | **Adopsi** untuk Silver/Gold, dokumentasi dan tes. | Ubah layer staging/dwh/mart menjadi Bronze/Silver/Gold; tidak membawa star schema. Adapter, incremental strategy, delete/update semantics perlu dicocokkan dengan ClickHouse OSS. |
| Compose ETL-sevima | **Referensi, jangan salin.** | Compose asal mengelola Airflow/metadata Postgres dan ClickHouse eksternal; tidak menyediakan stack lokal MySQL+Kafka+Debezium+ClickHouse. |
| `ENGINE = PostgreSQL(...)` + reload partisi | **Tinggalkan untuk jalur utama.** | Batch extraction bukan CDC dan tidak memenuhi histori/replay. Snapshot/bootstrap hanya dipertimbangkan bila ada kebutuhan khusus. |
| Metabase | **Adopsi** sebagai BI read-only ke Gold. | Tidak diberi akses ke Bronze atau kontak sintetis. |
| Struktur folder ETL-sevima | **Adaptasi pola, bukan copy-paste.** | README-nya sendiri mengingatkan peta folder tidak seluruhnya sesuai checkout; gunakan file/config aktif. Repo dibaca read-only: README, Compose, DAGs, dbt models/macros. Tidak ada file/secret disalin. |

## Versi, operasi, dan batas freshness

Broker Kafka lokal dipin ke `apache/kafka:4.1.2` pada Tahap 11 melalui ADR-003. Tahap 12 menetapkan image `quay.io/debezium/connect:3.4.3.Final` melalui ADR-004. Rilis Debezium tersebut dibangun dan diuji dengan Kafka 4.1.1; smoke test lokal bersama broker 4.1.2 lulus. Ini membuktikan readiness lingkungan lokal, bukan dukungan produksi umum. Komponen ClickHouse, dbt, Airflow, dan Metabase kemudian dipin serta diuji pada Tahap 14–17; versi aktual dan batas bukti berada di dokumen tiap tahap dan Compose. Perubahan versi memerlukan pemeriksaan kompatibilitas ulang.

Pantau connector/task state, consumer lag per topic/partition, event/insert rate, error/retry/quarantine, watermark tiap layer, freshness akhir, dan hasil rekonsiliasi. Timestamp bisnis, Debezium source time, Kafka time, ingest, dan transform tetap dibedakan; semua operasi teknis memakai WIB dan latency membandingkan instant.

Target freshness 60 detik configurable adalah target simulasi, belum jaminan. CDC→Bronze berjalan kontinu. Waktu refresh dbt/Gold perlu diukur end-to-end; bila Airflow tidak memenuhi target, ubah mekanisme refresh setelah bukti, tanpa memindahkan CDC ke Airflow.

## Keputusan rancangan Tahap 6

| ID | Keputusan rancangan | Dampak |
|---|---|---|
| T6-01 | **Arah disetujui untuk POC:** Kafka Engine + materialized view sebagai jalur Kafka→Bronze; simpan envelope lengkap dan kolom source-aligned. POC durability/replay wajib sebelum implementasi. | Menentukan consumer native; jika POC gagal, evaluasi Kafka Connect Sink. Tidak mengizinkan DDL/service pada tahap desain. |
| T6-02 | Topic dipisah per sumber dan tabel; UUID sebagai message key; satu partisi awal per topic untuk demo lokal; `sistem_sumber` dipetakan saat landing. | Menjaga batas source dan urutan sederhana; tambah partisi hanya setelah workload/order key dievaluasi ulang. |
| T6-03 | Tidak memakai Schema Registry pada baseline awal; gunakan JSON Debezium dengan schema/envelope dan uji evolution. Evaluasi registry jika compatibility enforcement dibutuhkan. | Mengurangi satu service; schema changes tetap diuji, tidak diasumsikan aman otomatis. |
| T6-04 | CDC kontinu tetap di Debezium/Kafka. Airflow menjalankan bounded jobs; parameter refresh analytics baseline 60 detik dengan satu run aktif dan tanpa catchup, lalu ukur end-to-end. | Menjaga pemisahan CDC/orchestration; 60 detik tetap target simulasi, bukan SLA. |
| T6-05 | Retensi topic CDC dan TTL Bronze tidak dipilih sebelum volume/resource diukur. Broker lokal Kafka 4.1.2 kemudian dipin khusus pada Tahap 11 melalui ADR-003; retensi 1 jam/1 MiB hanya untuk topic readiness. | Nilai readiness tidak menjadi kebijakan retensi CDC atau arsip Bronze. |

**Gerbang Tahap 6: LULUS — rancangan ditetapkan dan pengguna mengarahkan untuk lanjut.** Setup dan uji broker ada di checkpoint Tahap 11 yang terpisah; langkah itu tidak menjalankan connector atau pipeline CDC.

---

# Standar Penamaan Data

**Status:** Kebutuhan bahasa Indonesia disetujui pengguna; aturan teknis dan pemetaan nama Scope A disiapkan sebagai rancangan untuk review.  
**Cakupan:** nama tabel dan kolom yang dikelola proyek pada OLTP dan model analitik.  
**Acuan:** [batas proyek](07-project-boundaries-and-gates.md), [ERD Scope A](../scopes/scope-a-topup-game/README.md), dan [schema fisik Scope A](../scopes/scope-a-topup-game/README.md).

## Aturan

1. Gunakan kata Bahasa Indonesia yang umum dan mudah dipahami. Hindari singkatan yang tidak jelas; istilah domain yang lazim seperti `voucher`, `email`, dan `topup` boleh dipakai bila lebih mudah dipahami daripada terjemahan yang kaku.
2. Gunakan `snake_case` huruf kecil, tanpa spasi, tanda baca, atau aksen. Nama tetap ASCII agar bisa ditulis tanpa kutip, konsisten pada Windows/Linux, dan mudah dipakai lintas driver/tool.
3. Pilih nama tabel singkat yang menjelaskan satu jenis entitas. Gunakan bentuk tunggal/label entitas yang konsisten, misalnya `pelanggan`, `pesanan`, `rincian_pesanan`.
4. Setiap tabel menggunakan `id` sebagai primary key. Foreign key memakai `id_<nama_tabel_induk>`; contoh `pesanan.id_pelanggan` menunjuk `pelanggan.id`. ID eksternal yang bukan relasi juga memakai awalan `id_` jika memang merupakan identifier, seperti `id_pemain_game`.
5. Business key memakai awalan `kode_` dan tidak menggantikan `id`, misalnya `kode_pelanggan` dan `kode_pesanan`.
6. Gunakan pola kolom konsisten: `waktu_...` untuk timestamp, `jumlah_...` untuk nilai kuantitas/nominal sesuai makna, `status_...` untuk state, `kode_...` untuk kode, `nama_...` untuk label, dan akhiran `..._saat_pesan` untuk snapshot yang dibekukan saat checkout. Setiap tabel memiliki `waktu_dibuat` (atau timestamp kejadian yang memang sekaligus menandai penciptaan row); `waktu_diperbarui` hanya dipakai pada row yang memang dapat berubah.
7. Pertahankan nilai kode/status wire-level yang telah ditetapkan (misalnya `pending`, `succeeded`, `failed`, `unknown`, serta kode pembayaran) sampai ada keputusan terpisah untuk menerjemahkannya. Nama kolom Indonesia tidak mengharuskan nilai protokol/kode ikut diterjemahkan.
8. Batasi nama identifier paling panjang 63 byte agar berada di bawah batas PostgreSQL 18; MySQL 8.4 mengizinkan 64 karakter. Nama saat ini menggunakan karakter ASCII sehingga jumlah byte sama dengan jumlah karakter. Gunakan huruf kecil konsisten; dokumentasi MySQL merekomendasikan nama tabel/database lowercase untuk portabilitas lintas platform.
9. Nama field milik envelope Debezium/Kafka atau metadata vendor yang tidak dibuat proyek mengikuti kontrak upstream pada raw layer. Saat dinormalisasi ke model yang dikelola proyek, gunakan standar Indonesia ini.

PostgreSQL melipat identifier tanpa kutip menjadi huruf kecil dan membatasi panjang default ke 63 byte; dokumentasinya menyarankan penggunaan identifier quoted secara konsisten atau tanpa kutip sama sekali. MySQL menjelaskan perbedaan sensitivitas huruf pada nama tabel antar-OS dan merekomendasikan lowercase untuk portabilitas. Sumber: [PostgreSQL 18 lexical structure](https://www.postgresql.org/docs/18/sql-syntax-lexical.html), [MySQL 8.4 identifier case sensitivity](https://dev.mysql.com/doc/refman/8.4/en/identifier-case-sensitivity.html), [MySQL 8.4 identifier length limits](https://dev.mysql.com/doc/refman/8.4/en/identifier-length.html). Dokumentasi tersebut menjelaskan batas/kompatibilitas mesin; pilihan bahasa Indonesia adalah kebutuhan pengguna, bukan aturan vendor.

## Nama tabel Scope A

| Nama konsep sebelumnya | Nama tabel rancangan | Tujuan |
|---|---|---|
| Digital service | `layanan_digital` | Game/layanan induk katalog |
| Digital product | `produk_digital` | Produk/denominasi yang dijual |
| Top-up product detail | `detail_produk_isi_ulang` | Detail produk khusus isi ulang |
| Customer | `pelanggan` | Customer sintetis, bila terdaftar |
| Sales order | `pesanan` | Header checkout/order |
| Order item | `rincian_pesanan` | Produk, target, jumlah, dan snapshot harga per baris |
| Payment method | `metode_pembayaran` | Data referensi metode pembayaran |
| Payment attempt | `percobaan_pembayaran` | Satu percobaan pembayaran |
| Fulfillment request | `permintaan_pemenuhan` | Permintaan pemenuhan logis per rincian order |
| Fulfillment attempt | `percobaan_pemenuhan` | Satu percobaan pemenuhan |
| Fulfillment target | `tujuan_pemenuhan` | Tujuan pengiriman/layanan digital |
| Top-up target detail | `detail_tujuan_isi_ulang` | Atribut akun game sintetis |

## Contoh nama kolom

| Makna | Nama kolom rancangan |
|---|---|
| UUID primary key | `id` |
| FK ke tabel `pesanan` | `id_pesanan` |
| FK ke tabel `pelanggan` | `id_pelanggan` |
| Customer code | `kode_pelanggan` |
| Waktu order dibuat | `waktu_dibuat` |
| Zona simulasi asal | `zona_asal` |
| Total yang ditagihkan | `total_tagihan` |
| Harga jual satuan saat order | `harga_jual_satuan_saat_pesan` |
| Biaya sintetis per unit saat order | `biaya_satuan_saat_pesan` |
| Status pembayaran | `status_pembayaran` |

## Batas keputusan

- Kebutuhan bahasa Indonesia dan pengecualian `id`/turunannya adalah keputusan pengguna.
- Pemetaan tabel/kolom di ERD dan schema Scope A merupakan rancangan konkret untuk review sebelum DDL diterapkan. DDL yang disiapkan memakai rancangan tersebut dan tidak mengubah data atau database.
- Untuk Scope B/C, gunakan aturan yang sama; tambah tabel/kolom ketika lifecycle scope disetujui, tanpa membuat nama table placeholder atau atribut bisnis yang belum diketahui.

---

# Assessment Awal Adaptasi ETL-sevima

**Status:** peninjauan read-only ETL-sevima selesai; pemetaan adaptasi kini disejajarkan dengan Tahap 7–18. Adaptasi dimulai bertahap, bukan menunggu seluruh stack selesai; implementasi tiap komponen tetap mengikuti prasyarat dan checkpoint tahapnya.  
**Referensi:** `Junior Data Engineer - SEVIMA/ETL-sevima` (repo di luar workspace portofolio).

## Arah portofolio yang sudah dikonfirmasi

Simulasi transaksi berjalan selama laptop dan layanan kontainer dinyalakan. Perubahan transaksi dibuat di MySQL dan PostgreSQL sebagai sumber; Debezium dan Kafka menangkap/meneruskannya; tujuan analitik adalah ClickHouse. Airflow, dbt, dan Metabase juga ingin dipakai untuk orkestrasi, transformasi, dan demonstrasi. Pembagian tanggung jawab database dan detil alur bisnis masih terbuka.

## Ringkasan ETL-sevima yang teramati

- Repo menyediakan Airflow + dbt + ClickHouse untuk alur Siakad.
- Jalur ETL yang didokumentasikan bersifat batch: Airflow menjalankan extract, memuat data dari PostgreSQL ke ClickHouse, kemudian menjalankan dbt.
- Implementasi extract yang dilihat menggunakan tabel `ENGINE = PostgreSQL(...)` di ClickHouse serta pola partisi/reload. Data tidak mengalir melalui Kafka atau Debezium.
- Airflow dan dbt dipisahkan secara dependency; Dockerfile menempatkan dbt di virtualenv tersendiri dan memanggilnya sebagai proses.
- Docker Compose menjalankan Airflow beserta PostgreSQL metadata. ClickHouse sengaja eksternal pada lingkungan asal, sehingga compose tersebut bukan stack lokal mandiri.
- dbt mendefinisikan layer staging, DWH, mart, dan ops metadata, beserta tes kualitas data.
- README/runbook menekankan penggunaan environment terisolasi, konfigurasi rahasia lewat env/secret, gerbang validasi, runbook yang eksplisit, dan penghindaran credential di repo/log.

## Struktur aktual dan batas bukti

Pada pemeriksaan lokal 4 Oktober 2026, folder tingkat atas yang terlihat mencakup `.agents/`, `.claude/`, `.codex/`, `bin/`, `dags/`, `dbt/`, `docker/`, `docs/`, `graphify-out/`, dan `sql/`. Ini inventaris struktur aktual, bukan keputusan bahwa semua folder perlu dibawa ke portofolio.

Pemeriksaan read-only lanjutan pada `docker/docker-compose.yml`, `docker/Dockerfile`, `dbt/dbt_project.yml`, dan `dbt/macros/generate_schema_name.sql` mengonfirmasi batas adaptasi penting: Compose mengelola layanan Airflow beserta metadata PostgreSQL, tetapi tidak menjalankan ClickHouse lokal; alur sumber→ClickHouse pada repo ini menggunakan integrasi batch berbeda dari CDC Kafka/Debezium yang direncanakan di sini. dbt memiliki grup staging (`raw_stage`), `dwh`, `mart`, dan `ops_meta`; macro-nya memetakan custom schema langsung ke database ClickHouse karena tidak ada sub-schema ClickHouse. Detail tersebut diperiksa sebagai pola, tanpa menyalin atau menjalankan file/secret dari repo sumber.

README ETL-sevima sendiri memberi peringatan bahwa bagian peta foldernya tertinggal dari kode: teksnya menyebut `sql/` sudah dihapus, sedangkan pemeriksaan checkout saat ini menemukan `sql/` dan subfolder `sql/extract/`. Karena itu, pemetaan folder untuk adaptasi harus diverifikasi terhadap file/config aktif dan caller aktual, bukan disalin dari README saja. Folder keluaran/cache seperti `graphify-out/`, serta direktori dependency atau hasil build di bawah toolchain, tidak otomatis menjadi bagian struktur target.

## Matriks reuse sementara

| Bagian ETL-sevima | Penilaian untuk portofolio | Catatan |
|---|---|---|
| Pembagian layer staging → DWH → mart | Adaptasi pola | Penamaan, model, dan grain harus dirancang sesuai transaksi e-commerce digital. |
| dbt sources, tests, dokumentasi model, dan pemisahan model | Adaptasi pola/konfigurasi | Adapter, struktur CDC, freshness, incremental merge, dan strategi delete/update harus ditentukan ulang. |
| DAG Airflow untuk menjalankan dbt dan tugas pemeliharaan | Adaptasi pola | CDC berjalan terus-menerus; Airflow tidak otomatis menjadi transport CDC. Perannya perlu dipilih (mis. lifecycle, snapshot/backfill, validasi, dbt). |
| Gerbang data quality, audit run, dan observability | Adaptasi pola | Kontrak baru perlu mencakup lag, duplikasi, urutan/replay, schema evolution, dan rekonsiliasi aliran. |
| Dockerfile serta Compose ETL-sevima | Referensi struktur, bukan salin langsung | Mengasumsikan Airflow + metadata PostgreSQL dan ClickHouse eksternal; tidak menyediakan MySQL, Kafka, Debezium/Connect, ClickHouse, dan Metabase lengkap. |
| Loader PostgreSQL → ClickHouse berbasis ENGINE, SQL extract, penghapusan/reload partisi | Tidak dipakai untuk jalur CDC utama | Model ini batch dan menggantikan partisi; perlu pola ingest event CDC yang tahan replay dan operasi update/delete. Dapat dipertimbangkan terpisah untuk bootstrap/snapshot hanya setelah kebutuhan jelas. |
| Registry tenant, konfigurasi Siakad, model akademik, migrasi Profeeder | Tidak relevan langsung | Khusus use case ETL-sevima; jangan dibawa kecuali pengguna kemudian menentukan kebutuhan yang sepadan. |
| Konvensi credential, env example, pemisahan secret dari kode, runbook | Adaptasi dengan review | Jangan menyalin nilai, hostname, user, token, atau rahasia dari proyek sumber. Gunakan nilai dummy dan file env lokal yang diabaikan Git. |

### Status kecocokan tools

| Tool/pola | Status untuk portofolio | Batas |
|---|---|---|
| Airflow, dbt, ClickHouse | **Adopsi sebagai tool target** karena sudah masuk kebutuhan portofolio yang disepakati dan dipakai ETL-sevima. | Peran, versi, adapter, model, dan konfigurasi lokal tetap ditetapkan di desain/ADR; pola extract Siakad tidak ikut otomatis. |
| MySQL, PostgreSQL, Kafka, Debezium/Kafka Connect, Metabase | **Bagian dari target proyek**, bukan reuse dari ETL-sevima. | Desain dan setup ditentukan dari kebutuhan portofolio dan tahap roadmap masing-masing. |
| Penggunaan Docker Compose di portofolio | **DISETUJUI pengguna.** | Implementasikan pada tahap fondasi/service; urutan/profil service dan resource harus diuji. Ini tidak berarti menyalin Compose ETL-sevima. |
| Dockerfile/Compose ETL-sevima | **Referensi pola saja.** | Struktur layanan, versi, dan asumsi ClickHouse eksternal tidak sama dengan stack CDC lokal; jangan salin Compose/Dockerfile langsung. |
| Shell setup/run lokal ETL-sevima | **Belum diadopsi.** | Periksa OS, runtime yang dipilih, pin dependency, dan kebutuhan aktual. Script khusus tidak dibawa hanya karena ada. |
| Folder keluaran, cache, hasil build, dependency vendor, konfigurasi agent spesifik vendor | **Tinggalkan dari scaffold portofolio.** | Hanya folder source yang memenuhi kebutuhan repo yang dipertimbangkan; secret dan artefak generated tetap di-ignore sesuai desain. |

## Ekspektasi pengguna dan arah adaptasi yang disetujui

Pengguna menetapkan ETL-sevima sebagai referensi praktis yang harus dianalisis dan diadaptasi, bukan hanya dibaca sebagai inspirasi. Keputusan batas adaptasi:

1. **Struktur folder:** gunakan struktur ETL-sevima sebagai baseline pembanding untuk menyusun folder repo portofolio. Adaptasikan nama dan batas folder ke domain e-commerce digital, alur Kafka/Debezium CDC, ClickHouse, dbt, Airflow, dan kebutuhan lokal. Jangan menyalin struktur secara mekanis; setiap folder yang dibawa harus punya tanggung jawab nyata.
2. **Tools:** inventarisasi tools, versi, konfigurasi, dan cara operasi ETL-sevima. Nilai masing-masing terhadap kebutuhan repo ini. Terapkan yang kompatibel dan diperlukan; tinggalkan yang khusus Siakad, tidak kompatibel, berlebihan, atau tidak memiliki kebutuhan yang disetujui. Catat alasan dan alternatif untuk keputusan penting.
3. **Penerapan:** pola/komponen yang lolos penilaian masuk ke artefak dan implementasi portofolio pada tahap yang sesuai. “Langsung lakukan” berarti tidak berhenti pada rekomendasi setelah prasyarat desain serta gate tahapnya lulus; ini tidak membatalkan urutan roadmap, batas lokal, review perubahan, atau checkpoint pengguna.
4. **Batas domain:** model akademik, registry/config tenant Siakad, migrasi Profeeder, dan asumsi source tertentu tidak dibawa ke domain ini kecuali ada kebutuhan setara yang disetujui dan dibuktikan.
5. **Airflow dan pemeliharaan:** pola pemisahan DAG, shared utilities/config, validasi, bookkeeping/audit, retry, serta runbook ditelaah sebagai kandidat. Adaptasikan hanya untuk pekerjaan yang sesuai, seperti dbt, pemeriksaan kualitas, rekonsiliasi, backfill/snapshot, dan maintenance bounded. DAG tidak menggantikan Kafka/Debezium sebagai jalur CDC kontinu.

### Pemetaan adaptasi ke tahapan proyek

Rekomendasi: **mulai adaptasi sekarang, bersamaan dengan setup bertahap**. Tidak perlu menunggu semua layanan selesai dipasang. Setiap pola ETL-sevima diterapkan hanya ketika tahap pemiliknya aktif dan prasyaratnya tersedia. Dengan cara ini struktur operasi dapat dipakai sejak awal tanpa membawa asumsi batch/Siakad ke jalur CDC e-commerce.

| Tahap | Pola ETL-sevima yang relevan | Yang tidak dibawa | Status/tindakan |
|---|---|---|---|
| 6 — Arsitektur dan assessment | Inventarisasi struktur, Compose, dbt layers/macros/tests, Airflow/runbook, env/secret hygiene, dan loader aktual ETL-sevima; nilai ADOPSI/ADAPTASI/TINGGALKAN/TERBUKA. | Menyalin kode/config ETL-sevima atau menyamakan batch reload dengan CDC. | **SUDAH DIKERJAKAN sebagai assessment read-only** dalam dokumen ini. Belum ada komponen ETL-sevima yang disalin ke repo portofolio. |
| 7 — Fondasi lokal dan struktur repo | Adaptasi pemisahan konfigurasi, env contoh tanpa secret, dokumentasi cara start/stop, Compose profile, dan batas resource. | Salin Compose/Dockerfile ETL-sevima secara utuh, konfigurasi ClickHouse eksternal, atau dependency yang belum dipilih. | **LULUS.** Compose satu stack, `.env.example`, hygiene secret, named volumes, profiles, lifecycle, dan catatan adaptasi tersedia; tidak ada kode ETL-sevima yang disalin. |
| 8 — MySQL OLTP | Terapkan hygiene konfigurasi/credential dan dokumentasikan prosedur setup/reset yang relevan. | Schema atau loader ETL-sevima; OLTP mengikuti ERD dan DDL Scope A yang sudah disetujui. | **LULUS.** Schema 12 tabel diterapkan pada service khusus proyek; data/transaksi tetap dummy. |
| 9 — PostgreSQL OLTP | Terapkan hygiene konfigurasi/credential dan prosedur setup/reset yang sama, disesuaikan dengan engine. | Menganggap PostgreSQL harus jadi sumber utama karena ETL-sevima menggunakannya. | **LULUS.** Schema 12 tabel dan kolom audit diterapkan serta divalidasi pada service khusus proyek. |
| 10 — Generator sintetis | Tidak ada komponen ETL-sevima yang layak dipakai langsung. | Generator transaksi, data, cadence, atau skema dari use case Siakad. | **LULUS.** Generator Scope A sintetis dan bounded diterapkan; batch `demo-001` tervalidasi pada kedua OLTP. |
| 11 — Kafka lokal | Adaptasi dokumentasi operasi, start/stop, readiness, dan batas resource. | Salin image/config ETL-sevima atau klaim satu-node sebagai HA. | **LULUS.** Apache Kafka 4.1.2 satu node KRaft diuji; detail di ADR-003 dan catatan setup Kafka. |
| 12–13 — Debezium/Connect dan CDC | Adaptasi observability, pencatatan run/error, dokumentasi operasi, dan pemulihan untuk menelusuri connector/topic/watermark. | Loader batch, polling Airflow, reload partisi, atau menganggap retry batch sama dengan replay CDC. | **LULUS.** Dua connector, snapshot 12 tabel per sumber, update/delete, restart dan catch-up diuji; detail pada catatan Tahap 12–13. |
| 14 — ClickHouse dan ingestion | Adaptasi pemisahan koneksi/config serta disiplin dokumentasi; Bronze mengikuti ADR sumber-aligned dan historis. | `ENGINE = PostgreSQL(...)` dan extract/reload partisi sebagai jalur CDC. | POC ingestion dan engine diverifikasi di tahap ini sesuai ADR-001/002. |
| 15 — dbt dan kualitas | Adaptasi sumber (`sources`), tes, dokumentasi model, modularitas, dan quality gate. | Nama/layer `raw_stage`/`dwh`/`mart` secara mekanis, macro schema ClickHouse sebelum diperiksa, maupun star schema. | **LULUS dan diterima pengguna.** 7 model Silver, 5 Gold, 44 tes; dua build berurutan lulus. |
| 16 — Airflow | Adaptasi pemisahan DAG dan dbt venv; satu run `dbt build`, retry sesuai bukti, metadata run dan runbook. | Consumer CDC, DAG besar campur ingestion, komponen Siakad, atau retry otomatis tanpa bukti recovery. | **LULUS dan diterima pengguna.** Readiness, happy path DAG, error-query terkontrol, dan recovery full refresh manual di schema scratch diverifikasi. Jadwal tetap pause; retry 0. Rujuk [catatan Tahap 16](20-airflow-scope-a.md) dan [ADR-005](adr/ADR-005-airflow-local-orchestration.md). |
| 17 — Metabase | Adaptasi hygiene koneksi dan prinsip akses terbatas bila pola sumber mendukungnya. | Dashboard atau hak akses khusus ETL-sevima. | Akses read-only ke Gold dirancang dan diperiksa pada tahap dashboard. |
| 18 — E2E Scope A | Adaptasi runbook, pemeriksaan operasi, audit, dan recovery yang relevan untuk demo berulang. | Menganggap bukti batch ETL sebagai bukti replay/CDC end-to-end. | Tutup hanya setelah gerbang E2E proyek lulus dengan data sintetis. |

**Urutan pelaksanaan:** assessment ETL-sevima berada di Tahap 6; adaptasi Compose, hygiene konfigurasi, dan operasi lokal sudah diterapkan pada Tahap 7–11. Generator adalah implementasi baru dari kontrak Scope A, bukan salinan ETL-sevima. Tahap 12–17 kemudian menerapkan CDC, ingestion, dbt, Airflow dan Metabase; bukti rinci berada pada dokumen pemilik tahap. Tidak ada modul/kode ETL-sevima yang disalin hanya karena tersedia.

## Implikasi instalasi

Untuk aplikasi pipeline, pola venv Airflow/dbt per repo dan container Airflow ETL-sevima menunjukkan alasan kuat untuk menghindari instalasi global: versi, konfigurasi Airflow, `AIRFLOW_HOME`, dan dependensi dapat saling bertabrakan. Rekomendasi portofolio adalah Docker Compose untuk konsistensi dan kemudahan siklus start/stop lokal. Ini belum membuktikan seluruh stack muat berjalan bersama: broker, dua OLTP, ClickHouse, Airflow, dbt runtime, dan Metabase berbagi CPU/RAM/disk. Hidupkan komponen bertahap sesuai roadmap, ukur resource aktual, dan pilih service groups/profiles setelah dependency tervalidasi. Batas resource dan Docker Engine readiness diperiksa pada tahap fondasi lokal sebelum implementasi stack.

Skill agen berbeda dari software pipeline. Format `SKILL.md` dapat dipakai lintas agen; folder skill tingkat proyek dapat menyimpan pilihan yang bisa direview dan direproduksi. Lokasi serta discovery Claude/Codex/Antigravity tidak sepenuhnya sama, sehingga opsi penyimpanan bersama atau adapter/symlink harus dipastikan sebelum mengimplementasikan instalasi.

Gambar spesifikasi pengguna menunjukkan Windows 11 Home, Intel Core i7-10750H (12 CPUs), dan RAM 16 GB. Pemeriksaan read-only 10 Oktober 2026 memastikan Docker Engine 28.4.0 dan Compose v2.39.2 tersedia; Docker VM menyediakan sekitar 7.71 GiB. Snapshot host menunjukkan 3.31 GiB RAM bebas ketika layanan Docker milik pengguna masih berjalan. Pengguna menyatakan layanan itu dapat dimatikan sebelum proyek dijalankan. Pada pemeriksaan awal itu layanan portofolio belum berjalan. Hasil ini historis; pengukuran tiap tahap berikutnya tidak membuktikan kapasitas seluruh stack sekaligus.

## Risiko adaptasi yang harus ditangani di desain

1. Mengira loader batch dari ETL-sevima sudah menjadi CDC akan menghasilkan desain yang salah: mekanisme dan failure modes-nya berbeda.
2. Membawa asumsi ClickHouse eksternal akan membuat demo tidak berjalan sepenuhnya saat startup lokal.
3. Memasang semua layanan sekaligus dapat melewati kapasitas laptop; RAM bebas baru diukur saat layanan Docker milik pengguna masih berjalan, sedangkan beban stack proyek belum diketahui.
4. Menganggap kedua DB berisi entitas yang berbeda atau peran yang berbeda akan menjadi asumsi. Pengguna telah menetapkan keduanya sebagai sumber transaksi; Scope A kemudian menerapkan kontrak 12 tabel setara pada kedua sumber; detail Scope B/C belum ditetapkan.
5. Data transaksi simulasi harus sintetis dan tidak menyalin data pelanggan atau rahasia dari sistem lain.

## Hal yang masih perlu dipastikan pada tahap implementasi terkait

- Snapshot setelah Tahap 11: Docker VM menyediakan 7.71 GiB; setelah dua OLTP proyek dihentikan normal RAM host bebas 1.03 GiB sebelum Kafka, lalu 3.02 GiB setelah uji; disk C: bebas 63.11 GiB setelah image Kafka. Broker memakai 342.1 MiB/640 MiB saat diukur. Nilai host dinamis, bukan bukti semua service dapat dijalankan bersama.
- Image broker Kafka `apache/kafka:4.1.2` sudah dipin dan diuji lokal. Versi/kompatibilitas komponen berikutnya dicatat dan diuji pada Tahap 12–17; perubahan versi tetap ditinjau sebelum diterapkan.
- Lisensi/provenance ditinjau hanya bila kode atau modul eksternal tertentu benar-benar dipilih untuk reuse; tidak ada kode dari ETL-sevima yang disalin dalam review ini.
- Freshness end-to-end: target awal 60 detik configurable sudah dicatat sebagai target simulasi, bukan SLA; benchmark dilakukan ketika jalur berjalan.

## Kesimpulan dan pekerjaan lanjutan

Gunakan ETL-sevima sebagai baseline nyata untuk struktur, tools, pola operasi, dan maintenance yang dapat diadaptasi. Fondasi Compose, OLTP, generator, dan broker Kafka telah diterapkan bertahap sesuai kebutuhan e-commerce lokal. Desain ulang CDC, model bisnis, dan metrik tetap mengikuti PRD/ADR proyek. Belum ada kode ETL-sevima yang disalin. Komponen berikutnya diterapkan setelah prasyarat desain selesai dan di dalam tahap yang disetujui; keputusan yang belum punya bukti atau kebutuhan tetap **TERBUKA**.

---

# Rekomendasi Pemakaian MySQL dan PostgreSQL sebagai Sumber OLTP

**Status:** SELESAI — pengguna menyetujui dua stream sintetis independen dengan kontrak bisnis setara. Tahap 10 menyediakan pemilih sumber `mysql`, `postgres`, atau `both`; mode `both` menjalankan batch independen berurutan.

## Tujuan pengguna

Pengguna ingin memakai MySQL dan PostgreSQL sebagai sumber transaksi agar portofolio menunjukkan CDC dapat menangkap perubahan dari lebih dari satu jenis OLTP. ClickHouse menjadi tujuan analitik.

## Pilihan yang dibandingkan

| Opsi | Bentuk | Kelebihan | Trade-off |
|---|---|---|---|
| A. Dual-write transaksi yang sama | Generator/aplikasi menulis transaksi bisnis yang sama ke MySQL dan PostgreSQL, lalu CDC keduanya masuk ke ClickHouse. | Perbandingan sumber mudah dipahami karena baris seharusnya ekuivalen; dua connector terlihat bekerja. | Bukan arsitektur OLTP umum untuk satu transaksi tanpa mekanisme konsistensi lintas database. Satu write bisa sukses dan yang lain gagal. Hasil ClickHouse bisa terduplikasi jika digabung, atau perlu deduplikasi/rekonsiliasi yang menjadi scope tambahan. |
| B. Pisahkan domain bisnis permanen | Jenis transaksi/entitas berbeda ditulis hanya ke salah satu database. | Mendekati pola multi-service nyata dan menghindari mirror transaksi. | Perbandingan MySQL vs PostgreSQL kurang adil karena connector membaca bentuk kerja/domain berbeda; domain yang dipilih menambah asumsi produk. |
| C. Dua jalur demonstrasi paralel dengan kontrak sama **(rekomendasi)** | Kedua database punya skema dan kontrak transaksi sintetis yang setara. Generator membuat rangkaian transaksi independen pada tiap sumber (ID dan namespace terpisah); Debezium masing-masing menangkap CDC. Di ClickHouse data diberi penanda asal (`sistem_sumber`) dan dashboard dapat membandingkan hasil per sumber. | Menunjukkan dukungan dua connector pada event/model setara, tanpa mengklaim kedua OLTP menulis satu transaksi bersama. Dapat menguji perbedaan binlog MySQL dan logical decoding PostgreSQL pada alur bisnis sebanding. | Membutuhkan model identitas dan dashboard yang jelas agar dua set sintetis tidak terbaca sebagai dua kali transaksi bisnis nyata; hasil agregat gabungan harus diberi label eksperimen atau dinonaktifkan. |

## Rekomendasi

Pilih **opsi C**: dua jalur sintetik paralel yang setara, bukan dua penulis untuk transaksi bisnis yang sama. Bentuk ini paling langsung membuktikan portofolio mampu menangkap CDC dari MySQL dan PostgreSQL sambil menghindari masalah dual-write yang tidak perlu bagi tujuan demonstrasi.

Kontrak analitik minimal perlu mempertahankan asal data (`sistem_sumber`) dan identitas transaksi yang unik dalam ruang sumbernya. Jika dashboard menampilkan hasil per sumber, pengguna bisa melihat perbandingan connector dan hasil pemrosesan. Metrik gabungan lintas sumber tidak dianggap total bisnis kanonis kecuali ada aturan eksplisit yang menyatakan kedua set tersebut memang tidak saling menghitung transaksi yang sama.

Debezium mendokumentasikan connector MySQL yang membaca binlog dan mengirim event insert/update/delete ke topik Kafka; connector PostgreSQL memakai logical decoding/WAL dan juga mengirim perubahan row-level ke topik Kafka. Keduanya memerlukan snapshot awal serta pengaturan/izin database yang spesifik. Artinya portofolio ini dapat mempraktikkan dua jalur CDC nyata, tetapi perlakuan teknis connector tidak identik. Referensi: [Debezium MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html), [Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html).

## Keputusan pengguna

Pengguna menyetujui opsi C: schema/kontrak bisnis setara di dua database, transaksi sintetis terpisah dengan namespace/identitas sumber, kemudian dapat dibandingkan di ClickHouse. Ini membuktikan implementasi awal untuk MySQL dan PostgreSQL; tidak menjadi klaim bahwa semua OLTP kompatibel tanpa adapter/connector serta validasi tersendiri.

## Implementasi dan batas lanjutan

Scope A memakai 12 tabel berkontrak setara pada kedua OLTP. `--source` memilih `mysql`, `postgres`, atau `both`; batch tetap independen. Model dbt dan Metabase mempertahankan `sistem_sumber` untuk perbandingan. Tahap 18 mengukur sampel source-to-Bronze 1,764 detik (MySQL) dan 2,109 detik (PostgreSQL); ini bukan benchmark kesetaraan kapasitas seluruh stack. Kontrak Scope B/C ditetapkan ketika scope dibuka. Lihat [rencana teknis](11-technical-stage-plan.md).
