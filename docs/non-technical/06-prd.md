# PRD — Portofolio Data Warehouse E-commerce

**Status:** AKTIF — sumber utama kebutuhan bisnis portofolio dan dashboard. Pembaruan 16 November 2026 menyelaraskan cakupan dashboard Game Commerce Analytics empat tab dengan rancangan bisnis yang disetujui; keputusan lain yang masih terbuka tetap dicatat di Bagian 12 dan discovery.  
**Jenis dokumen:** kebutuhan produk dan bisnis (non-teknis; keputusan teknis rinci ada di dokumen terpisah).  
**Sumber:** discovery proyek dalam [`00-discovery-and-open-decisions.md`](../project/00-discovery-and-open-decisions.md)  
**Otoritas:** PRD ini menjadi acuan utama tujuan, kebutuhan bisnis, pertanyaan, KPI, formula, populasi, pengecualian, periode, dan kriteria penerimaan. Dokumen desain dashboard menerjemahkan kebutuhan ini ke tata letak dan interaksi tanpa mengubah kontrak bisnis. Revisi berikutnya wajib mengacu ke PRD ini. Folder baru hanya boleh dibuat setelah persetujuan eksplisit pengguna.
**Catatan:** kebutuhan yang belum diputuskan ditandai sebagai terbuka; rekomendasi teknis tidak dianggap sebagai keputusan produk.

Aturan kerja yang mengikat ada di [07-project-boundaries-and-gates.md](../technical/07-project-boundaries-and-gates.md). PRD menetapkan kebutuhan dan roadmap tingkat milestone; rincian Scope A — Top-up Game dikelompokkan di [folder dokumentasi Scope A](../scopes/scope-a-topup-game/README.md), sedangkan desain ClickHouse lintas scope berada di [kandidat desain analytics](../technical/10-candidate-clickhouse-analytics-design.md).

## 1. Ringkasan

Membangun portofolio data warehouse e-commerce yang berjalan lokal dan dapat didemonstrasikan. Sistem mensimulasikan transaksi digital yang terinspirasi layanan VocaGame, menangkap perubahan dari MySQL dan PostgreSQL melalui CDC, mengolahnya hingga ClickHouse, lalu menyajikan analisis melalui Metabase.

Pembangunan dilakukan bertahap: satu scope diselesaikan end-to-end dan memenuhi kriteria aman sebelum scope berikutnya dimulai. Semua scope pada akhirnya harus terhubung pada model data dan alur pemeliharaan yang konsisten.

## 2. Masalah dan peluang

Portofolio ini perlu menunjukkan pemahaman alur data dari sistem transaksi ke analitik, bukan hanya komponen yang berdiri sendiri. Demo harus membantu audiens campuran memahami bagaimana perubahan transaksi dari lebih dari satu jenis OLTP dapat menjadi data analitik yang dapat digunakan untuk keputusan bisnis.

## 3. Pengguna dan audiens

- **Audiens demo:** campuran; tidak dibatasi pada rekruter, tim teknis, atau calon pengguna.
- **Pengguna analitik:** peran bisnis yang perlu memahami permintaan produk, keberhasilan pembayaran, dan pemenuhan pesanan. Persona dan hak akses spesifik masih terbuka.
- **Pengguna teknis/pemelihara:** orang yang menjalankan demo lokal, memeriksa aliran data, dan memperluas scope atau sumber data.

## 4. Tujuan dan bukan tujuan

### Tujuan

- Menjalankan simulasi transaksi lokal yang mengalir end-to-end dari MySQL dan PostgreSQL sampai model analitik di ClickHouse.
- Menunjukkan dukungan CDC untuk kedua OLTP dengan kontrak bisnis setara dan transaksi sintetis independen.
- Menampilkan metrik bisnis alur top-up di Metabase.
- Mengembangkan scope top-up, voucher, dan reseller secara berurutan tanpa membuat alur yang terisolasi dan sulit dipelihara.
- Membuat e-commerce barang/jasa digital terinspirasi studi kasus VocaGame: top-up game, voucher digital, dan penjualan melalui reseller. Model bersama memakai konsep produk digital, order multi-item, item order, pembayaran, dan pemenuhan per item; tidak mencakup ritel/pengiriman barang fisik.
- Menjaga target keterlambatan data sebagai konfigurasi yang dapat diubah dan mencatat latensi aktual.

### Bukan tujuan versi awal

- Dual-write satu transaksi bisnis yang sama ke MySQL dan PostgreSQL.
- Sistem ritel barang fisik, persediaan gudang, dan pengiriman kurir.
- Mengklaim kompatibilitas universal dengan seluruh OLTP. Implementasi pertama membuktikan MySQL dan PostgreSQL; sumber lain memerlukan connector/adapter dan validasi.
- Meniru sistem internal, kebijakan, atau data nyata VocaGame.
- Menetapkan detail arsitektur, skema fisik, atau pilihan infrastruktur sebelum desain data dan arsitektur ditinjau.

## 5. Strategi scope

Urutan yang disetujui:

1. **Scope A — Top-up Game:** alur transaksi digital end-to-end.
2. **Scope B — Voucher Digital:** perluasan model dan alur untuk pembelian voucher.
3. **Scope C — Reseller/VocaBisnis:** perluasan untuk mitra, termasuk kebutuhan deposit/kredit yang relevan.

Scope berikutnya dimulai setelah scope aktif memenuhi kriteria aman pada Bagian 9. Inspirasi domain berasal dari layanan publik VocaGame; dokumen ini bukan spesifikasi produk atau sistem internal VocaGame.

## 6. Alur bisnis scope pertama

1. Pesanan top-up dibuat.
2. Pembayaran menunggu dan berakhir berhasil atau gagal.
3. Pembayaran gagal dapat dicoba ulang.
4. Pembayaran berhasil memicu pemenuhan top-up.
5. Pemenuhan berakhir berhasil atau gagal.

Jalur berhasil adalah jalur utama demo. Kegagalan pembayaran, retry, dan kegagalan pemenuhan disediakan sebagai skenario simulasi. Refund disarankan untuk scope lanjutan, bukan kebutuhan awal.

## 7. Kebutuhan fungsional

