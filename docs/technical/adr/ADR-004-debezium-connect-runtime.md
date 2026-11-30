# ADR-004: Runtime Debezium dan Kafka Connect lokal

**Status:** DITERAPKAN dan diverifikasi pada Tahap 12 — 14 Oktober 2026.  
**Tahap terkait:** 12 — Runtime Debezium dan Kafka Connect.  
**Dokumen terkait:** [ADR-003 broker Kafka](ADR-003-local-kafka-broker.md), [catatan streaming CDC](../04-streaming-cdc-bronze.md), [rencana teknis](../03-stage-plan-and-checkpoints.md).

## Konteks

Tahap 11 menyediakan broker `apache/kafka:4.1.2` satu node. Proyek memerlukan runtime Kafka Connect yang menyediakan REST API lokal dan plugin Debezium untuk MySQL serta PostgreSQL Scope A. Tahap ini hanya menyiapkan runtime. Connector sumber, perubahan konfigurasi OLTP untuk CDC, snapshot, topic CDC, dan pengiriman event diuji pada tahap berikutnya.

Dokumentasi rilis Debezium 3.4.3.Final menyatakan rilis tersebut dibangun dengan Kafka Connect 4.1.1 dan diuji dengan broker Kafka 4.1.1. Debezium 3.4 mencantumkan MySQL 8.4 dan PostgreSQL 18 pada versi yang diuji. Broker proyek 4.1.2 berbeda satu patch dari versi yang diuji. Smoke test lokal pada Tahap 12 berhasil, tetapi bukan bukti dukungan produksi.

## Keputusan

1. Gunakan `quay.io/debezium/connect:3.4.3.Final`, dipin ke rilis final, karena seri ini paling dekat dengan baseline broker 4.1.x dan versi sumber proyek. Image membawa Kafka Connect serta plugin Debezium tanpa Dockerfile atau proses unduh plugin buatan sendiri.
2. Jalankan sebagai satu worker distributed mode dalam profile Compose `connect`, dengan Kafka sebagai dependency sehat. Aktifkan profile `kafka` bersama profile `connect` saat start.
3. Publikasikan REST API hanya pada `127.0.0.1:18083` di host. Bind di dalam container ke `0.0.0.0` agar pemetaan port Docker dapat menjangkaunya. REST API belum memiliki autentikasi; loopback membatasi akses ke mesin lokal.
4. Simpan konfigurasi connector, offset, dan status worker di tiga internal Kafka topics bernama `porto.connect.configs`, `porto.connect.offsets`, dan `porto.connect.status`. Gunakan satu partition untuk offset/status dan replication factor 1 untuk semua internal topics agar sesuai dengan satu broker. Nilai ini untuk simulasi lokal, bukan availability produksi.
5. Gunakan JSON Converter dengan schema aktif, selaras dengan rancangan event Debezium JSON yang sudah disetujui. Tidak menambah Schema Registry.
6. Batasi Connect ke 1 CPU dan 768 MiB RAM, dengan heap JVM 256–384 MiB. Batas ini kandidat awal lokal; ukur setelah Docker dapat menjalankan Kafka dan Connect bersamaan, lalu evaluasi sebelum tahap menambah service.
7. Jangan pasang volume lokal pada Connect. Worker state persisten berada di internal topics Kafka, dan Kafka memakai volume persisten yang sudah ada. Menghentikan Connect mempertahankan state Kafka.
8. Pertahankan `plugin.path` default image `/kafka/connect`. Uji pemisahan path langsung ke direktori plugin MySQL/PostgreSQL gagal memuat dependency Debezium (`NoClassDefFoundError: io/debezium/util/IoUtil`); jangan mengulang pola tersebut. Konsekuensinya worker memindai plugin lain yang dibundel image.

## Alasan dan bukti

- Debezium 3.4.3.Final adalah rilis final stabil dan dokumentasi resminya menyebut Kafka Connect 4.1.1 serta broker Kafka 4.1.1 sebagai basis build dan versi yang diuji. Smoke test lokal bersama broker 4.1.2 lulus; ini bukti untuk stack proyek, bukan klaim kompatibilitas umum. [Catatan rilis Debezium 3.4.3](https://debezium.io/releases/3.4/release-notes)
- Matriks Debezium 3.4 mencakup MySQL 8.4.x dan PostgreSQL 18, sesuai engine OLTP proyek. Ini bukti versi engine yang diuji oleh seri Debezium; belum membuktikan konfigurasi binlog atau logical replication lokal. [Matriks Debezium 3.4](https://debezium.io/releases/3.4/)
- Panduan resmi memasang image `quay.io/debezium/connect:3.4` dan mengonfigurasi `GROUP_ID`, `CONFIG_STORAGE_TOPIC`, `OFFSET_STORAGE_TOPIC`, serta `STATUS_STORAGE_TOPIC`. Proyek memakai tag patch final dan nama internal-topic tersendiri. [Tutorial Kafka Connect Debezium 3.4](https://debezium.io/documentation/reference/3.4/tutorial.html)
- Kafka Connect menyimpan konfigurasi, offset, dan status worker di Kafka topics. Replication factor default 3 tidak cocok untuk satu broker, sehingga harus diturunkan ke 1. [Konfigurasi Kafka Connect 4.1](https://kafka.apache.org/41/configuration/kafka-connect-configs/)
- Debezium mensyaratkan offset topic compacted; state/schema perlu bertahan agar connector dapat melanjutkan. Untuk tahap ini tidak ada connector sehingga schema history topic khusus sumber belum dibuat. [Penyimpanan state Debezium 3.4](https://debezium.io/documentation/reference/3.4/configuration/storage.html)

## Konsekuensi dan batas

- Smoke test 14 Oktober 2026 lulus: Connect 4.1.1 tersambung ke Kafka 4.1.2, REST API merespons, dua plugin sumber terdeteksi, dan daftar connector kosong. Ini membuktikan readiness lokal, bukan dukungan produksi atau HA.
- Satu worker dan satu broker tidak memberi high availability. Hilangnya volume Kafka akan menghapus konfigurasi/offset/status worker.
- Internal topics adalah state operasional Connect, bukan event CDC bisnis dan bukan data Bronze.
- Runtime Connect saja tidak membuat sumber CDC aktif. Logical replication PostgreSQL, binlog MySQL, akun/izin, dan pemilihan sumber diverifikasi terpisah sebelum connector dijalankan.
- Image Debezium dari Quay digunakan untuk evaluasi lokal sesuai tutorial resmi Debezium; proyek ini tidak menganggap image tersebut sertifikasi produksi.
- Jika versi 3.4.3 gagal setelah perubahan image/broker atau pada tahap CDC, jangan mengubah versi diam-diam. Catat hasil dan usulkan revisi matriks/ADR sebelum penggantian.
