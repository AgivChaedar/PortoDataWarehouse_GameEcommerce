# Setup Kafka lokal — Tahap 11

**Status:** **LULUS — 13 Oktober 2026.** Broker readiness dan publish/consume lokal tervalidasi.  
**Jenis dokumen:** catatan teknis dan operasi service Kafka proyek.  
**Service:** `kafka` dalam [Compose proyek](../../compose.yaml), profile `kafka`.  
**Keputusan:** [ADR-003 broker lokal](adr/ADR-003-local-kafka-broker.md).  
**Batas:** broker dan pesan readiness sintetis saja. Debezium, Kafka Connect, connector, topic CDC, ClickHouse, dan CDC end-to-end belum dijalankan.

## Tujuan

Menyediakan broker Kafka lokal sebagai komponen dalam satu stack Compose portofolio. Tahap ini menguji readiness, listener, topic, key, serta aliran satu pesan sintetis dari producer ke consumer. Tidak ada transaksi demo atau data pribadi yang dikirim ke Kafka.

## Pilihan konfigurasi dan alasan

| Bagian | Pilihan | Alasan dan batas |
|---|---|---|
| Image | `apache/kafka:4.1.2` (JVM) | Image resmi Apache dan patch dipin. Versi ini berada pada minor 4.1 yang menjadi basis Kafka Debezium 3.4; kompatibilitas final Connect/connector tetap diuji pada Tahap 12. |
| Mode | Satu node KRaft `broker,controller` | Ringkas untuk development satu laptop. Bukan HA atau konfigurasi produksi. |
| Listener Docker | `kafka:9092` | Alamat internal untuk Connect dan service berikutnya di network Compose. |
| Listener host | `127.0.0.1:19092` | Dibatasi ke loopback; tidak membuka broker ke interface jaringan lain. Controller tidak dipublikasikan ke host. |
| Waktu | `TZ=Asia/Jakarta` | Hanya untuk operasi/log yang mendukung timezone. Metadata record Kafka tetap timestamp epoch; event time bisnis dibawa sebagai field terpisah. |
| Penyimpanan | Named volume `porto-dwh_kafka_data` pada `/var/lib/kafka/data` | Log dan metadata broker bertahan setelah `stop` normal. Image Apache menyediakan direktori ini untuk user non-root `appuser`. |
| Resource | CPU 1; RAM 640 MiB; heap `-Xms256m -Xmx384m` | Batas awal simulasi untuk menjaga penggunaan laptop. Pemakaian aktual diukur; angka ini bukan benchmark produksi. |
| Topic readiness | `porto.kafka.readiness`, 1 partition, replication factor 1 | Probe lokal, bukan topic CDC. Retensi `3,600,000 ms` dan `1,048,576 bytes`; dijaga kecil. Auto-create topic dimatikan. |
| Keamanan | Plaintext, loopback saja | Cukup untuk uji lokal terisolasi ini. Authentication/TLS wajib dinilai sebelum akses non-lokal dan tidak diklaim tersedia pada tahap ini. |

