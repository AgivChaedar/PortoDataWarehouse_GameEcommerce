# Riset Domain Publik VocaGame untuk Desain Portofolio

**Ditinjau:** 4 Oktober 2026  
**Status:** SELESAI untuk riset publik dan pembanding transaksi/tagihan awal; bukan konfirmasi schema VocaGame dan dapat diperbarui bila ada sumber baru.  
**Tujuan:** memberi dasar yang dapat dilacak untuk discovery domain, calon OLTP ERD, KPI, dan rancangan analytics.  
**Batas penting:** ini bukan akses ke database/API privat VocaGame dan bukan rekonstruksi schema internal.

## Ringkasan temuan

Materi publik yang ditinjau menggambarkan beberapa alur e-commerce digital yang berbeda:

1. **Top-up langsung ke akun game:** pilih game dan denominasi/produk, isi pengenal akun game yang dibutuhkan, pilih metode pembayaran, bayar, lalu kredit/top-up diproses ke akun. Contoh publik Valorant menggunakan Riot ID/tagline; contoh PUBG Mobile meminta Player ID dan Server ID. Ini menunjukkan input pemenuhan dapat bervariasi menurut layanan, bukan satu kolom account identifier universal.
2. **Voucher/kode redeem:** pilih produk dan denominasi, berikan alamat_email untuk pengiriman, bayar, terima kode, lalu redeem pada layanan/game pihak ketiga. Ini berbeda dari top-up langsung karena hasil yang dikirim adalah kode/credential produk, bukan selalu kredit langsung ke akun.
3. **Riwayat order:** VocaGame menyediakan halaman Riwayat Pesanan untuk melihat transaksi terdahulu dan status pembelian. Halaman publik tidak mengungkap semua nilai status atau struktur penyimpanannya.
4. **Reseller/VocaBisnis dan panel:** materi publik menyebut membership reseller, pengelolaan produk/order/user, laporan transaksi, integrasi pembayaran, serta platform mitra membeli/deposit kredit untuk menjual top-up lagi. Ini mengindikasikan adanya alur mitra dan saldo/kredit yang terpisah dari checkout pelanggan biasa.

Sumber publik menunjukkan perilaku produk dan beberapa kemampuan panel; tidak menunjukkan tabel, foreign key, transaksi database, service boundary, kebijakan internal, atau event schema VocaGame.

## Fakta publik vs inferensi desain

| Topik | Fakta yang terlihat pada sumber publik | Inferensi yang boleh dipakai untuk rancangan portofolio | Belum diketahui; perlu keputusan pengguna |
|---|---|---|---|
| Katalog top-up | Produk mencakup banyak game/layanan dan pilihan nilai/denominasi. | Model konseptual perlu membedakan layanan/game dari pilihan produk yang dijual. | Nama entitas, hierarki katalog, aturan harga, stok/availability, dan apakah ada multi-item cart. |
| Target akun | Ada produk yang meminta Riot ID/tagline, Player ID/Server ID, atau informasi akun berbeda. | Target pemenuhan perlu mendukung atribut yang bergantung pada produk/layanan dan harus dibatasi/minim data. | Bentuk atribut resmi, validasi per game, penyimpanan, retensi, dan masking. |
| Pembayaran | Halaman produk menyebut metode pembayaran seperti transfer, e-wallet, QRIS, dan convenience store. | Order dapat memiliki payment attempt/transaction terpisah sehingga gagal dan retry tidak menimpa riwayat. Pola umum e-commerce juga memisahkan order dan payment transaction. | Gateway aktual untuk proyek, transisi status, expiry, callback/idempotency, partial/refund, dan aturan akuntansi. |
| Pemenuhan top-up | Produk tertentu dinyatakan dikreditkan langsung ke akun setelah pembayaran berhasil. | Order item dapat menghasilkan satu atau lebih fulfillment attempt dengan status/waktu sendiri. | Apakah supplier/provider terlihat sebagai pihak terpisah, retry pemenuhan, reversal, kompensasi, dan failure codes. |
| Voucher | Beberapa halaman menunjukkan kode dikirim ke alamat_email dan diredeem di pihak ketiga; halaman lain menggunakan istilah voucher untuk kredit yang masuk ke akun. | Scope voucher harus membedakan setidaknya dua pola pemenuhan: kode redeem dan kredit/top-up langsung, jika keduanya memang termasuk tujuan proyek. | Varian mana yang masuk Scope B; lifecycle kode, inventory, expiry, reservasi, dan pengiriman. |
| Reseller | Panel publik menyebut reseller membership, pengelolaan produk/order, reporting, dan VocaBisnis berupa pembelian/deposit kredit oleh mitra. | Scope reseller kemungkinan memerlukan entitas partner/account serta ledger deposit/kredit dan transaksi penjualan mitra. Ledger adalah kandidat desain, bukan fakta schema VocaGame. | Definisi saldo/kredit, deposit, settlement, harga khusus, komisi/margin, batas kredit, refund, dan pihak yang memiliki order. |
| Customer identity | Sebagian halaman memungkinkan transaksi tanpa registrasi dan meminta kontak alamat_email untuk bukti/kiriman. | Order dapat perlu membedakan akun customer terdaftar dari identitas checkout/contact untuk transaksi guest. | Apakah portofolio perlu akun customer, guest checkout, riwayat lintas akun, customer ID sintetis, dan kebijakan data pribadi. |

