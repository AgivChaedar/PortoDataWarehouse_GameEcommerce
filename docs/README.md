# Dokumentasi Proyek

Dokumen ini adalah indeks. [Rencana teknis](technical/03-stage-plan-and-checkpoints.md) merangkum status dan acceptance tiap tahap; keputusan bisnis ada di [roadmap dan keputusan](project/00-decisions-and-roadmap.md), sedangkan gerbang dan aturan mengikuti [tata kelola AI dan batas proyek](technical/01-ai-governance-and-boundaries.md). Jika catatan tahap bertentangan, jangan memilih sendiri: ikuti prosedur eskalasi batas proyek.

## Urutan baca untuk AI/agen

Ikuti urutan ini sebelum mengubah proyek; baca file tugas secara selektif, bukan seluruh repo.

1. Baca `AGENTS.md` dan indeks ini untuk mengetahui aturan lokal serta letak sumber informasi.
2. Baca [tata kelola AI dan batas proyek](technical/01-ai-governance-and-boundaries.md). Dokumen ini mencakup aturan rinci no-assumptions, satu tahap aktif, persetujuan, Graphify, skill, protokol AI lintas sesi, dan keselamatan data.
3. Pahami [PRD](non-technical/06-prd.md), [roadmap dan keputusan](project/00-decisions-and-roadmap.md), dan [rencana teknis](technical/03-stage-plan-and-checkpoints.md): kebutuhan, DISETUJUI/TERBUKA, urutan, tahap aktif, prasyarat, dan checkpoint.
4. Baca [dokumen scope aktif](scopes/scope-a-topup-game/README.md) dan hanya runbook/ADR/skill yang relevan. Verifikasi source/config aktual sebelum menyimpulkan; bedakan fakta, keputusan pengguna, kandidat, dan hal terbuka. Untuk perubahan kode, ikuti gerbang Graphify serta pemeriksaan pada batas proyek.

Perbaikan nama pelanggan dan pengujian manual/otomatis 22 Oktober 2026 **lulus teknis** dalam batas run lokal; bukti dan batas ada di [panduan E2E](technical/08-e2e-review-and-testing-guide.md). Hasil tersebut menjadi bagian dari E2E gabungan A/B/C; penerimaan bisnis portofolio menunggu review pengguna.

## Checkpoint terkini — 16 November 2026

> Pengguna menetapkan empat tab sebagai rancangan baru dashboard bisnis: Ringkasan Bisnis, Analisis Produk, Pembayaran & Pemenuhan, dan Analisis Promo. PRD diperbarui agar menjelaskan pertanyaan dan alasan pembagian tab serta menjadi sumber utama kebutuhan bisnis. Tidak ada file atau folder baru.

