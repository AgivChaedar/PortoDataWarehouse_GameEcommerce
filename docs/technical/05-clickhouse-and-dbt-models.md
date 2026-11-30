# Desain Analytics ClickHouse

**Status:** desain Tahap 5 disetujui; POC Tahap 14 dan model Tahap 15 diterima pengguna. Airflow Tahap 16 serta Metabase Tahap 17 lulus. Kolom Bronze source-aligned diterapkan dan diuji pada 20 Oktober 2026; Tahap 18 menunggu pemeriksaan visual dashboard setelah refresh.
**Peran dokumen:** keputusan desain lintas model. SQL/grain/tes aktual berada di [katalog dbt](19-dbt-models-scope-a.md), ingestion di [POC Bronze](18-clickhouse-ingestion-scope-a-poc.md), dan peran komponen di [arsitektur teknis](14-technical-architecture-and-adr-proposals.md).
**Input:** [desain OLTP](../scopes/scope-a-topup-game/README.md), [kontrak KPI](../scopes/scope-a-topup-game/README.md#9-kpi-dan-kebutuhan-analitik), serta event aktual CDC Tahap 13.

## Tanggung jawab layer

Satu ClickHouse lokal memakai database `bronze`, `silver`, dan `gold`. Ini pemisahan tanggung jawab, bukan tiga cluster. Medallion dipilih untuk memisahkan jejak CDC, konformasi dua sumber, dan serving KPI; konsekuensinya tambahan storage, transformasi, serta waktu refresh. Buat representasi hanya bila memiliki konsumen yang jelas.

| Layer | Grain dan tanggung jawab | Kontrak |
|---|---|---|
| Bronze | Satu event CDC per record transport; histori append-only per entitas logis | Target: kolom sumber + metadata CDC + `sistem_sumber`. Dua sumber hanya digabung bila arti/nama/tipe logisnya setara. Jika berbeda material, tinjau kontrak sebelum ingest. |
| Silver | Model terkonformasi per konteks dan grain | Deduplikasi transport, pilih keadaan terkini secara eksplisit, terapkan delete dan validasi. Histori turunan hanya dibuat jika ada kebutuhan analitik; bukan menyalin semua histori Bronze. |
| Gold | Serving table terdenormalisasi per KPI/grain | Tanpa star schema atau satu flat table universal. Hitung fakta pada grain asal agar order value tidak berulang akibat join item/attempt. |

Identitas row adalah `(sistem_sumber, id_sumber)`. UUID dari OLTP berbeda tidak menjadi identitas global. Kedua stream sintetis independen dibandingkan per sumber; agregat gabungan bukan total bisnis kanonis.

## Bronze: target, POC, dan histori

[ADR-001](adr/ADR-001-bronze-source-shaped-cdc-history.md) menetapkan `MergeTree` untuk mempertahankan seluruh versi; `ReplacingMergeTree` tidak digunakan karena merge versi bertentangan dengan tujuan histori kanonis. `MergeTree` tidak menegakkan uniqueness: replay dapat menghasilkan event berulang.

POC menyimpan `amplop_json`, `sistem_sumber`, `topik`, `partisi`, `offset_kafka`, `waktu_kafka`, `waktu_diterima`, `waktu_sumber_ms`, `kunci_json`, `id_sumber`, `operasi`, dan `metadata_sumber`. Kolom domain `before`/`after` belum dipecah menjadi kolom fisik sumber. dbt membaca envelope aktual, termasuk representasi desimal base64/binary. Perubahan menjadi Bronze source-aligned tetap memerlukan penerapan dan pembuktian tersendiri; arah targetnya bukan keputusan terbuka.

[ADR-002](adr/ADR-002-kafka-to-bronze-ingestion.md) dan POC menetapkan Kafka Engine + materialized view. Null tombstone adalah marker transport yang tidak menjadi event bisnis tambahan; rekonsiliasi menghitungnya terpisah. Event `op=d` tetap dipertahankan. Snapshot `op=r` adalah baseline saat snapshot, bukan histori sebelum snapshot. Event gagal parse diarahkan ke error route dengan identitas/alasan, bukan dilewati diam-diam. POC membuktikan routing/replay/restart normal, bukan exactly-once end-to-end atau durability power-loss.

## Silver dan Gold

Silver langsung membaca delapan source table Bronze untuk tujuh model. Customer master dan target game tidak disalin karena KPI baseline tidak membutuhkannya. Model keadaan terkini memilih versi berdasarkan metadata transport yang diuji pada POC satu partition/topic; jangan mengganti dengan waktu ingest/`ts_ms` atau mengasumsikan urutan global lintas sumber. Identitas event transport mencakup sumber, topic, partition, dan offset. `op=d` menghapus row dari current-state, bukan dari histori Bronze.

Gold melayani KPI-01–06; KPI-07 ditunda dan KPI-08 belum didukung lifecycle. Grain rinci beserta dimensi aktual mengikuti [katalog model](19-dbt-models-scope-a.md), bukan contoh kandidat lama.

| Gold | Kegunaan |
|---|---|
| `penjualan_harian` | Jumlah/nilai pesanan paid dan AOV; KPI-01/04 |
| `penjualan_produk_harian` | Unit/nilai item paid per produk; KPI-05 |
| `pembayaran_harian` | Attempt terminal, konversi order, dan retry; KPI-02 |
| `pemenuhan_harian` | Item sukses/gagal/unresolved dan durasi; KPI-03 |
| `pembelian_ulang_kohor_30_hari` | Pembelian paid pertama per customer dan repeat; KPI-06 |

KPI-06 mengelompokkan pelanggan menurut bulan transaksi berbayar pertama, lalu menghitung pembelian berulang dalam 30×24 jam. Tingkat pembelian ulang hanya dihitung setelah masa pengamatan seluruh pelanggan pada bulan itu lengkap. [Metabase](21-metabase-scope-a.md) memakai enam kartu dari lima tabel; AOV ditampilkan terpisah. Filter satu hari dapat menghasilkan nol baris jika tidak memuat tanggal awal bulan pembelian pertama.

## Materialisasi dan pemulihan

**DISETUJUI dan diterapkan:** seluruh tujuh Silver dan lima Gold memakai materialisasi `table`, full refresh, `MergeTree()`, `ORDER BY` per model, tanpa partisi/TTL. Sort key bukan unique constraint. Tidak ada staging persisten atau incremental baseline.

Pada dataset POC 218 event Bronze, full refresh menghindari state watermark, penanganan koreksi terlambat, dan recovery incremental yang belum dirancang. Dua build berurutan lulus 12 model/44 test (`PASS=56`); runtime sekitar 4,4–4,8 detik adalah pengamatan lokal, bukan jaminan freshness. Model dbt tidak menulis Bronze. Versi serta operasi aktual mengikuti katalog Tahap 15.

Full refresh membangun ulang tabel, bukan append hasil baru atau `TRUNCATE` manual. Adapter dbt-clickhouse 1.10.3 menukar tabel secara atomik per tabel pada database ClickHouse Atomic; seluruh graph bukan satu transaksi. Uji Tahap 16 pada database scratch membuktikan error-query setelah 11 model sukses lalu recovery manual 12 model/44 test; tidak mencakup process kill/host/power/storage failure. Bukti di [Airflow](20-airflow-scope-a.md) dan [ADR-005](adr/ADR-005-airflow-local-orchestration.md).

Incremental dievaluasi hanya jika pengukuran biaya full refresh membutuhkannya. Sebelum berubah, tetapkan key/urutan CDC, late-arrival, delete, replay idempotent, serta rebuild/recovery. `append` sendiri tidak menghapus replay; `delete+insert` dapat meninggalkan hasil parsial; overwrite partisi memerlukan grain dan jendela koreksi yang teruji. Engine agregasi atau replacing menambah semantik merge yang belum dibutuhkan. Perubahan strategi dicatat dalam ADR sebelum diterapkan.

## Waktu dan provenance

- Transaksi disimpan sebagai instant. MySQL `DATETIME(6)` dikontrak UTC eksplisit; PostgreSQL `TIMESTAMPTZ(6)` membawa instant. `zona_asal` menyimpan wilayah IANA Jakarta/Makassar/Jayapura.
- Runtime, log, jadwal, tampilan, dan bucket kalender memakai `Asia/Jakarta`; ClickHouse menggunakan `DateTime64(6, 'Asia/Jakarta')`. Transaksi 12.00 WIT adalah 03.00 UTC dan tampil 10.00 WIB; jangan menambahkan offset dua kali.
- Pisahkan waktu bisnis, source CDC, timestamp Kafka, ingest, dan transform. Hitung latency dengan instant, bukan string jam lokal; Kafka `CreateTime` bukan pengganti event time bisnis.
- Lineage minimum: sumber/tabel/key OLTP → topic/posisi CDC → Bronze → Silver → Gold → KPI/dashboard. Perubahan versi/precision mode connector memerlukan uji mapping ulang.

## Kualitas, governance, dan ownership

| Batas | Pemeriksaan |
|---|---|
| Source → Bronze | Cocokkan sumber/rentang posisi, operasi, tombstone, dan duplikasi transport. Row count OLTP tidak harus sama dengan Bronze historis. |
| Bronze → Silver | Gunakan watermark yang sama; jelaskan event terpakai/ditolak/delete serta validasi key/relasi/domain. Jangan menyatakan rekonsiliasi lulus saat consumer tertinggal. |
| Silver → Gold | Cocokkan jumlah/nilai pada grain KPI dengan referensi generator/sumber yang sama; catat selisih, penyebab, watermark, waktu, dan tindakan. |
| Katalog | Catat tujuan, grain, key, kolom/unit/nullability, upstream/lineage, sensitivitas, role, retensi, freshness target/aktual, versi, quality rule, dan status keputusan. |

Kontak sintetis boleh tetap berada di Bronze untuk source-alignment, tetapi tidak dibawa ke Silver/Gold secara default; repeat memakai UUID pelanggan stabil. UUID tetap identifier yang menghubungkan aktivitas, bukan jaminan anonimitas. Data nyata memerlukan penilaian kebutuhan capture, masking, akses, dan retensi sebelum dialirkan.

Pemilik bisnis/KPI menjaga definisi; pemilik model menjaga grain/kontrak/kualitas/lineage; operator menjaga service/akses/backup/restore. Satu orang boleh menjalankan ketiga peran pada portofolio lokal. Pisahkan privilege ingestion ke Bronze, transformasi ke targetnya, dan baca Metabase hanya ke Gold; akses raw Bronze dibatasi operator/pipeline.

## Operasi dan hal terbuka

Compose/profile lokal disetujui; [panduan Docker](../../docker/README.md) adalah sumber perintah dan inventaris resource. Adaptasi ETL-sevima mengikuti [assessment](01-etl-sevima-reuse-assessment.md): pola DAG/venv/dbt/quality diadaptasi, loader batch PostgreSQL tidak menggantikan CDC. Jangan mengklaim seluruh stack aman serentak berdasarkan limit Compose.

| Item | Status / tindak lanjut |
|---|---|
| Bronze kolom sumber | **Diterapkan 20 Oktober**; 86 kolom/12 tabel, hash historis dipertahankan, tidak ada mismatch. Lihat [bukti Tahap 18](22-scope-a-end-to-end.md). |
| Freshness 60 detik configurable | Target; sampel Tahap 18 menghasilkan 1,764 detik (MySQL) dan 2,109 detik (PostgreSQL) dari timestamp source pesanan terbaru ke Bronze. Ini bukan SLA atau benchmark. |
| Retensi Kafka/Bronze, TTL/partisi | **Lokal diputuskan:** Kafka 168 jam/7 hari dan bytes `-1` dengan environment override Compose; Bronze tanpa TTL karena publisher memerlukan histori aktif. **Produksi/retensi arsip tetap TERBUKA** sampai replay window, volume dan pemulihan disepakati. |
| Kapasitas seluruh stack dan failure abrupt | **Belum terbukti**; pengukuran dan uji hanya sesuai tahap yang diizinkan. |
| Incremental | **Belum diterapkan**; evaluasi setelah biaya refresh terukur, bukan blocker baseline. |

## Sumber desain

[Medallion Databricks](https://docs.databricks.com/aws/en/lakehouse/medallion) mendukung pembagian tanggung jawab logis, bukan konfigurasi ClickHouse OSS. [Denormalisasi ClickHouse](https://clickhouse.com/resources/engineering/when-to-denormalize-when-to-join) menjelaskan trade-off join/storage; keputusan ini terbatas pada workload KPI yang diketahui. [Materialisasi dbt-clickhouse](https://github.com/ClickHouse/clickhouse-docs/blob/main/docs/integrations/data-ingestion/etl-tools/dbt/materializations.md), [partition key](https://clickhouse.com/docs/best-practices/choosing-a-partitioning-key), dan [primary key](https://clickhouse.com/docs/best-practices/choosing-a-primary-key) mendukung pilihan fisik yang diuji secara lokal. [DateTime64](https://clickhouse.com/docs/reference/data-types/datetime64) dan dokumentasi connector [MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html)/[PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html) menjelaskan representasi waktu. [NIST SP 800-122](https://csrc.nist.gov/pubs/sp/800/122/final) menjadi referensi pembatasan akses PII; proyek ini hanya memakai data sintetis.

---

# Katalog Model dbt Scope A — Top-up Game

**Jenis dokumen:** katalog implementasi, lineage, kualitas, dan operasi model analytics.  
**Status:** **Tahap 15 diterima pengguna dan LULUS; Tahap 16 readiness Airflow diterima pengguna.**  
**Cakupan:** dbt Core 1.12.6 dan dbt-clickhouse 1.10.3; 7 model Silver, 5 model Gold, 44 data test.  
**Tanggal verifikasi:** 15 Oktober 2026.  
**Sumber desain:** [PRD](../non-technical/06-prd.md), [ERD dan schema Scope A](../scopes/scope-a-topup-game/README.md), [KPI Scope A](../scopes/scope-a-topup-game/README.md#9-kpi-dan-kebutuhan-analitik), [POC Bronze](18-clickhouse-ingestion-scope-a-poc.md), dan [gerbang proyek](07-project-boundaries-and-gates.md).

## Ringkasan implementasi

- dbt membaca envelope CDC historis dari database `bronze`, membentuk keadaan terkini dan kontrak terkonformasi di `silver`, lalu membuat tabel serving per kebutuhan bisnis di `gold`.
- Seluruh 12 model menggunakan materialisasi dbt `table` (full refresh) dan engine ClickHouse `MergeTree()`. Model memiliki `ORDER BY` yang ditetapkan sesuai grain/filter yang digunakan; tidak ada partitioning pada tahap ini.
- Tidak ada staging table atau event-history duplikatif di Silver. Bronze tetap menyimpan rekaman CDC sumber. Silver mengubah event menjadi model bisnis terkini yang bisa dibaca dan diuji.
- SQL berjalan dari data Bronze aktual, bukan mengakses OLTP secara langsung. Deduplikasi transport memakai `(sistem_sumber, topik, partisi, offset_kafka)`; keadaan terakhir per UUID dipilih dengan posisi `(partisi, offset_kafka)`. Urutan ini mengikuti konfigurasi POC satu partition untuk tiap topic; perubahan partitioning/kontrak ordering perlu ditinjau sebelum mengubah setup.
- Field nama/email, identitas akun game tujuan, dan credential tidak disalin ke Silver atau Gold. ID pelanggan UUID sintetis hanya dipakai untuk menghitung pembelian ulang berdasarkan bulan pembelian pertama dan tetap diperlakukan sebagai identifier yang dapat ditautkan.
- Nilai `DECIMAL` di envelope Debezium datang dalam bentuk base64/binary; macro membaca signed Decimal128 dan mempertahankan skala desimal sumber sebelum perhitungan uang.

## Katalog Silver

Semua model Silver menggunakan `MergeTree()` dan materialisasi `table`. Grain memakai pasangan sumber dan UUID, karena UUID antar-sistem tidak diasumsikan unik global.

| Model | Grain / isi satu baris | Sumber dan transformasi utama | KPI / penggunaan |
|---|---|---|---|
| `pesanan_terkonformasi` | Pesanan terkini per sumber dan `id_pesanan` | CDC `pesanan`; status `op=d` dikeluarkan dari current state; email tidak dipilih; total tagihan diubah dari representasi Debezium ke desimal | Dasar penjualan, nilai pesanan, customer dan tanggal transaksi |
| `rincian_pesanan_terkonformasi` | Item terkini per sumber dan `id_rincian_pesanan` | CDC rincian; menyertakan nama/denominasi/harga snapshot saat order dan jumlah; atribut akun tujuan tidak dipilih | Analisis produk dan layanan dengan label historis yang tidak berubah saat master produk diperbarui |
| `percobaan_pembayaran_terkonformasi` | Payment attempt terkini per sumber dan `id_percobaan_pembayaran` | CDC attempt; status, metode, waktu dibuat/hasil diketahui, kode kegagalan, jumlah dan ID pesanan; email tidak dibawa | KPI pembayaran, kegagalan, pending/unknown, retry, dan waktu penyelesaian |
| `pemenuhan_item_terkonformasi` | Permintaan pemenuhan terkini per sumber dan `id_permintaan_pemenuhan` | CDC permintaan + percobaan; status akhir, jumlah attempt, waktu dan durasi; ID akun tujuan tidak dibawa | Keberhasilan, kegagalan akhir, unresolved, durasi pemenuhan |
| `produk_layanan_terkonformasi` | Produk digital terkini per sumber dan `id_produk_digital` | CDC produk; kode, jenis, nama, layanan dan harga saat ini | Lookup untuk pengelompokan produk saat tidak tersedia snapshot di fakta |
| `layanan_terkonformasi` | Layanan terkini per sumber dan `id_layanan_digital` | CDC master layanan; hanya atribut klasifikasi produk | Pengelompokan layanan/game |
| `metode_pembayaran_terkonformasi` | Metode pembayaran terkini per sumber dan `id_metode_pembayaran` | CDC master metode; kode dan label | Penjelas hasil pembayaran di Gold |

Model tidak memakai `ReplacingMergeTree` untuk memilih versi. SQL memilih versi lebih dulu dari histori Bronze, mengeluarkan delete dari hasil keadaan terkini, lalu menulis hasil penuh ke tabel `MergeTree`. Dengan begitu pembacaan tidak bergantung pada merge latar belakang atau `FINAL`.

## Katalog Gold

Gold adalah serving layer terdenormalisasi dengan satu grain per tabel, bukan star schema atau satu flat table universal. Model menggabungkan Silver hanya dalam lingkup yang dibutuhkan dan menghitung metrik sebelum disajikan.

| Model | Grain | Metrik/keputusan yang didukung | Catatan penggunaan |
|---|---|---|---|
| `penjualan_harian` | Tanggal WIB × sumber × zona asal × mata uang | Jumlah order berhasil dibayar, nilai penjualan, dan AOV (KPI-01/KPI-04) | Order dihitung sekali, tidak dijumlah ulang per item atau attempt |
| `penjualan_produk_harian` | Tanggal WIB × sumber × zona asal × layanan × produk × denominasi | Unit, jumlah order yang mencakup produk, nilai item (KPI-05) | Nama produk mengacu pada snapshot saat pembelian; bukan laba bersih dan tidak mengurangi penyesuaian yang belum dimodelkan |
| `pembayaran_harian` | Tanggal attempt WIB × sumber × zona asal × metode pembayaran | Success/failure/pending/unknown, rasio terminal, order paid/tried/retry dan conversion (KPI-02) | Jumlah order per metode/tanggal bisa non-additive; jangan menjumlahkannya lintas metode/tanggal untuk total unik tanpa kalkulasi ulang |
| `pemenuhan_harian` | Tanggal permintaan WIB × sumber | Permintaan, sukses/gagal/unresolved, success rate terminal, jumlah attempt, rata-rata dan median durasi sukses (KPI-03) | Unresolved tidak diperlakukan sebagai sukses atau gagal terminal |
| `pembelian_ulang_kohor_30_hari` | Bulan pembelian pertama WIB × sumber | Jumlah pelanggan baru, pelanggan yang kembali belanja dalam 30 hari, tingkat pembelian ulang, status masa pengamatan (KPI-06) | Tingkat tersedia setelah masa pengamatan 30 hari lengkap; ID pelanggan tidak diekspos di Gold |

KPI-07 margin/laba kotor tetap ditunda hingga cost sintetis dan definisinya disetujui secara lintas scope. KPI-08 cancel/refund belum dihitung karena lifecycle tersebut belum ada di data. Gold tidak membuat tabel khusus untuk dua metrik itu.

## Waktu, uang, lineage, dan governance

- Parsing waktu transaksi mempertahankan instant dari payload sumber. Tanggal laporan di-bucket dalam `Asia/Jakarta` (WIB); runtime pipeline lokal juga beracuan WIB. WITA/WIT adalah atribut wilayah transaksi yang telah ditangkap sumber, bukan zona untuk menggeser ulang instant event.
- Konversi uang mengikuti scale field sumber dan memakai representasi decimal, bukan floating point. IDR adalah mata uang simulasi awal.
- Lineage dbt: delapan source table yang dikonsumsi di Bronze → model Silver yang merepresentasikan entitas/konteks → model Gold → KPI terkait. Dua belas tabel Bronze tetap tersedia; tidak semua dibaca langsung karena misalnya tabel customer/target game tidak diperlukan untuk KPI saat ini.
- dbt catalog YAML memuat deskripsi model/kolom dan test. dbt graph menjadi lineage model; identitas event/source tetap dapat ditelusuri ke metadata Bronze. POC ini belum mengirim lineage ke katalog eksternal.
- Owner belum ditetapkan sebagai individu karena repo belum mencatat penugasan. **Business owner:** pemilik definisi KPI Scope A (penetapan personel terbuka). **Technical/data steward:** maintainer analytics proyek (penetapan personel terbuka). **Platform operator:** operator lokal stack (penetapan personel terbuka). Jangan menganggap role tersebut telah diberikan ke orang tertentu.
- Klasifikasi data saat ini sintetis. Bronze dapat memuat contact PII sintetis dan dibatasi; Silver/Gold menghilangkan contact dan atribut akun target yang tidak diperlukan. Jika sumber nyata ditambahkan, kontrak capture, masking, akses, retensi, dan deletion wajib disetujui sebelum ingest.

## Kualitas dan rekonsiliasi

Build menghitung **12 model + 44 data test = 56 node**. Dua full refresh berurutan pada 15 Oktober 2026 selesai dengan `PASS=56`, `WARN=0`, `ERROR=0`, `SKIP=0`.

Tes meliputi:

- kolom kunci/grain tidak null dan grain unik di Silver/Gold;
- pemeriksaan metadata model Silver terhadap nama field yang termasuk PII;
- rekonsiliasi jumlah dan nilai order dibayar Gold terhadap Silver;
- kontrak batch generator `demo-001` per sumber: pesanan, rincian, attempt pembayaran, pembayaran sukses/gagal, dan permintaan fulfillment;
- uniqueness untuk grain serving penjualan, produk, pembayaran, dan fulfillment.

Kesalahan awal pada tes generator mengungkap bahwa kode sumber generator PostgreSQL menggunakan awalan `sim-postgres-…`, sedangkan dimensi source di analytics bernama `postgresql`. Tes diperbaiki agar mengikuti kontrak generator yang ditemukan di `scripts/generate_scope_a.py`; semua build setelah perbaikan lulus. Ini adalah bukti pemetaan aktual, bukan perubahan pada generator.

Waktu build sekitar 4.4–4.8 detik per full refresh pada volume demo lokal. Angka tersebut **bukan benchmark**, SLA, atau proyeksi pertumbuhan. Tes ini juga bukan validasi kapasitas semua service aktif bersamaan.

## Operasi dan batas hasil

- Versi: dbt Core `1.12.6`, dbt-clickhouse `1.10.3`, ClickHouse OSS `26.8.21.10`.
- Konfigurasi profile memakai `CLICKHOUSE_PASSWORD` dari environment proses. Nilai secret hanya dibaca dari file secret lokal oleh wrapper eksekusi; jangan menaruhnya pada YAML, shell history, log, atau dokumen.
- Jalankan `dbt build` dari folder `dbt` setelah ClickHouse tersedia dan environment secret tersetel dengan aman. Perintah membangun ulang Silver/Gold serta menjalankan tests; Bronze tidak ditulis oleh model dbt.
- Pada tahap ini ClickHouse memerlukan Kafka sebagai dependency deklaratif Compose. Keduanya dinyalakan hanya untuk build dan dihentikan normal setelah verifikasi; volume dipertahankan.
- Pada checkpoint Tahap 15, DAG/dashboard belum termasuk bukti uji; keduanya kemudian lulus di [Tahap 16](20-airflow-scope-a.md) dan [Tahap 17](21-metabase-scope-a.md). Benchmark skala besar, privilege produksi, incremental, dan durability host mati mendadak tetap tidak diklaim.
- Graphify tidak mem-parse SQL karena parser SQL tidak tersedia. Pekerjaan ini digrounding ke DDL Scope A, payload CDC yang benar-benar mendarat, generator, KPI yang disetujui, serta graph lineage dbt; jangan menyebut Graphify sebagai validator SQL.

## Checkpoint

**Kriteria teknis Tahap 15: LULUS dan diterima pengguna.** Keputusan model/materialisasi/engine sudah diterapkan sesuai desain yang disetujui; model berjalan dua kali dan kualitas/reconciliation lulus. **Tahap 16 — happy path dan recovery error-query pada schema scratch lulus**, sesuai bukti pada [catatan Airflow](20-airflow-scope-a.md). Recovery process kill/host/storage belum diuji.

Keputusan terbuka yang tidak menghalangi hasil Tahap 15: penetapan individu untuk owner/steward/operator; strategi incremental jika full refresh kelak terbukti mahal; perluasan data/cakupan untuk KPI-07 dan KPI-08. Tidak ada keputusan tersebut yang diimplementasikan dengan asumsi.