## Model konseptual kandidat untuk portofolio

Ini adalah **daftar konsep untuk dibahas pada tahap domain/ERD**, bukan schema yang sudah dipilih atau disetujui:

### Core top-up/voucher

- Katalog layanan/game dan pilihan produk/denominasi.
- Order sebagai transaksi checkout yang selalu tercatat dan banyak order item; portofolio memilih multi-item lintas produk digital. Ini keputusan desain portofolio, bukan bukti bahwa cart VocaGame tersedia.
- Payment attempt/transaction yang terkait ke order, sehingga kegagalan dan retry tetap dapat dibedakan. Invoice formal dipisahkan hanya jika memiliki lifecycle tagihan sendiri.
- Data target pemenuhan (misalnya ID game) dan kontak pengiriman, dipisah sesuai jenis produk dan minimisasi data.
- Fulfillment/delivery attempt yang menyimpan status serta waktu proses. Jalur langsung ke akun dan jalur kode voucher dapat memiliki kebutuhan payload/penyimpanan yang berbeda.
- Identitas sumber dan ID transaksi harus tetap unik antara generator MySQL dan generator PostgreSQL.

### Tambahan reseller

- Partner/reseller dan keanggotaan/akun operasional.
- Order penjualan reseller yang berhubungan dengan konsep katalog, pembayaran/pemakaian kredit, dan fulfillment yang konsisten dengan core.
- Ledger untuk deposit/kredit hanya jika pengguna menyetujui aturan saldo dan transaksi yang mendasarinya; jangan simpan hanya saldo yang ditimpa tanpa sejarah jika rekonsiliasi/riwayat merupakan kebutuhan.

Kardinalitas, atribut, foreign key, status, batasan unik, tipe target akun, harga saat transaksi, hubungan customer-order, dan pilihan bentuk ledger belum ditentukan. Semua akan ditetapkan setelah alur bisnis scope disepakati dan dipresentasikan dalam ERD untuk ditinjau.

## Catatan arsitektur analytics

Riset kecocokan Medallion, asumsi batas OSS/Cloud, dan template catalog analytics ditempatkan terpisah di [Kandidat Desain Analytics ClickHouse](../technical/10-candidate-clickhouse-analytics-design.md) agar dokumen riset domain ini tetap berfokus pada fakta bisnis dan studi kasus pembanding.

## Urutan rancangan yang disarankan

