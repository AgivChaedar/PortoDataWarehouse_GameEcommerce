# Log Keputusan Proyek

**Status:** AKTIF; discovery awal selesai. Log ini menyimpan keputusan dan hal terbuka, bukan duplikasi requirement/hasil uji. Kebutuhan bisnis ada di [PRD](../non-technical/06-prd.md), urutan/gate di [rencana teknis](../technical/03-stage-plan-and-checkpoints.md), dan inventaris lokal di [panduan Docker](../../docker/README.md).

**Konteks:** portofolio e-commerce produk digital sintetis, dua stream MySQL/PostgreSQL independen, lokal Windows/Docker. VocaGame adalah inspirasi publik; ETL-sevima referensi pola, bukan schema/data yang disalin. Detail bukti publik dan keterbatasannya ada di [riset domain](../non-technical/08-vocagame-public-domain-research.md).

## Keputusan dan pertanyaan terbuka

| ID | Pertanyaan/keputusan | Status |
|---|---|---|
| D-01 | Cakupan akhir meliputi Scope A — Top-up Game, Scope B — Voucher Digital, dan Scope C — Reseller/VocaBisnis; delivery bertahap satu scope end-to-end sampai aman, lalu scope berikutnya. Urutan disetujui; detail bisnis Voucher Digital dan Reseller/VocaBisnis dibuka saat workstream masing-masing dimulai. | Urutan terjawab; detail scope lanjutan terbuka |
| D-02 | Audiens portofolio bersifat campuran; kemampuan spesifik yang perlu terlihat masih perlu dipilih. | Sebagian terjawab |
| D-03 | Makna operasional “beberapa detik” serta cara ukur end-to-end; target diminta fleksibel dan realistis untuk simulasi lokal. Default awal sekitar 60 detik, mudah diubah (misalnya 30 detik), diukur aktual. | Sebagian terjawab |
| D-04 | Adaptasi ETL-sevima: struktur folder dan tools dianalisis sebagai baseline; yang cocok diterapkan sesuai tahap, yang tidak cocok ditinggalkan dengan alasan, dan pola maintenance DAG disesuaikan untuk e-commerce/CDC. Domain dan implementasi khusus Siakad tidak dipindahkan. Modul/kode tertentu serta atribusi perlu direview sebelum reuse. | Arah disetujui; seleksi teknis dan detail reuse terbuka |
| D-05 | Windows 11; i7-10750H/12 CPUs; RAM 16 GB menurut gambar; Docker CLI/Compose ada, daemon tidak aktif/terjangkau saat pemeriksaan; storage kosong belum diketahui. | Sebagian terjawab |
| D-06 | Skill data engineering disiapkan per-repo dan diterapkan sesuai tahap; review saat ini selesai. | Terjawab untuk paket yang tersedia |
| D-07 | Kriteria aman per scope telah disetujui; definisi akhir portofolio/MVP demo dan kemampuan yang ingin ditonjolkan masih perlu dipilih. | Sebagian terjawab |
| D-08 | Kedua OLTP memakai kontrak/transaksi sintetis setara dan independen. ERD logis Scope A telah disetujui. Mapping fisik MySQL/PostgreSQL dan DDL harus ditinjau sebelum penerapan schema; perbedaan tipe yang disengaja dicatat. | Baseline ERD/schema diterapkan dan tervalidasi Tahap 8–9; revisi pelanggan 19 Oktober diterapkan dan lulus verifikasi kedua sumber |
| D-09 | Scope top-up: pesanan dibuat; pembayaran pending lalu berhasil/gagal; retry setelah pembayaran gagal; pembayaran berhasil memicu fulfillment top-up berhasil/gagal. Refund ditunda dari scope awal. | Sebagian terjawab |
| D-10 | Pengguna setuju dua jalur sintetis setara MySQL/PostgreSQL, bukan dual-write transaksi yang sama. Maksudnya adalah menunjukkan arsitektur dapat menerima beragam sumber OLTP; batas klaim dan strategi perluasan ke sumber lain tetap perlu dijelaskan. | Disetujui |
| D-11 | Delivery bertahap satu scope end-to-end hingga dirasa aman, lalu menambahkan scope lain, disetujui. Kriteria “aman” telah disetujui pengguna: alur utama/kegagalan berjalan lokal; aliran kedua OLTP ke ClickHouse/model terjaga dan terlabel; hasil cocok dengan generator; latensi memenuhi parameter; rerun tanpa kehilangan/duplikasi; dashboard menjawab metrik scope. | Terjawab |
| D-12 | Metabase menjadi lapisan output analisis. KPI-01–06 Scope A disetujui; KPI-07 estimasi laba kotor ditunda; KPI-08 cancel/refund belum tersedia karena lifecycle tidak termasuk baseline. Metrik reseller mengikuti Scope C. Model dbt dan enam visual Metabase lulus pada Tahap 15/17; refresh dan pipeline E2E diperiksa 20 Oktober, kemudian redesign dan render dashboard setelah refresh diperiksa pada 20 Oktober: tiga KPI ringkasan, lima grafik, dan lima tabel; keenam query asli tetap. Penerimaan Scope A menunggu penilaian pengguna. | KPI-01–06 diterapkan dbt/Metabase; run E2E terbatas lulus hingga Gold, bukan benchmark; lihat catatan Tahap 18 |
| D-13 | E-commerce portofolio dibatasi pada produk digital terinspirasi VocaGame (top-up, voucher digital, reseller), bukan ritel barang fisik. Baseline inti: order multi-item lintas tipe digital; Scope A boleh mencampur game; semua OLTP PK UUID dan `kode_pelanggan` unique; guest checkout; kontak sintetis baseline awal opsional (digantikan D-22); IDR dengan QRIS/e-wallet/transfer bank; fulfillment per item dengan default maksimum 3 attempt yang configurable; cost sintetis per item untuk seluruh kategori digital; ringkasan order diturunkan di analytics. Seluruh data dummy. Detail aturan voucher dan ledger reseller tetap ditetapkan di scope masing-masing. | Disetujui; ERD logis Scope A lulus |
| D-14 | Seluruh PK dan FK OLTP memakai UUID; setiap tabel PK bernama `id`, FK child mengikuti `id_<parent_table>`; kode bisnis unik (contoh `kode_pelanggan`, `kode_pesanan`) terpisah dari relational key. `pesanan` dibuat sejak checkout sebagai parent untuk item dan payment attempts; `total_tagihan` tersimpan sebagai snapshot order. Scope A tidak memakai tabel invoice formal karena checkout top-up tidak memerlukan lifecycle invoice independen. Kebutuhan invoice/receivable ditinjau kembali pada Scope C — Reseller/VocaBisnis. | Disetujui; keputusan invoice Scope A ditutup |
| D-15 | Rancangan fisik Scope A memakai kandidat MySQL 8.4 LTS dan PostgreSQL 18; UUID MySQL `CHAR(36)` dan PostgreSQL `UUID`; uang `DECIMAL/NUMERIC(19,4)`; instant transaksi yang sama pada kedua sumber; zona asal IANA terpisah; `waktu_dibuat` pada semua tabel dan `waktu_diperbarui` hanya pada tabel/baris yang mutable; serta constraint dan indeks setara. Simulasi mencakup WIB/WITA/WIT dengan `Asia/Jakarta`, `Asia/Makassar`, dan `Asia/Jayapura`. Semantik baris order: produk dan akun tujuan sama digabung lewat jumlah; akun berbeda menjadi baris terpisah. DDL disiapkan dan diperiksa statis; parser/server memvalidasi pada tahap setup. | Baseline DDL diterapkan/tervalidasi Tahap 8–9; revisi pelanggan 19 Oktober diterapkan dan lulus verifikasi kedua sumber |
| D-16 | Pengguna meminta pemisahan jelas antara master/referensi dan transaksi, serta normalisasi yang efisien untuk keseluruhan scope. Rancangan saat ini mengelompokkan katalog/customer sebagai master, metode pembayaran sebagai tabel referensi UUID, dan order/payment/fulfillment sebagai transaksi. Status kecil tetap kode terkendali/constraint; tidak dibuat tabel lookup tanpa metadata atau lifecycle pengelolaan tersendiri. Baseline ini telah diterapkan pada DDL Scope A. | Baseline master/referensi/transaksi disetujui dan diterapkan pada 12 tabel OLTP |
| D-17 | Zona asal transaksi merepresentasikan simulasi pembelian WIB/WITA/WIT dan disimpan sebagai zona IANA per order. Zona operasional pipeline, database session, scheduler, log, serta kalender/reporting adalah WIB (`Asia/Jakarta`). Semua timestamp tetap merepresentasikan instant yang sama lintas OLTP/CDC/ClickHouse; writer mengubah jam lokal wilayah ke instant saat simpan, konsumen mem-parsing sesuai kontrak sumber, dan ClickHouse memakai `DateTime64` dengan zona `Asia/Jakarta` untuk tampilan/bucket. PostgreSQL boleh menyimpan `TIMESTAMPTZ` internal sebagai UTC dan MySQL `DATETIME` tetap dikontrak berisi instant UTC demi mapping CDC yang tidak ambigu; detail internal tersebut tidak mengubah zona operasional WIB. Pertahankan `zona_asal` untuk breakdown dan rekonstruksi jam lokal. Hindari timestamp lokal duplikat. | Maksud disepakati; implementasi konfigurasi per layanan diuji pada tahap setup/ingestion |
| D-18 | Pengguna meminta semua nama tabel dan kolom yang dikelola proyek memakai Bahasa Indonesia yang mudah dipahami. PK tetap `id`; FK mengikuti `id_<nama_tabel_induk>`. Rekomendasi teknis: lowercase `snake_case`, ASCII tanpa aksen, nama singkat yang jelas, business key `kode_`. Semua tabel memiliki waktu penciptaan row; `waktu_diperbarui` hanya ada pada master/katalog dan row lifecycle yang benar-benar dapat berubah. Snapshot dan catatan append-only hanya menyimpan waktu penciptaan/kejadian. | Kebutuhan bahasa, pola ID, dan metadata audit disetujui; pemetaan Scope A ada pada ERD/schema/DDL |
| D-19 | Untuk ClickHouse, pengguna memilih nama database layer `bronze`, `silver`, dan `gold`; pengguna menyetujui Docker Compose untuk setup lokal. Silver dibuat per konteks bisnis/grain, Gold berupa serving tables terdenormalisasi tanpa star schema untuk mengurangi join konsumen; tiap serving table tetap satu grain. KPI-06 mengelompokkan pelanggan menurut bulan transaksi berbayar pertama dengan jendela pembelian ulang 30 hari; hanya bulan dengan masa pengamatan lengkap yang dihitung dalam tingkat pembelian ulang. | **Disetujui pada checkpoint Tahap 5.** Detail implementasi teknis mengikuti Tahap 6 dan setup terkait |
| D-20 | Bronze menyimpan histori CDC dengan kolom domain yang mengikuti tabel sumber. Bila kontrak dua sumber setara, gabungkan pada satu tabel per entitas logis dan tambahkan `sistem_sumber`; gunakan engine histori `MergeTree`. Silver dapat membentuk model histori dan model keadaan terkini secara terpisah. Nama/email sintetis tetap di Bronze untuk source-alignment, dikeluarkan dari Silver/Gold secara default, dan akses Bronze dibatasi ke pipeline/pengelola. Keputusan arah ini dicatat pada ADR-001. | Arah dan kebijakan data dummy disetujui; bentuk payload, pre-image/delete, deduplikasi replay, retensi, mapping schema, detail Silver, serta implementasi role/privilege tetap terbuka. |
| D-21 | Pengguna memiliki Compose MySQL belajar Apache Superset (`mysql_local`, database `sekolah`). Inventaris Docker read-only 13 Oktober 2026 menemukan lima container PostgreSQL lama berhenti: `docker-airflow-db-1` (`postgres:16-alpine`), `postgres-db` (`postgres:15`, port 5435), `postgres-airflow` (`postgres:15`, internal), `postgres` (`postgres:latest`, port 5433), dan `superset_db` (`postgres:16`). | **DISETUJUI:** satu stack/Compose khusus portofolio berisi service proyek terpisah (MySQL, PostgreSQL, Kafka, Kafka Connect/Debezium, ClickHouse, dan komponen lain sesuai tahap); profile menyalakan service sesuai tahap; stack lama tidak disentuh; setiap sumber OLTP memakai container/volume sendiri. **Tahap 9 PostgreSQL Scope A LULUS, 13 Oktober 2026:** PostgreSQL 18.6 diterapkan pada `oltp_topup_game`, 12 tabel dan constraint sesuai DDL, volume `porto-dwh_postgres_scope_a_data` dipertahankan. Image baru memakai sekitar 635 MB dan volume setelah schema sekitar 49.06 MB. RAM bebas 2.00 GiB sebelum start dan 1.14 GiB setelah service dihentikan; disk C: tersisa 64.39 GiB. Kapasitas menjalankan stack end-to-end masih perlu dibuktikan. Tidak ada container/volume lama yang dihapus atau diubah. Kesiapan CDC dan pemilihan sumber diperiksa pada tahap Debezium/Kafka. |
| D-22 | **Revisi pelanggan 19 Oktober 2026:** `nama_pengguna` wajib unique per sumber, lowercase 3–64 `[a-z0-9_]`; nama tampilan wajib nonunique; email wajib, dinormalisasi lowercase dan unique per sumber sehingga variasi case dianggap sama. Profil sintetis dibuat sebelum pesanan. Password/OTP/login belum disimulasikan. Menggantikan nullable profil baseline pada D-13; guest order tetap diperbolehkan. | **DISETUJUI pengguna; diterapkan dan lulus verifikasi runtime MySQL lalu PostgreSQL pada 19 Oktober 2026.** Lihat [kajian pelanggan](../scopes/scope-a-topup-game/README.md#8-profil-pelanggan). |
| D-23 | **Dashboard dan visualisasi 20 Oktober 2026:** kebutuhan tiap scope mendahului skill. Terapkan panduan AI umum untuk hierarki informasi, pemilihan grafik, interaksi, keterbacaan, dan tabel pendukung di bawah. Jangan mengubah metrik yang telah dibuat tanpa persetujuan eksplisit pengguna. Pengguna meminta perbaikan dashboard Scope A yang ada hari ini. | **DISETUJUI.** `build-dashboard` dan `visualize-data` awalnya dibaca sebagai referensi; atas koreksi pengguna, pada 21 Oktober dipasang lengkap sebagai skill proyek di `.agents/skills/`, pada commit upstream yang sama. Folder referensi duplikat dihapus; dashboard/metrik tidak diubah oleh koreksi penempatan. Tidak memasang plugin/runtime baru. Lihat [standar lintas scope](../technical/23-dashboard-design-and-visualization.md) dan [hasil Scope A](../technical/21-metabase-scope-a.md). |

## Cara membaca status
| D-24 | **Simulasi kontinu 21 Oktober 2026:** pengguna menegaskan otomatisasi hidup/mati sesuai kebutuhan, interval awal 60 detik dan boleh diperlambat untuk laptop, pelanggan dinamis tanpa batas dua profil tetap, serta pembelian pertama, pembelian ulang, dan guest. | **DISETUJUI dan diuji teknis secara terbatas.** Generator kontinu dan opsi kontrol jadwal `--refresh-analytics` diterapkan; Ctrl+C menjeda jadwal kembali. Pola cakupan empat order: pertama → guest → ulang → pertama lain; identitas terus bertambah. Tiga run terjadwal 12 model/44 test lulus setelah tuning merge log ClickHouse, tanpa menaikkan RAM atau mengubah metrik. Retensi/operasi jangka panjang tetap terbuka; [bukti](../technical/22-scope-a-end-to-end.md#simulasi-kontinu--21-oktober-2026). |

| D-25 | **Nama pelanggan realistis, 22 Oktober 2026:** pengguna menegaskan nama tampilan berupa nama manusia sintetis dan username wajar berbasis nama; label teknis `Pelanggan Simulasi <UUID>` tidak memenuhi kebutuhan. Identitas pelanggan dinamis, keunikan username/email, serta relasi pembelian ulang tetap mengikuti D-22/D-24. | **DISETUJUI pengguna.** Implementasi dan bukti pada [acuan pelanggan](../scopes/scope-a-topup-game/README.md#8-profil-pelanggan) dan [catatan E2E](../technical/22-scope-a-end-to-end.md). |

| D-26 | **Visibilitas Airflow, 22 Oktober 2026:** pengguna menyetujui pemisahan `build_and_test` menjadi `build_silver` → `test_silver` → `build_gold` → `test_gold`, berjalan berurutan dan Gold diblokir bila tes Silver gagal; sekaligus meminta panduan praktik `.md`. | **DISETUJUI.** Kontrak 7 model/28 tes/5 model/16 tes; concurrency 1, retry 0, CDC dan definisi metrik tetap. Revisi [ADR-005](../technical/adr/ADR-005-airflow-local-orchestration.md), [Airflow](../technical/20-airflow-scope-a.md), dan [panduan praktik](../technical/24-e2e-review-and-testing-guide.md). |

Keputusan arah yang sudah disetujui tidak kembali terbuka hanya karena implementasinya belum lengkap. Bentuk Bronze source-aligned diterapkan dan diverifikasi pada 20 Oktober. Retensi tetap terbuka; freshness sampel di bawah 60 detik, tetapi bukan SLA atau benchmark. Status uji lama melekat pada checkpoint yang disebut, bukan keadaan runtime terbaru. Lihat [catatan Tahap 18](../technical/22-scope-a-end-to-end.md).

Sebelum pekerjaan dependen, ikuti [batas proyek](../technical/07-project-boundaries-and-gates.md): satu tahap aktif, tidak membuat asumsi, bukti source/konfigurasi, checkpoint pengguna, dan local-only. Scope B/C baru dibuka setelah Scope A dinilai aman.

## D-26 — Pembukaan Scope B, 22 Oktober 2026

**DISETUJUI pengguna:** mulai Scope B sembari pengguna melakukan review/test Scope A. Izin ini membuka Scope B sebelum penerimaan akhir Scope A; bukan pernyataan bahwa Scope A sudah diterima. Tahap aktif agen adalah discovery domain Scope B. Aturan urutan sebelumnya dibaca dengan pengecualian eksplisit ini; Scope C belum dibuka.

**TERBUKA:** bentuk voucher: kode redeem dengan penukaran di luar sistem, kode beserta simulasi penukaran, atau produk lain. Pilihan telah ditanyakan kepada pengguna. ERD/schema dan implementasi dependen menunggu keputusan domain. Stok/reservasi, pengiriman, expiry, retry, dan metrik ditinjau setelah pilihan tersebut. Izin mulai tidak mengizinkan otomatis mutasi database/connector/DAG atau service tambahan.

### Keputusan cakupan Scope B — 22 Oktober 2026 (D-27)

**DISETUJUI pengguna:** Scope B mencakup keduanya: **B1 — Voucher Digital sebagai Produk**, dibeli untuk memperoleh kode voucher; **B2 — Voucher Promo Belanja**, diklaim lalu digunakan saat checkout. Pembagian ini menggantikan pertanyaan sebelumnya tentang memilih hanya satu jenis voucher. Ini persetujuan cakupan, bukan persetujuan ERD, formula diskon/KPI, atau penerapan schema/runtime. Scope A tetap dalam review/test pengguna.

**Bukti dan batas:** [GoPay Games — Steam Voucher](https://gopay.co.id/games/steam-voucher-indonesia?itemId=493) mencantumkan kode setelah pembayaran pada hasil penelusuran; [VocaGame Panel](https://panel.vocagame.com/) menyebut Voucher Management dan Voucher Diskon. Bukti tersebut mendukung keberadaan dua konsep dalam perdagangan gaming, tetapi tidak membuktikan alur klaim ke akun atau aturan internal VocaGame. Alur klaim kemudian checkout pada B2 merupakan kebutuhan portofolio dari pengguna; pembanding publiknya adalah [panduan Shopee](https://help.shopee.co.id/portal/4/article/74745-?seo=1).

**TERBUKA, discovery belum lulus:** B1 perlu menentukan sumber/stok kode, pengiriman/retry, jumlah kode per unit, dan batas redeem eksternal; B2 perlu menentukan bentuk diskon, syarat produk/minimum belanja, masa berlaku, kuota/hak klaim, serta perlakuan ketika pembayaran gagal atau ditinggalkan. Cakupan penggunaan promo untuk produk B1 juga belum ditentukan. Nilai, status, formula, dan kebijakan ini tidak ditetapkan dari contoh pihak lain. Desain dan implementasi dependen menunggu keputusan tersebut. Urutan pengerjaan B1 lalu B2 masih USULAN, bukan checkpoint desain yang disetujui.

**Catatan rasional MVP, 22 Oktober 2026:** pengguna menegaskan berangkat dari B1 dan B2 serta meminta alasan pemilihan MVP dicatat juga untuk Scope A. Acuan utama ada pada [PRD — rasional MVP](../non-technical/06-prd.md#15-rasional-pemilihan-mvp-per-scope). Catatan selesai dalam batas dokumentasi; tidak mengubah acceptance Scope A atau menyelesaikan keputusan lifecycle B yang masih terbuka.

## D-28 — Persetujuan paket domain Scope B dan mulai ERD

**DISETUJUI pengguna, 22 Oktober 2026:** “ya lanjut dulu” atas paket PRD Bagian 16, lalu instruksi melanjutkan sesuai roadmap. B1 memakai simulator penyedia tanpa stok lokal, kode per unit, pengiriman dummy/retry kode sama, redeem eksternal; B2 memakai klaim pelanggan, potongan nominal tetap, satu promo per order top-up, penahanan saat checkout dan konsumsi saat pembayaran sukses. Detail dalam PRD menjadi acuan; status USULAN sebelumnya untuk paket tersebut digantikan. Nilai konfigurasi, KPI, dan detail penutupan pembayaran yang masih terbuka tidak otomatis diputuskan. Persetujuan ini memulai penyusunan ERD, bukan menyetujui ERD/DDL atau operasi service. [Draf Scope B](../scopes/scope-b-voucher/README.md) menjadi acuan desain berikutnya.

## D-29 — Kontrak penutupan pembayaran dan istilah program promo

**DISETUJUI pengguna, 22 Oktober 2026:** kontrak simulator penutupan pembayaran yang diusulkan pada checkpoint B-1 diterima. Saat batas bayar tercapai, attempt baru dihentikan; promo tetap ditahan untuk pembayaran aktif/ambigu sampai rekonsiliasi; pelepasan mensyaratkan pembayaran lama tidak dapat berhasil lagi; callback duplikat memakai hasil terminal tersimpan. Nilai durasi dan pembuktian implementasi masih diperlukan pada tahapnya.

**Arahan penamaan pengguna:** ganti istilah entitas promosi dengan istilah profesional. Istilah yang diterapkan adalah **program promo**, entitas `program_promo`, FK `id_program_promo`. Perubahan hanya pada dokumen desain; belum ada tabel fisik yang perlu dimigrasikan. Persetujuan kontrak tidak dianggap persetujuan seluruh ERD kandidat atau penerapan schema.

## D-C01 — Pembukaan Scope C paralel, 22 Oktober 2026

**DISETUJUI pengguna:** mulai Scope C sambil Scope A direview/dites dan Scope B dikerjakan; jaga sinkronisasi dengan kedua scope. Ini menggantikan batas pembukaan C pada catatan sebelumnya, bukan penerimaan akhir A/B atau izin menerapkan schema/runtime. Tahap awal C-0 adalah discovery domain. Penomoran D-C01 digunakan agar tidak bertabrakan dengan penambahan keputusan Scope B yang sedang berlangsung.

**Pembaruan D-C02/D-C03:** model prabayar dan paket domain disepakati; detail ERD dan implementasi belum ditetapkan. Kontrak A/B tetap menjadi acuan masing-masing dengan pengecualian promo reseller D-C03.

## D-30 — Lanjut dari ERD ke rancangan fisik Scope B

**DISETUJUI pengguna, 22 Oktober 2026:** “oke lanjutkan” sesudah checkpoint D-29 dicatat sebagai izin melanjutkan baseline ERD ke B-2. Kontrak domain/penutupan tetap D-28/D-29 dan penamaan `program_promo` dipertahankan. Rancangan fisik dan DDL adalah artefak review; belum disetujui untuk diterapkan ke service. Nilai konfigurasi/KPI tetap terbuka pada tahapnya. Lihat acuan Scope B Bagian 6–9.

## D-31 — Rancangan fisik diterima, mulai B-3 KPI

**DISETUJUI pengguna, 22 Oktober 2026:** “sudah oke lanjutkan ke tahap selanjutnya” menerima B-2 dalam batas rancangan/artefak review dan membuka B-3. Ini bukan izin penerapan DDL atau klaim validasi server. KPI Scope B belum disepakati; usulan dibahas di chat sesuai aturan pengguna. Definisi KPI A dan query yang sedang dipakai belum diubah.


## D-32 — Pembahasan di chat, pencatatan hasil keputusan

**DISETUJUI melalui instruksi eksplisit pengguna, 22 Oktober 2026:** eksplorasi/usulan dan penjelasan keputusan wajib dibahas di chat; `.md` mencatat hasil keputusan, bukan bahan eksplorasi yang belum disepakati. Pengguna tidak boleh diwajibkan berpindah tab untuk memahami usulan. Berlaku untuk semua AI/model, agent/subagent, dan sesi berikutnya. Aturan ditegaskan pada AGENTS, batas proyek, dan protokol AI. Usulan B-3 yang belum disepakati dikeluarkan dari dokumen; KPI dan dampak populasi analytics belum menjadi keputusan.

## D-B33 — Kerangka analitik penjualan dan profitabilitas terpadu, 23 Oktober 2026

**DISETUJUI melalui arahan pengguna, pemilihan yang didelegasikan, dan instruksi melanjutkan:** dashboard ditujukan untuk keputusan bisnis/keuangan/keuntungan penjualan dan harus mewakili A, B, C dalam kerangka bersama. Alokasi diskon analitik proporsional pada nilai item/unit eligible dipilih agar nilai setelah potongan dan estimasi laba dapat ditelusuri per produk; total alokasi harus sama dengan potongan pesanan. Ini menggantikan batas lama yang meniadakan alokasi analitik per item, tanpa memperluas eligibility promo secara otomatis.

Pisahkan permintaan, pembayaran berhasil, pemenuhan berhasil, serta mutasi saldo reseller. Estimasi laba kotor bagian terpenuhi memakai nilai setelah alokasi diskon dikurangi cost snapshot bagian yang sama; margin periode memakai total laba dibagi total nilai tersebut. Biaya yang belum tersedia tidak dianggap nol, hasil bukan laba bersih. Keuntungan platform atas penjualan reseller memakai harga reseller snapshot; deposit bukan penjualan dan penjualan akhir reseller tidak diamati. Perbandingan promo bersifat deskriptif sampai tersedia desain pengukuran sebab-akibat.

Rasional yang disepakati: keputusan produk/kanal/promo membutuhkan kontribusi nilai dan laba, bukan volume saja; membedakan pembayaran dari pemenuhan mencegah hasil yang belum selesai terbaca sebagai penjualan terpenuhi. Pembanding terdokumentasi: [Shopify Finance Reports](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/finances-report), [Profit Reports](https://help.shopify.com/en/manual/reports-and-analytics/shopify-reports/report-types/default-reports/profit-reports), dan [Microsoft PlayFab Experiments](https://learn.microsoft.com/en-us/xbox/playfab/live-service-management/game-configuration/experiments/experimentation-keys). Basis pemenuhan untuk ukuran manajerial adalah pilihan proyek, bukan klaim menyalin seluruh definisi akuntansi penyedia tersebut.

B-3 masih menyelesaikan kontrak metrik rinci dan kecukupan field di chat; bukan persetujuan atas seluruh formula rinci, nilai konfigurasi, atau penerapan runtime. KPI A yang lama belum diedit. Penundaan laba pada baseline A tetap catatan implementasi historis; arah analitik terpadu kini mencakup estimasi laba kotor sintetis. Sumber MySQL/PostgreSQL tetap independen.

## D-B34 — Kontrak pengukuran B-3 dan lanjut desain B-4, 23 Oktober 2026

**DISETUJUI dalam batas pembahasan yang sudah dijelaskan di chat dan instruksi lanjut pengguna:** pengukuran permintaan memakai tanggal order; pembayaran memakai sukses pertama per order; nilai terpenuhi/estimasi laba memakai waktu pemenuhan berhasil; backlog adalah posisi as-of, bukan selisih arus pembayaran/pemenuhan periode. Analisis cohort mengikuti order dibuat dan cutoff pengamatan yang dilabeli terpisah. Order dihitung sekali, pemenuhan top-up pada grain rincian, voucher pada grain unit; tidak mengarang partial success dalam satu rincian top-up.

Alokasi diskon memakai aritmetika exact skala empat desimal mengikuti kontrak uang proyek, total alokasi sama dengan potongan, hasil deterministik. Cost dan harga berasal dari snapshot; tambahan penyimpanan hasil alokasi di OLTP tidak otomatis diperlukan. Klaim/pemakaian promo memakai grain berbeda; deposit, debit pembelian, dan pengembalian saldo tetap terpisah dari penjualan. Definisi dan hasil baseline A tidak diganti diam-diam.

B-3 selesai dalam batas kontrak pengukuran yang sudah dijelaskan; tahap aktif B-4 membahas desain analytics/CDC di chat. Detail rancangan cutoff/publikasi, klasifikasi historis dan perluasan pipeline belum otomatis menjadi keputusan implementasi. DDL, connector, model, DAG dan dashboard belum dijalankan/diubah oleh keputusan ini.

## D-B35 — Detail desain B-4 diterima, 26 Oktober 2026

**DISETUJUI dalam batas tiga pilihan yang telah dijelaskan di chat, melalui “lanjutkan dulu”:** rilis analytics tervalidasi dengan ID bersama untuk seluruh kartu, kelengkapan CDC berdasarkan metadata/urutan transaksi dengan baseline yang direkonsiliasi, serta snapshot jenis produk saat order untuk data baru. Data historis tanpa bukti tidak diisi dari master terkini. Rincian keputusan dan gate pada [ADR-006](../technical/adr/ADR-006-validated-analytics-releases.md). Tidak memilih nilai konfigurasi simulator atau retensi dan bukan izin penerapan database/pipeline/dashboard.

## D-B36 — Persiapan implementasi offline yang dibatasi, 27 Oktober 2026

**DISETUJUI melalui instruksi melanjutkan, delegasi memilih praktik yang relevan, dan penegasan pengguna untuk tidak overengineering:** kerjakan simulator bounded B1/B2, tes offline dan revisi artefak snapshot jenis produk; tanpa dependency/service/framework baru atau penerapan runtime. Paket konfigurasi yang telah dijelaskan di chat dipilih: voucher harga/cost 50.000/45.000 dan 100.000/88.000; promo 1.000 minimum 15.000 serta 3.000 minimum 25.000; aktif 24 jam dari awal run tetap; batas bayar 15 menit. Nilai seluruhnya sintetis, bukan harga pasar. Kontrak perilaku dan batas hasil ada pada Scope B Bagian 12.

Praktik pembanding: [Digiflazz Topup](https://developer.digiflazz.com/api/buyer/topup/) memeriksa transaksi pending dengan ref_id sama; [Midtrans Handle Notifications](https://docs.midtrans.com/reference/handle-notifications) menjelaskan callback terlambat/tidak berurutan dan pemeriksaan status. Simulator memakai identitas stabil, hasil terminal tidak ditimpa, dan rekonsiliasi hasil ambigu; tidak terhubung ke layanan tersebut atau mengklaim meniru sistem VocaGame. Checkpoint B-5a lulus teknis offline; bukan penerimaan DB/CDC/E2E atau persetujuan penerapan MySQL/PostgreSQL.

## D-B37 — Penerapan MySQL Scope B, 27 Oktober 2026

**DISETUJUI pengguna melalui “oke lanjutkan” setelah checkpoint offline yang menyebut tahap berikutnya readiness/penerapan MySQL terlebih dahulu:** target dedicated proyek diperiksa, backup dibuat sebelum mutasi, DDL additive B diterapkan satu kali pada `oltp_topup_game`, dan fixture/negative checks dijalankan dalam transaksi rollback. Data A tetap, tabel B kosong sesudah pengujian; MySQL dihentikan normal dan volume/backup dipertahankan. Bukti serta batas [Scope B Bagian 13](../scopes/scope-b-voucher/README.md#13-penerapan-mysql--d-b37-27-oktober-2026). Hasil **LULUS TEKNIS MySQL** tidak otomatis menerima E2E atau mengizinkan penerapan PostgreSQL/connector/model/dashboard; tunggu checkpoint pengguna.

## D-B38 — PostgreSQL dan kelanjutan berurutan Scope B, 27 Oktober 2026

**DISETUJUI pengguna:** “lanjutkan sampai selesai” membuka kelanjutan Scope B secara berurutan tanpa meminta izin lanjut pada setiap checkpoint yang lulus. Ini menggantikan kewajiban menunggu instruksi lanjut per tahap untuk pekerjaan B dalam sesi ini; tidak mengubah kontrak bisnis, mengizinkan perubahan destruktif atau operasi stack lain. Penerapan PostgreSQL lulus teknis dengan backup, preservasi 12 tabel A, fixture rollback dan lima negative checks; lihat [Bagian 14](../scopes/scope-b-voucher/README.md#14-penerapan-postgresql--d-b38-27-oktober-2026). Pengguna menyatakan sudah menutup service lain setelah hambatan RAM dilaporkan; agen memeriksa ulang kapasitas sebelum CDC. Implementasi tetap minimum sesuai kebutuhan portofolio.

## D-C02 — Model reseller prabayar, 23 Oktober 2026

**DISETUJUI pengguna melalui “oke setuju” setelah penjelasan tiga model:** pilih model 1, deposit saldo prabayar untuk pembelian reseller. Kredit pascabayar dan komisi terpisah tidak masuk MVP. Persetujuan ini bukan persetujuan nominal contoh, harga khusus, produk, eligibility promo, lifecycle dana, ERD atau penerapan runtime. Detail domain dilanjutkan di chat sesuai D-32; PRD Bagian 17 mencatat kontrak dan statusnya.

## D-C03 — Paket domain reseller dan pembahasan ERD, 23 Oktober 2026

**DISETUJUI pengguna melalui “lanjutkan” setelah paket domain dijelaskan di chat:** profil reseller pada pelanggan terdaftar; pesanan milik reseller; produk top-up dan voucher B1 dengan pengujian bertahap; deposit sukses dikreditkan satu kali; satu tingkat harga reseller dengan snapshot; tanpa promo B2 pada pembelian reseller; debit atomik saat pembayaran sukses; pending/unknown menunggu rekonsiliasi; bagian gagal final tanpa produk dikembalikan satu kali dengan referensi debit asal; kode terbit dilanjutkan pengirimannya tanpa refund otomatis. Kredit, komisi, pencairan saldo dan penjualan akhir reseller di luar MVP. Kontrak lengkap pada PRD Bagian 17. Nilai contoh, formula KPI, ERD dan operasi runtime tidak otomatis disetujui. C-0 selesai dalam batas kontrak domain; lanjut pembahasan C-1 di chat sesuai D-32.

## D-C04 — Rancangan logis reseller diterima, 23 Oktober 2026

**DISETUJUI pengguna melalui “oke lanjutkan dulu” setelah penjelasan rancangan di chat:** enam entitas `reseller`, `harga_reseller`, `rekening_saldo`, `deposit_saldo`, `percobaan_pembayaran_deposit`, `mutasi_saldo`; reuse pesanan/item dan pembayaran pembelian A/B; relasi profil pelanggan, harga per produk, rekening IDR per reseller, pembayaran deposit terpisah, saldo dan histori diperbarui atomik, serta pengembalian terkait debit asal pada grain top-up/unit voucher. Kontrak logis pada PRD Bagian 17. C-1 selesai dalam batas rancangan logis; pembahasan C-2 dibuka. Kamus/constraint fisik, DDL, KPI dan operasi runtime belum disetujui.

## D-C05 — Penyusunan rancangan fisik Scope C, 23 Oktober 2026

**DISETUJUI pengguna melalui “langsung kerjakan” setelah penjelasan C-2:** penyusunan kamus fisik/DDL mengikuti tipe A/B, unique operasi bisnis, debit/saldo/histori atomik, pembayaran deposit terpisah, pemeriksaan refund dan perluasan nullable pada pesanan. Dua DDL review dan kamus/protokol/transisi tersedia pada PRD Bagian 17. Detail artefak belum dinilai pengguna; belum ada izin penerapan database. Pemeriksaan statis: enam tabel per vendor, kesetaraan setelah mapping tipe/boolean/transaksi, nama constraint/index unik maksimal 63 byte, 15 referensi FK MySQL ditemukan di DDL A/B/C. Tidak ada parser/server, concurrency atau data mutation yang dijalankan. Graphify explain dipakai untuk navigasi pesanan; graph tidak dibangun ulang untuk artefak DDL ini dan tidak menjadi bukti SQL.

## D-C06 — Artefak fisik diterima dan pembahasan KPI, 23 Oktober 2026

**DISETUJUI pengguna melalui “lanjutkan” setelah checkpoint C-2:** artefak fisik diterima dalam batas rancangan/statik; mulai C-3 kebutuhan analitik/KPI di chat. Ini bukan izin menjalankan DDL atau klaim parsing server/concurrency. Kerangka bersama mengikuti D-B33: pisahkan permintaan, pembayaran, pemenuhan dan dana reseller; penjualan terpenuhi serta estimasi laba memakai snapshot aktual, deposit bukan penjualan. Kontrak metrik rinci C belum disepakati dan tidak ditulis sebagai proposal dalam dokumen. KPI A yang berjalan tidak diubah.


## D-A-M01 — Tampilan terkini dan riwayat Scope A, 23 Oktober 2026

**DISETUJUI pengguna melalui instruksi langsung mengerjakan:** data terkini dan histori dapat dilihat di klien database serta dashboard; analitik bisnis tetap tersedia, dashboard monitoring CDC dibuat terpisah. Pengguna mendelegasikan pemilihan metrik monitoring sesuai data yang tersedia. Pencatatan identitas/role pengubah **DITUNDA** sesuai jawaban terakhir; jangan mengarang aktor dari user koneksi database. Tidak mengubah definisi KPI bisnis, sumber OLTP, retensi atau offset.

Kontrak hasil: view reguler pada schema `pemantauan`, bukan salinan tabel baru. Snapshot/tambah/update/hapus dibedakan; transport dideduplikasi sebelum pembentukan versi. Keadaan terkini dipilih sebelum pengecualian delete, mempertahankan NULL. Identitas lintas topik/partisi yang tidak memiliki urutan tunggal ditandai ambigu dan tidak dipaksakan menjadi keadaan terkini. Histori terkait pesanan menunjukkan hubungan yang pernah tercatat; bukan rekonstruksi transaksi atomik pada satu waktu. Detail implementasi/status pengujian berada di dokumen teknis 18, 21 dan panduan 24.


## D-A-M02 — Urutan kolom Bronze, 24 Oktober 2026

**DISETUJUI pengguna:** Bronze harus menampilkan seluruh kolom domain sesuai urutan OLTP terlebih dahulu, disusul metadata CDC. Perbaikan diterapkan pada 12 tabel yang sama, tanpa objek atau kolom baru. Urutan kedua OLTP aktif diperiksa dan sama; username pelanggan berada terakhir dalam blok domain karena ditambahkan pada sumber berjalan. DDL setup baru tetap mengikuti urutan kontrak DDL; jangan mengubah OLTP hanya untuk menyamakan posisi dengan setup tersebut. `--order-sql` memakai urutan sumber aktif, menolak perbedaan layout MySQL/PostgreSQL atau field di luar kontrak, dan hanya menghasilkan SQL posisi. Dashboard monitoring tetap diperlukan. Pengurangan jumlah view tidak dilakukan dalam koreksi urutan ini; tidak dianggap persetujuan penghapusan objek/dependensi.

## D-C07 — KPI reseller dalam kerangka terpadu, 26 Oktober 2026

**DISETUJUI dalam batas paket KPI dan penyelarasan yang telah dijelaskan di chat, melalui instruksi “lanjutkan”:** kanal reseller dipisahkan dari jenis produk top-up/voucher, tanpa hitung ganda; nilai terpenuhi dan estimasi laba memakai harga/cost snapshot serta sukses pemenuhan/pengiriman pertama. Reseller bertransaksi dan pesanan dibayar memakai debit berhasil; arus deposit/debit/pengembalian terpisah dari penjualan. Saldo merupakan posisi, bukan arus yang dijumlah lintas hari. Definisi rinci yang sudah dibahas dicatat pada PRD Bagian 17. Acuan lintas scope D-B33/D-B34 dan D-A-M01.

Backlog as-of mengikuti D-B34; klasifikasi gagal final menunggu refund serta cutoff/publikasi saldo yang konsisten masih perlu pembahasan. Persetujuan ini tidak memilih mekanisme watermark, menandai CDC lengkap berdasarkan waktu semata, atau mengizinkan implementasi runtime. C-3 masih berjalan untuk penyelesaian gap tersebut; KPI A lama tetap.

## D-C08 — Klasifikasi backlog dan kelayakan publikasi saldo, 26 Oktober 2026

**DISETUJUI pengguna melalui “oke lanjutkan langsung” sesudah penjelasan di chat:** bagian berbayar pending/unknown masuk backlog pemenuhan; gagal final tanpa produk dan belum dikembalikan masuk menunggu pengembalian; refund dibukukan masuk pengembalian selesai. Voucher berkode terbit namun belum terkirim tetap backlog pengiriman. Umur backlog sejak pembayaran sukses; umur menunggu refund sejak hasil gagal final diketahui; kedua durasi tidak dijumlahkan.

Publikasi saldo menampilkan identitas/waktu build; selisih hanya dinilai pada cakupan/cutoff yang terbukti konsisten. Data belum terbukti lengkap ditandai belum dapat direkonsiliasi, bukan kesalahan dana. Angka terakhir yang tervalidasi dapat ditampilkan dengan waktu validasinya. Mekanisme pembuktian kelengkapan dan publikasi masih TERBUKA pada desain B-4/C-4; timestamp saja tidak cukup. Tidak memilih watermark, menghentikan writer, atau mengubah runtime melalui keputusan ini.

Kontrak metrik dan klasifikasi C-3 diterima dalam batas D-C07/D-C08; kecukupan data dan mekanisme konsistensi diteruskan sebagai prasyarat desain C-4, bukan dianggap sudah terbukti.

## D-C09 — Publikasi analytics kontinu tervalidasi, 26 Oktober 2026

**DISETUJUI melalui delegasi eksplisit pengguna untuk memilih praktik yang sesuai bisnis e-commerce digital:** pilih operasi transaksi kontinu dengan publikasi build analytics yang tervalidasi, bukan penghentian writer sebagai prosedur rutin. Saldo checkout bersumber pada OLTP; saldo analytics untuk pemantauan/rekonsiliasi. Run terhenti tetap alat uji tambahan.

Desain menggunakan metadata transaksi Debezium 3.4, deduplikasi event, pemeriksaan END dan jumlah/identitas event koleksi yang masuk cakupan, serta frontier posisi sumber dengan seluruh transaksi sebelumnya lengkap. END atau timestamp saja tidak membuktikan kelengkapan. Setiap sumber memiliki frontier independen; tidak membuat urutan global MySQL/PostgreSQL. Silver/Gold dan rekonsiliasi memakai input beku per build. Versi baru dipublikasikan sebagai satu unit hanya setelah gate kelengkapan, kualitas dan rekonsiliasi lulus; kegagalan mempertahankan build valid terakhir dengan freshness/status eksplisit. Mekanisme manifest/penunjuk versi dan retensi build perlu dirinci sebelum implementasi.

Metadata tidak berlaku surut; snapshot/bootstrap dan data lama memerlukan baseline terverifikasi sebelum klaim konsistensi. Filter tabel/topik, jumlah event dalam cakupan, ordering sumber, event terlambat, restart dan replay wajib dibuktikan pada tahap desain/pengujian. Konfigurasi file connector saat diperiksa belum mengaktifkan `provide.transaction.metadata`; perubahan connector/topic/ingestion, ADR teknis, kapasitas dan uji kompatibilitas tetap melalui tahap tersendiri. B-4 wajib diselaraskan sebelum implementasi shared; keputusan ini tidak mengklaim B-4/runtime sudah berubah.

Dasar: [Debezium MySQL 3.4](https://debezium.io/documentation/reference/3.4/connectors/mysql.html#mysql-transaction-metadata) dan [PostgreSQL 3.4](https://debezium.io/documentation/reference/3.4/connectors/postgresql.html#postgresql-transaction-metadata) mendokumentasikan transaction metadata, bukan publikasi warehouse otomatis. [Stripe webhooks](https://docs.stripe.com/webhooks#event-ordering) mendokumentasikan kemungkinan urutan berbeda dan duplikasi; [Digiflazz callback](https://developer.digiflazz.com/fm/seller/callback/) menunjukkan pending menjadi hasil sukses/gagal pada layanan digital. Pola frontier/build tervalidasi adalah keputusan desain proyek dari kebutuhan konsistensi tersebut, bukan klaim implementasi internal VocaGame atau standar tunggal industri.

## D-C10 — Batas portofolio dan penutupan minimum pemenuhan, 27 Oktober 2026

**Arahan pengguna:** lanjutkan pekerjaan yang terputus; hindari overengineering dan percepat penyelesaian portofolio, tetap memenuhi kebutuhan. Penerusan paket perbaikan minimum yang telah dijelaskan di chat dicatat pada artefak C: `waktu_gagal_final` nullable pada request top-up dan unit voucher, tanpa tabel baru. Data lama tidak diisi dari jumlah retry. Penutupan hanya setelah tidak ada produk/sukses/attempt aktif atau ambigu, melarang attempt baru, dan callback duplikat mempertahankan hasil. Refund memerlukan bukti penutupan dan merujuk debit asal.

Dua DDL C direvisi sebagai artefak, bukan diterapkan; DDL A/B dasar tetap. CHECK hanya menegakkan urutan waktu, bukan konsistensi lintas tabel/transisi writer. Tiga query pemeriksaan konflik/refund disertakan di DDL untuk gate penerapan. 16 kasus predikat waktu lulus di SQLite in-memory; bukan parser/uji runtime MySQL/PostgreSQL atau concurrency.

Stop condition portofolio: alur deposit, pembelian, retry tanpa debit ganda, refund tepat satu kali, lalu rekonsiliasi hasil hingga dashboard sesuai kontrak A/B/C. Tidak menambah service, dependency atau mesin status generik. ADR-006/D-C09 belum diimplementasikan dan tidak dibatalkan diam-diam; kebutuhan publikasi yang material tetap pada gate bersama sebelum runtime. Nilai konfigurasi, retensi dan kapasitas tidak diisi sebagai keputusan implisit.

## D-C11 — Implementasi simulator minimum offline, 27 Oktober 2026

**DISETUJUI pengguna melalui “oke lanjutkan” setelah perubahan minimum dan arah implementasi dijelaskan:** persiapan implementasi offline C menggunakan simulator B, bukan mesin order/pembayaran/voucher baru. `scripts/generate_scope_c.py` menambah saldo prabayar, deposit, pembayaran saldo, top-up, terminalisasi gagal dan refund; `scripts/test_generate_scope_c.py` menjadi pemeriksaan runnable. Harga reseller dan deposit wajib parameter eksplisit, bukan konfigurasi bisnis yang dipilih diam-diam. Produk/cost sintetis memakai katalog simulator B; nilai pada tes bukan seed yang disetujui untuk database.

**Hasil:** 21 tes C dan 53 regresi A/B lulus (74 total); fixture deterministik kedua sumber dan kolom output SQL cocok dengan DDL A/B/C. Graphify code-only diperbarui pada scripts tanpa semantic/backend eksternal. Tidak ada dependency/service baru. Git status/diff dilewati karena rev-parse tidak menghasilkan root repository yang dapat dipakai.

Batas: simulator proses tunggal/in-memory, bukan writer database. Lock hanya membuktikan serialization thread lokal; restart persisten, rollback database dan concurrency lintas koneksi belum diuji. SQL adalah review event lifecycle, tidak aman direrun buta pada database berisi fixture; tidak dieksekusi. C-5a offline LULUS TEKNIS, bukan C-4/Scope C end-to-end lulus. Baseline/capture/publikasi, konfigurasi, retensi/resource serta izin penerapan tetap mengikuti checkpoint terkait.

## D-C12 — Sinkronisasi implementasi B/C, 27 Oktober 2026

Pengguna meminta lanjut sampai selesai dan sinkron dengan Scope B. Pemeriksaan terbaru menemukan B-5b MySQL sudah lulus teknis (19 tabel), sedangkan PostgreSQL/CDC/dashboard B belum diterapkan. Simulator C memperbaiki kode produk fixture menjadi namespace `c-`, karena ID terpisah dengan kode unik `b-` yang sama akan berbenturan saat B dan C dimuat bersama. Tidak mengubah harga, metrik, atau kontrak bisnis. Tes gabungan namespace ditambahkan pada tes C; 22 tes C + 35 B + 18 A = 75 lulus.

Pemeriksaan runtime read-only mengonfirmasi MySQL 8.4.11, 19 tabel, `unit_voucher` tersedia dan `reseller` belum ada. Hanya MySQL dedicated proyek dinyalakan untuk pemeriksaan, lalu dihentikan kembali. Eksekusi backup `.secrets/scope-c-mysql-2026-10-27.sql` dan DDL C ditolak review persetujuan otomatis karena dump seluruh database dan implicit commit DDL memerlukan izin eksplisit. Perintah tidak dijalankan; file backup C tidak ada. Tidak ada perubahan schema/data C, connector, atau dashboard.

**Status:** perbaikan sinkronisasi offline LULUS TEKNIS; penerapan C TERHALANG persetujuan eksplisit backup dan migrasi MySQL pada `oltp_topup_game`. Uji rollback yang direncanakan hanya untuk fixture DML; tidak membatalkan DDL MySQL. Pemulihan migrasi memerlukan pemeriksaan objek dan backup/perbaikan maju, bukan rerun buta. PostgreSQL, CDC, rilis analytics dan dashboard tetap belum selesai.

## D-C13 — Lanjutan penerapan MySQL C, 27 Oktober 2026

Pengguna melanjutkan penerapan yang disetujui. Backup database lokal berhasil dibuat di `.secrets/scope-c-mysql-2026-10-27.sql` (200.086 byte, SHA-256 `a24f3e27fa91787060992d0289d373034a4227f857d827a2710d6e5a105c97a9`). DDL pertama ditolak MySQL 8.4.11 karena `CHAR(36)` di DDL C memakai collation default berbeda dari key A/B `ascii/ascii_bin`; koreksi DDL C menyamakan charset/collation seluruh UUID dengan schema bersama. Tidak ada tabel C berhasil dibuat pada percobaan pertama.

Tes kolom UUID ditambahkan. 23 tes C dan 53 regresi A/B lulus, 76 total. Percobaan pengulangan DDL, fixture B+C, probe constraint, verifikasi fingerprint, dan penghentian service tertunda: automatic approval review tidak dapat berjalan karena batas penggunaan akun dan secara eksplisit memblokir retry melalui jalur tidak langsung. Perintah tidak dieksekusi. Database belum diverifikasi ulang setelah percobaan gagal; kondisi terakhir yang diketahui: MySQL proyek menyala, jumlah awal 19 tabel, backup tersedia.

**Status:** perbaikan offline LULUS TEKNIS; penerapan C TERHALANG oleh batas penggunaan review tool. Berikutnya, setelah izin eksekusi tersedia: inventaris tabel sebelum migrasi, terapkan DDL yang telah diperbaiki sekali, verifikasi enam tabel/tiga kolom/constraint, fixture B+C dalam transaksi DML rollback, audit ledger dan fingerprint 19 tabel awal, lalu stop MySQL. Jangan ulang seluruh DDL sebelum inventaris metadata; backup dipertahankan. PostgreSQL C, CDC/analytics/dashboard C belum selesai.

## D-C14 — Penerapan MySQL Scope C, 27 Oktober 2026

**LULUS TEKNIS untuk tahap MySQL C.** Pengguna melanjutkan pengerjaan yang sebelumnya terhenti. Target dedicated MySQL 8.4.11, database `oltp_topup_game`. Backup C dipertahankan: `.secrets/scope-c-mysql-2026-10-27.sql`, 200.086 byte, SHA-256 `a24f3e27fa91787060992d0289d373034a4227f857d827a2710d6e5a105c97a9`. DDL C menggunakan `CHARACTER SET ascii COLLATE ascii_bin` sesuai FK A/B.

DDL berhasil diterapkan sekali. Schema kini 25 tabel; 42 constraint bernama DDL muncul pada metadata; kolom nullable `pesanan.id_reseller`, `permintaan_pemenuhan.waktu_gagal_final`, `unit_voucher.waktu_gagal_final` terverifikasi. Fixture B dan C berjalan bersamaan dalam satu transaksi uji lalu di-rollback: saldo 91.000 dari deposit 100.000, 3 mutasi, 4 unit voucher gabungan. Lima query audit bawaan DDL tidak menemukan anomali. Probe fingerprint semua 19 tabel sebelum migrasi sama persis setelahnya, dan tabel reseller kosong sesudah rollback. MySQL dihentikan normal; volume dan backup dipertahankan. Tidak ada layanan lain yang disentuh pada tahap ini.

Batas: ini membuktikan DDL dan fixture transaksi pada satu koneksi MySQL, bukan writer aplikasi, concurrency multi-koneksi, restart persisten, CDC, atau dashboard. Scope C end-to-end belum lulus. Lanjut C-5b secara terpisah pada PostgreSQL dedicated setelah checkpoint tahap ini.

## D-C15 — Penerapan PostgreSQL Scope C, 27 Oktober 2026

**LULUS TEKNIS untuk DDL dan fixture PostgreSQL C.** Target dedicated portofolio `porto-dwh-postgres-scope-a-1`, PostgreSQL 18.6, database `oltp_topup_game`; container telah sehat sebelum tahap dimulai dan tidak dinyalakan/diubah ulang. Backup custom `.secrets/scope-c-postgres-2026-10-27.dump` berukuran 109.890 byte, SHA-256 `42b26c593a181c6dd22d10867c94aa6533f5dd028a653aaad6f24ac017202927`.

DDL berhasil: 19 menjadi 25 tabel; 41 constraint bernama C ada pada katalog; tiga kolom nullable C terpasang. Fixture B+C diproses dalam satu transaksi lalu di-rollback: saldo 91.000, tiga mutasi dan empat unit gabungan; lima audit DDL kosong. Pemeriksaan sesudahnya mengonfirmasi data dasar A tetap 27 pelanggan/87 pesanan/112 rincian, tidak ada order fixture atau reseller/deposit/rekening/mutasi C tertinggal, serta kolom baru bernilai NULL pada semua baris lama.

Satu probe fingerprint JSON awal keliru menganggap tiga kolom baru sebagai perubahan pada data historis; probe tidak dipakai untuk klaim preservasi. Klaim preservasi didasarkan pada DDL aditif tanpa update/backfill, query hitungan data sumber, semua field baru NULL, dan tidak ada fixture setelah rollback. Backup dipertahankan. Service PostgreSQL sudah aktif sebelum tahap dan dibiarkan tetap aktif; service lain tidak disentuh.

Batas: belum ada writer durable, concurrency multi-koneksi, restart simulator, CDC, analytics/dashboard atau E2E Scope C. Tes offline 23 C + 53 A/B = 76 lulus.

## D-C16 — CDC terpadu A/B/C, 27 Oktober 2026

**LULUS TEKNIS untuk aktivasi CDC lokal tahap ini.** Dua connector Debezium live kini mencakup 25 tabel per sumber dan `provide.transaction.metadata=true`; offsets/topic lama dipertahankan dan snapshot mode tetap `initial`. Template `config/connectors/*.json` disamakan. PostgreSQL publication `porto_scope_a` dan hak SELECT role `debezium_cdc` diperluas dari 12 ke 25 tabel. Akun MySQL sudah memiliki SELECT schema-wide.

Empat belas tabel khusus B/C (13 tabel domain + metadata transaksi sebagai topic) sebelumnya kosong; 13 tabel domain kembali kosong sesudah uji. Satu fixture B+C per sumber di-commit dalam satu transaksi lalu dibersihkan dalam transaksi kedua. Topic transaksi Debezium menunjukkan `END` dengan 78 event/24 tabel touched dan 66 event/24 tabel pada cleanup; event deposit dari kedua vendor memiliki metadata `transaction`. Seluruh 13 tabel domain B/C nol setelah cleanup; source C orders/reseller/ledger tidak tersisa. Kedua task connector kembali `RUNNING`. Perintah tidak mengubah data A. 76 tes A/B/C offline lulus.

MySQL dedicated yang dimulai untuk tahap ini dibiarkan aktif agar connector dapat terus menangkap perubahan; PostgreSQL/Kafka/Connect memang aktif saat tahap dimulai. Topic data kini berjumlah 25 per sumber dan dua topic metadata transaksi. Tidak ada ClickHouse/Metabase/Airflow yang dijalankan atau diubah pada tahap ini.

**Batas dan langkah berikut:** snapshot metadata transaksi tidak berlaku surut; histori A sebelum 27 Oktober belum punya metadata, dan baseline lama perlu rekonsiliasi sesuai ADR-006. Retensi Kafka tetap konfigurasi lokal bawaan; ukuran/jangka panjang belum diukur. Ingestion Bronze B/C beserta transaction topics, Silver/Gold bersama, validasi release ID, dan dashboard portofolio belum diterapkan. Tidak ada klaim E2E.

## D-C17 — Artefak Bronze B/C dan pemeriksaan kontrak, 27 Oktober 2026

**LULUS STATIS; BELUM DITERAPKAN.** Generator `scripts/bronze_source_columns.py` kini membaca kontrak sumber A/B/C dari DDL PostgreSQL dan menangani helper virtual `penggunaan_promo.klaim_aktif` yang hanya ada di MySQL. Layout metadata read-only kedua OLTP cocok pada 25 tabel dan 197 kolom sumber; helper virtual tetap nullable bila tidak dikirim CDC.

Artefak aditif `docker/clickhouse/poc/004-scope-bc-bronze-cdc.sql` dibangkitkan oleh `--write-bc-sql`. Isinya target/queue/view untuk 13 tabel khusus B/C, perluasan kolom nullable pada tabel A bersama, dan penangkapan raw metadata dua topic transaksi. `--check-bc-sql` memastikan hasil generator dan jumlah objek cocok dengan kontrak. Tidak membuat model serving, snapshot baseline, atau rilis tervalidasi; penerimaan D-C09/ADR-006 tetap menjadi syarat dashboard.

Kompilasi helper, pemeriksaan generator, 19 fixture parsing ekspresi `SELECT` pada ClickHouse, dan regresi offline Scope A/B/C lulus (76 tes). Graphify code-only scripts: 337 node/793 edge. Suite penuh belum lulus: 88 tes memuat 12 error pada pengujian Airflow akibat akses direktori sementara Windows dan satu assertion monitoring yang mengharapkan 26 view, sementara hasil aktual 52. Parsing/aplikasi DDL 004 dan konsumsi topiknya belum berjalan.

**Runtime belum dilanjutkan ke migrasi:** ClickHouse dinyalakan satu-satunya service tambahan dan sehat (26.8.21.10); Kafka/Connect/MySQL/PostgreSQL tetap sehat. Pada cek terakhir ClickHouse memakai 730 MiB/1 GiB dan RAM bebas host ~1,3 GB. File 004 belum diterapkan karena memerlukan ingestion berhenti dan ruang verifikasi/mutasi; tidak ada DDL ClickHouse yang berubah. Langkah berikut tetap C-4/B-4 bersama: verifikasi bootstrap baseline dan frontier transaksi lengkap sebelum build rilis; lanjutkan parser/runtime hanya pada jendela aman. Tidak menganggap event fixture yang telah dibersihkan sebagai saldo atau penjualan hidup.

## D-C18 — Penerapan Bronze B/C dan validasi ingestion, 27 Oktober 2026

**DISETUJUI pengguna untuk melanjutkan secara aman:** migrasi ClickHouse hanya setelah antrean ingestion dijeda dan data A dibackup. DDL 004 diterapkan; 13 tabel domain B/C dan satu tabel transaksi CDC tersedia, tabel bersama diperluas nullable. Queue di-DETACH/ATTACH tanpa reset offset. Backup fisik 12 tabel Bronze A disimpan lokal; arsip dapat dibaca, restore penuh belum dibuktikan.

**LULUS TEKNIS dalam batas migrasi:** pasca migrasi, layout 25 tabel/197 kolom cocok, fingerprint 12 tabel Bronze A identik, 26 queue aktif, dan END marker cocok hitungan pada 6/6 transaksi fixture setelah ID event PostgreSQL dinormalisasi ke XID. Regresi simulator A/B/C 76/76; generator cocok dengan migrasi. Pemeriksaan live `--check-order` sebelumnya lulus; saat pembaruan dokumen, Docker API menolak akses dari shell aktif sehingga verifikasi live ulang tidak tersedia.

**Bukan penerimaan ADR-006 atau E2E:** backlog Kafka CDC lama tidak memiliki metadata transaksi retroaktif; baseline/frontier Release-0, build input beku, manifest/validasi/publikasi `id_rilis`, dan crash/retry masih belum dibuktikan. Snapshot `jenis_produk_saat_pesan` belum ada pada OLTP bersama. Source B/C tetap kosong setelah fixture dibersihkan; Bronze berisi riwayat buat/hapus fixture, bukan sales atau saldo untuk dashboard. Analytics serving/dashboard B/C tidak boleh dibuat seolah-olah angka nol itu data bisnis valid. Keputusan berikut yang diperlukan adalah menyelesaikan mekanisme baseline/frontier dan konfigurasi data demo berdasarkan kontrak C yang telah disetujui sebelum publikasi bersama.

## Keputusan bisnis dashboard dan otoritas PRD — 16 November 2026

Pengguna menetapkan rancangan **empat tab** Game Commerce Analytics sebagai desain baru yang diinginkan: Ringkasan Bisnis, Analisis Produk, Pembayaran & Pemenuhan, dan Analisis Promo. Susunan serta komponen visual yang telah disetujui dipertahankan. PRD Bagian 18 mencatat pertanyaan yang dijawab tiap tab dan alasan pemisahan berdasarkan alur keputusan, grain, dan penyebut metrik; dokumen teknis dashboard menjabarkan visual dan implementasi.

PRD `docs/non-technical/06-prd.md` menjadi acuan utama kebutuhan bisnis, pertanyaan, definisi metric, formula/populasi, batas, dan acceptance. Revisi proyek berikutnya harus mengacu ke PRD; perbedaan pada dokumen teknis tidak mengubah kebutuhan bisnis tanpa keputusan pengguna. Folder baru memerlukan persetujuan eksplisit pengguna.

Persetujuan rancangan ini menetapkan scope bisnis/visual, bukan bukti bahwa perubahan terbaru sudah diterapkan di Metabase. Status implementasi serta verifikasi UI/query tetap mengikuti checkpoint teknis B-7.

---

# Roadmap Proyek

**Riwayat checkpoint perluasan B, 27 Oktober 2026:** B-5a offline dan B-5b MySQL/PostgreSQL lulus teknis D-B36–D-B38. Catatan bahwa CDC/analytics/dashboard B masih berikutnya digantikan oleh checkpoint C-6f di bawah.

**Status terkini — C-6f, 29 Oktober 2026:** Scope A/B/C lulus teknis untuk E2E lokal sintetis pada release `3b970ab707f413bb7ef645d7`; hanya ada dua dashboard aktif, analitik gabungan ID 4 dan monitoring CDC ID 3. Penerimaan bisnis dan review visual release terbaru menunggu pengguna. Batas teknis tersisa tercatat pada [rencana teknis](../technical/11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026).

**Pembaruan 29 Oktober 2026:** satu dashboard analitik gabungan A/B/C (ID 4, 15 kartu) dan satu dashboard monitoring CDC (ID 3) tetap menjadi satu-satunya dashboard aktif. Release terbaru `3b970ab707f413bb7ef645d7` terbit dan kedua dashboard lulus verifikasi API pada MySQL/PostgreSQL; nilai dibayar Rp2.197.000 dan terpenuhi Rp1.607.000/source. Build dbt 19 model/71 test lulus; latency sampel B/C 2,4–10,5 detik; suite offline 110 tes. E2E portofolio lokal sintetis selesai dalam batas bukti yang dicatat pada [C-6f](../technical/11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026). Forced power-loss recovery, kebijakan retensi jangka panjang, cutoff/kartu rekonsiliasi saldo C, inspeksi visual release terbaru, dan penerimaan bisnis pengguna masih terbuka; tidak ada perubahan KPI tanpa keputusan.

## Urutan kerja

Alur portofolio lokal yang aktif menggabungkan Scope A (top-up), B (voucher/promo), dan C (reseller) melalui MySQL/PostgreSQL → Kafka/Connect/CDC → ClickHouse → dbt → release → Metabase. Airflow tidak harus berjalan untuk review manual; dbt dapat dijalankan dengan container satu kali seperti dijelaskan pada runbook. Setelah pengguna menilai hasil, perubahan lanjutan mengikuti temuan review dan keputusan bisnis yang diperlukan.

| Scope | Fokus | Syarat membuka tahap berikutnya |
|---|---|---|
| A — Top-up Game | Alur inti checkout, pembayaran/retry, dan pemenuhan digital per item. | Implementasi dan KPI tergabung dalam E2E lokal; menunggu review bisnis pengguna. |
| B — Voucher Digital | Voucher sebagai produk digital dan promo checkout dengan lifecycle terpisah. | OLTP, CDC, analytics, release dan dashboard teruji sebagai E2E lokal sintetis; menunggu review bisnis pengguna. |
| C — Reseller/VocaBisnis | Penjualan produk digital melalui mitra dengan deposit, debit, refund, dan ledger. | E2E lokal sintetis lulus; cutoff konsisten untuk rekonsiliasi saldo tetap terbuka dan tidak boleh diasumsikan. |

## Pembukaan paralel Scope C — 22 Oktober 2026

**DISETUJUI D-C01:** C dimulai sambil review/test A dan pengerjaan B, menggantikan syarat pembukaan C pada baseline di atas. A belum diterima final; B-2 diterima dan pembahasan KPI B-3 dibuka D-31. Tahap C-0 menyusun kontrak domain dan dependensi bersama pada PRD Bagian 17; model prabayar D-C02 dan paket domain D-C03 disetujui pada 23 Oktober; C-0 selesai dalam batas kontrak. C-1 rancangan logis diterima D-C04; artefak fisik C-2 diterima D-C06, belum diterapkan; pembahasan KPI C-3 mengikuti D-B33. Checkpoint terpisah adalah C-1 ERD → C-2 schema fisik → C-3 KPI/desain analytics → penerapan dan integrasi bertahap → regresi A/B/C dan dashboard. C-3 terbatas pada pembahasan KPI; penerapan database dan tahap setelahnya belum mendapat izin pelaksanaan. Setiap perubahan kontrak bersama wajib menilai dampak ke A/B sebelum implementasi.

## Sumber acuan

- [PRD](../non-technical/06-prd.md): kebutuhan dan batas bisnis.
- [Log keputusan](00-decisions-and-roadmap.md): keputusan disetujui dan pertanyaan terbuka.
- [Scope A](../scopes/scope-a-topup-game/README.md): desain, schema, profil pelanggan, KPI, dan generator.
- [Rencana teknis](../technical/03-stage-plan-and-checkpoints.md): status tahap, bukti, dan checkpoint.
- [Batas proyek](../technical/01-ai-governance-and-boundaries.md): aturan urutan, persetujuan, dan keselamatan operasi.

## Pembaruan 22 Oktober 2026 — izin mulai Scope B

**DISETUJUI (D-26):** pengguna meminta Scope B dimulai sembari review/test Scope A. Ini memperbarui syarat pembukaan B pada tabel di atas; penerimaan akhir Scope A tetap menunggu pengguna. Tahap aktif agen adalah discovery bentuk voucher dan lifecycle sebelum desain. Scope C belum dibuka. Status rinci ada di rencana teknis.

### Keputusan cakupan Scope B — 22 Oktober 2026 (D-27)

**DISETUJUI pengguna:** Scope B mencakup keduanya: **B1 — Voucher Digital sebagai Produk**, dibeli untuk memperoleh kode voucher; **B2 — Voucher Promo Belanja**, diklaim lalu digunakan saat checkout. Pembagian ini menggantikan pertanyaan sebelumnya tentang memilih hanya satu jenis voucher. Ini persetujuan cakupan, bukan persetujuan ERD, formula diskon/KPI, atau penerapan schema/runtime. Scope A tetap dalam review/test pengguna.

**Bukti dan batas:** [GoPay Games — Steam Voucher](https://gopay.co.id/games/steam-voucher-indonesia?itemId=493) mencantumkan kode setelah pembayaran pada hasil penelusuran; [VocaGame Panel](https://panel.vocagame.com/) menyebut Voucher Management dan Voucher Diskon. Bukti tersebut mendukung keberadaan dua konsep dalam perdagangan gaming, tetapi tidak membuktikan alur klaim ke akun atau aturan internal VocaGame. Alur klaim kemudian checkout pada B2 merupakan kebutuhan portofolio dari pengguna; pembanding publiknya adalah [panduan Shopee](https://help.shopee.co.id/portal/4/article/74745-?seo=1).

**TERBUKA, discovery belum lulus:** B1 perlu menentukan sumber/stok kode, pengiriman/retry, jumlah kode per unit, dan batas redeem eksternal; B2 perlu menentukan bentuk diskon, syarat produk/minimum belanja, masa berlaku, kuota/hak klaim, serta perlakuan ketika pembayaran gagal atau ditinggalkan. Cakupan penggunaan promo untuk produk B1 juga belum ditentukan. Nilai, status, formula, dan kebijakan ini tidak ditetapkan dari contoh pihak lain. Desain dan implementasi dependen menunggu keputusan tersebut. Urutan pengerjaan B1 lalu B2 masih USULAN, bukan checkpoint desain yang disetujui.

**Catatan rasional MVP, 22 Oktober 2026:** pengguna menegaskan berangkat dari B1 dan B2 serta meminta alasan pemilihan MVP dicatat juga untuk Scope A. Acuan utama ada pada [PRD — rasional MVP](../non-technical/06-prd.md#15-rasional-pemilihan-mvp-per-scope). Catatan selesai dalam batas dokumentasi; tidak mengubah acceptance Scope A atau menyelesaikan keputusan lifecycle B yang masih terbuka.

**Checkpoint terkini D-28:** paket domain B1/B2 diterima; tahap B-1 menyusun [ERD logis Scope B](../scopes/scope-b-voucher/README.md). Roadmap rinci B-0 sampai B-6 berada pada acuan tersebut. Finalisasi ERD menunggu kontrak penutupan pembayaran dan tinjauan desain; tahap schema fisik belum dimulai.

**Checkpoint D-29 — 22 Oktober 2026:** kontrak simulator penutupan pembayaran disetujui; status terbuka kontrak pada checkpoint B-1 sebelumnya digantikan. Penamaan menjadi `program_promo`/`id_program_promo`. ERD logis tetap kandidat menunggu tinjauan pengguna; nilai konfigurasi dan KPI belum diputuskan. Schema fisik/runtime belum disentuh.

**Checkpoint B-2 — 22 Oktober 2026:** instruksi pengguna “oke lanjutkan” setelah D-29 membuka rancangan fisik dari baseline ERD. [Acuan Scope B](../scopes/scope-b-voucher/README.md#6-rancangan-fisik-mysql-dan-postgresql) mencakup dua DDL review, tujuh tabel, empat kolom pesanan, kamus kolom, eksklusivitas klaim, dan rencana transisi/pemulihan. Pemeriksaan statis dilakukan; server/parser, penerapan dan concurrency belum diuji. Artefak selesai disusun, menunggu penilaian B-2 sebelum B-3 KPI. Tidak ada izin penerapan database yang diambil dari checkpoint desain.

**Checkpoint B-3 — diperbarui 23 Oktober 2026:** B-2 diterima pengguna (D-31); kerangka dashboard analitik penjualan/profitabilitas terpadu A/B/C diterima D-B33. Eksplorasi kontrak metrik rinci, periodisasi dan kecukupan field dilanjutkan di chat. Bukan keputusan mengecualikan transaksi B/C dari analitik A. B-4 belum dimulai; model/dashboard belum berubah.

**Checkpoint C-3, 26 Oktober 2026 — D-C07:** KPI inti reseller diterima dalam kerangka D-B33/D-B34, dicatat pada PRD Bagian 17. C-3 tetap berjalan untuk klasifikasi backlog/penyelesaian dana, kecukupan field serta cutoff/publikasi yang menjamin rekonsiliasi konsisten; runtime belum dibuka.

**Checkpoint C-3/C-4, 26 Oktober — D-C08:** metrik dan klasifikasi backlog/refund serta aturan kelayakan publikasi diterima. C-3 selesai dalam batas kontrak tersebut; C-4 membahas kecukupan field, konsistensi dan publikasi analytics bersama B-4. Mekanisme cutoff belum dipilih atau diuji, runtime tetap belum dibuka.

**Checkpoint C-4, 26 Oktober — D-C09:** dipilih analytics kontinu dengan transaction metadata/frontier dan publikasi build tervalidasi; penghentian writer bukan prosedur rutin. Detail bootstrap/capture/publikasi dan kompatibilitas B-4 masih harus diselesaikan sebelum implementasi shared. Tidak mengubah izin runtime.

**Pemeriksaan C-4:** publikasi bersama mengikuti ADR-006/D-B35. Pemetaan sumber menemukan gap terminalisasi gagal pemenuhan untuk status/umur menunggu refund; desain belum lulus lengkap dan belum membuka runtime. Detail pada PRD Bagian 17 dan rencana teknis.

**27 Oktober — D-C10:** fokus penyelesaian minimum portofolio; perubahan dua field penutupan tersedia pada DDL C, belum diterapkan. Prioritaskan satu alur deposit/pembelian/refund/dashboard dengan reuse; tanpa service/dependency atau mesin status generik baru. Gate data/runtime tetap berlaku; tidak membatalkan ADR bersama secara implisit.

**27 Oktober — D-C11:** C-5a persiapan implementasi offline lulus teknis (21 tes C, 74 total A/B/C) dengan reuse simulator B. Ini pekerjaan independen dari penerapan; C-4 dan gate runtime tetap belum selesai. Tidak ada service/database/CDC/dashboard C berubah.

**Checkpoint C D-C12 — 27 Oktober:** sinkronisasi namespace katalog B/C selesai, 75 tes A/B/C lulus. Readiness MySQL 8.4.11 dengan 19 tabel A/B terverifikasi. Backup/migrasi C ditolak review persetujuan otomatis; membutuhkan izin eksplisit, belum diterapkan. MySQL kembali berhenti. PostgreSQL B/C, CDC dan dashboard belum selesai.

**C D-C13:** backup MySQL C berhasil. Percobaan DDL awal gagal karena collation UUID; DDL diperbaiki dan 76 tes lulus. Retry terhalang batas penggunaan approval reviewer; schema C belum terverifikasi terpasang. Lihat rencana teknis dan log D-C13.

**Scope C D-C14 — MySQL lulus teknis:** DDL C terpasang (25 tabel/42 constraint); fixture B+C rollback, audit dan preservasi data lulus. Backup tersedia, service dihentikan. Berikutnya PostgreSQL C; sesudah dua vendor, CDC, model analytics tervalidasi dan dashboard portofolio masih harus dikerjakan.

**Scope C D-C15 — PostgreSQL lulus teknis:** schema C diterapkan pada vendor kedua; fixture B+C rollback dan pemeriksaan preservasi data lulus. Backup custom disimpan. DDL kedua vendor kini ada; CDC/analytics/dashboard terpadu dan E2E masih harus dikerjakan.

**Scope C D-C16 — CDC live B/C tersinkron:** 25 tabel per source, metadata transaksi aktif, transaction topics dua source terverifikasi melalui fixture commit/cleanup; tabel uji kembali kosong. Berikutnya ingestion Bronze, build/release analitik terpadu, rekonsiliasi baseline A dan dashboard; histori metadata tidak retroaktif.
