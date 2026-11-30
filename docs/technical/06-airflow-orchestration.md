# Orkestrasi Airflow Scope A — Top-up Game

**Jenis dokumen:** desain operasional dan catatan implementasi DAG.  
**Status:** **Tahap 16 LULUS dan checkpoint diterima pengguna pada 15 Oktober 2026. Happy path serta pemulihan setelah kegagalan model diuji pada database scratch; seluruh service dihentikan normal setelah verifikasi.**  
**Revisi 22 Oktober 2026:** empat task berurutan lulus uji manual/otomatis serta blokir Gold saat tes Silver gagal pada scratch; prosedur pause/resume mengikuti perilaku native Airflow. [Bukti](22-scope-a-end-to-end.md#empat-task-airflow-dan-panduan-praktik--22-oktober-2026).
**Sinkronisasi A/B/C, 27 Oktober 2026:** DAG memilih 7 model Silver dan 5 Gold Scope A secara eksplisit. Model voucher/promo dan kandidat rilis A/B/C tidak ikut full refresh Scope A. Model Gold Scope A saat ini masih membaca Silver konformasi bersama; karena itu DAG tetap pause sampai populasi metrik legacy A diverifikasi terhadap kontrak KPI A dan build bersama dinyatakan kompatibel.
**Keputusan arsitektur:** [ADR-005](adr/ADR-005-airflow-local-orchestration.md) disetujui pengguna pada 15 Oktober 2026.  
**Aturan:** [batas proyek dan gerbang](07-project-boundaries-and-gates.md).

## Tujuan dan batas

Airflow menjadwalkan pekerjaan dbt yang bounded. CDC kontinu tetap berjalan melalui Debezium/Kafka, di luar Airflow. DAG yang sama kini memisahkan build dan tes per layer menjadi empat task berurutan agar kemajuan dan kegagalan terlihat pada UI. Implementasi awal satu `dbt build --full-refresh` digantikan berdasarkan persetujuan pengguna 22 Oktober 2026; hasil checkpoint lama di bawah tetap historis.

Tidak ada trigger DAG, connector CDC, query OLTP, DDL, Metabase, backfill, atau pembersihan volume dalam Tahap 16.

## Adaptasi ETL-Sevima

| Pola ETL-Sevima | Perlakuan di Scope A | Alasan |
|---|---|---|
| DAG khusus transform dbt | Adaptasi jadi satu DAG `dwh_analytics_refresh` | Ada pekerjaan bounded nyata sesudah Tahap 15. |
| dbt dalam virtualenv terpisah | Adaptasi pada image Airflow | Mencegah paket dbt mengubah dependency Airflow. |
| Gerbang model + test | Empat task build/test per layer sejak 22 Oktober 2026 | Seluruh 44 tes dipertahankan; Gold baru dibangun sesudah tes Silver lulus. |
| Airflow Connection dibaca saat DAG parse | Tidak diadopsi | DAG harus terdaftar tanpa bergantung pada secret ClickHouse; task membaca Compose secret ketika mulai. |
| `source freshness` ETL-Sevima | Tidak diadopsi | Belum ada freshness contract yang disetujui untuk dbt source Bronze; CDC lag/freshness bukan fungsi DAG transform. |
| Tabel `_etl_run` custom | Belum diadopsi | Airflow mencatat status run/task; dbt menyediakan `run_results.json`. Tambah custom ledger hanya bila pertanyaan audit belum terjawab. |
| Retry otomatis | Dimatikan (0) | Error-query dan pemulihan full refresh manual sudah diuji pada scratch; operator tetap meninjau kegagalan sebelum rerun. |
| DAG/SQL domain Siakad | Tidak disalin | Domain dan sumber berbeda. |

## Kontrak DAG

| Atribut | Nilai |
|---|---|
| DAG ID | `dwh_analytics_refresh` |
| Task | `build_silver` → `test_silver` → `build_gold` → `test_gold`; berurutan dengan trigger rule default `all_success` |
| Pemicu / Interval | **Event-driven (`schedule=None`)** saat data baru mendarat di Bronze; opsi fallback interval via `DWH_ANALYTICS_INTERVAL_SECONDS` |
| Zona Airflow | `Asia/Jakarta` |
| Catchup / concurrency | `catchup=False`, `max_active_runs=1`, `max_active_tasks=1` |
| Keadaan awal | Aktif tanpa jadwal berkala; siap menerima pemicu event |
| Retry | 0 otomatis; periksa run result/log sebelum manual rerun |
| Output | Silver/Gold ClickHouse; status run mengikuti metadata Airflow |
| Penulisan oleh Airflow | Tidak menulis ke Bronze atau OLTP |

Konfigurasi interval yang tidak dapat dibaca sebagai integer harus membuat DAG gagal parse dengan jelas. Jangan mengubah interval tanpa mengukur waktu build aktual; jika build mendekati/lebih lama daripada interval, evaluasi cadence sebelum menyalakan jadwal.

## Service dan rahasia lokal

- Compose profile: `airflow`.
- Metadata PostgreSQL: container dan named volume khusus; image referensi `postgres:18.6-bookworm`, sama dengan tag OLTP proyek. Tidak ada port metadata di host.
- Airflow API server, scheduler, dan dag processor dipisah sesuai komponen Airflow 3. Triggerer belum dibutuhkan.
- Image Airflow dipin `apache/airflow:3.3.2-python3.12`; dbt Core dan adapter di virtualenv `/opt/dbt-venv`, memakai pin dari `dbt/requirements.txt`.
- Batas Compose yang didefinisikan: metadata 512 MiB/0.5 CPU; API 512 MiB/0.5 CPU; scheduler 768 MiB/1 CPU; DAG processor 384 MiB/0.5 CPU. Jumlah batas RAM 2,176 MiB, bukan pemakaian aktual.
- UI host bind hanya `127.0.0.1:18080`.
- UI memakai Simple Auth Manager development bawaan Airflow. Compose saat ini menetapkan user `porto-admin` dengan password `admin` melalui `AIRFLOW__CORE__SIMPLE_AUTH_MANAGER_USERS`; gunakan nilai yang sama untuk API server dan komponen Airflow lain. Perintah membaca `simple_auth_manager_passwords.json.generated` tidak sesuai dengan konfigurasi Compose saat ini. Ganti password dengan keputusan tersendiri sebelum layanan diekspos di luar host lokal.
- File secret: `airflow_metadata_password`, `airflow_fernet_key`, `airflow_api_secret`, `airflow_jwt_secret`, dan `clickhouse_password`. Gunakan `scripts/pipeline/init_airflow_secrets.py`; helper tidak mengganti file yang ada dan tidak menampilkan nilai.
- Source DAG dipasang read-only; proyek dbt disalin ke image saat build, sehingga perubahan SQL dbt memerlukan rebuild image. Target/log dbt berada di `/tmp` per run/task. Task memakai host internal Compose `clickhouse:8123`.

## Empat task dan panduan praktik

| Task | Perintah dbt / seleksi | Hasil wajib |
|---|---|---|
| `build_silver` | `run --select path:models/silver --full-refresh` | 13 model success |
| `test_silver` | `test --select path:models/silver no_pii_in_silver --indirect-selection cautious` | 51 tes pass |
| `build_gold` | `run --select path:models/gold --full-refresh` | 12 model success |
| `test_gold` | `test --select path:models/gold gold_paid_orders_reconcile_to_silver game_commerce_item_terbayar_rekonsiliasi kandidat_bagian_penjualan_rekonsiliasi --indirect-selection cautious` | 55 tes pass |

Setiap pemanggilan memakai `--target local`, project/profiles lokal, dan artefak `/tmp/dbt-target/<hash-run>/<task_id>/run_results.json`; log berada pada pola sepadan di `/tmp/dbt-logs`. Hasil lama dibuang sebelum task berjalan. Exit bukan nol, hasil hilang/kosong, node tidak lengkap, atau status selain success/pass membuat task gagal. Jumlah model/tes yang ditambahkan kelak harus memperbarui kontrak dan pemeriksaan cakupan ini bersama-sama.

`no_pii_in_silver` dipilih eksplisit karena tidak memiliki `ref()`. Tes rekonsiliasi lintas Silver/Gold hanya dipilih pada gerbang Gold. Audit dbt terpasang membuktikan 28 + 16 = 44 tes, tanpa duplikasi atau tes hilang. Kegagalan Silver menghentikan downstream Gold; perubahan tabel yang sudah terjadi pada task sebelumnya tidak di-rollback sebagai satu transaksi lintas model. Gold lama dapat tetap dibaca dashboard saat run gagal; periksa status run sebelum menyimpulkan data sudah diperbarui.

Panduan perintah lengkap, koneksi DBeaver/DBCode, login UI, manual E2E, serta otomatis hidup/mati ada di [panduan praktik](24-e2e-review-and-testing-guide.md). Bukti runtime revisi ada di [catatan E2E](22-scope-a-end-to-end.md). Empat proses dbt berjalan bergantian, dengan tambahan overhead startup; interval 60 detik tetap konfigurasi, bukan SLA. Pause bawaan Airflow menghentikan penjadwalan task berikutnya bahkan pada run aktif; hanya task yang sudah berjalan dapat menyelesaikan pekerjaan. Membuka jadwal kembali melanjutkan task yang tertahan. Jangan menunggu seluruh run selesai saat pause di tengah alur; prosedur stop/resume dan snapshot manual dijelaskan dalam panduan praktik.

## Pemeriksaan yang direncanakan

1. Uji helper secret dalam folder temporer: file valid, pemanggilan ulang tidak mengganti nilai, dan nilai tidak ditulis ke output.
2. `python -m py_compile` untuk DAG/helper.
3. `docker compose config --quiet` dan build image; jangan menarik image yang sama berulang bila tag sudah tersedia.
4. Start hanya profile `airflow`: metadata, migrasi metadata, API, scheduler, dan DAG processor. Jangan nyalakan OLTP, Kafka, Connect, atau ClickHouse untuk readiness parsing.
5. Periksa API health, versi, import errors, DAG schedule/pause, satu active run, `catchup=False`, dan retry=0.
6. Setelah persetujuan pengguna, jalankan satu DAG test manual yang membangun ulang Silver/Gold; jangan unpause DAG atau menyalakan jadwal berkala.
7. Verifikasi run/task, hasil dbt, jumlah baris layer, RAM/CPU, lalu stop normal tanpa menghapus volume.

## Checkpoint Tahap 16

### Bukti dan hasil pemeriksaan

- DAG, profile Compose, Dockerfile Airflow, helper URI metadata, generator secret lokal, `.dockerignore`, dan catatan ADR tersedia.
- `docker compose config --quiet` setelah perubahan: **lulus**.
- `python -m py_compile` pada DAG dan helper: **lulus**. Uji helper secret (buat key valid dan tidak menimpa saat rerun): **1 lulus**. Graphify code-only lokal diperbarui ke 634 node/761 edge; pencarian nilai secret aktual di graph: **False**. Graphify tidak mem-parse SQL.
- Airflow base image berhasil ditarik dan image custom berhasil dibangun: `porto-dwh-airflow:3.3.2-dbt1.12.6`, tampilan Docker **3.68 GB**. Build context hanya 31.33 KB; `.secrets`, `.user.yml`, virtualenv, target dan hasil build dikecualikan. Inventaris image Docker berubah dari 56.66 GB/56 image menjadi 60.69 GB/57 image (bertambah sekitar **4.03 GB** pada keseluruhan image inventory). Image PostgreSQL `postgres:18.6-bookworm` sudah tersedia sebelum tahap ini, jadi tidak perlu menarik image PG baru.
- Tidak ada container atau named volume Airflow yang dibuat. `docker ps` kosong dan `docker stats` tidak menunjukkan container aktif; seluruh container lain dibiarkan.
- Saat dicoba ulang, `airflow-init` pertama gagal karena perintah pembentuk URI database menambahkan newline pada stdout. Helper diperbaiki agar mencetak URI tanpa newline; image dibangun ulang dan migrasi metadata lulus. Password tidak dicetak.
- Runtime readiness 15 Oktober 2026: metadata PostgreSQL sehat; migrasi selesai; API health HTTP 200; DAG processor tidak melaporkan import error; `dwh_analytics_refresh` terdaftar `paused=True`; scheduler mencapai status healthy. Run pertama belum ada pada pemeriksaan awal.
- Batas Compose tetap per layanan: metadata 512 MiB, API 512 MiB, scheduler 768 MiB, DAG processor 384 MiB (maksimum gabungan 2,176 MiB). Snapshot aktual saat semua layanan aktif sekitar **753 MiB** (metadata 85, API 264, scheduler 229, DAG processor 176 MiB). RAM host bebas sekitar 2.92 GiB sebelum start dan sempat turun ke sekitar 615 MiB pada pemeriksaan scheduler; karena headroom host menipis, semua service Airflow dihentikan normal. Setelah stop, `docker stats` kosong dan RAM host bebas terbaca sekitar 1.28 GiB. Named volume metadata, auth, dan log dipertahankan; tidak ada volume yang dihapus.
- Status akhir container Airflow: berhenti dengan exit code 0, termasuk metadata, API, scheduler, dan DAG processor. Container servis portofolio lain tidak disentuh. Graphify code-only diperbarui: 634 node/761 edge; hubungan helper URI ditinjau. Graphify tetap tidak mem-parse SQL.
- Setelah checkpoint pengguna untuk melanjutkan, satu run manual dilakukan dengan `airflow dags test` pada DAG yang tetap pause: run `manual__2026-10-15T06:50:48.865690+00:00` berstatus **success** dari 06:50:48 sampai 06:51:33 UTC (sekitar 44,2 detik). DAG wrapper hanya menyelesaikan task bila `run_results.json` tersedia, tidak ada node `error`/`fail`, dan dbt exit code 0. Jumlah baris aktif terverifikasi setelah run: Bronze 218, Silver 102, Gold 46—sama dengan baseline tepat sebelum run. Hasil ini membuktikan satu eksekusi sukses dan mempertahankan hitungan layer, tetapi tidak menguji pemulihan dari proses yang gagal di tengah.
- Uji recovery 15 Oktober 2026 dilakukan dengan DAG tetap pause, menggunakan dua database ClickHouse sementara (`silver_recovery_20261015`, `gold_recovery_20261015`) dan salinan sementara dbt project. Baseline `manual__2026-10-15T09:51:48.915269+00:00` sukses (`12 success`, `44 pass`). Run injeksi `manual__2026-10-15T09:52:37.563398+00:00` gagal sesuai rencana pada model `penjualan_produk_harian`: 11 model lain sukses, model tersebut error, 41 test pass, dan 3 test terkait model gagal dilewati. Airflow mencatat task/DAG run `failed`; retry tidak berjalan. Run pemulihan `manual__2026-10-15T09:53:14.821522+00:00` sukses (`12 success`, `44 pass`). Untuk seluruh 12 model, jumlah baris scratch sama dengan model utama: 7 Silver/102 baris dan 5 Gold/46 baris. Satu baseline scratch tambahan (`manual__2026-10-15T09:49:28.558397+00:00`) juga sukses; pemeriksaan sementara pada harness mengasumsikan run ID sama dengan logical date, lalu diperbaiki agar mengikuti perilaku Airflow 3. Tidak ada run tersebut menargetkan database utama.
- Setelah verifikasi, API server, DAG processor, metadata PostgreSQL, ClickHouse, dan Kafka dihentikan normal. `docker compose ps` menunjukkan **0 service aktif**; named volume tidak dihapus. Sebelum penghentian, pemakaian aktual sekitar 803 MiB ClickHouse/1 GiB, 440 MiB Kafka/640 MiB, 244 MiB API/512 MiB, 191 MiB DAG processor/384 MiB, dan 60 MiB metadata/512 MiB.
- Kedua database scratch kemudian dihapus dengan `DROP DATABASE ... SYNC`; katalog ClickHouse tidak lagi menampilkan nama scratch. Hitungan database utama sesudah cleanup tetap Bronze 218, Silver 102, Gold 46. Skrip uji sementara dihapus.

### Status

**LULUS dan diterima pengguna.** Migrasi, health API, pemuatan DAG, status pause, scheduler, happy path, penandaan error, recovery melalui full refresh manual, kesetaraan hitungan seluruh model scratch dengan model utama, cleanup scratch, dan stop normal terverifikasi. Uji mensimulasikan error query pada satu model dbt; ini tidak mensimulasikan process kill, host/power loss, atau kegagalan storage. Pantau resource setiap kali stack dinyalakan.

### Hal terbuka dan Pola Eksekusi

- **Pola Utama Aktif — Event-Driven Pipeline (Pemicu Mendaratnya Data Bronze):**
  - DAG `dwh_analytics_refresh` beroperasi dalam mode `schedule=None` (tanpa timer pasif berulang). Airflow hanya bangun dan mengeksekusi 4 task dbt saat terpicu oleh mendaratnya data baru dari streaming Kafka ke ClickHouse Bronze.
  - Pemicu mengimplementasikan tiga mitigasi:
    1. *Mencegah Trigger Storm:* Mekanisme debouncing penahan buffer (~5 detik) dan state lock konkurensi `max_active_runs = 1` memastikan Airflow tidak pernah dibanjiri panggilan ganda saat trafik transaksi deras.
    2. *Mencegah Race Condition:* Verifikasi query langsung ke `bronze.pesanan` memastikan data benar-benar telah mendarat di disk ClickHouse sebelum dbt build dimulai.
    3. *Keandalan & Zero Waste:* Airflow berada dalam keadaan *zero idle compute* (tidak membakar CPU/RAM) saat tidak ada aktivitas transaksi baru di OLTP/Kafka.
- **Pola Alternatif Cadangan — Jadwal Berkala (Interval 60s):**
  - Dapat diaktifkan kembali secara opsional dengan menyetel env var `DWH_ANALYTICS_INTERVAL_SECONDS` (misal 60 detik) bila lingkungan operasional menghendaki polling berbasis waktu tanpa pemantau event.
- **Tahap berikutnya:** Metabase dan akses Gold tidak masuk tahap ini.

## Arti `dbt build --full-refresh` pada proyek ini

“Dibangun ulang” berarti setiap model dbt bertipe `table` menghasilkan tabel target baru dari query modelnya pada setiap run. Pada adapter dbt-clickhouse `1.10.3` dan database ClickHouse `Atomic` yang dipakai proyek ini, adapter membuat tabel pengganti, mengisi hasil query, lalu menukar nama tabel secara atomik per tabel (`EXCHANGE TABLES`) dan membersihkan backup. Jadi bukan menjalankan `TRUNCATE` pada seluruh Silver/Gold terlebih dahulu; data lama untuk sebuah model tetap tersedia sampai tabel penggantinya siap.

Jaminan tersebut berlaku **per tabel**, bukan untuk seluruh graph dbt sekaligus. Bila proses berhenti di antara dua model, sebagian model dapat berisi hasil run terbaru dan sebagian masih dari run sebelumnya. Karena itu satu happy-path run belum membuktikan pemulihan di tengah proses; jangan aktifkan jadwal otomatis atau retry sebelum recovery diuji. Lihat [materialization table adapter versi 1.10.3](https://raw.githubusercontent.com/ClickHouse/dbt-clickhouse/v1.10.3/dbt/include/clickhouse/macros/materializations/table.sql) dan [konsep materialisasi dbt](https://docs.getdbt.com/docs/build/materializations).