1. Pastikan alur bisnis dan varian produk tiap scope dari sumber publik, lalu minta pengguna memilih apa yang disimulasikan.
2. Susun lifecycle dan konsep domain per scope.
3. Buat ERD logis OLTP untuk alur yang disetujui, lalu rancangan schema fisik MySQL dan PostgreSQL dengan kontrak setara.
4. Definisikan pertanyaan bisnis, formula KPI, grain, dan mock output dashboard.
5. Rancang model analitik Medallion Bronze/Silver/Gold di ClickHouse dari ERD, CDC envelope, dan KPI tersebut.
6. Baru setelah itu putuskan ADR arsitektur, pin versi, pilih ingestion dan rencana resource; kemudian setup satu komponen per checkpoint.

Jika sumber tidak menjawab pertanyaan detail, statusnya tetap **TERBUKA** dan ditanyakan kepada pengguna; tidak diisi dengan schema VocaGame rekaan.

## Studi kasus analog publik

Kasus berikut dipilih karena mendekati bentuk transaksi digital/top-up, bukan karena dianggap mencerminkan implementasi VocaGame. Tingkat kedekatan menilai alur bisnis yang terlihat, bukan kualitas atau kecocokan schema untuk disalin.

| Kasus publik | Bukti yang ditinjau | Kedekatan dengan portfolio | Pola yang dapat menjadi bahan diskusi | Batas bukti / bagian yang tidak boleh diasumsikan |
|---|---|---|---|---|
| [GameTopUp — Intermediary Game Top-Up Operations System](https://github.com/MinhKhoa05/gametopup) | README dan direktori database publik menyatakan aplikasi memodelkan layanan top-up perantara; katalog game/paket, deposit wallet, pembelian dengan saldo, reservasi slot paket, status order, proses admin, refund, dan dashboard operasional. README menunjuk schema SQL, seed, serta migrations MariaDB/MySQL. | **Sangat dekat untuk top-up dan operasi reseller/wallet**, tetapi proyek komunitas/portfolio dengan alur manual tertentu. | Kandidat konsep: game/product package, order, deposit/payment, wallet transaction/history, status order/admin processing. Menunjukkan mengapa transaksi saldo, order, dan fulfillment perlu dapat direkonsiliasi. | Nama dan struktur tabel perlu diperiksa langsung sebelum dijadikan rujukan schema. Desain aplikasi ini bukan standar industri dan bukan schema VocaGame. Wallet/deposit/reservasi paket tidak otomatis masuk scope awal kita. |
| [Telegram Shop — digital goods](https://github.com/interlumpen/Telegram-shop) | README publik menyebut katalog/barang digital, stock codes/accounts, cart multi-item, payment methods, top-up saldo, pembelian dari saldo, transaksi idempotent, referral, dan PostgreSQL migrations. | **Dekat untuk voucher/kode digital dan pembayaran**, sedang untuk top-up akun game karena tidak menunjukkan integrasi kredit ke akun game. | Kandidat konsep: product/category, item/code inventory, cart/order lines, payment/top-up balance, redemption/delivery, serta idempotency dan audit. | Ini bot toko komunitas dengan desain dan kebutuhan Telegram; tidak menyatakan transaksi payment attempt yang identik dengan proyek kita. Jangan mengadopsi RBAC, Redis, saldo, atau seluruh fitur tanpa kebutuhan. Dokumen yang ditinjau belum memetakan seluruh ERD/migration satu per satu. |
| [Voucher Management System — Laravel/MySQL](https://github.com/arthajonar/voucher-management-system) | README menjelaskan jenis voucher, batas jumlah dan expiry, penerbitan kepada customer, kode dikirim lewat alamat_email, validasi dan registrasi satu kali. Skema dikelola melalui migrations; repo juga memuat folder database publik. | **Dekat untuk lifecycle kode voucher**, rendah untuk payment/order top-up end-to-end. | Kandidat konsep: voucher type/campaign, kode/penerbitan, expiry, customer association, redemption/registration status. | Aplikasi voucher yang sederhana dan memiliki aturan spesifik (satu valid voucher per customer); aturan ini tidak menjadi kebutuhan kita. Tidak cukup untuk mendesain order/payment/fulfillment gabungan. |
| [Shopify Admin API: Order, OrderTransaction, LineItem](https://shopify.dev/docs/api/admin-graphql/latest/objects/order) | Referensi resmi memodelkan Order sebagai checkout/pembelian satu atau lebih produk dan menyediakan transaksi order untuk aksi pembayaran seperti sale, authorization, capture, dan refund. | **Pembanding umum**, bukan analog digital-top-up yang dekat. | Mendukung pola transaksi/order parent, item anak, dan payment transactions yang terkait langsung ke order; invoice tidak diwajibkan sebagai objek inti order. | API object Shopify bukan ERD netral atau template; sifat dan relasi internal Shopify tidak boleh dianggap wajib. Dokumentasi tidak membuktikan cart VocaGame. |
| [Stripe PaymentIntent dan Invoice](https://docs.stripe.com/api/payment_intents) | Dokumentasi resmi merekomendasikan PaymentIntent per order/sesi yang menyimpan lifecycle dan history percobaan; Invoice adalah objek terpisah dengan status tagihan dan finalisasi membuat PaymentIntent. | **Pembanding pembayaran dan penagihan**, bukan toko top-up game. | Menunjukkan bahwa model invoice→payment valid bila invoice memiliki lifecycle sendiri, sedangkan payment intent dapat langsung berkaitan dengan order untuk checkout biasa. | Stripe adalah model API pembayaran/billing, bukan schema OLTP universal atau bukti VocaGame. Implementasi portfolio tidak harus menyalin objek Stripe. |

### Kesimpulan penggunaan analog

- Tidak ditemukan bukti publik yang mengungkap ERD/schema internal VocaGame. Katalog halaman, halaman history, dan panel hanya membantu menyimpulkan alur/fitur yang terlihat.
- GameTopUp adalah rujukan terdekat untuk top-up game dan operasi saldo; Telegram Shop lebih dekat untuk inventory kode digital; Voucher Management System memberi pembanding lifecycle redeem/expiry. Tidak satu pun mencakup persis keseluruhan scope.
- Maka ERD portofolio disusun dari alur **Scope A — Top-up Game** yang pengguna setujui, lalu diuji terhadap analog dan pola order umum. Ini adalah sintesis desain baru untuk simulasi portofolio, bukan rekonstruksi schema privat.
- Pada tahap riset/ERD, bila perlu, lakukan pemeriksaan langsung `schema.sql`/migration publik untuk menguatkan atau menggugurkan kandidat entitas. Catat tabel/kolom yang benar-benar diperiksa dan jangan menyalin DDL sebagai keputusan.
- Beri nilai kedekatan ulang ketika riset diteruskan; repo komunitas bisa berubah, punya batas lisensi/maintainership, serta merepresentasikan trade-off pembuatnya sendiri.

### Urutan planning yang dikunci oleh kebutuhan pengguna

1. Konfirmasi ruang lingkup dan lifecycle bisnis tiap scope dengan fakta VocaGame yang tersedia dan analog publik yang relevan.
2. Susun ERD logis scope aktif, tinjau entitas, cardinality, identity, lifecycle dan grain transaksi; minta persetujuan.
3. Turunkan ke schema fisik MySQL dan PostgreSQL dengan kontrak bisnis setara; DDL tetap belum diterapkan sampai tahap setup disetujui.
4. Definisikan KPI/pertanyaan keputusan, formula, grain, filter, dimensi serta mock output; pastikan ERD menyediakan data atau catat gap.
5. Rancang ClickHouse Medallion dari kebutuhan di atas. Tetapkan apakah Bronze/Silver/Gold masing-masing diperlukan dan tanggung jawabnya.
6. Baru susun ADR serta setup lokal Kafka, Connect/Debezium, OLTP, ClickHouse, dbt, Airflow, Metabase secara bertahap dan dengan gate tiap tahap.

Urutan ini menegaskan bahwa infrastruktur tidak digunakan sebagai alasan untuk mengarang model bisnis: rancangan domain dan kebutuhan analitik menjadi input bagi setup.

## Sumber

Semua sumber di bawah merupakan halaman publik/primer. Sumber VocaGame dan analog awal ditinjau 3 Oktober 2026; dokumentasi OrderTransaction/Invoice terbaru diperiksa 4 Oktober 2026. Konten dapat berubah dan tidak mewakili akses internal.

- [VocaGame — halaman Valorant](https://vocagame.com/id-id/valorant): Riot ID/tagline, jumlah VP, pembayaran, top-up ke akun.
- [VocaGame — PUBG Mobile](https://vocagame.com/id-id/pubg-mobile): Player ID/Server ID, pilihan nominal, pembayaran.
- [VocaGame — Steam Voucher](https://vocagame.com/id-id/steam-voucher-indonesia): pilihan denominasi, kontak alamat_email, pembayaran, pengiriman kode dan redeem.
- [VocaGame — Riwayat Pesanan](https://vocagame.com/id-id/history): riwayat dan status transaksi.
- [VocaGame Panel](https://panel.vocagame.com/): product/order/user management, reseller membership, reporting, payment integration, deposit kredit VocaBisnis.
- [Shopify Order](https://shopify.dev/docs/api/admin-graphql/latest/objects/order), [OrderTransaction](https://shopify.dev/docs/api/admin-graphql/latest/objects/ordertransaction), [LineItem](https://shopify.dev/docs/api/admin-graphql/latest/objects/lineitem), [Refund](https://shopify.dev/docs/api/admin-graphql/latest/objects/refund): referensi publik tentang order, item, transaksi pembayaran, fulfillment/refund. Dipakai sebagai pembanding industri, bukan schema VocaGame atau template yang harus disalin.
- [Stripe Payment Intents](https://docs.stripe.com/api/payment_intents) dan [Invoice object](https://docs.stripe.com/api/invoices/object): pembayaran satu order/sesi dan model invoice-based billing; ditinjau 4 Oktober 2026. Bukan persyaratan bahwa portfolio harus menggunakan invoice terpisah.
- [Databricks: Medallion architecture](https://docs.databricks.com/aws/en/lakehouse/medallion): definisi Bronze/Silver/Gold sebagai pola data design.
- [ClickHouse Academy: Data Warehousing with ClickHouse, Level 2](https://learn.clickhouse.com/visitor_catalog_class/show/2295872): materi ClickHouse yang mencakup layer Bronze/Silver/Gold; periksa batas Cloud vs OSS sebelum menerapkan detailnya.

## Pembanding dua jenis voucher — pemeriksaan 22 Oktober 2026

- **Primer, dekat untuk B1:** [GoPay Games — Steam Voucher](https://gopay.co.id/games/steam-voucher-indonesia?itemId=493). Hasil penelusuran halaman produk mencantumkan pilihan nominal, kode setelah pembayaran, dan akses dari riwayat transaksi. Pembukaan halaman hanya menampilkan kerangka situs; detail ini berasal dari hasil indeks, bukan transaksi yang diuji. Tidak membuktikan inventory/schema internal.
- **Primer, dekat untuk B2 pada bisnis gaming:** [VocaGame Panel](https://panel.vocagame.com/). Halaman yang dibuka menampilkan Voucher Management untuk promo dan fitur Voucher Diskon. Mendukung keberadaan fitur promosi; tidak menjelaskan proses klaim ke akun, formula diskon, kuota, atau penanganan payment failure.
- **Primer, analog e-commerce umum:** [Shopee — jenis voucher](https://help.shopee.co.id/portal/4/article/74745-?seo=1). Mendukung pola klaim dan penggunaan checkout, bukan bukti bahwa VocaGame menerapkan pola identik.

**Keputusan pengguna D-27:** kedua jenis masuk Scope B. Alur klaim pada B2 adalah kebutuhan simulasi portofolio; lifecycle detail belum disetujui. Tidak ada pembelian, login, atau pengujian transaksi layanan publik yang dilakukan.
