# ADR-005: Orkestrasi Airflow lokal untuk Scope A

**Status:** **DISETUJUI pengguna pada 15 Oktober 2026.** Happy path dan recovery manual setelah error-query terbukti pada database scratch; jadwal berkala tetap pause, retry otomatis tetap 0.
**Tanggal:** 15 Oktober 2026; revisi task disetujui pengguna pada 22 Oktober 2026.  
**Konteks:** [arsitektur teknis](../02-architecture-and-standards.md), [rencana tahap](../03-stage-plan-and-checkpoints.md), dan [model dbt Scope A](../05-clickhouse-and-dbt-models.md).

## Masalah

Model Silver/Gold Scope A sudah dibangun dengan `dbt build` full refresh. Pekerjaan berikutnya memerlukan penjadwalan, riwayat run, visibilitas kegagalan, dan cara operasi yang dapat diulang. Kafka/Debezium tetap menjalankan CDC kontinu; Airflow tidak mengambil alih jalur tersebut.

## Keputusan yang diusulkan

1. Jalankan Airflow OSS 3.3.2 dan Python 3.12 dalam profile `airflow` di Compose portofolio.
2. Pisahkan tiga komponen wajib Airflow 3: API server, scheduler, dan DAG processor. Triggerer tidak ditambahkan karena DAG ini tidak memakai operator/trigger deferrable. Gunakan `LocalExecutor` untuk task dbt berurutan yang terbatas.
3. Gunakan service metadata PostgreSQL khusus pada image `postgres:18.6-bookworm` yang juga dipakai OLTP proyek. Image tag yang sama menghindari definisi image versi baru; database dan named volume metadata tetap terpisah dari PostgreSQL OLTP. Service tidak membuka port host.
4. Bangun dbt di virtualenv terpisah dalam image Airflow agar dependency dbt tidak dipasang ke environment Airflow. dbt dijalankan sebagai subprocess dengan argv, bukan string shell.
5. DAG `dwh_analytics_refresh` menjalankan empat task berurutan: `build_silver` → `test_silver` → `build_gold` → `test_gold`. Build menggunakan `dbt run --full-refresh` per layer; pengujian menggunakan `dbt test` dengan seleksi 106 tes (51 Silver, 55 Gold). Kegagalan tes Silver memblokir kedua task Gold. Ini menggantikan task tunggal `build_and_test` berdasarkan persetujuan pengguna 22 Oktober 2026. Mode aktif beroperasi secara **Event-Driven (`schedule=None`)** yang dipicu saat data baru mendarat di Bronze; opsi fallback interval dapat diubah melalui `DWH_ANALYTICS_INTERVAL_SECONDS`; `catchup=False`, satu run aktif, satu task aktif.
6. Set retry otomatis `0`. Model dbt memakai full refresh. Pada adapter dbt-clickhouse `1.10.3`, tabel baru dibangun dan ditukar secara atomik **per model/tabel** pada database `Atomic`; tidak ada jaminan atomik untuk seluruh graph. Uji error-query pada model di schema scratch menunjukkan Airflow menandai task/run gagal, lalu full refresh manual berikutnya berhasil. Ini belum membuktikan pemulihan dari process kill, host/power loss, atau kegagalan storage; operator tetap memeriksa run/log sebelum rerun manual.
7. Task membaca password ClickHouse dari Compose secret hanya saat eksekusi. Host/port ClickHouse diinjeksi sebagai konfigurasi proses, dengan default lokal di profile dbt yang tetap kompatibel untuk pemakaian manual.
8. Gunakan riwayat DAG/task Airflow sebagai audit run orkestrasi dan `run_results.json` dbt sebagai bukti perintah transform. Belum ada tabel audit data custom; bookkeeping terpisah hanya ditambahkan bila kebutuhan pertanyaan operasional tidak dapat dijawab dari dua artefak tersebut.
9. Untuk UI lokal, pakai Simple Auth Manager development Airflow dengan satu user admin proyek, bind hanya ke loopback, dan simpan file password yang dibuat Airflow pada named volume khusus API. Nilai password tidak masuk Compose, prompt, maupun dokumentasi.

## Alasan dan trade-off