Apache menyatakan combined KRaft lebih sederhana untuk lingkungan development, tetapi tidak disarankan di deployment kritis karena controller tidak terpisah dari broker. [Dokumentasi KRaft 4.1](https://kafka.apache.org/41/operations/kraft/). Kafka 4.1.2 tercatat sebagai rilis yang didukung; Debezium 3.4 menggunakan Kafka 4.1.1 sebagai basis dan menguji Kafka Connect 3.1 ke atas. Pemilihan minor 4.1 mengurangi jarak versi untuk tahap integrasi selanjutnya, tetapi tetap merupakan alasan desain, bukan bukti bahwa connector proyek sudah kompatibel. [Daftar rilis Kafka](https://kafka.apache.org/community/downloads/), [Debezium 3.4 tested versions](https://debezium.io/releases/3.4/), [catatan rilis Debezium 3.4](https://debezium.io/blog/2025/12/16/debezium-3-4-final-released/).

## Operasi lokal

Jalankan service saja, tanpa menyalakan seluruh stack:

```powershell
docker compose --profile kafka up -d kafka
docker compose --profile kafka ps
docker compose --profile kafka logs --tail 100 kafka
```

Healthcheck TCP memastikan listener internal menerima koneksi; readiness protokol Kafka diperiksa terpisah dengan CLI producer/consumer. Setelah validasi tahap, gunakan stop normal:

```powershell
docker compose --profile kafka stop kafka
```

Stop mempertahankan named volume. Jangan gunakan `down -v` sebagai prosedur normal karena itu menghapus metadata serta data topic.

## Bukti Tahap 11

- `docker compose --profile kafka config --quiet` lulus.
- Image `apache/kafka:4.1.2` berjalan dengan health `healthy`; listener `127.0.0.1:19092` dapat dijangkau dari host.
- Topic `porto.kafka.readiness` dibuat dan diperiksa: 1 partition, replication factor 1, leader/ISR node 1, retensi 1 jam, batas 1 MiB.
- Producer mengirim key `readiness-001` dan payload sintetis dengan `waktu_peristiwa` ber-offset `+07:00`. Consumer membaca kembali key dan payload serta mencetak timestamp record Kafka (`CreateTime`) secara terpisah.
- Log broker menunjukkan startup KRaft dan operasi consumer; tidak ditemukan kegagalan uji. Broker memakai RAM 342.1 MiB dari batas 640 MiB dan CPU 1.46% saat pengukuran sesaat. Image lokal berukuran 234,734,547 byte. RAM host bebas terukur 1.03 GiB sebelum broker dijalankan setelah dua OLTP proyek distop; sesudah pengujian 3.02 GiB bebas. Disk C: bebas 63.11 GiB sesudah image ditarik.
- Sesudah pemeriksaan, Kafka dihentikan normal. Volume `porto-dwh_kafka_data` dipertahankan. Service MySQL dan PostgreSQL proyek juga dalam status stopped; volume serta data sintetis Scope A tetap ada.

## Batas dan langkah setelah checkpoint

- Satu broker dengan replication factor 1 tidak dapat menoleransi kegagalan broker. Nilainya hanya untuk sandbox lokal.
- Topic readiness bukan kontrak penamaan/topic CDC; topic CDC, key UUID, retensi, jumlah partition, serialization, schema evolution, source identity, dan delete/tombstone akan diuji pada tahap Debezium/CDC dan POC ingestion terkait.
- Kafka Connect/Debezium, izin replication OLTP, dan kesiapan log binlog/WAL bukan bagian dari Tahap 11.
- Jangan mengklaim durability, replay, atau exactly-once ke Bronze dari keberhasilan probe ini.

---

# Setup Debezium dan Kafka Connect lokal — Tahap 12

**Status:** **LULUS — 14 Oktober 2026.** Runtime dan plugin terverifikasi; Kafka/Connect dihentikan normal dan volume dipertahankan.  
**Tahap:** 12 — Runtime Debezium dan Kafka Connect.  
**Keputusan:** [ADR-004](adr/ADR-004-debezium-connect-runtime.md).  
**Tahap sebelumnya:** [Kafka lokal — Tahap 11](15-kafka-local-setup.md).  
**Aturan:** [batas proyek dan gerbang](07-project-boundaries-and-gates.md).

## Tujuan dan batas

Tahap ini menambahkan runtime Kafka Connect dengan plugin Debezium MySQL/PostgreSQL, menghubungkannya ke broker lokal, dan membuktikan REST API serta plugin readiness.

Tahap ini tidak mendaftarkan connector sumber, mengubah konfigurasi OLTP, membuat topic CDC, mengambil snapshot, menerbitkan event bisnis, atau mengubah data sintetis. Pekerjaan tersebut milik Tahap 13 — CDC OLTP ke Kafka, setelah kesiapan sumber dan izin CDC dinilai.

## Versi dan alasan

| Komponen | Pilihan | Alasan dan batas bukti |
|---|---|---|
| Kafka broker | `apache/kafka:4.1.2` | Versi yang sudah diuji pada Tahap 11. |
| Debezium + Connect | `quay.io/debezium/connect:3.4.3.Final` | Rilis final Debezium 3.4.3 dibangun dengan Kafka Connect 4.1.1 dan diuji terhadap Kafka 4.1.1. Debezium 3.4 menguji MySQL 8.4 dan PostgreSQL 18. Broker proyek 4.1.2 berbeda satu patch; smoke test lokal berhasil. |
| Format worker | JSON Converter dengan schema aktif | Mengikuti arah event JSON Debezium yang telah disetujui; Schema Registry tidak ditambahkan. |

Sumber versi: [rilis Debezium 3.4.3](https://debezium.io/releases/3.4/release-notes), [matriks Debezium 3.4](https://debezium.io/releases/3.4/), [tutorial resmi Connect](https://debezium.io/documentation/reference/3.4/tutorial.html), dan [konfigurasi worker Kafka Connect 4.1](https://kafka.apache.org/41/configuration/kafka-connect-configs/).

## Penyimpanan state Connect

Kafka Connect menyimpan konfigurasi worker/connector, offset, dan status di internal Kafka topics. Tahap ini menetapkan nama proyek tersendiri:

| Topic internal | Isi | Konfigurasi lokal |
|---|---|---|
| `porto.connect.configs` | Konfigurasi connector yang terdaftar | 1 partition, replication factor 1 |
| `porto.connect.offsets` | Posisi pembacaan source connector | 1 partition, replication factor 1 |
| `porto.connect.status` | Status connector dan task | 1 partition, replication factor 1 |

Connect membuat internal topics ketika worker dimulai. Karena Kafka berjalan satu broker, faktor replikasi 1 wajib dinyatakan; nilai bawaan 3 dari Kafka Connect tidak valid untuk cluster ini. Konfigurasi dan offset topic memakai kebijakan compact sesuai kebutuhan state Connect. Nama-nama ini bukan topic CDC.

Tidak ada volume tambahan untuk Connect. State worker berada pada volume Kafka `porto-dwh_kafka_data`; stop normal mempertahankannya. Kehilangan/reset volume Kafka menghilangkan internal state tersebut.

## Batas resource dan jaringan

- Compose profile: `connect`; start bersama profile `kafka`.
- CPU maksimum: 1 core.
- RAM maksimum: 768 MiB; JVM heap 256–384 MiB.
- REST API host: `127.0.0.1:18083` menuju container port `8083`.
- REST API tidak memiliki autentikasi pada konfigurasi ini. Jangan bind ke interface publik; akses loopback hanya untuk penggunaan lokal.
- Timezone proses/log: `Asia/Jakarta`; ini tidak mengubah timestamp event sumber.
- `depends_on` menunggu health broker Kafka sebelum Connect dimulai.

Batas RAM adalah anggaran awal, bukan benchmark. Saat readiness dapat dijalankan, ukur penggunaan Kafka dan Connect bersamaan sebelum melanjutkan ke service lain.

## Operasi lokal

Start hanya Kafka dan Connect proyek:

```powershell
docker compose --profile kafka --profile connect up -d kafka connect
docker compose --profile kafka --profile connect ps
Invoke-RestMethod http://127.0.0.1:18083/
Invoke-RestMethod http://127.0.0.1:18083/connector-plugins
Invoke-RestMethod http://127.0.0.1:18083/connectors
```

Kriteria readiness:

1. Kafka berstatus `healthy` dan Connect mencapai readiness.
2. Endpoint `/` mengembalikan versi worker.
3. `/connector-plugins` mencantumkan class connector MySQL dan PostgreSQL Debezium.
4. `/connectors` mengembalikan daftar kosong. Connector belum boleh didaftarkan pada tahap ini.
5. Topik internal Connect ada dengan partition/faktor replikasi yang ditetapkan dan kebijakan compact yang sesuai.
6. Penggunaan CPU/RAM aktual dicatat; setelah pemeriksaan, hentikan service normal dan pertahankan volume.

Stop normal:

```powershell
docker compose --profile kafka --profile connect stop connect kafka
```

Jangan memakai `down -v` untuk stop rutin. Bila startup gagal, kumpulkan log Connect/Kafka, periksa hasil konfigurasi dan internal topics; jangan menghapus volume atau mendaftarkan ulang connector sebagai jalan pintas.

## Pemeriksaan dan bukti checkpoint

- File Compose dan keputusan teknis ditinjau terhadap kontrak Tahap 11, ADR-003, panduan boundary, dan skill `kafka-cdc-review`.
- Dokumentasi resmi Debezium/Kafka diperiksa untuk versi, database yang didukung, konfigurasi internal topics, dan contoh pemanggilan REST API.
- `docker compose config --quiet`: **lulus**.
- Image `quay.io/debezium/connect:3.4.3.Final` berhasil ditarik; ukuran image lokal 736,090,904 byte (sekitar 702 MiB).
- Kafka `apache/kafka:4.1.2` berstatus `healthy`; Connect kemudian berstatus `healthy`. REST `/` menjawab versi Kafka Connect `4.1.1`.
- `/connector-plugins` mendeteksi `io.debezium.connector.mysql.MySqlConnector` dan `io.debezium.connector.postgresql.PostgresConnector`, keduanya `3.4.3.Final`.
- `/connectors` mengembalikan daftar kosong. Tidak ada connector sumber yang didaftarkan.
- Kafka membuat `porto.connect.configs`, `porto.connect.offsets`, dan `porto.connect.status`. Setiap topic memiliki 1 partition, replication factor 1, leader/ISR sehat, dan `cleanup.policy=compact`.
- Topic bisnis CDC tidak dibuat. Topic readiness lama `porto.kafka.readiness` tetap ada.
- Pengukuran sesaat pada run akhir: Kafka 359.1 MiB/640 MiB (56.11%), CPU 13.83%; Connect 421.4 MiB/768 MiB (54.87%), CPU 11.92%. Batas gabungan 1,408 MiB; angka sesaat ini bukan benchmark.
- Startup Connect memerlukan sekitar 80–90 detik, termasuk pemindaian plugin yang dibundel dalam image. Image membawa connector lain di luar dua plugin proyek.
- Uji pembatasan `plugin.path` langsung ke direktori plugin MySQL/PostgreSQL menyebabkan `NoClassDefFoundError: io/debezium/util/IoUtil` karena dependency tidak dimuat dalam classloader yang benar. Konfigurasi dikembalikan ke default `/kafka/connect`, lalu startup dan readiness lulus ulang. Hindari pola override tersebut.
- Kafka dan Connect dihentikan normal. `docker compose ps --all` menunjukkan keduanya berhenti; volume `porto-dwh_kafka_data` masih ada. Tidak memakai `down -v`.

## Status checkpoint

**LULUS.** Runtime Connect tersambung ke Kafka 4.1.2; REST dan plugin kedua sumber siap; worker connector list kosong; internal state topics compacted; batas resource terukur; stop normal mempertahankan volume. Belum ada connector CDC atau source OLTP yang dijalankan. Tahap 13 memerlukan checkpoint pengguna tersendiri.

---

# CDC Lokal Scope A — Top-up Game

**Status:** **LULUS — 14 Oktober 2026.** Snapshot, perubahan, delete, pemulihan setelah restart, dan penghentian normal terverifikasi pada dua OLTP proyek.
**Tahap:** 13 — CDC OLTP ke Kafka.
**Scope:** Scope A — Top-up Game.
**Aturan:** [batas proyek dan gerbang](07-project-boundaries-and-gates.md), [rencana teknis](11-technical-stage-plan.md), [skill Kafka/CDC](../../.agents/skills/kafka-cdc-review/SKILL.md).

## Tujuan dan batas

Tahap ini membuktikan perubahan dari dua OLTP dedicated proyek masuk ke Kafka dengan asal sumber yang dapat dibedakan. Sumber menggunakan dua jalur sintetis independen, bukan dual-write transaksi yang sama. Connector dibatasi ke 12 tabel pada schema/database `oltp_topup_game`. Seluruh baris uji tambahan sintetis dan probe sementara sudah dihapus dari sumber.

Container belajar pengguna tidak dijalankan atau diubah. Sumber proyek hanya dipublikasikan ke loopback host; satu Compose stack menjadi entry point.

## Prasyarat database

| Sumber proyek | Konfigurasi CDC | Hasil pemeriksaan |
|---|---|---|
| MySQL 8.4.11, `oltp_topup_game` | `server_id=5401`, `binlog_format=ROW`, `binlog_row_image=FULL`, retensi 30 hari; Debezium memakai client ID 5402 | `log_bin=1`; nilai sesuai; akun CDC berhasil digunakan |
| PostgreSQL 18.6, `oltp_topup_game` | `wal_level=logical`, kapasitas `max_wal_senders=10` dan `max_replication_slots=10` | Nilai sesuai; satu slot khusus dipakai connector |

## Akun dan batas akses

MySQL memiliki akun CDC dengan `SELECT` dibatasi ke `oltp_topup_game` dan privilege Debezium yang diperlukan pada tingkat server (`RELOAD`, `SHOW DATABASES`, `REPLICATION SLAVE`, `REPLICATION CLIENT`). Host `%` hanya dapat dicapai di jaringan Compose proyek; port MySQL host tetap `127.0.0.1:13306`. PostgreSQL memakai role replication terpisah, `SELECT` pada 12 tabel Scope A, dan publication admin `porto_scope_a` yang memuat tepat 12 tabel.

Kredensial acak tersimpan pada `.secrets/mysql_cdc_credentials` dan `.secrets/postgres_cdc_credentials`, diabaikan Git, serta dibaca melalui FileConfigProvider yang dibatasi ke `/run/secrets`. Connector berhasil menggunakan referensi secret, tanpa password literal dalam template.

## Connector dan topic

Template tersimpan di [`config/connectors/mysql-scope-a.json`](../../config/connectors/mysql-scope-a.json) dan [`config/connectors/postgres-scope-a.json`](../../config/connectors/postgres-scope-a.json). Keduanya memakai `snapshot.mode=initial`, satu task, daftar 12 tabel, prefix berbeda, satu partition/replica per topic untuk broker lokal. PostgreSQL memakai `pgoutput`, slot dan publication khusus. Connector `scope-a-mysql` dan `scope-a-postgres` terdaftar; keduanya berstatus RUNNING saat pengujian.

## Bukti uji dan hasil

| Pemeriksaan | Hasil |
|---|---|
| Snapshot | Masing-masing connector menghasilkan 12 topic, satu per tabel. Sampel `pesanan` menunjukkan `op=r`, sumber/database/tabel benar, dan key UUID. |
| Perubahan PostgreSQL | Generator `cdc-postgres-01` membuat 4 order: 5 rincian, 5 percobaan pembayaran, 5 permintaan pemenuhan, 6 percobaan pemenuhan, 5 tujuan, dan 5 detail target. Topic percobaan pembayaran menunjukkan 5 update (`op=u`). |
| Perubahan MySQL | Topic percobaan pembayaran menunjukkan 5 update (`op=u`). Uji pause/resume menulis satu order saat connector dijeda; offset topic `pesanan` berlanjut hingga 9 setelah resume. |
| Pemulihan PostgreSQL | Saat connector dijeda, satu order sintetis ditulis (`cdc-postgres-restart`). Worker Connect direstart. Startup plugin memakan waktu lebih lama dari healthcheck biasa; setelah pulih connector dilanjutkan dan offset topic `pesanan` bergerak dari 8 menjadi 9. Kedua connector kembali RUNNING. |
| Delete | Baris `layanan_digital` sintetis sementara dibuat lalu dihapus terpisah pada tiap sumber. Kedua topic menghasilkan `op=d` dan tombstone null-value dengan key UUID. Probe akhir: 0 baris pada kedua sumber. PostgreSQL memakai replica identity default; delete event tidak menjamin image penuh sebelum perubahan, sehingga key menjadi rujukan penghapusan. |
| Identitas dan waktu | Source database/table dan key UUID terverifikasi. MySQL `DATETIME(6)` muncul sebagai nilai microsecond; PostgreSQL `TIMESTAMPTZ` sebagai zoned timestamp. Konversi instant dilakukan menurut semantik tipe di Silver, bukan dengan menambahkan offset secara buta. |
| Cakupan source | Kedua OLTP tetap memiliki 12 tabel; publication PostgreSQL tepat 12 tabel; tidak ada tabel di luar Scope A yang ditangkap. |
| Error handling | Tidak menyuntikkan record/schema rusak ke aliran transaksi. Pemeriksaan konfigurasi Connect menunjukkan default `errors.tolerance=none`, jadi error tidak dilewati diam-diam. DLQ bukan bagian tahap ini. |
| Lifecycle | Connector dijeda dahulu lalu Compose dihentikan normal. Service stack proyek berhenti; volume, offset, topic, slot, dan konfigurasi connector dipertahankan. Tidak ada reset volume atau penghapusan connector. |

Tahap ini tidak mengklaim exactly-once end-to-end atau durability Bronze. Retensi topic dan replay ke sink/model Bronze akan diuji pada tahap ingestion.

## Pemulihan dan risiko lokal

- Jangan reset volume atau memakai `down -v`; offset Kafka, connector state, snapshot history, dan slot harus tetap ada untuk melanjutkan.
- Slot `porto_scope_a` dipertahankan. Setelah connector catch-up, lag teramati sekitar 240 byte. Karena PostgreSQL source ikut dihentikan, WAL tidak terus bertambah saat stack mati. Saat startup berikutnya, pantau lag/ukuran WAL hingga catch-up.
- REST Connect dipublikasikan hanya di loopback dan belum memiliki autentikasi. Jangan membuka port ke jaringan luar.
- Startup worker dapat memerlukan waktu untuk memindai plugin Debezium; healthcheck `starting` beberapa puluh detik setelah restart bukan bukti kegagalan. Verifikasi status REST dan task sebelum menganggap connector siap.

## Kriteria lulus Tahap 13

1. Akun CDC dan publication terbatas sesuai kontrak Scope A tersedia.
2. Snapshot seluruh 12 tabel per sumber menghasilkan key dan source identity yang benar.
3. Create/update/delete, tombstone, waktu, posisi sumber, dan UUID terbukti; perilaku replica identity PostgreSQL dicatat.
4. Pause/resume dan restart worker melanjutkan perubahan dari posisi tersimpan; error tidak diabaikan oleh konfigurasi default.
5. Event cocok dengan transaksi generator, probe sementara bersih, dan service dihentikan aman.
6. Review skill Kafka/CDC tidak menyisakan temuan kritis untuk batas tahap ini.

**Status gate: LULUS.** Persetujuan ini hanya untuk Tahap 13; tahap berikutnya memerlukan checkpoint pengguna terpisah.

## Sumber resmi

- [Debezium 3.4 MySQL connector](https://debezium.io/documentation/reference/3.4/connectors/mysql.html): kebutuhan binlog `ROW`/`FULL`, server identity, privilege, topic, dan schema history.
- [Debezium 3.4 PostgreSQL connector](https://debezium.io/documentation/reference/3.4/connectors/postgresql.html): `wal_level=logical`, replication slot, privilege, publication `pgoutput`, snapshot, dan risiko retensi WAL.
- [Kafka Connect 4.1 configuration](https://kafka.apache.org/41/configuration/kafka-connect-configs/): ConfigProvider untuk referensi konfigurasi eksternal seperti secret dan error tolerance default.

### Perluasan CDC A/B/C — D-C16, 27 Oktober 2026

Runtime awal Tahap 13 menangkap 12 tabel Scope A. Sebelum penyelesaian DB C, live connector masih pada cakupan awal itu. D-C16 menyelaraskan dua file template dan dua config live ke 25 tabel A/B/C serta mengaktifkan metadata transaksi pada Debezium 3.4.3.Final. PostgreSQL publication dan SELECT role `debezium_cdc` diperluas ke 25 tabel; akses MySQL schema-wide sudah tersedia. Offset, topic prefix dan `snapshot.mode=initial` tidak direset.

Tabel spesifik B/C kosong sebelum aktivasi. Transaksi fixture gabungan B+C lalu dibuktikan pada tiap vendor: metadata transaction END menunjukkan 78 event lintas 24 koleksi, cleanup 66 lintas 24 koleksi, dan event row deposit berisi metadata transaction. Fixture dibersihkan; 13 tabel B/C-only nol sesudah uji. Topic transaksi muncul untuk kedua source. A tidak ditulis.

Metadata tidak retroaktif. Snapshot awal A dan transaksi terdahulu tidak memiliki metadata transaksi; baseline lama harus direkonsiliasi sebelum frontier ADR-006 digunakan. Topic retention tetap konfigurasi broker yang berlaku dan belum diukur dalam jangka panjang. Tahap ini tidak menyentuh ClickHouse Bronze atau dashboard.

---

# Tahap 14 — POC ClickHouse dan ingestion Scope A: Top-up Game

**Status:** **LULUS dan diterima pengguna — 15 Oktober 2026, untuk POC lokal Scope A.** Seluruh 12 entitas mendarat, replay, restart normal, dan jalur error diuji. Pengguna menyetujui kontrak bahwa event delete `op=d` tetap disimpan, sedangkan tombstone null-value tidak menjadi baris Bronze dan dihitung dalam rekonsiliasi sebagai marker transport. Status ini bukan klaim exactly-once atau durability power-loss.  
**Tanggal pemeriksaan:** 14 Oktober 2026.  
**Batas tahap:** local-only, data sintetis yang sudah tersimpan di topic CDC, tanpa menyalakan OLTP/Kafka Connect dan tanpa membangun model Silver/Gold.

**Tindak lanjut 20 Oktober 2026:** DDL aditif untuk kolom sumber bertipe diterapkan pada seluruh 12 tabel setelah backup definisi dan hash baris lama. Parser fixture lulus 19/19; verifikasi fisik membuktikan 86 kolom termaterialisasi, 0 mismatch envelope, dan hash historis sama. Detail end-to-end berada di [Tahap 18](22-scope-a-end-to-end.md). Uji ini tidak mengubah keputusan POC, tombstone, retensi, atau durability.

## Urutan kolom Bronze — 24 Oktober 2026

**Status: LULUS untuk penataan posisi kolom pada 12 tabel yang diperiksa.** Kolom bisnis tampil lebih dahulu mengikuti urutan ordinal **OLTP yang aktif**, kemudian 15 kolom metadata/raw yang sudah ada:

```text
sistem_sumber, topik, partisi, offset_kafka, waktu_kafka,
waktu_diterima, kunci_json, id_sumber, operasi, jenis_pesan,
waktu_sumber_ms, metadata_sumber, amplop_json, pesan_error, pesan_raw_gagal
```

Pada instance aktif saat pemeriksaan, prefix `pelanggan` adalah `id`, `kode_pelanggan`, `nama_tampilan`, `alamat_email`, `waktu_dibuat`, `waktu_diperbarui`, `nama_pengguna`; kedua OLTP memiliki urutan yang sama. `nama_pengguna` berada di belakang karena ditambahkan melalui migrasi. DDL acuan untuk instalasi baru dapat menempatkannya lebih awal; urutan file DDL bukan bukti urutan instance yang sudah dimigrasikan.

Helper `source_orders()` membaca `information_schema.columns` kedua sumber menurut `ordinal_position`, memeriksa field terhadap kontrak, dan menolak urutan bersama bila MySQL/PostgreSQL berbeda. `order_sql()` hanya menghasilkan `MODIFY COLUMN ... FIRST/AFTER` untuk kolom yang sudah ada; tidak menerapkan DDL, menambah objek/kolom, atau melakukan materialisasi. Jalur artefak aditif tetap memakai DDL acuan, sedangkan penataan instance yang ada memakai urutan kedua sumber aktif.

Pemeriksaan ulang tanpa perubahan data:

```powershell
python scripts/bronze_source_columns.py --check-order
```

`python` menjalankan helper; `--check-order` membaca layout kedua OLTP dan posisi kolom ClickHouse, lalu membandingkan urutan bisnis + 15 metadata pada seluruh 12 tabel. Layanan MySQL, PostgreSQL, dan ClickHouse harus sudah berjalan. Perintah ini hanya menjalankan query baca, tidak menyalakan service, menghasilkan file, atau mengeksekusi DDL. Hasil sukses: `tables_checked=12`, `order_mismatches=0`; bila berbeda, pemeriksaan gagal tanpa memperbaikinya otomatis.

Penerapan posisi pada 24 Oktober mempertahankan hash SHA-256 tuple seluruh nilai sebelum/sesudah, hitungan baris, envelope, tipe, dan default pada 12 tabel. Bukti ini terbatas pada urutan dan pelestarian data, bukan pengujian ulang seluruh pipeline E2E. Tidak ada view yang dihapus atau disederhanakan oleh perbaikan ini.

## Tujuan dan pilihan yang diuji

Menguji arah ADR-002: satu Kafka Engine queue per entitas logis membaca topic MySQL dan PostgreSQL, lalu materialized view menulis envelope CDC serta metadata transport ke tabel histori `MergeTree` pada database `bronze`.

Versi ClickHouse dipin ke `clickhouse:26.8.21.10-jammy`. Server memakai zona operasi `Asia/Jakarta`, port hanya terikat ke loopback (`18123` HTTP dan `19000` native), password melalui file secret lokal, volume bernama `porto-dwh_clickhouse_data`, limit 1 CPU/1 GiB. Database `bronze`, `silver`, dan `gold` dibuat; hanya database Bronze dipakai dalam POC ini.

Image dipilih dari tag patch LTS yang tersedia saat tahap ini, lalu dicatat eksplisit agar build lokal dapat diulang. Ini bukan klaim dukungan produksi. [Daftar tag resmi Docker ClickHouse](https://hub.docker.com/_/clickhouse).

## Rangkaian objek

Untuk setiap 12 tabel sumber ada tiga objek: `bronze.antrean_<entitas>` (Kafka Engine dan consumer), `bronze.alirkan_<entitas>` (materialized view tanpa penyimpanan baris sendiri), dan `bronze.<entitas>` (satu-satunya target histori, `MergeTree`). Jadi `pesanan` disimpan di `bronze.pesanan`; bukan di view atau queue.

| Bagian target Bronze | Isi POC | Tujuan |
|---|---|---|
| Identitas transport | `topik`, `partisi`, `offset_kafka`, `sistem_sumber` | Menelusuri setiap baris ke sistem dan posisi Kafka; pasangan topic/partition/offset menjadi identitas transport untuk pengecekan duplikasi. |
| Waktu | `waktu_kafka`, `waktu_diterima`, `waktu_sumber_ms` | Memisahkan waktu Kafka, waktu landing lokal WIB, dan metadata waktu sumber yang tersedia. |
| Key dan metadata CDC | `kunci_json`, `id_sumber`, `operasi`, `metadata_sumber` | Menyimpan key sumber dan metadata operasi tanpa mengubah nilai bisnis. |
| Raw | `amplop_json`, `pesan_raw_gagal`, `pesan_error` | Menjaga envelope lengkap sebagai string, serta menyediakan kolom untuk diagnostik parse. |

`amplop_json` memang masih berupa envelope JSON utuh pada POC ini; field domain belum dipecah menjadi kolom bertipe. Ini belum memenuhi bentuk Bronze source-aligned yang telah **DISETUJUI** pengguna: kolom mengikuti OLTP ditambah metadata CDC dan `sistem_sumber`. POC membuktikan jalur transport/landing, bukan DDL final. Gap ini adalah pekerjaan implementasi yang wajib ditutup sebelum Scope A dinyatakan end-to-end selesai; tidak membuka kembali keputusan desain tersebut.

Semua 12 tabel target menggunakan `MergeTree`, tanpa partisi, dengan `ORDER BY (topik, partisi, offset_kafka)`. Ini dipilih untuk menjaga identitas dan penelusuran event yang masuk per topik/offset pada workload landing saat ini; bukan rekomendasi sort key final untuk query analitik. `fsync_after_insert=1` dan `fsync_part_directory=1` dipasang untuk memperkecil celah durability yang didokumentasikan ClickHouse antara commit offset dan part target. Dampak I/O jangka panjang belum diukur, dan restart proses biasa bukan uji kehilangan daya/OS cache. [Dokumentasi Kafka Engine resmi](https://clickhouse.com/docs/engines/table-engines/integrations/kafka).

`JSONAsString` dipakai agar format landing mempertahankan seluruh dokumen JSON dalam satu string, bukan menginferensikan kolom bisnis. [Penjelasan resmi ClickHouse tentang JSONAsString](https://clickhouse.com/blog/clickhouse-newsletter-april-2022-json-json-json).

## Bukti pemeriksaan

| Pemeriksaan | Hasil |
|---|---|
| Service dan isolasi | ClickHouse `26.8.21.10` dan Kafka sehat. Hanya keduanya dinyalakan; OLTP dan Connect tetap berhenti. Port ClickHouse terikat ke `127.0.0.1`. |
| Objek | 12 tabel target `MergeTree`, 12 queue `Kafka`, dan 12 materialized view terbentuk. Database Silver/Gold dibuat tetapi belum berisi model. |
| Landing awal | Semua 12 target memiliki data. Jumlah baris: layanan digital 8; produk digital 4; detail produk isi ulang 4; pelanggan 4; metode pembayaran 6; pesanan 18; rincian pesanan 24; percobaan pembayaran 34; permintaan pemenuhan 24; percobaan pemenuhan 44; tujuan pemenuhan 24; detail tujuan isi ulang 24. |
| Asal sumber | `sistem_sumber` membedakan MySQL dan PostgreSQL; topic masing-masing dipetakan ke target entitas yang sama. |
| Identitas/duplikasi | Pada seluruh tabel, jumlah baris sama dengan jumlah unik `(topik, partisi, offset_kafka)` pada snapshot pemeriksaan. |
| UUID dan waktu | Seluruh baris landing memiliki `id_sumber`, `waktu_kafka`, `waktu_diterima`, dan `waktu_sumber_ms` terisi pada sampel ini (0 nilai null di 12 tabel). Ini hanya membuktikan ketersediaan pada sampel CDC yang diuji. |
| Operasi delete | Pada `layanan_digital`, operasi `d` teramati dari kedua sumber (masing-masing satu); kedua event delete tercatat sebagai event biasa. |
| Replay | Consumer group baru membaca ulang topic `pesanan`: 18 baris, 18 identitas offset; masing-masing 9 dari MySQL dan PostgreSQL. Objek replay sementara dihapus setelah pemeriksaan. |
| Pesan cacat | Satu pesan sintetis tidak valid pada topic uji terpisah menghasilkan satu baris dengan kolom error dan raw-message terisi. Isi pesan/error tidak dicetak. Topic dan objek uji dihapus. |
| Restart normal | ClickHouse direstart dengan Kafka tetap hidup; 12 target/queue/view tetap ada dan `pesanan` tetap 18 baris/18 offset unik tanpa error. Ini bukan simulasi crash host atau power-loss. |
| Resource saat POC | Snapshot sesaat setelah uji: ClickHouse 576.4 MiB/1 GiB dan Kafka 437.4 MiB/640 MiB. Ini bukan benchmark beban penuh. Image ClickHouse lokal dilaporkan Docker sekitar 1.2 GB ukuran unpacked; penggunaan aktual image layer pada mesin dapat berbeda. |
| Penutupan | Objek dan topic sementara telah dibersihkan; ClickHouse dan Kafka dihentikan normal setelah pemeriksaan; volume dan topic CDC asli dipertahankan. |

## Rekonsiliasi jumlah record dan tombstone

Pada replay terisolasi `layanan_digital`, metadata consumer menunjukkan **10 pesan dibaca** dan tabel landing memiliki **8 baris/8 offset unik**. Selisihnya cocok dengan bukti Tahap 13: setiap source topic memiliki satu event `op=d` dan satu tombstone null-value setelah penghapusan probe. Empat baris landing per sumber terdiri dari dua snapshot (`op=r`), satu create (`op=c`), dan satu delete (`op=d`); setiap topic berisi satu pesan tambahan, yaitu tombstone. Pemeriksaan CDC sebelumnya mengonfirmasi pola delete+tombstone pada kedua source topic `layanan_digital`.

Perilaku yang teramati dan disetujui untuk proyek ini: simpan event perubahan database termasuk `op=d`; tombstone null-value tidak menjadi baris target dan tetap dihitung dalam rekonsiliasi sebagai marker transport. Keputusan ini menjaga Bronze berisi perubahan bisnis CDC tanpa menganggap tombstone sebagai entitas/transaksi tambahan. Jika kelak ada kebutuhan audit byte-per-byte semua record transport, penyimpanan arsip terpisah memerlukan keputusan tersendiri. Bukti POC ini spesifik pada dua topic sintetis yang diperiksa.

POC ini juga belum menguji simulasi kehilangan daya/kerusakan filesystem. Pengaturan fsync hanya mitigasi yang dikonfigurasi; tidak membuktikan jaminan durability pada semua kondisi.

## Hasil gate Tahap 14

Kriteria teknis POC lokal lulus: routing dua sumber ke 12 target, source identity dan metadata waktu, operasi delete, identitas transport tanpa duplikasi pada sampel, replay, restart normal, serta jalur error untuk pesan cacat. Dua null tombstone selaras dengan output CDC Tahap 13 dan tidak muncul di target; kedua operasi delete tetap tersimpan. Pengguna menerima POC Tahap 14 pada 15 Oktober 2026 dan menyetujui kebijakan tombstone di atas. Tahap 15 dapat dimulai setelah rekomendasi strategi dbt disepakati.

## Keputusan yang tidak dibuat oleh POC

- Durasi retensi topic Kafka dan retensi Bronze.
- Retensi topic Kafka dan retensi Bronze tetap terbuka untuk tahap governance/operasi yang relevan.
- Jaminan exactly-once lintas Kafka/ClickHouse atau durability power-loss.
- DDL final field-per-field Bronze dan strategi schema evolution.
- Strategi transformasi/load dbt Bronze→Silver dan Silver→Gold dibahas pada Tahap 15.
- Model Silver dan serving Gold.

## Sumber

- [ClickHouse Kafka table engine](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka) — pola Kafka Engine/MV, metadata virtual, mode error dan pertimbangan commit/durability.
- [ClickHouse Docker Official Image](https://hub.docker.com/_/clickhouse) — tag image.
- [ClickHouse JSONAsString](https://clickhouse.com/blog/clickhouse-newsletter-april-2022-json-json-json) — penggunaan string untuk mempertahankan dokumen JSON utuh.


## Tampilan data terkini dan histori

**Kontrak aktif, 26 Oktober 2026:** schema `pemantauan` berisi **delapan view reguler**. View monitoring pertama dibuat 23 Oktober; susunan ini menggantikan versi sebelumnya. Kebutuhannya adalah hubungan **antarversi record yang sama**, bukan penelusuran FK lintas tabel. Kunci record adalah `(sistem_sumber,tabel,id_sumber)`: perubahan nama A → B tetap memakai identitas itu, dengan versi, operasi dan waktu yang membedakan peristiwanya.

| View publik | Kegunaan |
|---|---|
| `entitas_terkini` | Satu keadaan terakhir per record aktif; pilih sumber, tabel dan ID. |
| `riwayat_perubahan` | Versi record yang sama, operasi, waktu, kolom berubah, nilai sebelum dan sesudah. |
| `ringkasan_cdc` | Jumlah terkini/peristiwa/update, duplikat transport, gagal parse dan waktu pesan terakhir per sumber/tabel. |
| `pelanggan_terkini` | Kolom pelanggan bertipe untuk inspeksi langsung di DBeaver/DBCode. Tidak menjadi query tambahan dashboard. |

Empat view internal, `peristiwa_cdc`, `peristiwa_unik`, `peristiwa_urut` dan `keadaan_terkini`, menyatukan bentuk event, menghapus replay transport, mengurutkan histori dan memilih keadaan terakhir. Tidak perlu membukanya untuk penggunaan sehari-hari. View relasi lintas tabel pesanan tidak digunakan atau dipertahankan.

### Alasan memilih view reguler

Bronze sudah menyimpan histori otoritatif. View reguler dipilih sebagai kontrak baca bersama bagi Metabase dan klien database agar aturan versi, delete dan NULL tidak ditulis berbeda di setiap kartu. Ia tidak menambah salinan data persisten, proses refresh, dependency, atau limit RAM. Definisi dibuat ketika SQL setup diterapkan; hasil dihitung **saat dibaca**, sehingga peristiwa yang sudah masuk Bronze terlihat setelah refresh tanpa menunggu Airflow. Hal tersebut sesuai [semantik view reguler ClickHouse](https://clickhouse.com/docs/reference/statements/create/view).

Tabel ringkasan/materialisasi tambahan memerlukan penyimpanan dan pengelolaan pembaruan hasil. Untuk kebutuhan lokal ini, pengukuran setelah pengurangan query menunjukkan bahwa pembacaan sesuai permintaan sudah memadai pada sampel yang diuji; belum ada bukti yang membenarkan tambahan storage tersebut. Ini keputusan untuk workload proyek ini, bukan klaim view reguler selalu paling cepat. Trade-off-nya adalah komputasi saat dibaca tetap ada dan dapat meningkat bersama volume. Batas 200 baris hasil histori bukan batas biaya scan. Pengukuran dan batas perbandingannya ada di [dashboard monitoring](21-metabase-scope-a.md#dashboard-monitoring-perubahan-data).

### Kontrak histori dan pengujian

Deduplikasi transport memakai `(sistem_sumber,tabel,topik,partisi,offset_kafka)`. Versi berurutan hanya dalam satu aliran topik/partisi. Keadaan terkini memakai agregasi event terdeduplikasi langsung; ringkasan menghitung agregasi per identitas, tanpa menjalankan window histori. Delete tetap ikut pemilihan versi terakhir sebelum record dikeluarkan dari keadaan terkini; NULL terbaru tidak diganti nilai lama. Identitas lintas aliran yang urutannya ambigu ditandai dan tidak dipaksakan menjadi satu keadaan terkini.

Before MySQL digunakan bila tersedia; PostgreSQL yang tidak menyertakan before memakai event sebelumnya pada aliran yang sama. Jika tidak pernah tertangkap, nilai sebelum ditandai **Tidak tersedia**. Histori tidak mengarang peristiwa sebelum CDC aktif. Aktor/role pengubah tetap ditunda. Profil dan tujuan sintetis hanya digunakan untuk inspeksi lokal; tidak dimasukkan ke model Silver/Gold bisnis. Susunan Bronze tetap kolom OLTP aktif dahulu, lalu 15 metadata/raw.

SQL berada pada `docker/clickhouse/poc/003-scope-a-readable-history.sql`. `python scripts/scope_a_monitoring.py --write-sql` menghasilkan ulang definisi SQL pada file tersebut; tidak menerapkannya. `python scripts/scope_a_monitoring.py --check-parsing` menjalankan fixture SELECT-only di ClickHouse tanpa menulis data. `python scripts/test_scope_a_monitoring.py` menjalankan tes kontrak offline.

Bukti correctness main pada 26 Oktober: hash seluruh nilai sebelum/sesudah identik untuk 12 tabel Bronze dan empat view publik (usia pesan yang berubah terhadap waktu dikecualikan). Lima tes offline lulus. Fixture independen lulus untuk 10 event histori, tiga keadaan terkini dan dua kelompok ringkasan, termasuk replay, update ke NULL, delete, before tidak tersedia, pemisahan sumber dan urutan ambigu. Bukti ini tidak mengulang pengujian transaksi E2E/Airflow atau menetapkan kapasitas jangka panjang.
