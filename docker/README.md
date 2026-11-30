# Fondasi Docker lokal

**Status:** Tahap 7–18 **lulus teknis untuk setup/POC/E2E sintetis lokal**; penerimaan bisnis menunggu review pengguna dan tidak ada klaim production-ready. Stack Compose khusus portofolio **DISETUJUI (D-21)**. Lihat [rencana teknis dan C-6f](../docs/technical/03-stage-plan-and-checkpoints.md#c-6f--release-dan-verifikasi-e2e-lokal-ab-c-29-oktober-2026), [catatan Airflow](../docs/technical/06-airflow-orchestration.md), dan [catatan Metabase](../docs/technical/07-metabase-and-dashboard-design.md).

## Arah adaptasi ETL-sevima

Repo ETL-sevima memisahkan Compose/Docker, DAG Airflow, proyek dbt, dan SQL. Portofolio ini mengadaptasi pemisahan tanggung jawab dan kebersihan konfigurasi, tetapi tidak menyalin Compose/Dockerfile ETL-sevima karena susunan layanan dan jalur batch-nya berbeda dari CDC lokal.

`compose.yaml` adalah entry point tunggal. Setiap service ditambahkan saat tahap pemiliknya aktif dengan profile eksplisit. Airflow dan dbt masuk pada tahap masing-masing, bukan pada fondasi awal. Jangan menjalankan stack penuh; pilih hanya profile yang sedang dikerjakan.

## Inventaris server database pengguna dan keputusan stack

Pengguna melaporkan memiliki Compose MySQL terpisah untuk belajar Apache Superset dengan konfigurasi yang dibagikan: `mysql_local`, image `mysql:8`, port `3306:3306`, database `sekolah`, volume `mysql_data`. Inventaris Docker read-only 13 Oktober 2026 mengonfirmasi container `mysql_local` ada dan berhenti, port 3306 terikat ke semua interface, volume `mysql_mysql_data`. Config server/binlog dan isi database tidak diperiksa. Tidak ada service pengguna yang dinyalakan atau diubah.

Proyek memiliki `mysql-oltp` pada `127.0.0.1:13306` dengan volume `porto-dwh_mysql_scope_a_data`, serta `postgres-oltp` PostgreSQL 18.6 pada `127.0.0.1:15432` dengan volume `porto-dwh_postgres_scope_a_data`. Keduanya berada di Compose portofolio dan telah dihentikan normal setelah penerapan DDL; volume persisten dipertahankan. Isolasi ini adalah keputusan pengguna di D-21, bukan duplikasi yang belum diputuskan.

Koreksi inventaris: lima container PostgreSQL lama berhenti: `docker-airflow-db-1` (`postgres:16-alpine`), `postgres-db` (`postgres:15`, port semua interface 5435, volume persisten dan init SQL mount), `postgres-airflow` (`postgres:15`, internal; label Compose menunjukkan service metadata Airflow), `postgres` (`postgres:latest`, port semua interface 5433), dan `superset_db` (`postgres:16`). Belum ada konfigurasi atau isi database yang diperiksa. Semuanya milik stack lain dan tidak akan dipakai bersama atau diubah oleh portofolio.

Docker Engine 28.4.0 menyediakan 12 CPU dan sekitar 7.71 GiB untuk Docker; pada pemeriksaan host tersisa sekitar 1.40 GiB RAM bebas dan disk C: sekitar 65.44 GiB bebas. Semua database yang tercantum berhenti. Ringkasan storage Docker: 51.84 GB image dan 20.3 GB volume. Tidak ada image, container, atau volume yang dibersihkan. RAM menjadi perhatian utama untuk menjalankan beberapa database bersamaan; disk saat pemeriksaan masih longgar.

Sebelum tahap pemilihan sumber OLTP dan CDC (Tahap 12–13):

- Periksa dahulu fungsi dan kesiapan server MySQL/PostgreSQL pengguna dengan konfigurasi CDC yang dibutuhkan. Untuk MySQL, verifikasi versi server aktual, binary log, format/row image, server identity, retensi, akun CDC, serta dampak konfigurasi server-global kepada database `sekolah`; jangan menganggapnya siap dari file Compose/container metadata.
- Untuk PostgreSQL, tentukan kandidat yang memang sumber OLTP. Verifikasi versi, `wal_level=logical`, kapasitas slot/sender, hak user replication, dan dampak slot yang dapat menahan WAL bila connector berhenti lama.
- Pemeriksaan konfigurasi server lama memerlukan service terkait berjalan dan query konfigurasi; jangan menyalakannya tanpa checkpoint khusus. Service PostgreSQL proyek sudah selesai diterapkan dan saat ini berhenti.
- Dasar pemeriksaan: [prasyarat Debezium MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html) menyebut binary log, format ROW, row image FULL, server ID unik, retensi, dan privilege connector; [prasyarat Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html) memerlukan logical decoding/slot serta hak yang sesuai; [PostgreSQL 15 logical replication settings](https://www.postgresql.org/docs/15/logical-replication-config.html) menjelaskan `wal_level=logical` dan kapasitas slot/sender. Sumber tersebut menetapkan kebutuhan connector, bukan membuktikan container lokal ini sudah memenuhi konfigurasi.
- Bandingkan isolasi, konektivitas container, resource aktual, dan risiko bagi database pengguna. Menggunakan satu server untuk beberapa database dapat menghemat resource jika persyaratan teknis dan operasional cocok; server terpisah memberi isolasi namun menggandakan pemakaian resource. Ini evaluasi proyek, bukan aturan universal.
- Jangan start/stop, mengubah Compose, membuat database, atau mengubah data/konfigurasi pada service pengguna tanpa persetujuan eksplisit. Service MySQL proyek yang ada jangan dihapus atau volumenya direset tanpa tahap dan persetujuan terpisah.

Satu file `compose.yaml` tidak berarti semua service harus dinyalakan sekaligus. Compose mendukung profiles untuk mengaktifkan subset service. Service dapat didefinisikan satu per satu sesuai checkpoint pemilik tahap, lalu tetap berada pada satu entry point; layanan yang sudah ada di host harus dinilai sebelum mendefinisikan duplikat proyek.

**DISETUJUI pada D-21:** kelola service OLTP MySQL dan PostgreSQL portofolio sebagai container proyek terpisah di satu Compose bersama Kafka, Kafka Connect/Debezium, ClickHouse, dan komponen lain. Container stack lain tetap dibiarkan; jalankan hanya profile/service portofolio yang diperlukan. PostgreSQL Scope A menggunakan image 18.6 dan volume `porto-dwh_postgres_scope_a_data`; penerapan Tahap 9 lulus. Pengukuran menunjukkan image baru sekitar 635 MB dan volume setelah schema sekitar 49.06 MB. Pemakaian RAM end-to-end masih perlu diuji sebelum semua service berjalan bersama.

## Kafka lokal (Tahap 11)

Broker lokal `apache/kafka:4.1.2` dalam profile Compose `kafka` **LULUS** untuk readiness dan publish/consume. Pilihan satu node KRaft, listener, volume, batas resource, uji, alasan pemilihan versi, dan batas non-produksi tercatat di [catatan streaming CDC](../docs/technical/04-streaming-cdc-bronze.md) dan [ADR-003](../docs/technical/adr/ADR-003-local-kafka-broker.md). Kebijakan lokal saat ini: retensi waktu 168 jam (7 hari) dan batas byte tak terbatas; Compose mengekspose `PORTO_KAFKA_LOG_RETENTION_HOURS` dan `PORTO_KAFKA_LOG_RETENTION_BYTES` dengan default yang sama. Contoh override PowerShell sebelum `docker compose up`:

```powershell
$env:PORTO_KAFKA_LOG_RETENTION_HOURS = '168'
$env:PORTO_KAFKA_LOG_RETENTION_BYTES = '-1'
```

Ubah nilainya sesuai replay window dan kapasitas pada setup lokal berikutnya; perubahan hanya berlaku setelah Kafka dibuat ulang. Jangan menganggap default lokal sebagai kebijakan produksi: deployment produksi perlu nilai per lingkungan, storage/alerting, replication/availability, serta replay dan recovery window yang disetujui. Bronze sengaja tidak memiliki TTL: publisher mencocokkan histori sumber/CDC untuk validasi baseline. Jangan menghapus Bronze secara berkala sebelum ada mekanisme arsip/baseline yang dapat dipulihkan dan konsisten. Runtime saat checkpoint 29 Oktober: Kafka volume 39 MiB, Bronze 2.964 row/1,24 MiB, tanpa TTL; angka ini snapshot sintetis, bukan proyeksi pertumbuhan. Runtime Debezium/Kafka Connect lulus Tahap 12 dan CDC dua sumber lulus Tahap 13; catatan tiap tahap menjelaskan connector, event, dan pemulihan.

## Debezium dan Kafka Connect (Tahap 12)

Runtime ditambahkan sebagai service `connect` dalam profile Compose `connect`, memakai image `quay.io/debezium/connect:3.4.3.Final` dan broker proyek melalui jaringan internal `kafka:9092`. Versi dipilih karena Debezium 3.4.3 diuji dengan Kafka 4.1.1 dan mendukung MySQL 8.4 serta PostgreSQL 18; broker proyek 4.1.2 tetap harus dibuktikan melalui readiness lokal. Rincian keputusan dan sumber ada di [ADR-004](../docs/technical/adr/ADR-004-debezium-connect-runtime.md).

Expose REST API hanya pada `127.0.0.1:18083`; endpoint ini belum memakai autentikasi. Batas awal Connect 1 CPU/768 MiB RAM dengan heap 256–384 MiB. State config/offset/status disimpan di internal topics Kafka, bukan volume Connect. Topic internal itu bukan event CDC.

Jalankan dengan profile Kafka dan Connect bersama:

```powershell
docker compose --profile kafka --profile connect up -d kafka connect
docker compose --profile kafka --profile connect ps
Invoke-RestMethod http://127.0.0.1:18083/connector-plugins
Invoke-RestMethod http://127.0.0.1:18083/connectors
```

Tahap 12 hanya memverifikasi runtime dan plugin. Connector dan snapshot hanya dilakukan sebagai bagian Tahap 13 setelah checkpoint tahap itu disetujui. Stop normal tanpa menghapus volume:

```powershell
docker compose --profile kafka --profile connect stop connect kafka
```

Status konfigurasi dan hasil checkpoint ada di [setup streaming CDC](../docs/technical/04-streaming-cdc-bronze.md). Readiness lulus 14 Oktober 2026: API Connect merespons, kedua plugin terdeteksi, daftar connector kosong, lalu Kafka/Connect dihentikan normal dengan volume tetap ada.

## CDC OLTP Scope A (Tahap 13)

Tahap 13 hanya memakai `mysql-oltp` dan `postgres-oltp` yang dedicated untuk portofolio. Container lama pengguna tetap tidak dipakai. Konfigurasi Compose menetapkan MySQL binlog aktif dengan `ROW`/`FULL` dan source `server_id=5401`; Debezium memakai client ID `5402`. PostgreSQL memakai `wal_level=logical`; kapasitas sender/slot masing-masing 10.

Nilai MySQL yang diverifikasi: `log_bin=1`, `binlog_format=ROW`, `binlog_row_image=FULL`, masa retensi 30 hari; akun CDC memakai `SELECT` terbatas ke database proyek dan privilege binlog/snapshot yang diperlukan. PostgreSQL: `wal_level=logical`, sender/slot limit 10; role replication dan publication `porto_scope_a` dibatasi ke 12 tabel. Kedua connector menghasilkan 12 topic snapshot, update/delete terbukti, pause/resume serta restart/catch-up teruji. Connector dijeda dan stack dihentikan normal; offset Kafka, slot PostgreSQL dan volume dipertahankan. Rincian bukti ada di [catatan streaming CDC Bronze](../docs/technical/04-streaming-cdc-bronze.md).

File secret connector ada di `.secrets/mysql_cdc_credentials` dan `.secrets/postgres_cdc_credentials`, diabaikan Git, dan dibaca Kafka Connect melalui FileConfigProvider yang dibatasi ke `/run/secrets`. File tersebut belum dipakai untuk akun aktif.

Rincian, bukti, dan kriteria lulus ada di [setup streaming CDC Bronze](../docs/technical/04-streaming-cdc-bronze.md). Snapshot, perubahan/delete, pause/resume, restart, dan catch-up lulus. Slot PostgreSQL dipertahankan; saat startup berikutnya, pantau lag/WAL hingga connector catch-up.

## ClickHouse dan ingestion Scope A (Tahap 14)

Service `clickhouse` memakai image `clickhouse:26.8.21.10-jammy`, profile `clickhouse`, database `bronze`, `silver`, dan `gold`, port loopback `127.0.0.1:18123` (HTTP) dan `127.0.0.1:19000` (native), volume `clickhouse_data`, limit 1 CPU/1 GiB, dan secret lokal `.secrets/clickhouse_password`. Kafka Engine memakai broker internal `kafka:9092`; nyalakan kedua profile hanya saat Tahap 14 dilanjutkan:

```powershell
docker compose --profile kafka --profile clickhouse up -d kafka clickhouse
docker compose --profile kafka --profile clickhouse ps
```

DDL POC ada di `docker/clickhouse/poc/001-scope-a-bronze-cdc.sql`; jangan jalankan ulang ke target aktif sebelum mempertimbangkan posisi consumer dan risiko duplikasi. Bronze memakai satu target `MergeTree` per entitas; materialized view mengalirkan antrean Kafka ke target, bukan menjadi tempat simpan baris. `fsync_after_insert` dan `fsync_part_directory` dikonfigurasi pada target untuk memitigasi celah durability yang didokumentasikan ClickHouse, tetapi belum membuktikan power-loss safety.

**Catatan checkpoint:** POC membentuk 12 target, 12 queue, dan 12 view; restart normal serta replay pesanan lulus. Untuk `layanan_digital`, 10 record dibaca dan 8 event bisnis mendarat; dua sisanya adalah null tombstone setelah event delete dan bukan perubahan bisnis tambahan. Kedua event `op=d` tetap tersimpan. Service dihentikan normal setelah pekerjaan uji:

```powershell
docker compose --profile clickhouse --profile kafka stop clickhouse kafka
```

Volume `clickhouse_data` dan topic CDC tidak dihapus. Hasil lengkap dan batas klaim ada di [catatan streaming CDC Bronze](../docs/technical/04-streaming-cdc-bronze.md).

## Konvensi lokal

- Gunakan `.env.example` sebagai daftar variabel non-rahasia. Buat `.env` lokal untuk nilai yang dibutuhkan layanan; `.env` dan override lokal diabaikan Git.
- Jangan menaruh password, token, data transaksi, atau file volume lokal di repo. Data demo seluruhnya sintetis.
- Layanan yang menyediakan port host hanya boleh dipublikasikan ke `127.0.0.1` kecuali ada keputusan eksplisit lain.
- Gunakan `TZ=Asia/Jakarta` untuk log/proses teknis bila image mendukungnya. Nilai itu tidak menggantikan semantik instant transaksi atau zona waktu asal WIB/WITA/WIT.
- Gunakan volume bernama untuk data persisten. Perintah yang menghapus volume tidak menjadi bagian dari prosedur stop normal; prosedur reset harus ditetapkan pada tahap layanan terkait.
- Jalankan hanya profile/layanan pada tahap aktif. Jangan menyalakan seluruh stack bersamaan; ukur RAM/CPU setelah tiap layanan sebelum menambahkan layanan yang bergantung padanya.
- Pin versi image saat definisi layanan ditambahkan, memakai matriks kompatibilitas resmi pada tahap tersebut. Jangan memakai `latest` untuk layanan proyek.

## MySQL — Scope A: Top-up Game (Tahap 8)

- Image: `mysql:8.4.11-oraclelinux9`, tag patch resmi pada seri 8.4 LTS. Seri LTS dipilih untuk perilaku yang lebih stabil; Docker Official Image saat pemeriksaan mencantumkan tag 8.4.11. Ini kandidat teknis yang cocok dengan baseline DDL MySQL 8.4; kompatibilitas CDC tetap diperiksa pada tahap Debezium.
- Profile: `oltp-mysql`; service: `mysql-oltp`; database: `oltp_topup_game`.
- Akses host hanya melalui `127.0.0.1:13306`; operasional database memakai WIB (`+07:00`). Kontrak DDL tetap menulis nilai instant ke `DATETIME(6)` dalam UTC eksplisit.
- Batas awal service berdasarkan kapasitas aktual lokal: 1 CPU dan 1 GiB RAM. Ini batas untuk service MySQL saja, bukan klaim bahwa seluruh stack aman dinyalakan bersama.
- Data tersimpan pada volume bernama `mysql_scope_a_data`. `down` menghentikan service tanpa menghapus volume; jangan gunakan `down -v` sebagai stop rutin.
- Password root dibuat lokal di `.secrets/mysql_root_password` dan dipasang sebagai file-backed Compose secret. `.secrets/` diabaikan Git. Jangan menyalin password ke command, dokumen, atau log.

Perintah siklus hidup:

```powershell
docker compose --profile oltp-mysql up -d mysql-oltp
docker compose --profile oltp-mysql ps
docker compose --profile oltp-mysql logs --tail 100 mysql-oltp
docker compose --profile oltp-mysql stop mysql-oltp
```

Service dianggap siap saat healthcheck `mysqladmin ping` berstatus healthy. Setelah verifikasi tahap, hentikan dengan `stop` agar resource host tersedia; volume tetap ada untuk restart dan pemeriksaan berikutnya. Untuk reset volume atau mengganti credential pada data directory yang sudah terinisialisasi, buat langkah pemulihan terpisah dan tinjau dampaknya terlebih dahulu.

**Rujukan versi:** [model rilis MySQL LTS/Innovation](https://dev.mysql.com/doc/refman/8.4/en/mysql-releases.html), [tag Docker Official Image MySQL 8.4.11](https://hub.docker.com/_/mysql/).

## Airflow lokal — DWH Analytics (Tahap 16, mode aktif Event-Driven)

- Profile `airflow` menambahkan metadata PostgreSQL terpisah, API server, scheduler, DAG processor, dan satu image Airflow/dbt. Image metadata memakai tag PostgreSQL 18.6 yang sudah ada; volume metadata dan container tetap khusus Airflow.
- DAG aktif `dwh_analytics_refresh` beroperasi dalam mode *event-driven* (`schedule=None` via default `DWH_ANALYTICS_INTERVAL_SECONDS=0`). Pendekatan jadwal berkala (`60s`) dicatat sebagai opsi pengembangan masa depan di [catatan Airflow](../docs/technical/06-airflow-orchestration.md#hal-terbuka-dan-pola-eksekusi).
- Airflow image lokal `porto-dwh-airflow:3.3.2-dbt1.12.6` tercatat 3.68 GB pada Docker. Inventaris image berubah sekitar +4.03 GB saat build; ukur kembali karena Docker dapat memakai shared layers.
- Batas RAM per container: metadata 512 MiB, API 512 MiB, scheduler 768 MiB, DAG processor 384 MiB; total plafon 2,176 MiB, bukan reservasi. Snapshot penggunaan aktual saat readiness sekitar 753 MiB. RAM host bebas sempat turun dari 2.92 GiB sebelum start menjadi sekitar 615 MiB saat semua service aktif; seluruh service kemudian dihentikan normal. Volume tetap dipertahankan. Jalankan profile ini ketika beban host rendah dan ukur ulang.
- Secret Airflow lokal dibuat dengan `python scripts/pipeline/init_airflow_secrets.py`; helper tidak menimpa file yang ada. Secret dan nilai rahasia dikecualikan dari Docker build context dan Graphify.
- UI lokal menggunakan Simple Auth Manager bawaan (development/testing) dan hanya bind ke loopback. Password acak disimpan di volume `airflow_auth_data`; pengguna dapat membacanya langsung dengan `docker compose --profile airflow exec airflow-api-server cat /opt/airflow/simple_auth_manager_passwords.json.generated`. Jangan expose port ini ke jaringan publik atau menyalin password ke log/dokumen.
- Setelah kapasitas memadai, perintah build/start/readiness/stop dan validasi tercantum di [catatan Airflow](../docs/technical/06-airflow-orchestration.md). Jangan trigger/unpause DAG pada tahap readiness.

## Metabase lokal — Scope A: Top-up Game (Tahap 17)

- Profile `metabase` mengaktifkan hanya Kafka, ClickHouse, dan Metabase. ClickHouse memerlukan Kafka; OLTP, Connect/Debezium, dan seluruh service Airflow tidak ikut aktif.
- Image dipatok ke `metabase/metabase:v0.63.18.x`. Driver ClickHouse tersedia di bundle Metabase 54+; tidak ada plugin eksternal.
- UI dibatasi ke `127.0.0.1:13000`; data aplikasi H2 disimpan pada volume `metabase_data`. H2 sesuai untuk demo lokal, bukan produksi. Backup volume sebelum upgrade; jangan gunakan `down -v`.
- `metabase_reader` memiliki GRANT `SELECT` hanya ke `gold.*` dan katalog yang diperlukan. Profil menggunakan `readonly=2` karena driver mengubah setting pada query baca; DDL/DML tidak diberi GRANT. Constraints membatasi query ke 60 detik, 512 MiB, dan 2 thread. Kredensial berada di `.secrets/metabase_clickhouse_password`; konfigurasi ClickHouse menyimpan hash saja.
- Batas Metabase: 1 CPU/1 GiB RAM. Pengukuran akhir sebelum checkpoint: Metabase ~945 MiB, ClickHouse ~692 MiB, Kafka ~406 MiB; RAM bebas host sekitar 0,67 GiB saat profile aktif. Profile kemudian dihentikan normal. Pada 15 Oktober 2026 profile dinyalakan kembali atas permintaan pengguna; setelah recovery migration lock, endpoint `/api/health` sehat dan stack saat ini dibiarkan menyala agar dashboard dapat dibuka. Gunakan on-demand; sebelumnya stop normal mengembalikan RAM bebas host sekitar 1,86 GiB.
- Dashboard ID 2 menampilkan enam visualisasi line/bar: penjualan harian, produk, pembayaran, pemenuhan, pembelian ulang pelanggan, dan AOV terpisah. Query tanpa filter menghasilkan 4/4/4/4/2/4 baris; filter tanggal dan sumber diuji pada semua kartu, wilayah pada empat kartu yang mendukungnya. Uji wilayah mengubah nilai agregat penjualan sesuai zona; filter satu hari pada pembelian ulang dapat kosong jika tidak mencakup tanggal awal bulan pembelian pertama. Hak `metabase_reader` dibatasi ke SELECT Gold/katalog; database contoh bawaan tidak digunakan proyek dan dibiarkan. Volume `metabase_data` dipertahankan. Tahap ini tidak menjalankan DAG Airflow.
- Recovery H2: bila log menyebut `Database has migration lock`, hentikan Metabase, cadangkan volume, lalu jalankan perintah resmi `migrate release-locks` dengan `MB_DB_FILE` diarahkan ke `/metabase-data/metabase/metabase` (sesuai pemetaan volume dan startup script). Jangan menghapus volume. Backup recovery tanggal 15 Oktober 2026 berada di `.secrets/backups/metabase-repair-backup-2026-10-15/`.

## Lifecycle Compose

Compose akan diletakkan di root repo (`compose.yaml`) agar satu entry point dipakai lintas tahap. Definisi setiap layanan/profile ditambahkan ketika tahap layanan itu aktif. Tahap layanan harus mendokumentasikan perintah start/stop, health/readiness check, volume yang dipakai, cara melihat log, dan prosedur pemulihan. Stop normal tidak menghapus volume. Jangan jalankan perintah reset/penghapusan data di luar tahap yang disetujui.


