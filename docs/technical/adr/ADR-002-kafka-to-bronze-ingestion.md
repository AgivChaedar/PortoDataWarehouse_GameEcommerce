# ADR-002: Ingestion Kafka ke Bronze ClickHouse

**Status:** POC Kafka Engine + materialized view **diterima pengguna untuk local Scope A pada 15 Oktober 2026**. Kebijakan disetujui: event `op=d` disimpan, tombstone null tidak menjadi baris Bronze dan dihitung dalam rekonsiliasi. Bukan klaim jaminan produksi, exactly-once, atau durability power-loss.  
**Tahap terkait:** 6 — rancangan; 14 — POC ClickHouse dan ingestion.  
**Dokumen terkait:** [Arsitektur teknis Scope A](../14-technical-architecture-and-adr-proposals.md), [ADR-001 Bronze](ADR-001-bronze-source-shaped-cdc-history.md).

## Konteks

Bronze menyimpan histori CDC, kolom domain source-aligned, serta satu tabel per entitas logis bila kontrak dua sumber setara. Event harus tetap ditelusuri sebagai pesan CDC; pemetaan bisnis lintas sumber berada di Silver. Stack berjalan lokal pada satu laptop.

## Pilihan yang dinilai

1. **ClickHouse Kafka Engine + materialized view:** native consumer membaca Kafka dan menulis ke `MergeTree`; berpotensi menggabungkan topic pasangan sumber ke Bronze per entitas.
2. **ClickHouse Kafka Connect Sink resmi:** consumer sink di framework Connect; memiliki pengaturan retry/DLQ/metrics dan `exactlyOnce` opsional, tetapi target table/topic mapping dan envelope Debezium perlu dibuktikan terhadap bentuk Bronze yang disepakati.
3. **Custom consumer:** kontrol parsing penuh namun menambah kode/service tanpa bukti bahwa dua pilihan native tidak memadai.

## Usulan

Gunakan **Kafka Engine + materialized view** sebagai jalur awal untuk POC lokal. Pertahankan envelope Debezium lengkap sebagai payload mentah, bersama metadata dan kolom domain source-aligned, di Bronze append-only `MergeTree`. View hanya mengurai kontrak transport/landing; transformasi bisnis dilakukan di Silver.

Contoh objek berada di database ClickHouse `bronze`: `antrean_pesanan` (tabel Kafka Engine/consumer), `alirkan_pesanan` (definisi materialized view), dan `pesanan` (tabel `MergeTree` tujuan). Hanya `bronze.pesanan` yang menjadi tabel penyimpanan histori. Materialized view adalah definisi metadata ClickHouse; jika memakai klausa `TO bronze.pesanan`, ia tidak memiliki tabel penyimpanan hasil terpisah.

Simpan identitas sumber/topic dan posisi event yang tersedia. Key row analitik tetap `(sistem_sumber, id)`. Snapshot/create/update/delete harus dibedakan; tombstone null bukan perubahan bisnis. Simpan event delete `op=d`; tombstone transport boleh tidak menjadi baris Bronze jika dikecualikan eksplisit dan direkonsiliasi. Jangan klaim exactly-once end-to-end. Replay dibuktikan dengan identitas event/offset dan rekonsiliasi.

## Alasan

- Menghindari service/plugin sink tambahan bila consumer ClickHouse OSS native memenuhi kontrak.
- Dapat memenuhi pemetaan topic dua sumber setara ke satu tabel Bronze logis.
- Mempertahankan sejarah append-only dan payload yang dapat diperiksa.

## Konsekuensi dan risiko

- ClickHouse mendokumentasikan risiko offset telah dikomit sebelum data target durable; pengaturan fsync perlu dievaluasi untuk semua target dan dampak I/O diukur.
- Bentuk event Debezium, tipe waktu/decimal, pre-image, dan delete harus diuji per connector.
- Konfigurasi topic/consumer/view harus terjaga konsisten untuk seluruh entitas.
- Retensi Kafka hanya buffer pemulihan; bukan backup permanen Bronze.
- Jika POC gagal membuktikan durability, replay, urutan per key, event penuh, dan routing dua sumber, usulan ditolak/revisi sebelum setup.

## Pemeriksaan sebelum implementasi

- Bandingkan snapshot/create/update/delete dari MySQL dan PostgreSQL.
- Buktikan source key, `sistem_sumber`, posisi, timestamp instant, decimal, operasi, before/after, tombstone.
- Simulasikan restart/crash dan replay; cocokan offset dengan baris Bronze setelah pulih.
- Pastikan event invalid tidak di-skip diam-diam dan memiliki quarantine/error route.
- Ukur RAM, disk, I/O, lag, freshness, dan jumlah parts lokal.
- Jangan menjalankan DDL/connector sebelum tahap setup ingestion disetujui.

## Hasil POC Tahap 14 — 14 Oktober 2026

- Terbentuk 12 target `MergeTree`, 12 Kafka Engine queue, dan 12 materialized view; seluruh target menerima data dari kedua sistem sumber.
- Replay terisolasi pada topic `pesanan` menghasilkan 18/18 pesan dengan 18 identitas offset unik. Restart normal ClickHouse mempertahankan target dan baris yang sudah landing.
- Satu pesan rusak pada topic uji terisolasi menghasilkan satu baris error/raw; topic dan objek uji dibersihkan.
- Untuk topic pasangan `layanan_digital`, consumer membaca 10 pesan, sementara landing berisi 8 baris. Tahap 13 mencatat satu delete (`op=d`) dan satu tombstone null-value pada setiap sumber; landing berisi per sumber dua snapshot, satu create, dan satu delete. Dua marker null dikecualikan, sedangkan kedua event delete tersimpan. Rekonsiliasi jumlah record dan bukti tahap CDC menjelaskan selisih tersebut.
- Pengaturan fsync aktif, tetapi POC tidak menguji kerusakan host, filesystem, atau kehilangan daya.

Rincian bukti, jumlah tabel, resource, dan batas POC ada di [catatan streaming CDC Bronze](../04-streaming-cdc-bronze.md). Pola diterima untuk lingkungan lokal Scope A. Durability power-loss, retensi, dan final mapping field tetap di luar klaim tahap ini dan memerlukan keputusan pada tahap yang sesuai.

## Referensi

- [ClickHouse Kafka table engine](https://clickhouse.com/docs/reference/engines/table-engines/integrations/kafka)
- [ClickHouse Kafka Connect sink](https://clickhouse.com/docs/integrations/data-ingestion/kafka/kafka-clickhouse-connect-sink)
- [Debezium MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html)
- [Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html)
