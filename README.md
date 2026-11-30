# Game Commerce Data Warehouse

> **Catatan untuk AI Agent:** wajib baca dan patuhi [AGENTS.md](AGENTS.md) serta [§6 Tata Kelola Pengembangan AI](#6-tata-kelola-pengembangan-ai-dan-pemilihan-skill) sebelum merencanakan atau mengubah file apa pun.

Platform data warehouse dan analitik end-to-end untuk transaksi e-commerce produk digital, mencakup penjualan langsung top-up game, voucher digital dan promo, serta transaksi reseller prabayar berbasis saldo. Sistem ini memisahkan beban transaksional (OLTP) dari beban analitik (OLAP) melalui replikasi berbasis log transaksi (CDC) secara kontinu, transformasi berlapis (Medallion Architecture), dan orkestrasi berbasis kejadian (*event-driven*).

---

## 1. Konteks Bisnis dan Cakupan Sistem

Platform ini melayani tiga lini produk digital dengan kontrak transaksi yang konsisten di dua mesin database transaksional yang berjalan independen (MySQL dan PostgreSQL):

1. **Top-up Game (Scope A):** pemesanan item digital, percobaan pembayaran (termasuk skenario gagal dan *retry*), serta pemenuhan pengiriman item per baris pesanan.
2. **Voucher Digital dan Promo (Scope B):** penerbitan dan pengiriman kode voucher digital per unit, serta pengelolaan klaim promo potongan harga saat checkout (hanya untuk pesanan top-up penuh oleh pelanggan terdaftar).
3. **Reseller Prabayar dan Saldo (Scope C):** pengelolaan profil mitra reseller, tarif harga khusus reseller, pengisian deposit saldo, debit saldo atomik saat pembelian, serta pencatatan mutasi saldo *append-only* (termasuk pengembalian dana saat pemenuhan gagal final).

### Tujuan Utama Arsitektur
- **Menjaga isolasi OLTP:** kueri analitik berat dan pelaporan dashboard tidak pernah menyentuh database transaksional.
- **Menyatukan sumber heterogen:** data transaksi dari MySQL dan PostgreSQL disatukan dengan mempertahankan identitas asal (`sistem_sumber`) dan histori perubahan lengkap.
- **Menjamin keandalan data analitik:** data mentah disimpan apa adanya (*append-only*), divalidasi dan dideduplikasi di Silver, lalu disajikan per KPI di Gold dengan gerbang kualitas otomatis sebelum terbaca oleh BI.

---

## 2. Cara Kerja End-to-End dan Kolaborasi Antar-Komponen

```mermaid
flowchart LR
    subgraph OLTP["1. Sistem Transaksional (OLTP)"]
        M[(MySQL 8.4.11)]
        P[(PostgreSQL 18.6)]
    end

    subgraph CDC["2. Capture & Streaming"]
        DM[Debezium MySQL]
        DP[Debezium PostgreSQL]
        KC[Kafka Connect 3.4.3]
        K[(Apache Kafka 4.1.2 KRaft)]
        M -->|binlog ROW/FULL| DM
        P -->|WAL logical replication| DP
        DM --> KC
        DP --> KC
        KC -->|Event CDC per tabel| K
    end

    subgraph DWH["3. Data Warehouse (ClickHouse 26.8.21)"]
        B[(Bronze: MergeTree append-only)]
        S[(Silver: Cleaned & Conformed)]
        G[(Gold: Serving & Release)]
        K -->|Kafka Engine + Materialized View| B
        B -->|dbt run + test| S
        S -->|dbt run + test| G
    end

    subgraph ORCH["4. Orkestrasi & Serving"]
        AF[Airflow 3.3.2 Event-Driven]
        MB[Metabase v0.63.18 Read-Only]
        AF -.->|Trigger saat ada data baru| S
        AF -.->|Quality Gate: Silver lulus -> Gold| G
        G --> MB
    end
```

### Peran, Cara Kerja, dan Alasan Pemilihan Tools

| Komponen & Versi | Mengapa Dipilih | Cara Kerja & Kolaborasi dengan Komponen Lain |
|---|---|---|
| **MySQL `8.4.11` & PostgreSQL `18.6`** | Membuktikan arsitektur mampu menangani lebih dari satu engine OLTP yang umum dipakai di industri dengan kontrak bisnis setara namun menghasilkan aliran transaksi independen. | Menulis transaksi bisnis nyata/sintetis ke tabel operasional. MySQL mencatat perubahan ke binary log (`ROW`/`FULL`), sedangkan PostgreSQL mencatat ke Write-Ahead Log (`wal_level=logical`). |
| **Debezium Connect `3.4.3.Final`** | Membaca log transaksi database secara langsung tanpa membebani tabel OLTP dengan *polling* `SELECT` berkala, serta menangkap setiap operasi (`insert`, `update`, `delete`) beserta metadata transaksi. | Membaca binlog MySQL dan slot replikasi logis PostgreSQL, lalu menerbitkan event CDC berformat JSON ke topic Kafka per sumber dan per tabel. |
| **Apache Kafka `4.1.2` (KRaft)** | Bertindak sebagai *buffer* dan *replay log* antara OLTP dan warehouse sehingga lonjakan trafik atau restart ClickHouse tidak menyebabkan kehilangan event. Mode KRaft menghilangkan ketergantungan ZooKeeper. | Menerima event dari Debezium ke topic per tabel dengan primary key UUID sebagai *message key* untuk menjaga urutan per baris, lalu menyimpannya selama jendela retensi (default lokal 7 hari). |
| **ClickHouse `26.8.21.10`** | Engine OLAP kolumnar berkecepatan tinggi yang memiliki **Kafka Engine** bawaan sehingga mampu mengonsumsi topic Kafka langsung ke tabel target tanpa service sink tambahan yang terpisah. | **Bronze:** `Kafka Engine` membaca topic dan `Materialized View` mengalirkannya ke tabel `MergeTree` *append-only*. **Silver & Gold:** menyimpan hasil transformasi tervalidasi dan tabel siap saji (*serving*). |
| **dbt `1.12.6` (dbt-clickhouse)** | Menjadikan seluruh logika transformasi SQL terstruktur sebagai kode (*version-controlled*), memiliki *lineage* jelas, dan dilengkapi *data testing* otomatis sebelum data disajikan. | Mengambil histori CDC dari Bronze, membersihkan serta mendeduplikasi ke **Silver**, lalu membentuk metrik bisnis dan tabel fakta/agregasi ke **Gold**. |
| **Apache Airflow `3.3.2`** | Memisahkan orkestrasi pekerjaan terbatas (*bounded batch/refresh*) dari aliran CDC kontinu. Menyediakan riwayat eksekusi, visibilitas kegagalan per tahap, dan gerbang kualitas. | Berjalan dalam mode **event-driven (`schedule=None`)**: dipicu ketika data baru mendarat di Bronze. Menjalankan 4 task berurutan: `build_silver` -> `test_silver` -> `build_gold` -> `test_gold` (kegagalan tes Silver otomatis memblokir Gold). |
| **Metabase `v0.63.18.x`** | Menyediakan antarmuka BI interaktif yang ringan dengan dukungan driver ClickHouse bawaan tanpa plugin eksternal. | Terhubung menggunakan akun khusus `metabase_reader` yang dibatasi **read-only (`SELECT`)** hanya ke layer Gold dan view pemantauan CDC. |

---

## 3. Pendekatan dan Praktik Terbaik yang Diterapkan

1. **Medallion Architecture yang Tegas (Bronze / Silver / Gold):**
   - **Bronze (*Source-Aligned Append-Only*):** menyimpan setiap event CDC beserta kolom bertipe dan metadata (`sistem_sumber`, operasi, waktu sumber, waktu terima). Tombstone null disaring sebagai marker transport, sedangkan event bisnis `op=d` tetap tersimpan untuk audit histori.
   - **Silver (*Conformed & Deduplicated*):** melakukan deduplikasi event transport, konversi zona waktu pelaporan (`Asia/Jakarta` / WIB sambil mempertahankan *instant* UTC asli), dan penyelarasan kontrak antar-sumber.
   - **Gold (*Serving per KPI & Grain*):** dioptimalkan khusus untuk kebutuhan pertanyaan dashboard dan metrik bisnis, bukan *star schema* generik atau satu tabel datar raksasa.
2. **Orkestrasi Event-Driven:**
   - DAG Airflow `dwh_analytics_refresh` diset `schedule=None` secara default. Refresh Silver dan Gold hanya berjalan saat ada transaksi baru yang masuk ke Bronze (baik dipicu otomatis oleh runner E2E maupun mode *watcher*), sehingga hemat resource dan menghindari eksekusi sia-sia. Opsi jadwal berkala tetap tersedia lewat variabel lingkungan `DWH_ANALYTICS_INTERVAL_SECONDS`.
3. **Quality Gate & Pertukaran Tabel Atomik:**
   - Pada Airflow, kegagalan di `test_silver` menghentikan pipeline sebelum `build_gold` berjalan. Di ClickHouse (`Atomic` database), dbt membangun tabel baru lalu menukarnya secara atomik per model.
4. **Rilis Analitik Tervalidasi & Pemantauan CDC:**
   - Selain dashboard bisnis utama (Dashboard ID 4, 4 tab, 35 kartu analitik), sistem menyediakan jalur pemantauan CDC terpisah (Dashboard ID 3) untuk melacak status replikasi terkini, jumlah event valid, serta riwayat perubahan record dengan ID yang sama.
5. **Isolasi Keamanan & Infrastruktur:**
   - Seluruh service dipisahkan per `profile` di satu `compose.yaml`, port hanya dibuka ke `127.0.0.1`, dan kredensial disimpan di `.secrets/` (di-mount sebagai Docker secrets) tanpa pernah masuk ke kode atau log.

---

## 4. Struktur Folder Repository

```text
.
├── compose.yaml              # Definisi seluruh service Docker (OLTP, Kafka, Connect, ClickHouse, Metabase, Airflow)
├── AGENTS.md                 # Aturan kerja, tata kelola, dan batasan wajib untuk semua AI agent
├── README.md                 # Dokumen ini: ringkasan bisnis, arsitektur E2E, dan peta navigasi
├── Game Commerce Analytics — Metabase (1).fig  # Referensi desain UI dashboard Metabase di Figma
│
├── airflow/                  # Konfigurasi & DAG orkestrasi Apache Airflow
│   └── dags/                 # DAG aktif (dwh_analytics_refresh.py)
│
├── config/                   # Konfigurasi konektor & komponen lokal (mis. Debezium connector configs)
│
├── dbt/                      # Proyek transformasi ClickHouse (models Bronze/Silver/Gold, tests, profiles)
│
├── docker/                   # Dockerfile custom (Airflow+dbt), init SQL ClickHouse, dan panduan operasi Docker
│   └── README.md             # Inventaris container, batas resource, dan prosedur recovery lokal
│
├── docs/                     # Pusat dokumentasi proyek (bisnis, keputusan, scope, dan teknis)
│   ├── README.md             # Indeks dokumentasi lengkap dan riwayat checkpoint
│   ├── non-technical/        # Kebutuhan bisnis (06-prd.md) & riset domain publik (08-vocagame-*.md)
│   ├── project/              # Log keputusan disetujui/terbuka dan roadmap (00-decisions-and-roadmap.md)
│   ├── scopes/               # Spesifikasi domain, ERD logis, dan DDL SQL per scope (A, B, C)
│   └── technical/            # Panduan teknis terstruktur (01 s.d. 08) dan arsitektur (adr/ ADR-001 s.d. ADR-006)
│
├── scripts/                  # Seluruh skrip utilitas, generator data sintetis, dashboard setup, dan unit test
│   ├── generators/           # Generator transaksi OLTP (Scope A/B/C) & runner simulasi E2E (simulate_e2e.py)
│   ├── pipeline/             # Skrip kontrak kolom Bronze, monitoring CDC, rilis analitik, & init secrets
│   ├── dashboards/           # Skrip provisioning & verifikasi otomatis kartu/dashboard Metabase
│   └── tests/                # Suite unit test offline (110 test Python unittest)
│
└── .secrets/                 # Kredensial lokal (file-backed Docker secrets) & folder backups/ (diabaikan Git)
```

---

## 5. Panduan Membaca (Harus Mulai dari Mana?)

### Untuk Pembaca Baru / Reviewer Bisnis & Arsitektur
1. **Halaman ini (`README.md`):** pahami gambaran besar bisnis, arsitektur E2E, dan alasan pemilihan tools.
2. **[PRD (Kebutuhan Bisnis & KPI)](docs/non-technical/06-prd.md):** baca tujuan bisnis, definisi metrik yang disetujui, serta rancangan 4 tab dashboard Game Commerce.
3. **[Arsitektur dan Standar Teknis](docs/technical/02-architecture-and-standards.md) & [ADR](docs/technical/adr/):** lihat alasan desain mendalam, kontrak streaming, dan trade-off per komponen.
4. **Struktur Data per Scope:**
   - [Scope A: Top-up Game](docs/scopes/scope-a-topup-game/README.md)
   - [Scope B: Voucher Digital & Promo](docs/scopes/scope-b-voucher/README.md)
   - [Scope C: Reseller Prabayar & Saldo](docs/scopes/scope-c-reseller/README.md)

### Untuk Pengujian / Menjalankan Sistem Secara Lokal
1. **[Panduan Docker Lokal](docker/README.md):** pahami cara menyalakan profile service, batas RAM, dan prosedur recovery.
2. **[Panduan Review & Pengujian E2E](docs/technical/08-e2e-review-and-testing-guide.md):** langkah lengkap menjalankan preview (`--dry-run`), simulasi manual per scope, simulasi otomatis *event-driven* (`simulate_e2e.py`), verifikasi CDC, dan pengecekan Metabase.
3. **Jalankan Unit Test Offline:**
   ```powershell
   python -B -m unittest discover -s scripts/tests -t scripts -v
   ```

---

## 6. Tata Kelola Pengembangan AI dan Pemilihan Skill

Pengembangan repository ini menggunakan alur kerja AI yang terstruktur dan dapat diaudit (*AI-assisted engineering*), bukan sekadar generasi kode bebas. Aturan dan skill berikut dipilih untuk menjaga kualitas rekayasa data sekaligus efisiensi:

- **Skill Domain Teknis (`.agents/skills/`):** mencakup `kafka-cdc-review`, `clickhouse-best-practices`, `using-dbt-for-analytics-engineering`, `airflow-authoring-dags`, `build-dashboard`, dan `visualize-data`. Dipilih agar desain topik CDC, *ORDER BY* ClickHouse, model dbt, DAG Airflow, serta tata letak dashboard mengikuti praktik standar tiap komponen tanpa mengubah definisi metrik di PRD.
- **Ponytail (*Lazy Senior Dev Mode* di `AGENTS.md`):** mencegah *over-engineering* dengan memaksa AI mencari reuse kode yang ada sebelum menulis baru, memperbaiki akar masalah, dan selalu meninggalkan uji verifikasi.
- **Antislop (`antislop` & `antislop-copywriting`):** menjaga dokumentasi, komentar kode, dan visualisasi tetap faktual, bebas klaim tanpa bukti, dan bersih dari bahasa pemasaran AI.
- **RTK & Caveman:** RTK memadatkan output perintah terminal yang panjang agar konteks AI tetap fokus pada sinyal error/hasil, sedangkan Caveman dipakai khusus saat komunikasi tahap implementasi teknis (kode/SQL/debug) untuk menghemat token tanpa mengurangi kelengkapan penjelasan pada tahap analisis maupun dokumentasi.

### Protokol Onboarding untuk AI Agent
**Sebelum merencanakan, mengubah file, atau menjalankan operasi proyek, setiap AI agent wajib membaca dan mengikuti [AGENTS.md](AGENTS.md).**

1. Baca [AGENTS.md](AGENTS.md) dan [tata kelola AI serta batas proyek](docs/technical/01-ai-governance-and-boundaries.md).
2. Gunakan [indeks dokumentasi](docs/README.md) dan [rencana teknis](docs/technical/03-stage-plan-and-checkpoints.md) untuk melihat status tahap aktif.
3. Baca source/config aktual dan skill relevan di [.agents/skills](.agents/skills/) (daftar sumber dicatat di [UPSTREAM.md](.agents/skills/UPSTREAM.md)).
4. Untuk setiap pekerjaan dashboard/visualisasi, ikuti [standar desain dashboard](docs/technical/07-metabase-and-dashboard-design.md), [build-dashboard](.agents/skills/build-dashboard/SKILL.md), dan [visualize-data](.agents/skills/visualize-data/SKILL.md) tanpa mengubah definisi metrik yang disetujui.

Prompt awal bila menjalankan agen baru yang tidak memuat `AGENTS.md` secara otomatis:

> Baca `README.md` dan `AGENTS.md` di root proyek, ikuti protokol onboarding serta dokumen/skill yang relevan, lalu periksa status tahap aktif sebelum bekerja. Jangan mengubah metrik yang telah disetujui tanpa persetujuan saya.
