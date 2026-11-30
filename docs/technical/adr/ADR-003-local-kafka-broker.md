# ADR-003: Broker Kafka lokal untuk portofolio

**Status:** DITERAPKAN untuk tahap Kafka lokal; konfigurasi bukan baseline produksi.  
**Tahap terkait:** 11 — Kafka.  
**Dokumen terkait:** [ADR-002 ingestion Kafka ke Bronze](ADR-002-kafka-to-bronze-ingestion.md), [ADR-004 runtime Debezium/Connect](ADR-004-debezium-connect-runtime.md), [fondasi Docker lokal](../../../docker/README.md), [rencana teknis](../03-stage-plan-and-checkpoints.md).

## Konteks

Proyek berjalan lokal dalam satu stack Docker Compose. Tahap ini hanya menyediakan broker untuk kebutuhan demonstrasi dan uji publish/consume; Debezium, Kafka Connect, topic CDC, dan ClickHouse belum diaktifkan. Host RAM bebas terukur 0,43 GiB ketika MySQL dan PostgreSQL proyek berjalan. Setelah keduanya dihentikan normal, RAM bebas menjadi 1,03 GiB; volume data OLTP tetap dipertahankan.

## Keputusan

1. Gunakan image JVM resmi `apache/kafka:4.1.2`, dipin ke patch version, bukan `latest` atau image native eksperimental.
2. Jalankan satu node KRaft combined broker/controller melalui profile Compose `kafka`. Mode ini cocok untuk pengembangan lokal; bukan konfigurasi high availability.
3. Gunakan listener internal `kafka:9092` untuk service Compose dan listener host `127.0.0.1:19092` untuk alat lokal. Port controller tidak dipublikasikan ke host.
4. Simpan log/metadata Kafka pada named volume proyek, di `/var/lib/kafka/data`, direktori yang disediakan image untuk user non-root `appuser`.
5. Batasi container hingga 1 CPU dan 640 MiB RAM; batasi heap Java ke 256–384 MiB. Nilai ini adalah batas awal lokal yang perlu dievaluasi dengan pengukuran, bukan benchmark.
6. Tetapkan satu partition dan replication factor 1 untuk uji readiness. Buat topic uji `porto.kafka.readiness` secara eksplisit dengan retensi dan byte limit kecil. Tidak mengaktifkan Schema Registry, SASL, TLS, Connect, atau topic CDC pada tahap ini.
7. Atur timezone proses/log ke `Asia/Jakarta` bila didukung. Timestamp broker Kafka tetap metadata epoch dari protokol; konfigurasi zona tidak mengubah event time sumber.

## Alasan dan evaluasi

- Apache menyediakan image JVM resmi `apache/kafka` serta contoh single-node KRaft melalui environment variable. Contoh resminya juga menetapkan replication factor internal-topic ke 1 untuk single-node. [Docker image Kafka 4.1.2](https://kafka.apache.org/41/getting-started/docker/), [contoh Compose resmi Kafka 4.1.2](https://github.com/apache/kafka/blob/4.1.2/docker/examples/docker-compose-files/single-node/plaintext/docker-compose.yml).
- Dokumentasi KRaft menyebut combined broker/controller lebih sederhana untuk development, tetapi tidak disarankan untuk deployment kritis karena controller tidak terisolasi dan tidak dapat diskalakan terpisah. Batas ini sesuai simulasi satu laptop. [Dokumentasi KRaft](https://kafka.apache.org/41/operations/kraft/).
- Rilis Kafka 4.1.2 tercatat sebagai supported release. Debezium 3.4 dibangun terhadap Kafka 4.1.1, sementara seri tersebut menguji Kafka Connect 3.1 dan lebih baru. Memilih patch 4.1.2 mempertahankan minor line yang dekat dengan baseline Debezium dan menghindari lompatan broker ke 4.2 sebelum kompatibilitas connector diuji. Ini alasan mitigasi risiko, bukan klaim bahwa kompatibilitas end-to-end sudah terbukti. [Rilis Kafka yang didukung](https://kafka.apache.org/community/downloads/), [Debezium 3.4 tested versions](https://debezium.io/releases/3.4/), [catatan Debezium 3.4 tentang Kafka 4.1.1](https://debezium.io/blog/2025/12/16/debezium-3-4-final-released/).
- Batas resource dan satu replica sengaja menjaga beban demo. Satu replica tidak memberi toleransi kegagalan; ini bukan saran untuk Kafka produksi.

## Konsekuensi dan batas

- Data uji bertahan pada volume bernama saat container dihentikan normal. `down -v` tidak digunakan sebagai prosedur stop.
- Single broker dengan replication factor 1 tidak memberi ketersediaan atau durability lintas node. POC berikutnya harus menguji replay/recovery bersama consumer ClickHouse; ADR ini tidak membuktikan jaminan exactly-once.
- Retensi Kafka hanya buffer operasional. Riwayat permanen tetap berada di Bronze setelah jalur ingestion disetujui dan dibuktikan.
- Pin Kafka Connect/Debezium dan matriks kompatibilitas ditetapkan di [ADR-004](ADR-004-debezium-connect-runtime.md) pada Tahap 12. Connector dan topic CDC tetap belum dibuat pada tahap runtime.
- Jika startup melampaui batas RAM atau menekan host, hentikan broker normal, pertahankan volume, lalu revisi budget sebelum tahap lain dijalankan.

