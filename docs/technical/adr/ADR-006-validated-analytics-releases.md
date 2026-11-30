# ADR-006 — Rilis analytics tervalidasi dan kelengkapan CDC

**Status:** keputusan desain diterima melalui pembahasan di chat dan instruksi pengguna “lanjutkan dulu”, 26 Oktober 2026 (D-B35). Bronze CDC A/B/C diterapkan sebagian pada ClickHouse sesuai D-C18; kontrak rilis tervalidasi, baseline/frontier, snapshot jenis produk, model serving, dan konsumsi ID rilis dashboard belum diimplementasikan atau dibuktikan runtime.
**Cakupan:** perluasan analytics terpadu A/B/C pada tahap desain B-4. Tidak mengganti pipeline baseline A secara otomatis.
**Acuan:** [kontrak Scope B](../../scopes/scope-b-voucher/README.md), [arsitektur dan standar](../02-architecture-and-standards.md), [tata kelola AI dan batas proyek](../01-ai-governance-and-boundaries.md), dan [keputusan dan roadmap](../../project/00-decisions-and-roadmap.md).

## Konteks

Dashboard harus mendukung keputusan penjualan dan profitabilitas. Full refresh tabel yang bergantian tidak menjamin semua kartu membaca generasi hasil yang sama. Cutoff per topic/partition menghasilkan input yang dapat diulang, tetapi tidak dengan sendirinya membuktikan seluruh perubahan satu transaksi OLTP telah diterima. Master jenis produk terkini juga tidak menjamin klasifikasi saat transaksi lama terjadi.

## Keputusan

1. Seluruh dataset hasil satu build memakai satu `id_rilis`. Kandidat diperiksa sebelum dipublikasikan; hasil gagal tidak menggantikan rilis terakhir yang lulus. Rilis yang sudah dipublikasikan tidak ditimpa.
2. Metabase menerima ID rilis eksplisit yang sama untuk seluruh kartu. Setiap kartu tidak mencari rilis terbaru secara independen. Publikasi mencatat identitas build, batas input dan hasil pemeriksaan. Retry publikasi harus menghasilkan satu rilis logis, bukan penggandaan nominal.
3. Pemrosesan kelengkapan CDC menggunakan metadata transaksi Debezium dan posisi sumber. Batas pembacaan maju mengikuti urutan transaksi yang lengkap; transaksi terdahulu yang belum lengkap tidak dilewati hanya karena transaksi berikutnya sudah tersedia. Data terlambat diproses setelah lengkap, tanpa mengubah rilis lama.
4. Baseline lama direkonsiliasi sebelum jaminan kelengkapan baru diterapkan. Metadata transaksi tidak dianggap tersedia secara retroaktif. Sumber MySQL/PostgreSQL tetap independen dan tidak diberi satu batas transaksi global bersama.
5. Rincian transaksi baru menyimpan snapshot `jenis_produk_saat_pesan` bersama snapshot nominal yang telah ada. Data historis hanya diisi dari bukti yang dapat diverifikasi; jenis historis yang tidak diketahui tidak ditebak dari master terbaru.

## Alasan dan batas

Rilis tervalidasi mencegah penjualan baru dibandingkan dengan cost/margin dari generasi lama. Metadata transaksi dipilih karena waktu tunggu dan pemeriksaan foreign key saja tidak membuktikan kelengkapan semua perubahan lintas tabel. Snapshot jenis produk menempatkan bukti klasifikasi pada transaksi, tanpa bergantung pada larangan perubahan master yang belum ditegakkan.

Keputusan ini mempertahankan local-only, pola Bronze/Silver/Gold, serta pemisahan monitoring CDC dari analytics bisnis. Ini bukan klaim snapshot atomik sudah tersedia di sistem berjalan, kepatuhan laporan keuangan formal, atau durability power-loss.

## Konsekuensi dan gate penerapan

- Perlu revisi artefak schema snapshot jenis produk, writer, cakupan/mapping CDC, metadata transaksi, pemrosesan kandidat/rilis, parameter dashboard, dan pemeriksaan Airflow. Seluruhnya tetap melalui tahap penerapan masing-masing.
- Candidate dan rilis terdahulu memerlukan ruang tambahan. Kebijakan retensi/pembersihan serta pengukuran resource harus disepakati sebelum operasi dependen; tidak ada penghapusan otomatis yang diizinkan ADR ini.
- Penerimaan metadata transaksi dan penggunaan ID rilis oleh semua kartu harus diuji pada versi dependency proyek. Tidak cukup menganggap konfigurasi tersedia berarti perilaku benar.
- Gate wajib mencakup partial transaction, event terlambat, crash sebelum publikasi, retry publikasi, rilis berganti saat query kartu berlangsung, rerun dengan input sama, rekonsiliasi nominal, serta regresi A.
- DDL, publication PostgreSQL, connector, topic/consumer, DAG, dan dashboard tidak dijalankan/diubah hanya karena ADR ini diterima.

## Rujukan primer yang diperiksa

- [Debezium MySQL 3.4 — transaction metadata](https://debezium.io/documentation/reference/3.4/connectors/mysql.html#mysql-transaction-metadata) dan [PostgreSQL 3.4](https://debezium.io/documentation/reference/3.4/connectors/postgresql.html#postgresql-transaction-metadata): event batas transaksi, jumlah/urutan event, serta keterbatasan histori metadata.
- [Metabase dashboard filters](https://www.metabase.com/docs/latest/dashboards/filters): parameter/filter bersama. Pemakaian ID rilis eksplisit dan pengujian cache merupakan desain proyek, bukan jaminan atomic publication bawaan Metabase.
- [ClickHouse transactional support](https://clickhouse.com/docs/concepts/features/operations/insert/transactions): jaminan operasi bergantung cakupan dan konfigurasi; tidak diasumsikan ada transaksi global untuk seluruh tabel dashboard.