- Dokumentasi Airflow 3 menyebut API server, scheduler, dan DAG processor sebagai komponen minimum; triggerer opsional tanpa pekerjaan deferrable. [Airflow services](https://airflow.apache.org/docs/apache-airflow/3.3.2/howto/run-with-systemd.html)
- Airflow mendukung PostgreSQL 18 pada daftar database versi yang diuji saat ADR ini ditulis, sedangkan metadata disimpan dalam service/database terpisah dari OLTP. [Airflow prerequisites](https://airflow.apache.org/docs/apache-airflow/3.3.2/installation/prerequisites.html)
- Official Airflow Docker quickstart ditujukan untuk eksplorasi; definisi Compose proyek ini tetap khusus, version-pinned, local-only, dan membatasi resource. [Airflow Docker installation notes](https://airflow.apache.org/docs/apache-airflow/stable/installation.html)
- Airflow menyarankan task idempotent agar aman diulang. Full refresh menghasilkan keadaan tabel dari sumber yang sama, tetapi build multi-model tidak dinyatakan atomik; karena itu retry otomatis dimatikan sampai recovery diuji. [Airflow best practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html)
- Simple Auth Manager bawaan ditujukan untuk development/testing; password dibuat dan disimpan di file konfigurasi Airflow. Penggunaan lokal membatasi port ke loopback dan menyimpan file itu pada volume API. [Simple Auth Manager](https://airflow.apache.org/docs/apache-airflow/3.3.2/core-concepts/auth-manager/simple/index.html)
- Service metadata baru menambah container dan volume walau menggunakan image tag yang sama dengan PostgreSQL proyek. Batas container Airflow + metadata ditetapkan 2,176 MiB total. Dalam readiness lokal seluruh service memakai sekitar 753 MiB pada snapshot; RAM host bebas sempat turun ke sekitar 615 MiB. Semua service dihentikan normal, volume dipertahankan. Hasil ini tidak menjamin kapasitas untuk beban lain atau full dbt run.

## Konsekuensi

- UI hanya dipublikasikan ke `127.0.0.1:18080`; metadata DB tidak dibuka ke host.
- Simple Auth Manager memang ditujukan untuk development/testing; jangan expose port Airflow ke jaringan publik. Password auto-generated disimpan di named volume API agar bertahan setelah stop/recreate.
- Perubahan DAG lokal terlihat melalui bind mount read-only. Proyek dbt disalin ke image saat build, sehingga perubahan SQL memerlukan rebuild image. Target dan log dbt berada di `/tmp` per run/task.
- Target Airflow tetap 60 detik, bukan SLA. Run berurutan dengan full refresh dapat menumpuk jika transformasi kelak lebih lama dari interval; limit satu run mencegah overlap.
- UI Airflow menampilkan empat task berdasarkan batas build/test per layer. Model dan tes individual tetap dikelola dbt; tidak ada dependency tambahan atau task per model. Empat pemanggilan dbt menambah overhead startup, sementara concurrency tetap satu. Artefak/log dipisahkan per run/task; kegagalan test tidak menerbitkan Gold baru, tetapi tidak membatalkan tabel yang sudah dibangun pada task sebelumnya.
- Password metadata, Fernet key, API secret, JWT secret, dan password ClickHouse tetap file-backed di `.secrets/`; helper hanya membuat secret yang belum ada dan tidak mencetak nilai.

## Pemeriksaan dan bukti ADR

- Validasi Compose dan build image; pastikan tag PG metadata sama dengan image project yang telah tersedia, atau catat pull baru.
- Ukur RAM/disk aktual sebelum dan selama Airflow readiness; hentikan jika memori host tidak cukup.
- Migrasi metadata, health/readiness, Airflow version, DAG import errors, schedule, paused state, executor, dan task retry telah diperiksa. DAG diuji manual dalam keadaan pause; jadwal berkala tidak diaktifkan.
- Verifikasi credential tidak muncul pada konfigurasi/log yang dicetak dan secret files tidak masuk Graphify.
- Error-query dan recovery manual telah diuji pada database scratch sesuai batas tahap dan persetujuan pengguna. Retry otomatis tetap 0; uji ini tidak mencakup process kill, host/power loss, atau storage failure. Jangan melakukan mutasi uji tanpa batas tahap dan persetujuan yang jelas.

## Bukti eksekusi lokal

Pada 15 Oktober 2026, DAG yang tetap pause dijalankan satu kali pada data utama; run `manual__2026-10-15T06:50:48.865690+00:00` berstatus `success` (sekitar 44,2 detik). Jumlah baris aktif sesudahnya: Bronze 218, Silver 102, Gold 46.

Uji recovery dilakukan melalui database scratch `silver_recovery_20261015` dan `gold_recovery_20261015`. Baseline (`manual__2026-10-15T09:51:48.915269+00:00`) sukses dengan 12 model dan 44 test. Error-query sengaja disuntikkan pada model terakhir `penjualan_produk_harian`; run `manual__2026-10-15T09:52:37.563398+00:00` berstatus `failed` dengan 11 model sukses, 1 error dan 3 test dilewati. Rerun manual (`manual__2026-10-15T09:53:14.821522+00:00`) sukses dengan 12 model dan 44 test. Jumlah baris setiap model scratch sama dengan pasangannya pada database utama. Kedua database scratch dihapus; volume proyek dipertahankan dan seluruh service dihentikan normal. Uji ini mencakup kegagalan query dbt, bukan penghentian paksa proses/host atau kegagalan storage. DAG tetap pause dan retry otomatis 0.
