# Panduan Review dan Praktik E2E Portofolio A/B/C

**Status:** Panduan aktif untuk review release `3b970ab707f413bb7ef645d7` dan pengujian lokal terpadu Scope A, B, dan C.  
**Pembaca:** Pemilik proyek dan pengembang yang ingin memahami arsitektur, memeriksa hasil analitik/monitoring yang tersedia, atau menjalankan pipeline data dari awal secara mandiri.  
**Prasyarat:** Instalasi Docker Desktop dan Python lokal. Seluruh data transaksi bersifat sintetis dan dieksekusi di lingkungan lokal laptop.

> [!NOTE]
> **Fungsi Opsi `python -B` pada Perintah:**  
> Flag `-B` (*don't write bytecode*) menginstruksikan Python mengeksekusi skrip di memori tanpa menulis file kompilasi cache (`__pycache__/*.pyc`) ke disk. Ini menjaga folder repositori tetap bersih dan memastikan Python selalu membaca kode skrip terbaru.

---

<a id="0-review-e2e-portofolio-abc-saat-ini"></a>
## 1. Arsitektur dan Alur Data Portofolio

Alur data portofolio ini menghubungkan transaksi operasional (OLTP) independen hingga penyajian analitik bisnis (BI) melalui arsitektur Medallion di ClickHouse:

```
[Generator Transaksi]
       ↓ (1. Auto-execute SQL Transactions)
[MySQL & PostgreSQL]
       ↓ (2. STREAMING OTOMATIS: Binlog / WAL via Debezium CDC)
[Kafka Connect & Broker]
       ↓ (3. STREAMING OTOMATIS: Kafka Engine Ingestion)
[ClickHouse Bronze] (Raw CDC Log & Riwayat Versi Imutabel)
       │
       ▼ (4. BATCH ELT: dbt Build — Manual CLI atau Terjadwal via Airflow DAG)
[ClickHouse Silver (13 Model) & Gold (12 Model)]
       ↓ (5. Visualisasi & Audit Query)
[Metabase Dashboard 4 (Analitik) & Dashboard 3 (Monitoring)]
```

> [!IMPORTANT]
> **Pemisahan Streaming vs Batch & Event-Driven Trigger:**  
> * **Otomatis (Streaming):** OLTP → Debezium → Kafka → ClickHouse Bronze berjalan *real-time* begitu ada transaksi masuk.  
> * **Event-Driven Transform (Airflow + dbt):** ClickHouse Bronze → Silver → Gold beroperasi dalam mode **Event-Driven (`schedule=None`)**. Begitu data baru terdeteksi mendarat di Bronze dari Kafka CDC, Airflow DAG `dwh_analytics_refresh` dipicu secara reaktif (dengan *debouncing* buffer dan *concurrency lock*). Airflow berada dalam keadaan *zero idle compute* saat tidak ada data baru. Opsi fallback jadwal berkala 60s tetap dapat diaktifkan melalui `DWH_ANALYTICS_INTERVAL_SECONDS`. Rincian arsitektur ada di [catatan teknis Airflow](20-airflow-scope-a.md#hal-terbuka-dan-pola-eksekusi).

### Domain Bisnis per Scope

| Scope | Domain Bisnis | Peran Transaksi | Output Analitik / Verifikasi |
| :--- | :--- | :--- | :--- |
| **A — Top-up Game** | Pembelian langsung item game (voucher game/kredit). | Membentuk entitas inti: pesanan (*orders*), item rincian, upaya pembayaran (*payment attempts*), dan pemenuhan digital (*fulfillment*). | Penjualan dibayar dan pesanan terpenuhi dihitung per sumber. Membuktikan alur retry pembayaran dan pemenuhan. |
| **B — Voucher & Promo** | Penjualan voucher serial dan program promosi diskon. | Mengelola lifecycle kode serial voucher dan kupon promo (*claim*, *held*, *consumed*, *released*). Menyimpan snapshot nilai diskon pada pesanan. | Membuktikan bahwa kode terbit terpisah dari kode terkirim. Tab promo membandingkan pesanan promo vs non-promo. |
| **C — Reseller (VocaBisnis)** | Pembelian grosir B2B berbasis deposit saldo prabayar. | Mencatat transaksi mutasi buku besar (*ledger*) reseller: deposit, pemotongan saldo belanja, dan pengembalian (*refund*). | Rekonsiliasi saldo akun terhadap total mutasi buku besar (harus cocok, misal Rp191.000 pada fixture standar). |

### Ketentuan Arsitektur

* **Dua Sumber Paralel:** MySQL dan PostgreSQL adalah dua OLTP terpisah. Kolom `sistem_sumber` membedakan asal data agar ID yang identik tidak bertabrakan dan metrik tidak dijumlahkan menjadi satu total bisnis yang keliru.
* **Streaming CDC & Kafka Buffer:** Debezium menangkap log mutasi (binlog MySQL dan WAL PostgreSQL). Kafka berfungsi sebagai buffer replay jika ClickHouse mengalami jeda konsumsi.
* **ClickHouse Medallion:**
  * **Bronze:** Menyimpan seluruh event log mentah dan metadata offset Kafka.
  * **Silver (13 model):** Menyeragamkan tipe data, menyamakan kontrak kolom kedua database, memisahkan PII, dan menentukan status terkini record.
  * **Gold (12 model):** Menyusun mart analitik dimensional (fakta penjualan, performa produk, funnel pembayaran, efektivitas promo, ledger reseller).
* **Serving Metabase:**
  * **Dashboard 4 (Analitik Game Commerce B-7):** 4 tab (*Ringkasan Bisnis*, *Analisis Produk*, *Pembayaran & Pemenuhan*, *Analisis Promo*) dengan 35 kartu query tersimpan.
  * **Dashboard 3 (Pemantauan CDC A/B/C):** 3 kartu audit operasional untuk memeriksa 25 tabel sumber dan riwayat versi record.

---

## 2. Mode Review Cepat (Read-Only)

Gunakan mode ini bila ingin langsung memeriksa dashboard analitik dan hasil data yang sudah ada di database lokal tanpa menulis transaksi baru.

1. **Periksa Status Container:**
   ```powershell
   docker compose ps
   ```
   Pastikan container `mysql-oltp`, `postgres-oltp`, `kafka`, `connect`, `clickhouse`, dan `metabase` berstatus `Up` (*healthy*). Jika belum menyala, ikuti perintah startup di Bagian 3 Tahap 1.

2. **Buka Dashboard Analitik Game Commerce:**  
   Akses di browser: [http://127.0.0.1:13000/dashboard/4](http://127.0.0.1:13000/dashboard/4)  
   * Buka tab: **Ringkasan Bisnis**, **Analisis Produk**, **Pembayaran & Pemenuhan**, atau **Analisis Promo**.
   * Pilih tepat satu sumber melalui dropdown **Sumber data** (`mysql` atau `postgresql`). Jangan memilih keduanya sekaligus.
   * Nilai acuan data rilis stabil: Rp2.197.000 penjualan dibayar (99 pesanan eligible dibayar per sumber).

3. **Buka Dashboard Pemantauan CDC:**  
   Akses di browser: [http://127.0.0.1:13000/dashboard/3](http://127.0.0.1:13000/dashboard/3)  
   * Pilih **Sumber data** dan **Entitas sumber** (tersedia 25 tabel bisnis Scope A, B, C).
   * Pilih salah satu baris di **Record (detail)** untuk melihat riwayat perubahan data versi demi versi pada ID record yang sama.

4. **Verifikasi Query Tersimpan secara Otomatis:**
   ```powershell
   # 1. Verifikasi 35 kartu query analitik Game Commerce B-7 (Dashboard 4)
   python -B scripts/dashboards/setup_game_commerce_analytics_dashboard.py --verify

   # 2. Verifikasi 3 kartu pemantauan audit CDC (Dashboard 3)
   python -B scripts/dashboards/setup_scope_a_monitoring_dashboard.py --verify --record mysql=05be7ae4-1d3e-5510-a0f7-b68f00655598 --record postgresql=533e15dc-39dc-5dd2-804f-92440666c1f0
   ```
   Kedua skrip hanya membaca (*read-only*) dan memastikan seluruh query kartu di Metabase dapat dieksekusi tanpa error SQL.

---

## 3. Praktik Mandiri: Eksekusi Pipeline Data End-to-End

Panduan ini membawa kamu menjalankan seluruh rantai data dari persiapan lingkungan, eksekusi transaksi, pemantauan CDC, transformasi data warehouse, hingga penyajian analitik.

---

### Tahap 1: Persiapan Lingkungan & Konektivitas Database

1. **Nyalakan Service Inti Portofolio:**
   ```powershell
   docker compose --profile oltp --profile kafka --profile connect --profile clickhouse --profile metabase up -d
   ```

2. **Parameter Koneksi Database Lokal (untuk DBeaver / DBCode / CLI):**

   | Parameter | MySQL (Scope A/B/C) | PostgreSQL (Scope A/B/C) | ClickHouse (Data Warehouse) |
   | :--- | :--- | :--- | :--- |
   | **Host Laptop** | `127.0.0.1` | `127.0.0.1` | `127.0.0.1` |
   | **Port Laptop** | `13306` | `15432` | `18123` (HTTP) / `19000` (Native) |
   | **Database / Schema** | `oltp_topup_game` | `oltp_topup_game` (schema `public`) | `bronze`, `silver`, `gold`, `pemantauan` |
   | **Username** | `root` | `postgres` | `porto_admin` |
   | **File Password** | `.secrets/mysql_root_password` | `.secrets/postgres_password` | `.secrets/clickhouse_password` |

3. **Pastikan Konektor Debezium Berstatus `RUNNING`:**
   ```powershell
   Invoke-RestMethod http://127.0.0.1:18083/connectors/scope-a-mysql/status | ConvertTo-Json -Depth 4
   Invoke-RestMethod http://127.0.0.1:18083/connectors/scope-a-postgres/status | ConvertTo-Json -Depth 4
   ```
   Pastikan bagian `connector.state` dan `tasks[0].state` keduanya bernilai `"RUNNING"`.

---

### Tahap 2: Pembuatan Transaksi & Ingesti Streaming CDC

#### Referensi Lengkap Parameter Generator

| Parameter | Scope | Tipe / Opsi | Nilai Default | Sifat | Penjelasan Teknis & Bisnis |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `--source` | A, B, C | `mysql`, `postgres`, `both` | - | **Wajib** | Menentukan target database OLTP yang akan menerima penulisan transaksi sintetis. |
| `--run-id` | A, B, C | String | `auto-<scope>-<timestamp>` | Opsional | Kunci pengenal batch unik untuk menjamin idempotensi penulisan transaksi. |
| `--start-at` | B, C | ISO-8601 atau `now` | `now` | Opsional | Waktu basis simulasi kejadian bisnis. Nilai `now` memakai jam laptop saat ini. |
| `--dry-run` | A, B, C | Flag boolean | `False` | Opsional | Mode simulasi *read-only*. Menghitung rencana batch tanpa menyentuh database atau jaringan. |
| `--execute` | B, C | Flag boolean | `True` (jika tanpa `--dry-run`/`--sql`) | Opsional | Menjalankan penulisan ke OLTP. Menjadi perilaku bawaan jika `--dry-run` tidak disertakan. |
| `--sql` | B, C | Flag boolean | `False` | Opsional | Mencetak string query SQL DRAFT ke terminal tanpa mengeksekusinya ke database. |
| `--orders` | A | Integer (> 0) | `6` | Kondisional | Jumlah pesanan per sumber pada mode batch Scope A (wajib jika tanpa `--continuous`). |
| `--continuous`| A | Flag boolean | `False` | Kondisional | Mengaktifkan generator dalam mode streaming terus-menerus hingga dihentikan (`Ctrl+C`). |
| `--interval-seconds` | A | Float (>= 0) | `60.0` | Opsional | Jeda waktu tunggu (detik) antar pesanan saat mode kontinu aktif. |
| `--event-step-seconds` | A | Float (>= 0) | `1.0` | Opsional | Jarak waktu sintetis (detik) antar perubahan status pesanan (checkout -> bayar -> selesai). |
| `--refresh-analytics` | A / E2E | Flag boolean | `False` | Opsional | Memicu refresh Airflow DAG `dwh_analytics_refresh` secara *event-driven* setelah data CDC mendarat di Bronze. |
| `--deposit` | C | Decimal string | - | **Wajib (C)** | Jumlah nominal deposit saldo awal reseller (contoh: `200000`). |
| `--topup-price` | C | Decimal string | - | **Wajib (C)** | Harga khusus yang dibebankan kepada reseller untuk item top-up (contoh: `9000`). |
| `--voucher-price` | C | Decimal string | - | **Wajib (C)** | Harga khusus yang dibebankan kepada reseller untuk voucher (contoh: `48000`). |

#### 1. Uji Pratinjau Aman (Dry-Run)
Gunakan flag `--dry-run` untuk melihat ringkasan rencana transaksi tanpa menulis ke database:

```powershell
# Preview Scope A (top-up game, 2 pesanan per sumber)
python -B scripts/generators/generate_scope_a.py --source both --orders 2 --dry-run

# Preview Scope B (voucher digital & klaim promo)
python -B scripts/generators/generate_scope_b.py --source both --dry-run

# Preview Scope C (deposit saldo & pesanan reseller)
python -B scripts/generators/generate_scope_c.py --source both --deposit 200000 --topup-price 9000 --voucher-price 48000 --dry-run
```

#### 2. Tulis Transaksi Nyata ke Database OLTP
Jalankan generator tanpa flag `--dry-run` agar skrip **otomatis mengeksekusi** transaksi ke MySQL dan PostgreSQL:

```powershell
# 1. Tulis 2 pesanan Scope A (top-up game) per sumber
python -B scripts/generators/generate_scope_a.py --source both --orders 2

# 2. Tulis transaksi Scope B (voucher & promo) per sumber
python -B scripts/generators/generate_scope_b.py --source both

# 3. Tulis transaksi Scope C (deposit saldo reseller) per sumber
python -B scripts/generators/generate_scope_c.py --source both --deposit 200000 --topup-price 9000 --voucher-price 48000
```

* **Dampak Eksekusi:**
  * Scope A menulis entitas pesanan dan pemenuhan digital (`committed=1`).
  * Scope B menulis unit voucher, kode serial, dan klaim diskon promo (`executed=true`).
  * Scope C menulis mutasi saldo rekening reseller (`executed=true`, `reconciled=true`).

#### 2b. Simulasi E2E Terpadu Berkelanjutan (Pendekatan Otomatis / Event-Driven)
Untuk menjalankan simulasi transaksi Scope A, B, dan C secara terus-menerus sekaligus memicu refresh Silver/Gold di Airflow secara *event-driven* begitu data mendarat di Bronze:
```powershell
# Pastikan service Airflow juga menyala terlebih dahulu
docker compose --profile airflow up -d airflow-scheduler airflow-api-server airflow-dag-processor

# Jalankan simulasi kontinu E2E + event-driven trigger Airflow (Ctrl+C untuk berhenti)
python -B scripts/generators/simulate_e2e.py --refresh-analytics --interval 60
```
*Setiap siklus mengirim transaksi Scope A, B, dan C ke MySQL & PostgreSQL, mengalir otomatis ke Bronze via Kafka, lalu memicu DAG Airflow `dwh_analytics_refresh` begitu data terkonfirmasi di Bronze.*

**Mode Watcher Daemon (untuk transaksi manual / skrip terpisah):**
```powershell
# Memantau tabel ClickHouse Bronze secara reaktif dan memicu Airflow saat ada data baru masuk
python -B scripts/generators/simulate_e2e.py --watch-bronze
```
*(Catatan pengembangan masa depan: Pendekatan Airflow awal berbasis timer berkala `60s` tetap tersedia sebagai opsi cadangan/pengembangan lanjutan via `DWH_ANALYTICS_INTERVAL_SECONDS`; rincian lengkap ada di [catatan teknis Airflow](06-airflow-orchestration.md#hal-terbuka-dan-pola-eksekusi)).*

#### 3. Pantau Replikasi CDC (Kafka & ClickHouse Bronze)
Periksa topik Kafka yang terisi event:
```powershell
docker compose --profile kafka exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list
```

Periksa data mentah CDC yang terserap ke ClickHouse Bronze:
```powershell
docker compose --profile clickhouse exec -T clickhouse clickhouse-client --database bronze --query "SELECT sistem_sumber, count() AS total_event, max(waktu_diterima) AS terakhir_masuk FROM pesanan WHERE jenis_pesan = 'event' GROUP BY sistem_sumber"
```
*(Catatan: Jika muncul error autentikasi `porto_admin`, pastikan container `clickhouse` sudah di-recreate dengan `docker compose --profile clickhouse up -d clickhouse` agar konfigurasi `/etc/clickhouse-client/config.d/client.xml` terbuat otomatis.)*

Verifikasi keselarasan urutan kolom Bronze terhadap OLTP aktif:
```powershell
python -B scripts/pipeline/bronze_source_columns.py --check-order
```
*Hasil yang diharapkan: `tables_checked=25`, `order_mismatches=0`.*

---

### Tahap 3: Transformasi Data Warehouse (Manual: Airflow Trigger atau dbt CLI)

Data di Bronze masih berupa log mutasi mentah. Gunakan dbt atau pemicu Airflow manual untuk memproses Medallion Architecture:
* **Silver (13 Model):** Konformasi tipe data, isolasi data sensitif, deduplikasi record aktif.
* **Gold (12 Model):** Pemodelan mart analitik dimensi dan fakta untuk melayani visualisasi.

**Opsi A — Picu DAG Airflow secara manual (*Event-Driven* on-demand):**
```powershell
docker compose --profile airflow exec -T airflow-scheduler airflow dags trigger dwh_analytics_refresh
```

**Opsi B — Jalankan container satu-kali (*one-off*) dbt CLI:**
```powershell
docker compose --profile airflow run --rm --no-deps --entrypoint bash airflow-scheduler -lc 'export CLICKHOUSE_PASSWORD="$(cat /run/secrets/clickhouse_password)"; /opt/dbt-venv/bin/dbt build --project-dir /opt/porto/dbt --profiles-dir /opt/porto/dbt --target local --full-refresh'
```

* **Hasil yang Diharapkan:** Seluruh 25 model sukses dikompilasi (`PASS=25`) dan seluruh 106 pengujian integritas data lulus tanpa error (`ERROR=0`).

---

<a id="15-membaca-data-terkini-dan-riwayat-tanpa-sql"></a>
### Tahap 4: Penyajian Analitik & Audit Monitoring di Metabase

1. **Jalankan Verifikasi Otomatis Seluruh Kartu Query:**
   ```powershell
   python -B scripts/dashboards/setup_game_commerce_analytics_dashboard.py --verify
   python -B scripts/dashboards/setup_scope_a_monitoring_dashboard.py --verify --record mysql=05be7ae4-1d3e-5510-a0f7-b68f00655598 --record postgresql=533e15dc-39dc-5dd2-804f-92440666c1f0
   ```
   Output menampilkan verifikasi 41 kartu analitik B-7 dan 3 kartu pemantauan berstatus `OK`.

2. **Tinjau Visual di Browser:**
   * **Dashboard 4 (Analitik Bisnis):** [http://127.0.0.1:13000/dashboard/4](http://127.0.0.1:13000/dashboard/4)
     * Periksa metrik penjualan, tren volume harian, rasio keberhasilan pembayaran, produk margin rendah, antrean pemenuhan, dan perbandingan performa promo.
     * Gunakan dropdown **Sumber data** untuk beralih antara `mysql` dan `postgresql`.
   * **Dashboard 3 (Pemantauan CDC):** [http://127.0.0.1:13000/dashboard/3](http://127.0.0.1:13000/dashboard/3)
     * Mengamati ringkasan event 25 tabel sumber.
     * Menelusuri riwayat versi baris pada kartu *Riwayat versi record* (membaca view `pemantauan.entitas_terkini` dan `pemantauan.riwayat_perubahan`).

---

### Tahap 5: Menghentikan Layanan dengan Aman

Setelah pengujian selesai, hentikan container untuk menghemat resource memori laptop tanpa menghapus volume data:

```powershell
docker compose --profile oltp --profile kafka --profile connect --profile clickhouse --profile metabase stop
```

> [!CAUTION]
> Jangan menjalankan `docker compose down -v` agar database OLTP, topik Kafka, data warehouse ClickHouse, dan metadata dashboard Metabase tidak terhapus.

---

## 4. Referensi Berkas Kunci Repositori

| Berkas / Direktori | Tanggung Jawab Teknis |
| :--- | :--- |
| `compose.yaml` | Definisi seluruh container, jaringan, port forwarding, named volume, dan batas resource. |
| `scripts/generators/generate_scope_a.py` | Generator transaksi sintetis modul Top-up Game (Scope A). |
| `scripts/generators/generate_scope_b.py` | Generator transaksi sintetis modul Voucher Digital & Diskon Promo (Scope B). |
| `scripts/generators/generate_scope_c.py` | Generator transaksi sintetis modul Saldo Reseller / Ledger Prabayar (Scope C). |
| `scripts/dashboards/setup_game_commerce_analytics_dashboard.py` | Pengelola dan penguji verifikasi 35 kartu analitik Dashboard 4 (Game Commerce B-7). |
| `scripts/dashboards/setup_scope_a_monitoring_dashboard.py` | Pengelola dan penguji verifikasi 3 kartu audit Dashboard 3 (Pemantauan CDC). |
| `scripts/pipeline/bronze_source_columns.py` | Skrip verifikasi keselarasan urutan kolom ClickHouse Bronze terhadap OLTP. |
| `dbt/models/silver/` | 13 model dbt Silver ClickHouse (normalisasi skema, deduplikasi, isolasi PII). |
| `dbt/models/gold/` | 12 model dbt Gold ClickHouse (dimensional mart, fakta penjualan, metrik bisnis). |
| `.secrets/` | Penyimpanan kredensial lokal (password database dan token akun pengelola). |