**B-7 / data, Metabase, dan desain Figma lulus pemeriksaan teknis.** Enam model Gold dibangun ulang dan 35 data test lulus. [Dashboard analitik Game Commerce ID 4](http://localhost:13000/dashboard/4) memuat empat tab, 35 kartu query, dan 7 catatan teks; penerapan akhir menjalankan preflight semua 35 kartu. Empat tab diperiksa pada UI lebar dan jendela 775 px: kartu bertumpuk, filter membungkus baris, serta tab pembayaran dan tabel pendukung tetap terbaca. Filter sumber pada tab promo memberi hasil setara. Kartu refund yang tidak dipakai diarsipkan; semua penyebutan refund pada konfigurasi aktif dashboard B-7 dihapus, tanpa menghapus model Scope C. File Figma yang sama dibuka ulang dari Recents dalam tab baru; label nilai dibayar yang diperbarui muncul satu hasil, pencarian "refund" tidak menghasilkan temuan, dan salinan cloud tidak menunjukkan peringatan sinkronisasi. Tidak ada file atau folder baru dibuat. Lihat [checkpoint B-7](technical/03-stage-plan-and-checkpoints.md#checkpoint-lanjutan-b-7--16-november-2026), [PRD §18](non-technical/06-prd.md#18-dashboard-analitik-game-commerce--b-7), dan [desain dashboard](technical/07-metabase-and-dashboard-design.md).

**Checkpoint portofolio sebelumnya — 29 Oktober 2026**

**C-6f / E2E lokal A/B/C — LULUS TEKNIS untuk rilis `3b970ab707f413bb7ef645d7`.** Output tetap tepat dua dashboard: [analitik e-commerce A/B/C, ID 4](http://localhost:13000/dashboard/4?id_rilis=3b970ab707f413bb7ef645d7&sumber_data=mysql) dengan 15 kartu, dan [monitoring CDC, ID 3](http://localhost:13000/dashboard/3). Analitik diverifikasi untuk MySQL/PostgreSQL; nilai dibayar Rp2.197.000 dan terpenuhi Rp1.607.000 per sumber. Monitoring tiga kartu lulus; masing-masing sumber 35 record terkini/57 event valid. Sampel latency fixture B/C 2,4–10,5 detik. Build dbt 19 model/71 test lulus dan suite offline 110 tes lulus. Kafka masih default 7 hari; Bronze 1,24 MiB/2.964 row tanpa TTL. Forced power-loss recovery, kebijakan retensi jangka panjang, cutoff/kartu rekonsiliasi saldo C, review visual release terbaru, dan penerimaan bisnis tetap terbuka. Detail [C-6f](technical/03-stage-plan-and-checkpoints.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026).

## Urutan review E2E untuk pengguna

1. Mulai dari [panduan review dan praktik E2E](technical/08-e2e-review-and-testing-guide.md); bagian awal menjelaskan fungsi scope, alasan keputusan teknis, mode review tanpa tulis, serta cara menjalankan fixture baru.
2. Untuk kontrak bisnis, baca [PRD](non-technical/06-prd.md), terutama Bagian 8/18; untuk detail struktur, lanjutkan ke [Scope A](scopes/scope-a-topup-game/README.md), [Scope B](scopes/scope-b-voucher/README.md), dan kontrak C pada PRD Bagian 17.
3. Untuk alasan desain Metabase, filter, tabel pendukung dan batas visual, baca [desain Metabase dan dashboard](technical/07-metabase-and-dashboard-design.md).
4. Cocokkan hasil dan keputusan terbuka pada [checkpoint teknis C-6f](technical/03-stage-plan-and-checkpoints.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026). Mulai dengan review release yang sudah terbit; jalankan fixture baru hanya jika ingin mengubah/menambah data sintetis lokal.

## Scope C — checkpoint terkini 29 Oktober 2026

**D-C18/C-6f — Bronze dan E2E lokal terpadu diterapkan.** Hasil terkini ada di release `3b970ab707f413bb7ef645d7`; 15 kartu analitik dan tiga kartu monitoring terverifikasi untuk dua sumber. Jalur fixture lokal melewati writer → CDC/Bronze → dbt → release → Metabase; detail dan batas di [C-6f](technical/03-stage-plan-and-checkpoints.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026). Ini menyelesaikan E2E portofolio lokal sintetis, bukan kesiapan produksi atau keputusan KPI/cutoff saldo C.

**Riwayat 28 Oktober — rilis dasar:** `c727da55b2be6106001ad17d` terverifikasi pada fakta/manifest; status lama ini digantikan oleh C-6f pada 29 Oktober. Release terbaru serta dashboard bersama tercatat pada checkpoint terkini di atas.

Monitoring Scope A **lulus teknis pada 27 Oktober 2026**: [dashboard 3](http://localhost:13000/dashboard/3) berisi tiga kartu, delapan view reguler, dan histori antarversi record dengan ID yang sama. Alasan desain dan bukti resource ada di [catatan Metabase](technical/07-metabase-and-dashboard-design.md); [panduan](technical/08-e2e-review-and-testing-guide.md). Aktor perubahan ditunda; penilaian pengguna tetap menunggu.

## Tujuan dan keputusan

| Dokumen | Isi |
|---|---|
| [PRD](non-technical/06-prd.md) | Sumber utama tujuan, kebutuhan, KPI, acceptance, rasional scope, dan kontrak bisnis dashboard empat tab (Bagian 18). |
| [Riset domain](non-technical/08-vocagame-public-domain-research.md) | Sumber publik dan batas kesimpulan. |
| [Roadmap dan keputusan](project/00-decisions-and-roadmap.md) | Urutan Scope A → B → C, keputusan disetujui, terbuka, atau digantikan. |

## Referensi teknis

| Dokumen | Isi |
|---|---|
| [01: Tata kelola AI dan batas proyek](technical/01-ai-governance-and-boundaries.md) | Aturan no-assumptions, gerbang tahap, protokol AI lintas sesi, keselamatan data. |
| [02: Arsitektur dan standar](technical/02-architecture-and-standards.md) | Relasi komponen, kontrak streaming, penamaan, trade-off, dan ADR teknis. |
| [03: Rencana tahap dan checkpoint](technical/03-stage-plan-and-checkpoints.md) | Status dan acceptance Tahap 0-18, checkpoint E2E, dan scope A-C. |
| [04: Streaming CDC Bronze](technical/04-streaming-cdc-bronze.md) | Kafka, Debezium Connect, CDC OLTP, dan ingestion ClickHouse. |
| [05: ClickHouse dan model dbt](technical/05-clickhouse-and-dbt-models.md) | Kontrak Bronze/Silver/Gold, lineage, grain, refresh, dan katalog dbt. |
| [06: Orkestrasi Airflow](technical/06-airflow-orchestration.md) | DAG event-driven, task build/test, secrets, dan prosedur operasi Airflow. |
| [07: Metabase dan desain dashboard](technical/07-metabase-and-dashboard-design.md) | Aturan visualisasi, desain filter, tabel pendukung, dan catatan Metabase. |
| [08: Panduan review dan pengujian E2E](technical/08-e2e-review-and-testing-guide.md) | Alur review portofolio A/B/C, fixture sintetis, dan panduan pengguna. |
| [ADR-001 s.d. ADR-006](technical/adr/) | Keputusan desain teknis individual (Bronze, Kafka, Connect, Airflow, rilis). |
| [Scope A: Top-up Game](scopes/scope-a-topup-game/README.md) | Domain, ERD, schema fisik, generator, dan KPI Scope A. |
| [Scope B: Voucher](scopes/scope-b-voucher/README.md) | Domain, ERD B1/B2, pipeline E2E lokal A/B/C. |
| [Scope C: Reseller](scopes/scope-c-reseller/README.md) | Domain reseller, saldo/deposit, ERD, dan DDL MySQL/PostgreSQL. |
| [Docker](../docker/README.md) | Inventaris, konfigurasi, dan operasi service lokal. |

## Pelaksanaan

Mulai review mandiri melalui [panduan review dan praktik E2E A/B/C](technical/08-e2e-review-and-testing-guide.md). Mode pertama hanya membaca release/dashboard yang tersedia; mode kedua opsional menulis fixture sintetis dan menjelaskan alur sampai release serta dua dashboard. Airflow scheduler tidak perlu berjalan untuk flow ini.

## Scope B — pembukaan 22 Oktober 2026

**Discovery dimulai dengan izin pengguna (D-26)** sembari pengguna mereview/test Scope A; penerimaan akhir Scope A tetap menunggu pengguna. Bentuk voucher dan lifecycle masih terbuka, sehingga desain/implementasi dependen belum dimulai. Acuan status: [rencana teknis](technical/03-stage-plan-and-checkpoints.md#scope-b--discovery-domain-22-oktober-2026); keputusan: [roadmap dan keputusan](project/00-decisions-and-roadmap.md#d-26--pembukaan-scope-b-22-oktober-2026). Belum diperlukan dokumen scope baru sebelum domain ditentukan.

**Pembaruan D-27, 22 Oktober:** cakupan Scope B disetujui mencakup B1 (voucher digital yang dibeli) dan B2 (voucher promo klaim/pakai saat checkout). Pertanyaan memilih satu jenis digantikan; aturan lifecycle masih terbuka. Lihat roadmap dan rencana teknis.

**Discovery B — USULAN siap ditinjau:** [kontrak domain MVP B1/B2](non-technical/06-prd.md#16-usulan-kontrak-domain-mvp-scope-b). Memuat alur, trade-off, skenario pemeriksaan dan keputusan terbuka; belum menjadi ERD/schema yang disetujui.

**Checkpoint D-28:** paket domain Scope B disetujui; [ERD B1/B2](scopes/scope-b-voucher/README.md) tersedia sebagai draf B-1. Status lama "menunggu persetujuan paket domain" digantikan; ERD belum final dan schema fisik belum dimulai.

**D-29:** kontrak penutupan pembayaran diterima; istilah desain menggunakan `program_promo`. ERD masih menunggu review; nilai konfigurasi/KPI tetap terbuka.

**Checkpoint terkini D-30:** B-2 schema fisik Scope B tersedia untuk review (mapping, dictionary, DDL dan pemulihan); hanya pemeriksaan statis. B-3 KPI belum dimulai. Ini menggantikan status lama ERD menunggu review.

**Checkpoint terkini D-31/D-32:** rancangan B-2 diterima; KPI B-3 belum disepakati dan dibahas di chat. Usulan yang sebelumnya ditulis ke dokumen ditarik. Aturan chat dahulu berlaku untuk seluruh AI/model dan sesi berikutnya.

**Scope C, D-C10:** prioritas minimum portofolio; dua DDL direvisi dengan field penutupan gagal-final nullable dan query pemeriksaan, tanpa tabel/service baru. 16 kasus predikat waktu lulus offline; belum ada penerapan vendor atau writer. Kontrak dan batas ada pada PRD Bagian 17 serta rencana teknis.

**Scope C — checkpoint D-C11, 27 Oktober:** simulator minimum offline selesai dan lulus 21 tes C serta 53 regresi A/B (74 total). Reuse lifecycle B, harga/deposit parameter eksplisit, ringkasan/SQL review tanpa akses database. Command pada PRD Bagian 17. C-4 dan penerapan database/CDC/dashboard belum lulus; jangan membaca hasil offline sebagai kelulusan end-to-end.

**Scope C — checkpoint D-C12, 27 Oktober:** benturan kode produk fixture B/C diperbaiki, 75 tes gabungan lulus. Runtime MySQL terverifikasi 19 tabel A/B; penerapan C terhalang izin eksplisit backup lokal dan migrasi yang ditolak review persetujuan otomatis. Backup C belum dibuat, schema belum berubah, MySQL kembali berhenti. Lihat rencana teknis dan log D-C12.

**Scope C — D-C13:** backup MySQL C tersedia; migrasi pertama gagal akibat collation UUID yang sudah diperbaiki dalam DDL. Retry/inspeksi server dibatasi kegagalan kuota approval reviewer. Schema C belum terverifikasi terpasang. 76 tes offline lulus; lihat rencana teknis.

**Scope C — D-C14, 27 Oktober:** tahap MySQL lulus teknis. DDL C, fixture gabungan B+C rollback, audit saldo/refund, dan fingerprint data lama berhasil. Backup dipertahankan; MySQL dihentikan. PostgreSQL C dan CDC/analytics/dashboard belum selesai. Lihat [rencana teknis](technical/03-stage-plan-and-checkpoints.md).

**Scope C — D-C15, 27 Oktober:** schema C terpasang pada PostgreSQL; fixture B+C rollback, audit dan preservasi data lulus. Backup custom dipertahankan. DDL C kini diterapkan pada MySQL dan PostgreSQL; CDC, analytics/dashboard dan E2E belum selesai. Rincian pada [rencana teknis](technical/03-stage-plan-and-checkpoints.md).

**Scope C — D-C16:** CDC live A/B/C menangkap 25 tabel dan metadata transaksi pada dua sumber. Fixture teruji lalu dibersihkan. Ingestion ClickHouse, model/release analitik dan dashboard bersama masih belum selesai. Histori lama memerlukan rekonsiliasi baseline. Lihat [rencana teknis](technical/03-stage-plan-and-checkpoints.md).