- **FR-1:** Generator lokal menghasilkan transaksi sintetis secara kontinu saat simulasi dinyalakan dan berhenti saat pengguna mematikannya. Interval awal yang ditegaskan kembali pengguna adalah 60 detik; dapat diperlambat sesuai kapasitas laptop. Pelanggan bertambah secara dinamis, tidak dibatasi dua profil tetap; pola mencakup pembelian pertama, pembelian ulang, dan guest. Mode kontinu, penghentian, pelanjutan run ID yang sama, dan pertumbuhan pelanggan telah diuji pada dua OLTP/CDC; batas resource dan orkestrasi seluruh stack dinilai terpisah. Detail pada [generator Scope A](../scopes/scope-a-topup-game/README.md#10-generator-transaksi-sintetis).
- **FR-2:** MySQL dan PostgreSQL memiliki kontrak data/transaksi yang setara, tetapi menghasilkan rangkaian transaksi independen.
- **FR-3:** Record analitik mempertahankan asal OLTP (`sistem_sumber`) dan identitas yang tidak ambigu lintas sumber.
- **FR-4:** CDC meneruskan perubahan transaksi sampai data analitik di ClickHouse.
- **FR-5:** Model analitik mendukung status pesanan, pembayaran, percobaan pembayaran, dan pemenuhan top-up.
- **FR-6:** Metabase menyediakan pertanyaan/dashboard untuk metrik bisnis alur top-up.
- **FR-6a — disetujui 20 Oktober 2026:** seluruh dashboard/visualisasi pada setiap scope harus menjelaskan tujuan dan cakupannya, memiliki alur baca dari ringkasan ke rincian, interaksi/filter yang bermakna, serta tabel angka pendukung di bagian bawah. Kebutuhan scope menjadi acuan; skill AI umum membantu pemilihan pendekatan desain. Metrik yang sudah disetujui tidak boleh diubah tanpa persetujuan eksplisit pengguna. Ikuti [standar dashboard lintas scope](../technical/23-dashboard-design-and-visualization.md).
- **FR-7:** Pipeline menyediakan cara mengukur waktu dari transaksi tersimpan di sumber sampai data tersedia di ClickHouse. Target ketersediaan di Metabase perlu diputuskan terpisah.
- **FR-8:** Proses dapat dijalankan ulang tanpa kehilangan atau menggandakan hasil analitik yang sudah diproses.
- **FR-9:** Setiap schema OLTP dan model analytics yang disetujui memiliki dokumentasi ERD, kamus kolom, metadata schema, data catalog, grain, key/relasi, provenance/lineage, sensitivitas, aturan kualitas, dan catatan operasi yang relevan.
- **FR-10:** Dokumen desain data dipisah dari badan PRD, dikelompokkan per scope, ditautkan dari PRD, dan diperbarui melalui checkpoint ketika keputusan schema/model berubah. ERD logis, schema fisik, dan profil pelanggan Scope A ada pada [acuan Scope A](../scopes/scope-a-topup-game/README.md). Model analytics ada di [katalog dbt](../technical/19-dbt-models-scope-a.md).
- **FR-11:** Simulasi transaksi harus mencakup pembeli dari zona WIB, WITA, dan WIT serta mencatat zona asal. Untuk pipeline, pengukuran latency memakai instant waktu yang konsisten dan tampilan/pengelompokan kalender analitik memakai satu zona acuan WIB (`Asia/Jakarta`); rincian teknis dan validasinya ada di dokumen desain schema OLTP dan analytics.

## 8. Metrik dan analisis

Kebutuhan analitik portofolio yang telah disetujui tetap mencakup:

- Jumlah pesanan dan nilai penjualan berhasil menurut game/produk/periode.
- Tingkat pembayaran berhasil/gagal, retry, dan alasan kegagalan menurut metode pembayaran.
- Tingkat keberhasilan top-up serta waktu pemenuhan.
- Nilai rata-rata pesanan.
- Produk atau denominasi terlaris.
- Pembelian berulang.
- Pembatalan/refund ketika lifecycle tersebut tersedia.

Kebutuhan tersebut berlaku pada portofolio dan scope terkait. Cakupan setiap dashboard harus dinyatakan terpisah; daftar portofolio tidak berarti semua metrik harus dimasukkan ke setiap dashboard atau dicampur ke satu grain.

Dashboard **Game Commerce Analytics B-7** memiliki empat tab yang ditetapkan di Bagian 18. Cakupannya mempertahankan pertanyaan dan visual dalam rancangan bisnis yang disetujui. Metrik portofolio yang tidak menjadi visual pada empat tab tetap tercatat sebagai kebutuhan proyek atau scope masing-masing; metrik tersebut tidak boleh disisipkan diam-diam ke tab ini atau dianggap sudah terjawab oleh metrik yang berbeda.

Estimasi laba kotor dan margin yang tampil pada dashboard B-7 adalah metrik estimasi berbasis biaya snapshot produk, bukan laba bersih dan bukan perubahan terhadap KPI-07 Scope A yang sebelumnya ditunda. Nilai hanya ditampilkan sesuai ketersediaan biaya pada cakupan data terpilih; NULL tidak dianggap nol.

Refund/pembatalan tetap menjadi kebutuhan ketika lifecycle dan pencatatannya tersedia. Data refund yang belum tersedia tidak ditafsirkan sebagai nol dan tidak mengizinkan klaim bahwa tidak ada refund.

Metrik tambahan bertahap:

- Data cost produk sintetis disimpan sebagai snapshot per item. KPI-07 tetap ditunda dalam baseline KPI Scope A; dashboard B-7 memakai estimasi laba kotor lintas scope sebagaimana disetujui di Bagian 18. Estimasi tersebut bukan laba bersih dan bukan data aktual VocaGame.
- Deposit, penjualan mitra, serta saldo/kredit ditambahkan pada scope reseller.
- Perbandingan teknis MySQL dan PostgreSQL ditampilkan per sumber. Transaksi independen dari dua jalur tidak digabung sebagai total bisnis kanonis.

Definisi KPI Scope A untuk KPI-01–06 telah disetujui pengguna. KPI-07 tetap ditunda untuk baseline Scope A. Dashboard lintas scope B-7 memiliki estimasi laba kotor berbasis biaya snapshot sesuai Bagian 18. Formula dan batas KPI Scope A dicatat di [acuan Scope A](../scopes/scope-a-topup-game/README.md#9-kpi-dan-kebutuhan-analitik); status uji dan checkpoint ada di [rencana teknis](../technical/11-technical-stage-plan.md).

## 9. Kriteria penerimaan dan gerbang scope

Scope aktif dianggap aman untuk diperluas jika:

1. Alur utama dan skenario gagal yang disepakati berjalan secara lokal.
2. Data dari MySQL dan PostgreSQL sampai ke model ClickHouse dengan asal sumber yang jelas.
3. Hasil model cocok dengan transaksi sintetis yang dihasilkan.
4. Latensi memenuhi nilai konfigurasi saat ini dan aktualnya dapat diamati.
5. Rerun tidak menyebabkan kehilangan atau duplikasi data.
6. Pertanyaan/dashboard Metabase untuk scope tersebut menghasilkan metrik yang disepakati.

## 10. Kebutuhan nonfungsional dan batasan

- Sistem pertama dijalankan secara lokal dan dapat didemonstrasikan.
- Konfigurasi target keterlambatan data memiliki nilai awal **60 detik** dan dapat diubah dengan mudah, termasuk ke 30 detik atau nilai lain. Ini target awal simulasi, bukan jaminan sebelum stack diuji.
- Keamanan data: seluruh data transaksi dan kontak pelanggan sintetis/dummy; tidak menggunakan data pelanggan nyata.
- Batas operasi lokal, kebutuhan resource, dan komponen teknis yang ingin dicoba dirinci dalam [roadmap teknis](../technical/11-technical-stage-plan.md); detail itu bukan keputusan arsitektur final.

## 11. Risiko dan prinsip desain

- Dua jalur OLTP sintetis dapat disalahartikan sebagai transaksi bisnis ganda. Selalu pertahankan label asal sumber dan pisahkan perbandingan teknis dari total bisnis.
- Klaim near-real-time bergantung pada pengukuran aktual di laptop dan parameter simulasi; jangan menyatakan SLA sebelum validasi.
- Detail implementasi dan operasi connector/replay dibahas dalam dokumen teknis sebelum setup.
- Scope lanjutan harus memperluas model yang disepakati, bukan menciptakan pipeline/dashboard terpisah tanpa kebutuhan.

## 12. Hal terbuka untuk ditinjau

- Daftar game/denominasi dan aturan atribut target sintetis yang berlaku untuk tiap game.
- Freshness dan kapasitas end-to-end pada skenario simulasi yang akan dijalankan; formula, pengelompokan menurut bulan pembelian pertama, dan dashboard baseline sudah ditetapkan di kontrak KPI dan Tahap 15/17.
- Cakupan lifecycle pembatalan/refund dan definisi hasil bisnis yang masuk metrik.
- Definisi sumber data dan model reseller pada scope ketiga.
- KPI-07 tetap ditunda pada baseline Scope A. Estimasi laba kotor berbasis snapshot untuk dashboard lintas scope B-7 sudah disetujui dan mengikuti Bagian 18; scope lain tetap membutuhkan keputusan cakupannya sendiri. Baseline identitas UUID, multi-item, guest opsional, dan retry fulfillment tercatat di dokumen ERD teknis.

## 13. Batasan dan checkpoint

Seluruh tahap wajib mengikuti [Batasan Proyek dan Gerbang Tiap Tahap](../technical/07-project-boundaries-and-gates.md). Dokumen itu menjadi sumber aturan kerja untuk larangan asumsi, satu tahap aktif, checkpoint pengguna, grounding Graphify, disiplin coding Ponytail, pemakaian skill, batas data/operasi, dan bukti kelulusan.

### Dokumen desain data dan katalog

PRD menetapkan artefak yang wajib tersedia dan kapan artefak tersebut diperlukan; rincian ERD/schema dan data catalog berada pada dokumen desain tersendiri. Untuk setiap scope, deliverable desain mencakup ERD logis, mapping schema fisik per OLTP, definisi tabel/kolom/metadata, dan setelah kebutuhan analitik disetujui: data catalog analytics yang meliputi grain, lineage Bronze/Silver/Gold, hubungan ke KPI, aturan kualitas, sensitivitas/retensi, serta cara maintenance. Detail final tidak boleh dibuat sebelum keputusan yang menjadi inputnya disetujui.

## 14. Delivery dan status terkini

Urutan scope disetujui: **Scope A — Top-up Game → Scope B — Voucher Digital → Scope C — Reseller/VocaBisnis**. Infrastruktur bersama dipakai kembali. Setiap perluasan melewati domain/ERD → schema fisik → KPI → model/CDC → dashboard/operasi → gerbang aman, dan memverifikasi scope sebelumnya.

Scope B perlu menetapkan bentuk voucher (kode redeem/produk lain) sebelum desain. Scope C perlu menetapkan mitra, deposit/kredit, saldo, ledger/komisi, dan metrik; jangan menganggap saldo sama dengan penjualan atau menyalin aturan internal VocaBisnis.

Baseline OLTP, CDC, dbt, Airflow, dan Metabase telah lulus sesuai checkpoint historis Tahap 17–18. Dashboard B-7 empat tab menjadi rancangan bisnis yang disetujui dan alasan pembagiannya tercatat pada Bagian 18. Pada 16 November, enam model Gold B-7 dibangun ulang dengan 35/35 data test lulus; dashboard Metabase ID 4 diterapkan dengan 35 kartu query dan 7 catatan teks. Penerapan akhir menjalankan preflight 35 query; pemeriksaan `--verify` sebelumnya juga lulus. Keempat tab diperiksa pada UI Metabase lebar dan jendela 775 px; filter membungkus baris dan kartu menjadi satu kolom tanpa konten utama terpotong. Pergantian sumber PostgreSQL/MySQL pada Analisis Promo menghasilkan nilai yang sama. File Figma yang sama dibuka ulang dari Recents di tab baru; definisi nilai dibayar yang diperbarui ditemukan satu hasil, pencarian “refund” tidak menghasilkan temuan, dan salinan cloud tidak menampilkan peringatan sinkronisasi. Konfigurasi aktif Metabase B-7 tidak lagi memuat referensi refund; model Scope C tetap dipertahankan. Status teknis rinci ada di [rencana teknis](../technical/11-technical-stage-plan.md) dan [catatan Metabase](../technical/21-metabase-scope-a.md).

**Revisi pelanggan disetujui 19 Oktober 2026:** profil sintetis untuk INSERT katalog sebelum order memiliki username wajib unik per sumber (lowercase 3–64 `[a-z0-9_]`), nama tampilan wajib nonunique, dan email wajib lowercase unik per sumber; variasi case email dianggap sama. Guest checkout tetap tersedia. Password/OTP/login belum disimulasikan. Migration/backfill lulus pada MySQL dan PostgreSQL; CDC dan nama tampilan teruji pada Tahap 18. Lihat [kajian pelanggan](../scopes/scope-a-topup-game/README.md#8-profil-pelanggan).

### Pembukaan Scope B — 22 Oktober 2026

**DISETUJUI pengguna (D-26):** mulai discovery Scope B sembari pengguna mereview/test Scope A. Ini pengecualian eksplisit atas urutan pembukaan scope pada baseline PRD, bukan penerimaan final Scope A. Bentuk voucher dan batas penukaran masih **TERBUKA** dan telah ditanyakan; desain serta implementasi dependen menunggu keputusan domain. Scope C belum dibuka. Lihat log keputusan dan rencana teknis untuk checkpoint.

### Keputusan cakupan Scope B — 22 Oktober 2026 (D-27)

**DISETUJUI pengguna:** Scope B mencakup keduanya: **B1 — Voucher Digital sebagai Produk**, dibeli untuk memperoleh kode voucher; **B2 — Voucher Promo Belanja**, diklaim lalu digunakan saat checkout. Pembagian ini menggantikan pertanyaan sebelumnya tentang memilih hanya satu jenis voucher. Ini persetujuan cakupan, bukan persetujuan ERD, formula diskon/KPI, atau penerapan schema/runtime. Scope A tetap dalam review/test pengguna.

**Bukti dan batas:** [GoPay Games — Steam Voucher](https://gopay.co.id/games/steam-voucher-indonesia?itemId=493) mencantumkan kode setelah pembayaran pada hasil penelusuran; [VocaGame Panel](https://panel.vocagame.com/) menyebut Voucher Management dan Voucher Diskon. Bukti tersebut mendukung keberadaan dua konsep dalam perdagangan gaming, tetapi tidak membuktikan alur klaim ke akun atau aturan internal VocaGame. Alur klaim kemudian checkout pada B2 merupakan kebutuhan portofolio dari pengguna; pembanding publiknya adalah [panduan Shopee](https://help.shopee.co.id/portal/4/article/74745-?seo=1).

**TERBUKA, discovery belum lulus:** B1 perlu menentukan sumber/stok kode, pengiriman/retry, jumlah kode per unit, dan batas redeem eksternal; B2 perlu menentukan bentuk diskon, syarat produk/minimum belanja, masa berlaku, kuota/hak klaim, serta perlakuan ketika pembayaran gagal atau ditinggalkan. Cakupan penggunaan promo untuk produk B1 juga belum ditentukan. Nilai, status, formula, dan kebijakan ini tidak ditetapkan dari contoh pihak lain. Desain dan implementasi dependen menunggu keputusan tersebut. Urutan pengerjaan B1 lalu B2 masih USULAN, bukan checkpoint desain yang disetujui.

## 15. Rasional pemilihan MVP per scope

**Status:** catatan rasional disusun 22 Oktober 2026 atas permintaan pengguna. Cakupan Scope A mengikuti baseline yang telah disetujui; dua konsep Scope B mengikuti D-27. Penjelasan di bawah adalah penilaian rasional atas keputusan tersebut berdasarkan tujuan PRD dan kontrak yang tersedia, bukan klaim bahwa seluruh alasan ini pernah dinyatakan pengguna pada awal proyek. Ini tidak mengubah requirement, KPI, penerimaan Scope A, atau gerbang desain/implementasi.

MVP di sini berarti potongan kemampuan yang cukup untuk membuktikan tujuan scope secara end-to-end dan dapat diperiksa. Istilah ini tidak berarti produk siap produksi atau seluruh aturan domain sudah lengkap. Definisi akhir demo portofolio pada D-07 tetap terbuka.

### Scope A — Top-up Game sebagai fondasi transaksi

**Pilihan:** checkout multi-item → pembayaran dengan skenario gagal/retry → pemenuhan top-up per item dengan skenario gagal/retry → CDC dari dua OLTP independen → model analytics → dashboard KPI-01–06.

**Mengapa dipilih dahulu:** tujuan utama portofolio adalah menunjukkan hubungan transaksi operasional dengan analitik yang dapat direkonsiliasi. Satu alur top-up menyediakan transaksi, perubahan status, beberapa percobaan, nominal snapshot, waktu kejadian, dan identitas pelanggan/guest dalam konteks bisnis yang sama. Dengan demikian, asal data, hasil transformasi, latency, serta keamanan rerun dapat diperiksa sebelum variasi domain ditambahkan. MySQL dan PostgreSQL menguji kontrak setara pada dua sumber, bukan dua kali pencatatan transaksi bisnis yang sama.

**Mengapa batasnya demikian:** jalur berhasil saja tidak cukup untuk memeriksa perbedaan pesanan, pembayaran, dan pemenuhan; kegagalan/retry masuk baseline karena dinyatakan dalam alur dan acceptance. Sebaliknya, autentikasi, refund, invoice kredit, dan ledger reseller memerlukan aturan serta siklus hidup tambahan dan tidak diperlukan untuk membuktikan alur top-up yang disepakati. Cost snapshot dipertahankan sesuai kontrak, tetapi tidak menjadi alasan mengaktifkan KPI laba kotor yang ditunda. Detail batas dan kontrak ada pada [acuan Scope A](../scopes/scope-a-topup-game/README.md); bukti dan keterbatasan uji tetap di rencana teknis/E2E.

**Nilai dan batas pembuktian:** Scope A memberi baseline rekonsiliasi dan regresi bagi perluasan berikutnya. Lulus pada run sintetis lokal tidak membuktikan integrasi provider/pembayaran nyata, ketahanan produksi, atau kapasitas jangka panjang; penerimaan akhir tetap milik pengguna.

### Scope B — dua konsep voucher sebagai dua MVP

**Pilihan disetujui D-27:** B1 menjual voucher digital sebagai produk untuk memperoleh kode; B2 menyediakan voucher promo yang diklaim lalu digunakan saat checkout. Keduanya dipisahkan karena objek bisnis dan kejadian yang perlu dicatat berbeda.

| MVP | Mengapa bernilai setelah Scope A | Batas keputusan saat ini |
|---|---|---|
| B1 — Voucher Digital sebagai Produk | Memperluas jenis barang digital: hasil pemenuhan berupa kode, sehingga inti katalog/order/payment dapat diuji ulang untuk bentuk delivery yang berbeda dari top-up ke akun. | Sumber/stok kode, reservasi, pengiriman/retry, jumlah kode per unit, dan batas redeem masih terbuka. Tidak otomatis membangun layanan redeem pihak ketiga. |
| B2 — Voucher Promo Belanja | Memperluas proses checkout: klaim dan penggunaan promo perlu dibedakan dari pembelian produk, sehingga hubungan pelanggan, promo, dan transaksi dapat ditelusuri. Ini memberi dasar untuk pertanyaan analitik promo setelah metriknya disepakati. | Bentuk/formula diskon, eligibility, minimum belanja, periode, kuota, penanganan pembayaran gagal/ditinggalkan, dan penggunaan pada B1 belum ditentukan. |

**Mengapa memilih keduanya dahulu:** keduanya sesuai istilah voucher yang dibahas pengguna dan memiliki pembanding publik di perdagangan gaming. B1 menguji perluasan produk/pemenuhan; B2 menguji perluasan promosi/checkout. Memulai dari dua konsep ini memberi batas discovery yang konkret sambil menggunakan fondasi Scope A, tanpa harus sekaligus menetapkan saldo, kredit, komisi, atau ledger reseller pada Scope C. Keberadaan dua konsep tidak mengharuskan dua pipeline/dashboard terpisah; rancangan reuse ditinjau pada tahap desain.

**Dasar real case dan batasnya:** [GoPay Games — Steam Voucher](https://gopay.co.id/games/steam-voucher-indonesia?itemId=493) menjadi pembanding B1; [VocaGame Panel](https://panel.vocagame.com/) menampilkan fitur pengelolaan voucher promo/diskon untuk layanan top-up. Bukti VocaGame tersebut tidak menjelaskan alur klaim ke akun; pola klaim lalu checkout berasal dari kebutuhan pengguna dengan [Shopee](https://help.shopee.co.id/portal/4/article/74745-?seo=1) sebagai analog e-commerce umum. Rincian pemeriksaan dan batas akses ada pada [riset domain](08-vocagame-public-domain-research.md#pembanding-dua-jenis-voucher--pemeriksaan-22-oktober-2026). Tidak ada klaim memakai schema atau aturan internal penyedia tersebut.

**Trade-off:** dua MVP menambah luas desain dan pemeriksaan regresi dibanding hanya satu konsep. Karena itu, persetujuan dua konsep belum berarti discovery selesai, keduanya diimplementasikan paralel, atau aturan diskon/stok boleh diasumsikan. Urutan B1 lalu B2 masih usulan. Kriteria lulus rinci dan metrik B baru disusun setelah kontrak domain masing-masing disepakati; KPI Scope A tetap mengikuti definisi yang telah disetujui.

## 16. Usulan kontrak domain MVP Scope B

**Status: DISETUJUI pengguna melalui “ya lanjut dulu”, 22 Oktober 2026 (D-28).** Paket aturan B1/B2 diterima sebagai baseline simulasi lokal; bukan kebijakan penyedia gaming. Nilai konfigurasi, KPI, dan detail penutupan pembayaran yang secara eksplisit ditandai terbuka tetap memerlukan keputusan. Tujuan tahap ini adalah menyepakati perilaku bisnis sebelum ERD/schema. Tidak ada perubahan runtime, DDL, connector, generator, atau metrik Scope A.

### 16.1 B1 — pembelian kode voucher

**Usulan minimum:** kode dummy diperoleh dari simulator penyedia setelah pembayaran berhasil, tanpa inventori kode prabayar lokal pada MVP. Pilihan ini mempertahankan pola request/attempt pemenuhan Scope A dan menghindari penambahan reservasi/replenishment sebelum ada kebutuhan stok. Konsekuensinya, MVP tidak membuktikan kontrol inventori atau risiko kode habis sebelum pembayaran; simulator tetap dapat menghasilkan kegagalan penyedia setelah pembayaran. Jika inventori merupakan tujuan demo, keputusan ini harus diganti sebelum desain.

1. Pembeli memilih produk voucher dan jumlah unit; pesanan, snapshot harga/cost, serta pembayaran memakai inti transaksi bersama. Guest tetap dapat membeli dengan email kontak dummy wajib untuk pengiriman B1.
2. Pembayaran berhasil memicu satu permintaan pemenuhan per item; satu unit pembelian menghasilkan satu kode. Item dengan jumlah tiga memerlukan tiga kode berbeda. Kode dipisahkan dari identifier produk dan tidak dipakai sebagai relational key.
3. Permintaan ke penyedia simulator memakai identitas stabil per unit. Retry unit yang sama mengembalikan kode yang sama; dua unit berbeda tidak boleh memperoleh kode yang sama dalam sumber yang sama. Kegagalan satu unit tidak menerbitkan ulang kode untuk unit lain yang sudah selesai.
4. Pengiriman email disimulasikan lokal; tidak mengirim email sungguhan. Kegagalan pengiriman dicoba ulang memakai kode yang sama, tanpa membeli/menerbitkan kode pengganti. Keberhasilan memperoleh kode dan keberhasilan mengirim harus bisa dibedakan. Pemenuhan item selesai setelah seluruh unit terkirim.
5. Hasil timeout ambigu direkonsiliasi dengan identitas permintaan sebelum retry. Batas attempt mengikuti konfigurasi simulator yang ditinjau; jangan menambah nilai baru tanpa keputusan.
6. Penukaran kode terjadi di layanan eksternal dan tidak disimulasikan pada MVP. Sistem hanya mengetahui penerbitan/pengiriman, tidak mengklaim kode sudah diredeem. Kode dummy tidak dibawa ke Silver/Gold; analitik memakai identitas unit dan status/waktu. Kebijakan expiry kode produk belum masuk usulan MVP; tidak boleh menyimpulkan kode nyata tidak kedaluwarsa.

**Contoh pemeriksaan:** beli tiga unit; dua terkirim dan satu gagal; rerun menyelesaikan unit ketiga dengan total tetap tiga kode unik dan tidak mengirim ulang unit selesai. Pembayaran gagal tidak menghasilkan kode. Restart di antara penerbitan dan pengiriman melanjutkan kode yang sama.

### 16.2 B2 — klaim dan penggunaan voucher promo

**Baseline domain D-28:** pelanggan terdaftar mengklaim promo; satu klaim per pelanggan per program promo dan satu pemakaian berhasil per klaim. Guest tetap berbelanja tanpa promo. Autentikasi tidak dibangun; simulator merujuk identitas pelanggan yang sudah ada. Satu order memakai maksimal satu promo. Tidak ada stacking, cashback, atau transfer promo pada MVP. Batas lama yang meniadakan alokasi diskon analitik per item digantikan D-B33: alokasi proporsional dipakai untuk analisis nilai/estimasi laba tanpa mengubah nominal tagihan atau eligibility promo secara otomatis.

**Diskon yang diusulkan:** nominal tetap dalam IDR, dengan minimum subtotal dan periode aktif program promo. Nilai nominal, minimum, waktu, dan contoh katalog promo adalah konfigurasi sintetis yang masih harus ditinjau sebelum generator. Diskon hanya berlaku pada order yang seluruh itemnya top-up Scope A; order berisi B1 atau campuran ditolak untuk penggunaan promo. Pembatasan awal ini menghindari alokasi diskon lintas jenis produk; perluasan eligibility menjadi keputusan berikutnya.

- Klaim hanya selama periode program promo aktif. Klaim tidak mengurangi kuota penggunaan; belum ada kuota global program promo pada MVP. Konsekuensinya, MVP belum membuktikan budget cap promosi.
- Penggunaan divalidasi saat checkout: pemilik klaim cocok, klaim belum dipakai/ditahan order lain, seluruh produk eligible, minimum subtotal terpenuhi, dan instant checkout berada pada periode aktif. Awal periode inklusif, akhir eksklusif; kalender tampilan WIB, penyimpanan mengikuti kontrak instant proyek.
- Promo ditahan untuk satu order saat checkout dan nilai diskon dibekukan pada snapshot order. Payment retry tetap pada order dan snapshot yang sama, tanpa konsumsi klaim tambahan. Klaim baru dikonsumsi ketika pembayaran berhasil; pemenuhan gagal tidak otomatis mengembalikan klaim karena refund belum termasuk baseline.
- Satu payment attempt gagal tidak melepaskan promo selama order masih dapat dibayar ulang. Order yang ditinggalkan memerlukan penutupan checkout dengan batas bayar yang dikonfigurasi; nilainya masih TERBUKA. Penutupan hanya melepas penahanan setelah tidak ada pembayaran sukses atau hasil pembayaran ambigu. Hasil ambigu wajib direkonsiliasi; callback terlambat tidak boleh menyebabkan promo dipakai oleh dua order. Detail batas waktu dan kontrak simulator pembayaran wajib disepakati sebelum ERD final.
- Order yang sudah menahan promo boleh menyelesaikan pembayaran sampai batas bayarnya meskipun periode program promo telah berakhir. Klaim yang dilepas setelah periode berakhir tidak bisa dipakai untuk checkout baru. Pengubahan aturan program promo tidak mengubah snapshot order lama.

**Usulan kontrak nominal:** subtotal = jumlah harga snapshot item dikali jumlah unit; potongan = nominal promo setelah validasi; total tagihan = subtotal dikurangi potongan. Tolak promo jika potongan lebih besar atau sama dengan subtotal agar pembayaran tetap positif sesuai kontrak attempt Scope A. Tidak ada pembulatan persentase karena MVP memakai nominal tetap. Contoh ilustratif saja: subtotal Rp100.000 dan potongan Rp10.000 menghasilkan tagihan Rp90.000. Harga, minimum, dan diskon tersebut bukan nilai konfigurasi yang telah disetujui.

**Contoh pemeriksaan:** klaim berulang tidak menambah hak; dua checkout bersamaan tidak menahan klaim yang sama; payment retry mengonsumsi satu kali; payment unknown tidak melepas penahanan; order kedaluwarsa melepaskan klaim sesuai aturan; promo kedaluwarsa/guest/produk tidak eligible ditolak; order lama tanpa promo tetap memiliki potongan nol dan total yang sama.

### 16.3 Dampak lintas scope dan checkpoint

- Reuse katalog, pelanggan, order/item, payment request/attempt, serta fulfillment request/attempt merupakan kandidat berdasarkan kontrak Scope A; ERD akan menentukan representasi detail B1/B2. Belum ditetapkan nama tabel/kolom baru.
- Scope A saat ini memeriksa total terhadap perkalian harga item dan jumlah; B2 memerlukan subtotal, potongan, dan nilai tagihan yang dapat direkonsiliasi. Perubahan ini harus ditelusuri pada writer, validator, model dbt, dan dashboard saat tahap implementasi disetujui. Jangan mengubah formula KPI-01–06 secara diam-diam. Makna penjualan sebelum/sesudah diskon serta populasi produk menjadi keputusan KPI terpisah sebelum perubahan analytics.
- Pengujian B1/B2 harus memeriksa kedua sumber secara independen, lineage sumber, keamanan rerun/restart, dan regresi transaksi Scope A. Bukti runtime belum tersedia; tahap ini hanya usulan kontrak.
- **USULAN urutan:** setujui kontrak domain kedua MVP → ERD logis bersama beserta batas B1/B2 → schema fisik dan KPI melalui checkpoint masing-masing → implementasi bertahap B1 kemudian B2 menggunakan infrastruktur bersama. Tidak mengimplementasikan dua tahap paralel.
- **Paket domain disetujui (D-28):** lanjut ke [ERD logis Scope B](../scopes/scope-b-voucher/README.md). ERD masih draf; kontrak penutupan pembayaran/rekonsiliasi disetujui D-29. Nilai durasi masih terbuka.
- **TERBUKA untuk tahap berikutnya:** nilai konfigurasi promo dan batas bayar, katalog produk, kontrak callback/reconciliation, definisi KPI B/efek diskon pada analytics, retensi, dan kebutuhan resource. Ini tidak diisi dengan asumsi saat desain/implementasi dependen.


**Pembaruan D-29, 22 Oktober 2026:** kontrak simulator penutupan pembayaran disetujui: hentikan attempt baru saat batas bayar, tahan promo untuk pembayaran aktif/unknown sampai rekonsiliasi terminal, lepas hanya setelah pembayaran lama tidak dapat berhasil lagi, dan proses callback duplikat dengan hasil terminal tersimpan. Ini menggantikan status terbuka kontrak callback/penutupan pada Bagian 16; nilai durasi tetap terbuka. Entitas promosi memakai `program_promo` dan FK `id_program_promo`.

**Riwayat status delivery D-30, 22 Oktober:** desain Scope B berlanjut ke rancangan fisik; [acuan Scope B](../scopes/scope-b-voucher/README.md#6-rancangan-fisik-mysql-dan-postgresql) menyimpan mapping MySQL/PostgreSQL, DDL review dan rencana transisi. Penerapan runtime berikutnya dicatat pada D-B37/D-B38 dan E2E terpadu C-6f; definisi KPI yang disetujui tetap dipertahankan.

## 17. Scope C — reseller prabayar dan sinkronisasi

**Status terkini — C-6f, 29 Oktober 2026:** kontrak domain C-0 dan rancangan logis C-1 disetujui; rancangan fisik C-2 diterapkan dan diverifikasi pada MySQL/PostgreSQL (D-C14/D-C15). Fixture C dan alur analytics gabungan lulus teknis dalam E2E lokal sintetis. Cutoff rekonsiliasi saldo, kebijakan produksi, dan penerimaan bisnis tetap terbuka. Riwayat keputusan domain dan batas model di bawah tetap berlaku.

### Model bisnis yang disepakati

Paket berikut disetujui pengguna melalui “lanjutkan” setelah penjelasan lengkap di chat:

- Reseller adalah pelanggan terdaftar dengan profil mitra; pesanan milik reseller. Pembeli akhir tidak wajib menjadi pelanggan platform. Penjualan akhir dan margin reseller tidak diamati pada MVP.
- Produk mencakup top-up A dan voucher digital B1, menggunakan fondasi pesanan bersama. Pengujian bertahap: top-up dahulu, voucher setelah B1 siap.
- Deposit baru menambah saldo setelah pembayaran terkonfirmasi sukses, tepat satu kali walaupun callback berulang. Pembayaran disimulasikan lokal tanpa rekening atau uang nyata.
- Satu tingkat harga reseller per produk, dikonfigurasi dan disimpan sebagai snapshot saat checkout; perubahan harga tidak mengubah pesanan lama. Tidak ada harga per mitra atau tingkatan volume pada MVP.
- Pembelian melalui reseller tidak memakai promo B2. Kontrak promo pelanggan biasa tetap mengikuti Scope B.
- Kecukupan saldo dan debit dilakukan atomik saat pembayaran pesanan sukses. Saldo tidak cukup menolak pembayaran tanpa memulai fulfillment; pembelian serentak tidak boleh membelanjakan dana yang sama. Retry fulfillment tidak menambah debit.
- Pending/timeout/hasil ambigu belum mengizinkan pengembalian dana. Setelah kegagalan final dipastikan tidak menghasilkan produk, nilai bagian gagal dikembalikan ke saldo tepat satu kali sebagai transaksi baru yang merujuk debit asal. Bagian sukses tidak dikembalikan.
- Kode voucher yang sudah terbit tetapi belum terkirim dilanjutkan pengirimannya dengan kode yang sama; kegagalan pengiriman tidak otomatis menghasilkan refund.
- Kredit pascabayar, komisi, pencairan saldo ke rekening dan pencatatan penjualan akhir reseller di luar MVP. Nilai contoh di chat bukan konfigurasi proyek.

### Sinkronisasi lintas scope

Gunakan kontrak katalog, pelanggan, pesanan, pembayaran dan fulfillment A serta kontrak voucher B sebagai acuan reuse. Identitas tetap UUID per OLTP dan lineage analytics menyertakan sistem sumber. Pengecualian promo reseller mengikuti D-C03; aturan pelanggan biasa dan penutupan pembayaran D-29 tetap. Formula dan populasi KPI A/B belum diubah; penyertaan transaksi C perlu checkpoint analytics tersendiri. Dampak perubahan bersama harus dibahas di chat sebelum implementasi dependen.

### Rancangan logis yang disepakati — D-C04

Enam entitas tambahan; PK UUID `id`, FK mengikuti penamaan proyek. Grain dan hubungan disetujui setelah penjelasan di chat:

| Entitas | Grain | Relasi dan tanggung jawab |
|---|---|---|
| `reseller` | Satu profil mitra untuk pelanggan terdaftar | Setiap profil milik satu pelanggan; maksimal satu profil per pelanggan. Pesanan reseller tetap memakai `pesanan` dengan relasi reseller opsional untuk membedakannya dari pesanan biasa. |
| `harga_reseller` | Satu harga reseller terkini per produk | Satu tingkat bersama, bukan per mitra. Snapshot harga transaksi tetap pada rincian pesanan. |
| `rekening_saldo` | Satu rekening IDR per reseller | Menyimpan saldo operasional; pemeriksaan kecukupan dan debit atomik. |
| `deposit_saldo` | Satu permintaan isi saldo | Milik satu rekening; nominal dan identitas deposit. Tidak membuat pesanan produk palsu. |
| `percobaan_pembayaran_deposit` | Satu upaya membayar deposit | Banyak attempt dapat merujuk satu deposit. Terpisah dari attempt pembayaran A yang wajib merujuk pesanan; referensi metode pembayaran dipakai bersama. |
| `mutasi_saldo` | Satu pergerakan dana yang sudah dibukukan | Milik satu rekening: kredit deposit, debit pembelian, atau pengembalian. Histori tidak ditimpa/dihapus; setiap pengembalian merujuk debit asal. |

Pembelian saldo tetap memakai `percobaan_pembayaran` pada pesanan A/B; satu debit untuk pembayaran sukses, lalu fulfillment bersama. Pengembalian merujuk rincian top-up atau unit voucher B1, sehingga bagian gagal dapat dipulihkan tanpa mengembalikan bagian sukses; identitas operasi mencegah pengembalian berulang.

Saldo tersimpan dan mutasi diperbarui dalam satu transaksi database. Rekonsiliasi: saldo rekening = jumlah mutasi masuk dikurangi jumlah mutasi keluar. Struktur ini rekening saldo operasional, bukan klaim implementasi buku besar akuntansi double-entry.

### Keputusan terbuka

**Status checkpoint rancangan C-1/C-2 pada 23 Oktober:** struktur logis disetujui D-C04; detail rancangan fisik dibahas di chat sebelum keputusan. D-C06 kemudian menerima artefak fisik, dan D-C14/D-C15 mencatat penerapan serta pemeriksaan kedua vendor. Validasi writer aplikasi dan recovery produksi berada di luar bukti fixture lokal; lihat C-6e/C-6f.

**Hal yang masih terbuka:** cutoff/cakupan konsisten untuk rekonsiliasi saldo C dan bukti operasionalnya; retensi, kapasitas jangka panjang, serta recovery untuk produksi. Kontrak metrik C diterima pada D-C07/D-C08. Retensi lokal Kafka ditetapkan 7 hari dengan override Compose; Bronze tidak memakai TTL. Kredit dan komisi berada di luar MVP yang disepakati, bukan blocker.

Periksa checkpoint A/B terbaru sebelum setiap perubahan C; perbarui dokumen bersama dengan patch terarah. Sinkronisasi berbasis checkpoint, bukan pemantauan otomatis.

**Riwayat status B, 27 Oktober 2026:** B-5a offline dan schema MySQL/PostgreSQL lulus teknis D-B36–D-B38; data A utuh, tabel B kosong setelah fixture rollback. Catatan bahwa CDC/analytics/dashboard B belum lulus runtime digantikan checkpoint C-6f. Kontrak analytics tetap alokasi proporsional, nilai bagian terpenuhi dan cost snapshot; estimasi laba sintetis, bukan laba bersih.

### Rancangan fisik Scope C — C-2, 23 Oktober 2026

**Status: ARTEFAK FISIK DITERIMA D-C06 dalam batas rancangan/statik, BELUM DITERAPKAN.** Instruksi pengguna “langsung kerjakan” menerima arah fisik yang dijelaskan di chat dan mengizinkan penyusunan kamus/DDL. Penerimaan artefak bukan bukti validasi server atau izin penerapan. Kontrak bisnis/logis tetap D-C03/D-C04.

Pada checkpoint rancangan 23 Oktober, DDL C mensyaratkan schema A dengan revisi pelanggan dan perluasan B-2, termasuk `unit_voucher`; B saat itu belum diterapkan dan C belum boleh diterapkan lebih dahulu. Penerapan B MySQL/PostgreSQL dan C MySQL/PostgreSQL kemudian lulus teknis dalam D-B37/D-B38 dan D-C14/D-C15. Artefak: [DDL MySQL](../scopes/scope-c-reseller/ddl/mysql.sql) dan [DDL PostgreSQL](../scopes/scope-c-reseller/ddl/postgresql.sql); file tidak membuat database/seed atau mengubah service.

#### Kamus fisik

UUID = CHAR(36)/UUID; MONEY = DECIMAL(19,4)/NUMERIC(19,4); TS = DATETIME(6) UTC/TIMESTAMPTZ(6); BOOL = TINYINT 0/1/BOOLEAN. PK `id` UUID setiap tabel. Waktu diisi writer secara eksplisit, bukan default. Saldo awal rekening nol; setiap dana berikutnya harus punya mutasi. Nilai uang operasional memakai rupiah bulat mengikuti generator A; tidak ada nominal contoh dijadikan seed. Harga reseller positif, sesuai pembayaran positif.

##### `reseller`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_pelanggan` | UUID | Tidak |
| `status_aktif` | BOOL | Tidak |
| `waktu_dibuat` | TS | Tidak |
| `waktu_diperbarui` | TS | Tidak |

##### `harga_reseller`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_produk_digital` | UUID | Tidak |
| `harga_jual` | MONEY | Tidak |
| `waktu_dibuat` | TS | Tidak |
| `waktu_diperbarui` | TS | Tidak |

##### `rekening_saldo`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_reseller` | UUID | Tidak |
| `kode_mata_uang` | CHAR(3) | Tidak |
| `jumlah_saldo` | MONEY | Tidak |
| `waktu_dibuat` | TS | Tidak |
| `waktu_diperbarui` | TS | Tidak |

##### `deposit_saldo`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_rekening_saldo` | UUID | Tidak |
| `jumlah_deposit` | MONEY | Tidak |
| `kunci_idempotensi` | UUID | Tidak |
| `waktu_dibuat` | TS | Tidak |

##### `percobaan_pembayaran_deposit`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_deposit_saldo` | UUID | Tidak |
| `nomor_percobaan` | INTEGER | Tidak |
| `id_metode_pembayaran` | UUID | Tidak |
| `jumlah_pembayaran` | MONEY | Tidak |
| `status_pembayaran` | VARCHAR(16) | Tidak |
| `kunci_idempotensi` | UUID | Tidak |
| `referensi_penyedia` | VARCHAR(128) | Ya |
| `kode_alasan_gagal` | VARCHAR(64) | Ya |
| `waktu_dibuat` | TS | Tidak |
| `waktu_hasil_diketahui` | TS | Ya |
| `waktu_diperbarui` | TS | Tidak |

##### `mutasi_saldo`

| Kolom | Tipe | Null |
|---|---|---|
| `id` | UUID | Tidak |
| `id_rekening_saldo` | UUID | Tidak |
| `jenis_mutasi` | VARCHAR(24) | Tidak |
| `jumlah_mutasi` | MONEY | Tidak |
| `kunci_idempotensi` | UUID | Tidak |
| `id_deposit_saldo` | UUID | Ya |
| `id_percobaan_pembayaran_deposit` | UUID | Ya |
| `id_pesanan` | UUID | Ya |
| `id_percobaan_pembayaran` | UUID | Ya |
| `id_mutasi_saldo_asal` | UUID | Ya |
| `id_rincian_pesanan` | UUID | Ya |
| `id_unit_voucher` | UUID | Ya |
| `waktu_dibuat` | TS | Tidak |

#### Integritas dan batas penegakan

- FK memastikan referensi ada; UNIQUE membatasi pelanggan/profil, produk/harga, reseller/rekening, deposit/kredit, pesanan/debit dan grain pengembalian. Kunci idempotensi selalu unik. Bentuk referensi mutasi ditentukan CHECK: deposit memiliki deposit+attempt; pembelian memiliki pesanan+attempt; pengembalian memiliki debit asal dan tepat satu rincian top-up atau unit voucher. UNIQUE nullable memberi banyak NULL pada kedua vendor, tetapi nilai referensi non-NULL tetap unik.
- `pesanan.id_reseller` nullable untuk kompatibilitas writer A/B. Harga transaksi tetap memakai `rincian_pesanan.harga_jual_satuan_saat_pesan`; tidak menambah snapshot kedua. Harga reseller tidak boleh fallback diam-diam jika konfigurasi produk belum ada.
- Writer wajib membuktikan pelanggan pesanan sama dengan pelanggan pemilik reseller; rekening dan mata uang cocok; reseller aktif untuk pembelian; promo tidak digunakan pada pesanan reseller. Menonaktifkan mitra tidak boleh menghalangi rekonsiliasi deposit/refund yang sudah terjadi.
- FK terpisah tidak membuktikan attempt milik deposit/pesanan yang dirujuk, status sukses, nominal cocok, atau seluruh referensi milik rekening/pesanan sama. Semua diperiksa dalam transaksi writer, lalu rekonsiliasi lintas tabel. Pengembalian top-up hanya memakai rincian top-up; voucher merujuk unit B1 dan menelusuri request ke rincian asal. Nominal refund top-up = snapshot harga x jumlah baris yang gagal seluruhnya; unit voucher = snapshot harga satuan. Partial success dalam satu rincian top-up belum didukung kontrak A; jangan refund seluruh baris bila hasil ambigu.
- Histori mutasi append-only melalui writer/privilege yang harus diverifikasi pada implementasi; DDL ini sendiri tidak melarang UPDATE/DELETE. Tidak menambah trigger atau role tanpa tahap penerapan. CHECK tidak menjamin jumlah seluruh refund <= debit; transaksi writer mengunci debit asal dan rekening sebelum pemeriksaan total.

#### Protokol transaksi dan callback

Semua operasi dana memakai urutan kunci yang konsisten: rekening dahulu, lalu deposit atau pesanan, lalu debit asal bila diperlukan. Tidak memanggil simulator/provider selama memegang lock database. Hasil provider diselesaikan lewat transaksi terpisah. Deadlock/lock-timeout harus rollback; pemulihan memakai identitas operasi sama dan membaca status commit sebelum mengulang. Tidak mengubah retry Airflow.

1. Deposit: kunci rekening dan deposit; cocokkan attempt/nominal/metode eksternal. Jika kredit sudah ada, kembalikan hasil tersimpan. Konfirmasi sukses, kredit mutasi dan saldo dalam satu commit. Jangan mulai attempt baru selagi attempt lama pending/unknown. Setelah deposit berhasil, attempt baru ditolak; callback duplikat tidak menambah saldo. Hasil ambigu tetap menunggu rekonsiliasi simulator, bukan dianggap gagal.
2. Pembelian: kunci rekening dan pesanan. Jika debit sudah ada, gunakan hasil sukses yang sama. Validasi pemilik, saldo dan total tanpa promo; jika kurang, catat attempt gagal tanpa debit. Jika cukup, debit dan mutasi serta attempt sukses commit bersama. Metode `saldo_reseller` memerlukan seed UUID saat tahap penerapan yang disetujui; DDL ini tidak menulis seed. Fulfillment dibaca dari pembayaran sukses setelah commit, sehingga restart dapat melanjutkan tanpa debit ulang.
3. Pengembalian: kunci rekening, pesanan dan debit asal; pastikan hasil gagal final tanpa produk, nominal snapshot serta total pengembalian. Insert satu mutasi pada grain yang tepat dan tambah saldo dalam satu commit. Kode sudah terbit tidak mendapat refund karena pengiriman gagal. Pending/unknown tidak memicu refund.

#### Transisi, pemulihan dan pemeriksaan

Expand struktur tambahan setelah B-2 diterapkan dan diverifikasi, tanpa backfill transaksi A/B menjadi reseller. Pastikan kolom nullable tidak merusak writer lama. Sebelum writer C diaktifkan, siapkan konfigurasi sintetis, metadata metode saldo, validasi transaksi, privilege dan pengujian kedua vendor melalui izin tahap masing-masing. CDC/ClickHouse/dbt tidak otomatis mencakup kolom/tabel baru; extension pipeline memerlukan tahap tersendiri dan tidak boleh mengubah KPI A/B diam-diam.

PostgreSQL membungkus DDL dalam transaksi; MySQL bisa implicit commit. Bila expand gagal, hentikan writer C dan inventaris metadata aktual; jangan rerun buta. Tidak menyediakan DROP otomatis. Jika dana sudah bergerak, pertahankan semua tabel/riwayat dan lakukan rekonsiliasi; menghentikan writer C tidak membatalkan mutasi yang telah commit. Backup dan pemulihan target lokal disiapkan pada tahap penerapan.

Dua SELECT rekonsiliasi runnable tersedia di akhir setiap DDL: saldo rekening versus histori, serta rekening/total pengembalian versus debit asal; hasil harus kosong. Ini hanya sebagian acceptance, bukan pengganti uji duplikat, crash, pending dan concurrency. Jangan menjalankan seluruh DDL untuk sekadar mengulang SELECT. Pemeriksaan statis saat penyusunan tidak membuktikan parsing server, constraint runtime atau transaksi bersamaan.

### Checkpoint C-3 — kebutuhan analitik

**Riwayat status analitik C saat D-C06, 26 Oktober:** penerimaan artefak C-2 membuka pembahasan KPI di chat. Kerangka terpadu A/B/C mengikuti D-B33/D-B34; kontrak C saat itu masih disusun. D-C07/D-C08 kemudian menerima kontrak metrik dan klasifikasi; C-6f mencatat implementasi E2E lokal sintetis. Deposit/saldo tetap terpisah dari penjualan, laba platform memakai harga reseller dan cost snapshot bagian terpenuhi, dan penjualan akhir reseller tidak diamati.

**Sinkronisasi 24 Oktober 2026:** acuan C-3 diperiksa terhadap D-B33/D-B34 dan D-A-M01. Permintaan, pembayaran, pemenuhan dan backlog mengikuti anchor/grain yang disepakati lintas scope; aliran dana reseller tetap terpisah dari penjualan. Tampilan terkini/histori dan monitoring CDC mengikuti D-A-M01, tanpa menganggap histori lintas entitas sebagai snapshot transaksi atomik. Cutoff/publikasi konsisten untuk rekonsiliasi saldo masih TERBUKA pada desain analytics B-4/C; belum dibuktikan oleh view monitoring A. Tidak ada persetujuan KPI rinci C atau perubahan schema/runtime dari pemeriksaan ini.

### Kontrak KPI C yang disepakati — D-C07, 26 Oktober 2026

Kerangka bersama mengikuti D-B33/D-B34. Jenis produk (top-up/voucher) dan kanal (langsung/reseller) merupakan dimensi berbeda pada transaksi sama; tidak menjumlahkan scope sebagai himpunan saling lepas. Identitas selalu menyertakan sistem sumber. MySQL/PostgreSQL tetap dipisahkan, kalender laporan WIB. Nilai contoh percakapan bukan seed atau hasil pengujian.

| Ukuran | Formula/grain/populasi | Anchor waktu |
|---|---|---|
| Penjualan reseller terpenuhi | Harga reseller snapshot x jumlah bagian sukses; grain rincian top-up atau unit voucher terkirim, deduplikasi keberhasilan. Pending/gagal/kode belum terkirim tidak masuk. Tidak ada promo pada pembelian reseller MVP. | Sukses pemenuhan/pengiriman pertama |
| Estimasi laba kotor | Nilai terpenuhi dikurangi cost snapshot bagian sama; bukan laba bersih atau keuntungan reseller di penjualan akhir. Cost tidak tersedia ditandai gap, tidak menjadi nol. | Sama dengan penjualan terpenuhi |
| Margin | Total laba / total nilai terpenuhi x 100%; denominator nol menghasilkan NULL; tidak merata-ratakan margin harian. Kelengkapan cost harus terlihat sebelum menyatakan margin keseluruhan. | Periode penjualan terpenuhi |
| Reseller bertransaksi | Distinct reseller dengan minimal satu debit pembelian berhasil dalam periode; deposit saja dikecualikan. Refund kemudian tidak menghapus fakta pernah membayar. Distinct dihitung ulang untuk setiap rentang. | Waktu pembukuan debit |
| Pesanan dibayar | Distinct pesanan dengan debit pembelian berhasil; retry tidak menggandakan. | Waktu pembukuan debit |
| Arus dana | Deposit berhasil, debit pembelian, dan pengembalian sebagai tiga jumlah terpisah dari mutasi dibukukan. Deposit bukan penjualan; refund bagian gagal tidak dikurangkan lagi dari penjualan terpenuhi. | Waktu pembukuan mutasi masing-masing |
| Saldo akhir | Seluruh mutasi masuk - seluruh mutasi keluar sejak rekening dibuat sampai batas akhir pengamatan. Tidak menjumlahkan posisi saldo harian. | Posisi akhir periode |
| Selisih rekonsiliasi | Saldo rekening tersimpan - saldo histori pada cakupan/cutoff yang konsisten; ekspektasi nol hanya setelah konsistensi dibuktikan. Bukan perbandingan saldo terkini terhadap histori periode yang dipotong. | Cutoff konsisten; mekanisme masih TERBUKA |

**Status saat checkpoint desain C-4, 26 Oktober 2026:** kontrak metrik/klasifikasi diterima D-C07/D-C08; implementasi runtime saat itu belum dilakukan. C-6f pada 29 Oktober kemudian membuktikan E2E lokal sintetis dan dua dashboard. Cutoff konsisten untuk rekonsiliasi saldo tetap terbuka; formula, grain, dan populasi metrik tidak berubah.

### Klasifikasi dan kelayakan publikasi — D-C08

- Backlog pemenuhan: bagian berbayar masih pending/unknown, termasuk kode voucher terbit belum terkirim; umur sejak pembayaran sukses.
- Menunggu pengembalian: gagal final tanpa produk, refund belum dibukukan; umur sejak kegagalan final diketahui.
- Pengembalian selesai: mutasi refund sudah dibukukan. Durasi antre pemenuhan dan antre refund dilaporkan terpisah, tidak dijumlahkan.
- Rekonsiliasi saldo hanya dinilai pada data dengan cakupan/cutoff konsisten yang terbukti. Jika belum terbukti, status belum dapat direkonsiliasi; jangan menyatakan selisih sebagai kesalahan dana. Hasil terakhir tervalidasi dapat ditampilkan bersama waktu validasinya. Identitas build dan waktu data terlihat.
- C-4 wajib menetapkan dan membuktikan mekanisme kelengkapan/publikasi bersama B-4; timestamp tidak cukup sebagai bukti. Tidak menganggap view histori lintas entitas A sebagai snapshot transaksi atomik. Tidak ada izin penghentian writer/service atau perubahan connector dari keputusan ini.

### Desain publikasi kontinu yang dipilih — D-C09

Operasi bisnis tetap berjalan. OLTP menjadi sumber saldo untuk otorisasi pembelian; warehouse menyajikan analitik dari build konsisten yang tervalidasi. Run berhenti hanya alat uji, bukan syarat rutin publikasi.

Debezium transaction metadata, deduplikasi dan frontier posisi sumber digunakan untuk membuktikan transaksi lengkap pada cakupan tabel yang ditetapkan. END harus dicocokkan dengan event, bukan dijadikan bukti tunggal. Tidak melewati transaksi sebelumnya yang belum lengkap. Sumber MySQL/PostgreSQL memiliki frontier masing-masing. Snapshot/data lama memerlukan baseline terverifikasi, bukan metadata retrospektif.

Model dan rekonsiliasi memakai input beku per build; hasil baru dibuka bersama setelah gate lulus, bukan kartu membaca campuran model dari build berbeda. Jika gagal, pertahankan hasil valid terakhir dengan waktu/status yang terlihat. Tanpa baseline valid, tampilkan belum dapat direkonsiliasi, bukan saldo valid nol.

**Status desain C-4 pada 26 Oktober 2026:** rincian capture/filter/event-count, bootstrap, frontier, manifest publikasi, event terlambat, kapasitas dan test masih harus ditetapkan dari source aktual serta diselaraskan dengan B-4. Pemeriksaan/implementasi lokal berikutnya dicatat pada C-6f; keputusan cutoff rekonsiliasi saldo dan kebijakan produksi tetap terbuka. Referensi keputusan ada pada D-C09 di log keputusan.

### Pemeriksaan kecukupan C-4 dan sinkronisasi ADR-006 — 26 Oktober 2026

**Riwayat C-6c: berjalan; status diperbarui 28 Oktober pada C-6d.** D-B35/ADR-006 menjadi acuan publikasi bersama: semua hasil rilis memakai `id_rilis`, Metabase memakai ID eksplisit sama pada setiap kartu, dan rilis lama tidak ditimpa. Release `c1d87cd9d0181976035f4ff9` kini dipublikasikan; satu dashboard analitik A/B/C ID 4 (15 kartu) lulus query dan rekonsiliasi untuk dua sumber, sementara monitoring tetap pada dashboard ID 3. Fixture B/C satu-kali kini melewati OLTP→CDC/Bronze→Silver/Gold→rilis→dashboard dan rerun idempotent. Ini membuktikan jalur E2E lokal untuk snapshot, bukan writer aplikasi durable/konkuren atau ketahanan produksi: crash recovery di setiap batas, latency khusus run, dan retensi jangka panjang belum tersedia. Lihat [checkpoint C-6d dan batas bukti](../technical/11-technical-stage-plan.md#c-6d--rilis-analitik-terpadu-dan-review-dashboard-28-oktober-2026).

**Pembaruan C-6f, 29 Oktober 2026:** release `3b970ab707f413bb7ef645d7` terbit setelah full-refresh 19 model/71 test dan preflight dua sumber; dashboard analitik 15 kartu serta monitoring tiga kartu diverifikasi via Metabase API untuk MySQL/PostgreSQL. Fixture sintetis B/C terbaru masuk snapshot; latency sampel CDC 2,4–10,5 detik. Ini menuntaskan jalur E2E portofolio lokal dalam batas sintetis; bukan SLA/production-ready. Forced power-loss, retensi jangka panjang, inspeksi visual release terbaru dan penerimaan bisnis tetap terbuka. Cutoff konsisten untuk saldo C tetap memerlukan keputusan/pembuktian tersendiri; tidak ada KPI yang diubah. Bukti teknis pada [C-6f](../technical/11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-abc-29-oktober-2026).

**Keputusan retensi lokal, 29 Oktober 2026:** Kafka menggunakan default 168 jam/7 hari dan batas byte tak terbatas (`-1`), diekspos sebagai override environment pada Compose. Bronze tidak memakai TTL agar rekonsiliasi/publish tetap mempunyai histori. Ini konfigurasi demo lokal; replay window, kapasitas/arsip dan retensi untuk deployment produksi tetap harus diputuskan tersendiri.

Pemeriksaan source: Silver A saat ini memilih versi terbaru dari offset per topik/partisi tanpa batas input rilis. POC satu partisi per topik tidak memberikan urutan transaksi lintas topik. Karena itu rilis konsisten membutuhkan perluasan model dan ingestion pada tahap tersendiri, bukan sekadar filter tanggal dashboard.

| Kebutuhan C | Bukti sumber | Hasil pemeriksaan desain |
|---|---|---|
| Kanal reseller historis | `pesanan.id_reseller` pada DDL C | Relasi pesanan tetap, tidak menebak dari keanggotaan pelanggan terkini. |
| Nilai dan cost transaksi | Snapshot pada `rincian_pesanan` | Mendukung nominal; klasifikasi jenis produk baru perlu perluasan D-B35. |
| Top-up terpenuhi | Request dan attempt A dengan status/waktu selesai | Mendukung sukses pertama pada rincian; tidak mengarang keberhasilan parsial baris. |
| Voucher terpenuhi | Unit, kode dan attempt pengiriman B1 | Mendukung sukses pengiriman per unit; kode terbit bukan bukti terkirim. |
| Deposit/debit/refund | Referensi dan waktu pembukuan `mutasi_saldo` | Mendukung arus dana dan penelusuran asal debit; filter rilis tetap diperlukan. |
| Saldo pada batas konsisten | Rekening dan histori mutasi C | Membutuhkan baseline dan transaksi lengkap yang sama; saldo sekarang tidak dibandingkan dengan histori cutoff lama. |
| Gagal final dan umur menunggu refund | Revisi DDL C D-C10 menambah `waktu_gagal_final` pada request top-up/unit voucher | Status pada checkpoint desain sebelum penerapan: representasi minimum tersedia sebagai artefak; writer/CDC belum diterapkan. Implementasi dan uji lokal berikutnya tercatat pada D-C14–C-6f. Attempt failed saja tetap bukan bukti penutupan. |

Tidak ada model/connector/DDL yang dijalankan atau diubah dari pemeriksaan ini. C-4 belum lulus karena gap terminalisasi dan rincian bootstrap/frontier/publikasi belum dibuktikan.

### Revisi minimum pemenuhan dan batas penyelesaian — D-C10

**27 Oktober 2026: artefak DDL C direvisi, BELUM DITERAPKAN.** Gunakan dua kolom tambahan, bukan tabel/mesin status baru:

| Tabel | Kolom | MySQL / PostgreSQL | Null | Aturan |
|---|---|---|---|---|
| `permintaan_pemenuhan` | `waktu_gagal_final` | DATETIME(6) UTC / TIMESTAMPTZ(6) | Ya | Jika terisi >= waktu_diminta. |
| `unit_voucher` | `waktu_gagal_final` | DATETIME(6) UTC / TIMESTAMPTZ(6) | Ya | Jika terisi >= waktu_dibuat. |

NULL historis tidak berarti sukses atau gagal final. Writer wajib menutup secara atomik setelah memeriksa tidak ada produk/sukses/attempt pending/unknown; seluruh jalur attempt/penerbitan/refund harus memeriksa lock dan bukti penutupan sama. Penutupan tidak dibatalkan oleh callback duplikat dan tidak mengizinkan attempt baru. Kode sudah terbit tetap dikirim ulang, tidak ditutup sebagai gagal tanpa produk. Refund hanya setelah waktu penutupan dan sesuai bagian gagal, tepat satu kali.

Kolom berada pada DDL perluasan C yang mensyaratkan B-2, agar file setup A/B tidak diubah sepihak. Tiga query runnable di akhir DDL memeriksa konflik request, kode/attempt unit dan refund sebelum/tanpa penutupan. Query read-only adalah pemeriksaan, bukan pengganti enforcement writer. Perubahan ini menutup gap representasi artefak, bukan gap implementasi/data aktual.

Prioritas portofolio mengikuti D-C10: satu alur end-to-end yang dapat dibuktikan, reuse service/helper/model, tanpa perluasan yang tidak dibutuhkan. C-4 belum lulus runtime; stop condition akhir adalah deposit/pembelian/refund dan angka dashboard benar dengan bukti duplikat/restart yang relevan. Retensi/resource dan konfigurasi tetap memerlukan checkpoint; tidak ada klaim selesai total dari perubahan artefak ini.

### Implementasi minimum offline C — D-C11

**Status pada checkpoint C-5a, 27 Oktober 2026: persiapan offline LULUS TEKNIS; database/CDC/dashboard C saat itu belum diterapkan.** Simulator C memakai helper dan lifecycle B untuk identitas, validasi uang/waktu, pesanan, attempt, unit/kode/pengiriman dan SQL review. Tambahan khusus C hanya register rekening, harga reseller eksplisit, deposit/kredit, debit, top-up, penutupan gagal dan refund. Tidak mengubah file simulator A/B. Status penerapan runtime berikutnya tercatat pada D-C14–C-6f.

Pemeriksaan runnable:

```powershell
python -B -m unittest discover -s scripts -p test_generate_scope_c.py
python -B -m unittest discover -s scripts -p 'test_generate_scope_*.py'
python -B scripts/generate_scope_c.py --source both --run-id check-c --start-at 2026-10-27T10:00:00+07:00 --deposit 100000 --topup-price 9000 --voucher-price 48000 --dry-run
```

Nominal command adalah fixture pemeriksaan, bukan keputusan konfigurasi produksi/generator live. Hasil tiap sumber: satu deposit 100000, debit pesanan 57000, refund voucher gagal 48000, saldo akhir 91000; tepat tiga mutasi walau operasi dipanggil berulang. Top-up selesai dan voucher gagal tidak menyebabkan refund seluruh order. SQL opsional `--sql` dicetak ke stdout untuk review dan tidak dieksekusi. Prasyarat DDL A/B/C harus diterapkan lewat gate terpisah sebelum SQL dapat dipertimbangkan untuk database target bersih; jangan rerun buta atau menggabungkan fixture beberapa run dengan kode katalog unik yang sama.

21 tes C mencakup input invalid tanpa mutasi parsial, deposit pending/unknown dan duplikat, perubahan identitas/nominal ditolak, saldo kurang dan retry, pembelian competing dalam satu proses, refund hanya setelah gagal final, callback terminal tidak membuka ulang, partial unit voucher, kode terbit dengan pengiriman gagal tanpa refund, rekonsiliasi per rekening, pemisahan sumber/determinisme, kecocokan kolom DDL dan CLI tanpa akses jaringan/proses. Total 74 tes A/B/C lulus. Peringatan ResourceWarning koneksi SQLite pada regresi yang sudah ada bukan bukti DB vendor diuji.

Batas yang disengaja: state in-memory dan satu lock proses; tidak menyediakan durable restart atau transaksi database. SQL lifecycle dihasilkan berurutan, bukan live streaming. Helper B privat dipakai ulang secara lokal dan dilindungi regresi; perubahan interface B perlu menjalankan tes C. Belum ada klaim freshness, CDC, dbt atau dashboard C. Stop condition offline tercapai; penerapan vendor dan integrasi tetap membutuhkan prasyarat C-4 serta verifikasi target/resource.

### Checkpoint Scope C — D-C12, 27 Oktober 2026

Sinkronisasi simulator B/C memperbaiki benturan kode unik produk fixture tanpa perubahan kontrak bisnis/KPI. Pemeriksaan lulus 75 tes A/B/C. Runtime MySQL terkonfirmasi memiliki schema A/B (19 tabel), belum C; PostgreSQL/CDC/dashboard masih mengikuti gate masing-masing. Penerapan C terhalang izin eksplisit backup penuh lokal dan migrasi MySQL yang ditolak review persetujuan otomatis. Belum ada backup C atau perubahan schema/data C; MySQL kembali dihentikan. Rincian pada rencana teknis dan log D-C12.

### Checkpoint C D-C13 — percobaan MySQL, 27 Oktober

Backup MySQL sukses (200.086 byte; SHA-256 `a24f3e27fa91787060992d0289d373034a4227f857d827a2710d6e5a105c97a9`). Percobaan DDL C gagal pada FK UUID/collation; schema C belum berhasil dibuat. Artefak DDL kini mengikuti `ascii/ascii_bin` A/B dan 76 tes lulus. Pengulangan dan pemeriksaan server tertahan karena batas penggunaan automatic approval review; jangan menganggap schema terpasang. Detail serta urutan recovery ada pada rencana teknis D-C13.

### Checkpoint D-C14 — MySQL C lulus teknis, 27 Oktober 2026

DDL Scope C berhasil pada MySQL 8.4.11 setelah collation UUID diselaraskan dengan A/B. 25 tabel dan 42 constraint bernama terverifikasi; tiga kolom tambahan nullable sesuai kontrak. Fixture B+C lulus dan di-rollback; saldo/ledger 91.000, tiga mutasi, empat unit gabungan, audit kosong. Fingerprint 19 tabel awal tidak berubah. Backup terverifikasi tersedia pada `.secrets/scope-c-mysql-2026-10-27.sql`; service dihentikan normal. Tahap ini belum membuktikan writer durable, concurrency, PostgreSQL C, CDC, analytics/dashboard atau E2E. Lanjut PostgreSQL sebagai tahap penerapan tersendiri.

### Checkpoint D-C15 — penerapan PostgreSQL C, 27 Oktober 2026

DDL C berhasil pada PostgreSQL 18.6: enam tabel baru dan tiga kolom tambahan nullable; 41 constraint C terverifikasi. Fixture B+C bersama di-rollback dan audit kosong. Data A tetap 27 pelanggan, 87 pesanan dan 112 rincian; tidak ada order fixture atau ledger C tertinggal. Backup custom tersedia di `.secrets/scope-c-postgres-2026-10-27.dump` (109.890 byte; SHA-256 `42b26c593a181c6dd22d10867c94aa6533f5dd028a653aaad6f24ac017202927`). PostgreSQL sudah aktif sebelumnya dan dibiarkan aktif. Database C diterapkan pada MySQL dan PostgreSQL. Writer durable, CDC, analytics/dashboard dan E2E belum selesai.

### Checkpoint D-C16 — CDC A/B/C, 27 Oktober

**Bukti:** Dua connector CDC mencakup 25 tabel per sumber dan metadata transaksi Debezium aktif. PostgreSQL publication/hak baca selaras; akses MySQL mencakup schema. Transaksi sintetis B+C terbukti pada kedua sumber, termasuk metadata row/transaction; fixture dihapus dan 13 tabel domain B/C kembali kosong. Dua topic transaction dan 50 topic tabel ada. Seluruh 76 tes offline saat itu lulus. Baseline historis metadata tidak retroaktif dan perlu rekonsiliasi sebelum Release-0; ClickHouse/dbt/Metabase B/C belum selesai pada checkpoint tersebut. Detail ada pada rencana teknis.

## 18. Dashboard analitik Game Commerce — B-7

**Status:** DISETUJUI pengguna pada 16 November 2026; cakupan pertanyaan dilengkapi atas instruksi pengguna pada 17 November 2026. Dashboard mempertahankan empat tab dan urutannya. Komponen visual di dalam tab dilengkapi untuk menjawab kebutuhan analitik portofolio yang sebelumnya belum tercakup; tidak ada tab atau metrik di luar kebutuhan bisnis yang ditambahkan. Detail grid, jenis visual, filter, dan interaksi berada di [standar dashboard dan rancangan bisnis](../technical/23-dashboard-design-and-visualization.md#7-cetak-biru-revisi-dashboard-game-commerce-analytics-4-tab-metabase); dokumen tersebut harus mengikuti kebutuhan bisnis dalam PRD ini.

### Tujuan dan alur keputusan

Dashboard membantu pemilik bisnis, tim komersial, dan tim operasional membaca kinerja transaksi digital dari ringkasan ke area yang perlu ditindaklanjuti. Empat tab membagi pembacaan menurut keputusan bisnis dan grain data. Pemisahan ini mencegah nilai item, pesanan, percobaan pembayaran, cohort, dan status snapshot dicampur ke dalam satu ringkasan yang sulit ditafsirkan.

Alur antartab bergerak dari **hasil keseluruhan → pendorong produk → tahap transaksi yang perlu diperiksa → penggunaan promo**. Pengguna dapat mulai dari besaran penjualan dan antrean, memeriksa produk/denominasi yang menyusun hasil, melihat apakah masalah berada pada pembayaran atau pemenuhan, lalu membaca diskon serta estimasi margin promo. Setiap tab tetap dapat digunakan sendiri, dengan filter dan batas cakupan yang terlihat.

### Alasan pembagian empat tab

| Tab | Pertanyaan dan keputusan bisnis | Alasan dipisahkan |
|---|---|---|
| **Ringkasan Bisnis** | Berapa nilai dan jumlah pesanan yang sudah dibayar, bagaimana trennya, bagaimana tingkat sukses pembayaran/pemenuhan, bagaimana pembelian ulang pelanggan, dan pesanan mana yang masih perlu diperiksa? | Memberi orientasi kinerja sebelum pengguna masuk ke rincian. Tren harian memakai satuan terpisah. Cohort pembelian ulang memberi konteks retensi 30 hari hanya saat cukup matang; antrean dan tabel produk memberi jalan dari sinyal ringkas ke item operasional. |
| **Analisis Produk** | Produk atau denominasi mana yang menyumbang unit, nilai, dan estimasi laba kotor; produk apa yang terlaris menurut unit; bagaimana margin antarproduk; serta produk mana yang layak ditelusuri? | Keputusan produk memakai grain item/produk dan biaya snapshot. Ranking unit terjual dipisahkan dari peringkat nilai karena menjawab pertanyaan berbeda; nilai, biaya, laba, margin, kelengkapan biaya, dan detail denominasi tetap terlihat pada konteks produk. |
| **Pembayaran & Pemenuhan** | Pada tahap mana transaksi berhenti, bagaimana attempt, retry, dan alasan gagal bekerja per metode, berapa lama pemenuhan yang berhasil, dan pesanan dibayar apa yang belum selesai dipenuhi? | Pembayaran dihitung pada grain percobaan dan pasangan order-metode untuk retry; funnel memakai cohort order; durasi pemenuhan memakai permintaan sukses; antrean memakai order eligible serta status saat snapshot. Penyebut dan tanggal berbeda dijelaskan dekat visual. |
| **Analisis Promo** | Berapa pesanan memakai promo, berapa diskonnya, berapa nilai setelah diskon dan estimasi laba kotor, serta bagaimana kelompok promo dibanding nonpromo secara deskriptif? | Promo memiliki atribusi diskon dan kelompok pembanding tersendiri. Halaman khusus mencegah pembacaan diskon sebagai biaya produk, menghindari hitung ganda saat promo dipilih, dan menjaga perbandingan deskriptif agar tidak ditafsirkan sebagai bukti sebab-akibat atau ROI. |

Alasan di atas menjelaskan susunan dan batas baca, bukan KPI tambahan. Pertanyaan, metrik, formula, grain, tanggal acuan, populasi, pengecualian, filter, serta kondisi data tetap mengikuti kontrak yang disetujui di bagian KPI dan rancangan bisnis dashboard. Angka pada Figma adalah ilustrasi; dashboard menghitung hasil dari data sumber dan tidak memakai angka mockup sebagai nilai produksi.

### Kontrak metrik dashboard B-7

#### Ringkasan Bisnis

- **Nilai pesanan dibayar:** jumlah nilai item setelah diskon dari order dengan pembayaran sukses. Diskon dihitung satu kali; pajak dan biaya layanan tidak masuk; nilai bersifat pre-refund. Periode memakai `paid_at`.
- **Pesanan dibayar:** jumlah `order_id` unik yang memiliki pembayaran sukses, memakai `paid_at`. Item dan retry tidak menggandakan order.
- **AOV:** nilai pesanan dibayar dibagi jumlah order dibayar unik dengan filter dan periode yang sama. Jika produk/denominasi dipilih, label menjadi rata-rata nilai produk terpilih per order, dengan penyebut order unik yang memuat item terpilih.
- **Keberhasilan pembayaran:** percobaan valid yang sukses dibagi seluruh percobaan valid. Periode memakai waktu attempt dibuat; attempt pending tetap dalam penyebut dan status diamati sampai pembaruan data.
- **Keberhasilan pemenuhan:** order dibayar eligible yang seluruh item eligible-nya selesai dibagi seluruh order dibayar eligible, berdasarkan cohort `paid_at`. Order eligible memiliki minimal satu item `topup` atau `voucher`; top-up selesai jika pemenuhannya sukses, voucher selesai jika semua unit terkirim. Metrik ini bukan SLA.
- **Tren harian:** nilai setelah diskon dan jumlah order unik, masing-masing memakai `paid_at`, filter dan rentang tanggal yang sama, serta sumbu/satuan terpisah.
- **Antrean:** jumlah order unik dibayar, eligible, belum selesai pada snapshot. Waktu tunggu adalah waktu snapshot dikurangi `paid_at`; 30 menit adalah penanda pemeriksaan, bukan target layanan. Tampilkan waktu snapshot. B-7 tidak menyertakan KPI atau kartu status penutupan pascapembayaran.
- **Tabel kinerja produk:** nilai item setelah diskon, order unik yang memuat produk, biaya snapshot, estimasi laba kotor, margin, dan cakupan biaya. Baris total menggunakan seluruh hasil filter; total order dihitung unik dan margin agregat adalah total estimasi laba dibagi total nilai setelah diskon. Biaya NULL tidak dianggap nol.
- **Pembelian ulang 30 hari:** bentuk cohort dari bulan pembayaran sukses pertama tiap pelanggan terdaftar. Pelanggan repeat adalah pelanggan dengan order lain yang dibayar dalam 30 hari sejak pembayaran pertama; satu pelanggan dihitung sekali. Checkout tamu tanpa `id_pelanggan` tidak masuk populasi. Tingkat repeat hanya ditampilkan pada cohort matang; cohort belum matang menampilkan jumlah pelanggan dan status kematangan tanpa angka tingkat repeat.

#### Analisis Produk

- Nilai produk menggunakan jumlah nilai item setelah diskon. Estimasi laba kotor adalah nilai setelah diskon dikurangi biaya snapshot; margin agregat adalah total laba dibagi total nilai setelah diskon.
- Pesanan produk dihitung sebagai order unik yang memuat item terpilih; jumlah per produk dapat tumpang tindih antarproduk.
- Ambang 10% adalah ilustrasi untuk daftar produk yang perlu diperiksa, bukan label sehat/buruk atau SLA. Produk tanpa biaya lengkap tidak diklasifikasikan sebagai margin rendah; laba negatif ditandai bila terjadi.
- Detail disusun menurut produk dan denominasi. Penelusuran lebih lanjut tidak boleh mengubah grain atau menggandakan nilai/order.
- **Unit terjual:** jumlah `jumlah` pada item order yang memiliki pembayaran sukses, berdasarkan `paid_at`. Ranking terlaris diurutkan menurut total unit terjual; jumlah order unik dapat tumpang tindih antarproduk dan tidak menggantikan ranking unit.

#### Pembayaran & Pemenuhan

- Pembayaran sukses/gagal dihitung pada grain percobaan, bukan order. Jumlah gagal adalah percobaan berstatus gagal; persentase gagal adalah percobaan gagal dibagi seluruh percobaan valid. Pending bukan gagal; kedaluwarsa dan dibatalkan tetap dibedakan menurut status sumber.
- Retry dihitung per pasangan order-metode: order retry adalah order dengan sedikitnya dua attempt pada metode tersebut; rasio retry adalah order retry dibagi seluruh order yang mencoba metode itu. Kode alasan hanya diringkas dari attempt berstatus gagal; alasan kosong/null ditampilkan sebagai belum tercatat, bukan alasan rekaan.
- Durasi pemenuhan sukses memakai waktu dari permintaan pemenuhan sampai waktu sukses pertama. Tampilkan rata-rata dan median hanya untuk permintaan yang berhasil; antrean yang masih terbuka tetap memakai waktu tunggu hingga snapshot dan tidak dicampur dengan durasi selesai.
- Funnel memakai cohort order yang sama menurut `created_at`: dibuat, dibayar, dipenuhi. Persentase utama setiap tahap memakai order dibuat sebagai penyebut; tampilkan pula fulfilled terhadap paid dengan penyebut tertulis. Cohort terbaru memiliki waktu observasi lebih singkat dan cutoff pengamatan harus tampak.
- Pembayaran per metode menunjukkan tingkat sukses beserta jumlah attempt total/sukses/gagal/pending/unknown secara terpisah. Periode memakai waktu attempt dibuat. Visual ini tidak menyatakan biaya metode, settlement, atau penyebab teknis.
- Ringkasan antrean per game menghitung order unik; daftar rinci memakai grain item antrean dan urutan waktu tunggu terlama. Filter periode membatasi `paid_at`, sedangkan status adalah keadaan snapshot. Filter lokal antrean tidak mengubah penyebut KPI atau funnel.

#### Analisis Promo

- Pesanan promo menghitung order dibayar unik dengan promo teridentifikasi. Total diskon adalah diskon yang dialokasikan ke item, satu kali. Nilai promo setelah diskon menjumlahkan nilai item setelah diskon pada cakupan promo.
- Estimasi laba kotor promo adalah nilai setelah diskon dikurangi biaya snapshot produk; margin adalah total estimasi laba dibagi total nilai setelah diskon. Biaya yang tidak lengkap tidak dihitung sebagai nol.
- Tabel promo/nonpromo membandingkan Dengan Promo, Tanpa Promo, dan Status Promo Tidak Diketahui jika ada. Tabel ini mengikuti periode/game/denominasi dan mengabaikan filter kode promo supaya pembanding tetap tampak.
- Rincian promo menampilkan diskon, penjualan, estimasi laba/margin, penanggung diskon, dan status kelengkapan. Penanggung yang tidak tercatat ditampilkan “Belum diketahui”. Perbedaan kelompok adalah deskriptif, bukan bukti kontribusi tambahan, sebab-akibat, atau ROI.

#### Tanggal, sumber, dan filter

- Penjualan, AOV, produk, biaya/laba, dan promo memakai `paid_at`; pembayaran memakai waktu attempt dibuat; funnel memakai `created_at`; antrean memakai `paid_at` untuk kohort dengan status pada snapshot.
- Kalender laporan memakai WIB (`Asia/Jakarta`). Pilih satu sumber (`mysql` atau `postgresql`) dalam satu waktu; keduanya transaksi sintetis independen dan tidak dijumlahkan sebagai total bisnis.
- Filter game/produk/denominasi hanya berlaku pada visual yang memiliki dimensi item. Filter metode mengikuti grain attempt atau atribusi pembayaran order sesuai visual. Filter kode promo tidak membatasi tabel promo/nonpromo. Cakupan filter yang tidak berlaku harus dijelaskan dekat visual.
- Periode pembanding harus eksplisit dan sebanding. Perubahan nilai memakai persentase perubahan; perubahan rasio memakai poin persentase. Pembanding nol/tidak tersedia tidak ditampilkan sebagai angka perubahan biasa.

**Batas refund B-7:** dashboard ini tidak memiliki KPI, kartu, atau model serving refund. Istilah pre-refund hanya menjelaskan batas nilai penjualan/pemenuhan yang tersedia dan bukan permintaan membuat metrik refund. Model Scope C yang mendukung ledger/dashboard reseller tetap berada di scope tersebut dan tidak menjadi dependensi B-7.

### Cakupan pertanyaan bisnis pada empat tab

| Kebutuhan analitik portofolio (§8) | Tab yang menjawab | Batas baca |
|---|---|---|
| Nilai/jumlah pesanan dibayar, AOV, tren, game/produk/periode | Ringkasan Bisnis; Analisis Produk | Nilai order dan nilai item mengikuti filter serta tanggal `paid_at`; order unik tidak dijumlahkan dari baris item. |
| Keberhasilan pembayaran dan kegagalan attempt | Ringkasan Bisnis; Pembayaran & Pemenuhan | Attempt bukan order. Pending tetap pada penyebut tingkat sukses; pending, gagal, kedaluwarsa, dan dibatalkan tidak boleh disatukan sebagai “gagal” jika status sumber membedakannya. |
| Keberhasilan fulfillment dan pesanan belum selesai | Ringkasan Bisnis; Pembayaran & Pemenuhan | Tingkat pemenuhan memakai order dibayar eligible yang seluruh item eligible-nya selesai. Antrean mengukur status pada waktu snapshot; waktu tunggu antrean bukan SLA atau durasi penyelesaian order yang telah selesai. |
| Produk, denominasi, nilai penjualan dan estimasi profitabilitas | Ringkasan Bisnis; Analisis Produk | Estimasi laba kotor = nilai item setelah diskon − biaya snapshot. Margin agregat dihitung dari total laba ÷ total nilai, dan biaya NULL tidak dianggap nol. |
| Pemakaian promo, diskon, nilai setelah diskon, estimasi laba/margin promo | Analisis Promo | Kelompok promo/nonpromo dibandingkan secara deskriptif. Penanggung diskon yang belum diketahui tidak diisi dengan nilai rekaan; dashboard tidak menyimpulkan ROI atau tambahan penjualan. |

Kebutuhan portofolio yang sebelumnya belum terwakili kini ditautkan ke tab yang sesuai tanpa mengubah empat tab: unit terjual/ranking unit berada pada Analisis Produk; retry serta kode alasan menurut metode dan durasi pemenuhan sukses berada pada Pembayaran & Pemenuhan; pembelian ulang 30 hari berada pada Ringkasan Bisnis. Ranking unit berbeda dari ranking nilai dan keduanya ditampilkan sebagai ukuran terpisah. Metrik refund tetap tidak masuk dashboard B-7.

### Sumber kebenaran dan penerimaan dashboard

- PRD ini menentukan pertanyaan bisnis, KPI yang disetujui, formula/populasi, batas, dan status cakupan. Dokumen dashboard teknis menjabarkan penyajian dan implementasinya; jika berbeda makna, PRD berlaku sampai pengguna menyetujui perubahan.
- Dashboard menampilkan empat tab dalam urutan di atas dan komponen yang ditetapkan pada kontrak bisnis terbaru ini. Nilai, rasio, penyebut, grain, periode, dan populasi cocok dengan kontrak masing-masing, termasuk kondisi cohort belum matang, filter, serta status snapshot antrean.
- Sumber `mysql` dan `postgresql` dipilih satu per satu dan tidak dijumlahkan sebagai total bisnis kanonis. Data lokal tetap dilabeli sintetis.
- Visual, tabel pendukung, kondisi NULL/kosong, filter tanpa hasil, filter yang tidak berlaku untuk suatu grain, serta periode/snapshot diperiksa pada dashboard Metabase aktual. Konfigurasi kartu saja belum membuktikan acceptance.
- Perubahan kebutuhan atau metrik dibahas di chat lebih dahulu dan dicatat di PRD setelah disepakati. Tidak membuat folder baru tanpa persetujuan eksplisit pengguna.
