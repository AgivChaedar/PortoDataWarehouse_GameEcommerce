# Standar Dashboard dan Visualisasi Lintas Scope

**Status:** AKTIF — standar visual disetujui pada 20 Oktober 2026; empat tab B-7 dan pertanyaan bisnis tambahannya diselaraskan dengan PRD atas instruksi pengguna pada 17 November 2026. Kebutuhan, pertanyaan bisnis, metrik, dan acceptance mengikuti PRD [`06-prd.md`](../non-technical/06-prd.md), Bagian 18. Dokumen ini menyimpan standar visual dan spesifikasi implementasi yang diturunkan dari PRD; jika terjadi konflik makna bisnis, PRD yang berlaku.

## 1. Kebutuhan mendahului skill

Setiap dashboard memiliki tujuan, pertanyaan bisnis, dan cakupan yang jelas. Scope A adalah top-up game; scope berikutnya memakai konteks dan kontraknya sendiri. Keseragaman desain membantu navigasi, tetapi bukan alasan menyalin isi atau membuat KPI tambahan.

Gunakan skill umum proyek [build-dashboard](../../.agents/skills/build-dashboard/SKILL.md) dan [visualize-data](../../.agents/skills/visualize-data/SKILL.md) secara selektif. Skill ini berasal dari `openai/plugins`, bukan skill khusus Metabase. Instruksi pengguna dan batas proyek mengalahkan instruksi upstream: tidak memperluas sumber data, mengubah metrik, memasang tools, membuat aplikasi lain, atau memublikasikan dashboard karena skill menyarankannya. Tujuan pengiriman saat ini tetap Metabase lokal.

Kedua skill terpasang di `.agents/skills/` sejak 21 Oktober 2026, lengkap dengan `SKILL.md`, metadata agen, dan berkas pendukung upstream. Tidak ada plugin, CLI, gateway, atau dependency runtime baru. Untuk pekerjaan BI, baca juga [spesifikasi BI](../../.agents/skills/build-dashboard/specifications/bi-platform-dashboard.md). Sumber, tanggal, dan commit disimpan pada [catatan upstream skill proyek](../../.agents/skills/UPSTREAM.md). Referensi lintas paket untuk permukaan lain hanya relevan bila permukaan itu diminta dan dependensinya tersedia; jangan memasang paket lain atau mengganti tujuan Metabase secara otomatis.

## 2. Kontrak yang tidak boleh berubah tanpa persetujuan

Pertahankan definisi, formula, grain, numerator/denominator, populasi, pengecualian, deduplikasi, mata uang, kalender laporan, dan window pengamatan metrik yang sudah disetujui. Perubahan apa pun pada makna tersebut memerlukan usulan beserta dampak dan persetujuan eksplisit pengguna terlebih dahulu.

Mengubah format `0.8` menjadi `80%`, label yang setara makna, ukuran kartu, urutan, warna, dan jenis grafik merupakan perubahan penyajian. Penjumlahan rasio atau rata-rata dari AOV harian bukan sekadar perubahan penyajian. Ringkasan periode harus menghitung kembali formula KPI dari numerator dan denominator sesuai kontrak, bukan merata-ratakan hasil rasio.

Simpan baseline konfigurasi/query sebelum mengubah dashboard. Periksa query asli sesudahnya; jika query harus berubah, tunjukkan bahwa perubahan hanya memenuhi kontrak penyajian yang disetujui dan cocokkan hasilnya. Jangan menggunakan NULL sebagai nol atau menggabungkan sumber teknis sebagai satu total bisnis.

## 3. Brief dan peta visual sebelum implementasi

Catat secara ringkas: scope, pengguna/keputusan yang dibantu berdasarkan requirement yang ada, pertanyaan bisnis, KPI yang disetujui, sumber/model serving, grain/waktu, filter beserta cakupannya, batas data, dan permukaan pengiriman. Ketidakjelasan material harus ditanyakan; pilihan rutin desain dapat ditentukan agen dalam lingkup yang telah disetujui.

Untuk setiap visual catat pertanyaan, field, jenis grafik, satuan/skala, kecukupan titik, serta tabel pembanding. Pilih bentuk berdasarkan data aktual. Sedikit tanggal diskret lebih tepat dibandingkan dengan batang daripada diberi kesan tren kontinu. Jangan memperpanjang data, mengisi celah dengan nol, atau mengarang pembanding untuk memperindah grafik.

## 4. Alur baca dan interaksi

Urutan default: tujuan/cakupan/periode, ringkasan KPI, perubahan atau perbandingan waktu, rincian penyebab/operasional, lalu tabel angka pendukung. Penyesuaian mengikuti scope. Gunakan bagian dan ukuran yang menunjukkan prioritas; hindari rangkaian kartu identik tanpa struktur.

Filter sedikit dan bermakna. Tampilkan pilihan yang valid, default yang jelas, dan batas penerapan. Filter wilayah tidak boleh mengesankan bahwa kartu tanpa dimensi wilayah ikut tersaring. Untuk metrik pembelian ulang, jelaskan bahwa tanggal mengacu pada bulan pembelian pertama. Drill-through dan unduh memakai kemampuan native BI yang tersedia dan diverifikasi; jangan menjanjikan interaksi yang belum diuji.

Gunakan judul bisnis yang spesifik, nama field yang mudah dipahami, Rupiah/persen/durasi eksplisit, tanggal ringkas, skala jujur, dan warna konsisten. Warna bukan satu-satunya pembeda. Beri konteks denominator dan masa pengamatan metrik pembelian ulang di dekat visual. Batas data sintetis harus terlihat. Jangan menambahkan target, label sehat/buruk, atau kesimpulan sebab-akibat tanpa dasar yang disetujui.

## 5. Tabel pendukung di bagian bawah

Setiap dashboard menyediakan tabel ringkasan/rincian untuk memeriksa angka grafik di atas, mengikuti filter dan aturan agregasi yang sama. Tabel bukan salinan gambar: tampilkan tanggal atau bulan pembelian pertama, dimensi identitas yang dibutuhkan, nilai tepat, satuan, dan ukuran pendukung yang tersedia dalam kontrak.

Pisahkan tabel yang berbeda grain atau populasi. Jangan membuat join lintas agregat yang menggandakan angka. Untuk Scope A, penjualan, produk, pembayaran, pemenuhan, dan pembelian ulang memakai tabel terpisah sesuai query masing-masing. Nama produk lengkap dapat diperiksa di tabel meskipun label grafik disingkat oleh platform.

## 6. Gerbang penyelesaian

- Dashboard asli terbuka dan tersimpan pada tujuan yang diminta; seluruh kartu selesai memuat tanpa error.
- Tujuan scope, alur baca, satuan, filter aktif, dan batas data terlihat.
- Nilai grafik/tabel cocok untuk baseline dan filter representatif; ringkasan periode memakai formula yang benar.
- Query/definisi metrik yang dipertahankan cocok dengan baseline; tidak ada KPI baru yang tidak disetujui.
- Nol, NULL, masa pengamatan pembelian ulang yang belum lengkap, filter tanpa hasil, dan batas cakupan filter tidak menyesatkan.
- Periksa tampilan laptop dan panel sempit bila alat tersedia; catat ukuran yang benar-benar diperiksa. Periksa label terpotong, seri tumpang tindih, tabel, dan navigasi.
- Simpan bukti konfigurasi, hasil cek, screenshot final, cara pemulihan, serta keterbatasan yang masih ada.

Dashboard belum selesai hanya karena kartu berhasil dibuat. Status teknis dan penilaian pengguna dicatat terpisah; tidak membuka scope berikutnya secara otomatis.

## 7. Cetak Biru Revisi Dashboard: Game Commerce Analytics (4 Tab Metabase)

**Status:** DISETUJUI dan tersinkron; file Figma yang sama dibuka ulang dari Recents untuk memastikan perubahan tersimpan di cloud. Label nilai dibayar yang diperbarui ditemukan pada versi cloud, pencarian “refund” tidak menghasilkan temuan, dan rancangan memuat empat tab sesuai PRD. Kebutuhan bisnis, pertanyaan, metric contract, dan acceptance bersumber dari [PRD Bagian 18](../non-technical/06-prd.md#18-dashboard-analitik-game-commerce--b-7). Dokumen ini menjabarkan tata letak, visual, filter, dan interaksi; tidak menjadi sumber pengganti definisi bisnis.  
**Tautan Desain Acuan:** [Figma Game Commerce Analytics — Metabase](https://www.figma.com/design/z79o5p1sHrus6UJSpe225E/Game-Commerce-Analytics-%E2%80%94-Metabase?node-id=0-1&p=f&t=cQ99erOBHdOKuAVB-0)  
**File Desain Lokal:** `Game_Commerce_Analytics_—_Metabase_(1).fig`  

### Prinsip Otoritas & Integrasi Desain:
1. **PRD adalah acuan utama kebutuhan bisnis dan perhitungan.** Rancangan visual ini mengikuti pertanyaan, definisi, populasi, dan batas bisnis di PRD.
2. **Desain Figma adalah ekspektasi visualnya** sehingga implementasi teknis di Metabase mengikuti tata letak dan formatnya selama tetap sesuai PRD.
3. **Penyelesaian Kondisi Kurang Lengkap:** Di desain Figma ini masih ada beberapa hal yang mungkin kurang lengkap atau jelas; ketika menemukan kondisi seperti ini, implementasi **wajib mengacu ke rancangan bisnis ini**.
4. **Perlakuan Angka Desain (Data Ilustrasi):** Angka yang sudah ditampilkan di desain adalah **data ilustrasi**. Pertahankan angka tersebut sebagai contoh visual. Bila suatu angka belum dicontohkan, gunakan rumus metrik yang sesuai. Dilarang menuliskan teks *"belum tersedia"* untuk metrik yang formulanya sudah ada; gantinya buatkan perhitungan bisnis dan data pipeline-nya dari data riil. State *“tidak ada data”*, *“biaya belum lengkap”*, atau *“penyebut nol”* hanya dipakai untuk kondisi data riil tersebut, bukan sebagai pengganti angka ilustrasi di seluruh desain.
5. **Goals:** Rancangan bisnis dan desain ini yang akan dijadikan patokan dan acuan revisi untuk proyek atau bagian dashboard Metabase, pemodelan data, dan analitik di proyek ini.

---

### Pemetaan Visual & Spesifikasi Desain Figma (`Game Commerce Analytics — Metabase`):

Berikut adalah spesifikasi tata letak, grid visual, kartu KPI, dan hierarki komponen yang diekstrak langsung dari berkas desain acuan Figma:

#### A. Identitas Berkas & Kanvas Desain
- **Tautan Figma Asli:** [Figma Game Commerce Analytics — Metabase](https://www.figma.com/design/z79o5p1sHrus6UJSpe225E/Game-Commerce-Analytics-%E2%80%94-Metabase?node-id=0-1&p=f&t=cQ99erOBHdOKuAVB-0)
- **Berkas Lokal:** `Game_Commerce_Analytics_—_Metabase_(1).fig` (node kanvas `0:1`)
- **Format Dashboard:** Multi-tab 4 halaman mandiri dengan Filter Bar global di bagian atas tiap halaman.

#### B. Struktur Layout & Visual per Tab di Figma

1. **Tab 1: Ringkasan Bisnis (Frame `Ringkasan Bisnis`)**
   - **Filter Bar:** Date Picker (All Options), Filter Game/Layanan, Filter Denominasi, Filter Metode Pembayaran.
   - **Baris 1 — Grid 5 Kartu KPI:**
     - `Nilai pesanan dibayar`: Format Rupiah (Ilustrasi Figma: `Rp884.600.000`, tren `+12,4%`).
     - `Pesanan dibayar`: Format Integer (Ilustrasi Figma: `19.660`, tren `+8,1%`).
     - `Rata-rata nilai pesanan`: Format Rupiah (Ilustrasi Figma: `Rp44.995`, tren `+3,9%`).
     - `Keberhasilan pembayaran`: Format Persen (Ilustrasi Figma: `94,8%`, tren `+0,5 pp`).
     - `Keberhasilan pemenuhan`: Format Persen (Ilustrasi Figma: `99,4%`, tren `-0,1 pp`).
   - **Baris 2 — 2 Grafik Tren Garis Sejajar:**
     - Kiri: Tren Nilai Pesanan Dibayar Harian (Line chart, sumbu Y Rupiah IDR).
     - Kanan: Tren Jumlah Pesanan Dibayar Harian (Line chart, sumbu Y Volume Pesanan Unik).
   - **Baris 3 — Operasional & Kinerja Produk:**
     - Kiri: Panel Perhatian Operasional (`Dibayar belum dipenuhi`, badge peringatan waktu tunggu $> 30$ menit, CTA tombol *"Lihat rincian pesanan"*).
      - Kanan: Tabel Kinerja Produk & Total Estimasi Laba Kotor (Game/Layanan, Unit terjual, Nilai dibayar, Biaya snapshot, Est. laba kotor, Est. margin %, baris bawah *Total / Margin agregat*).
   - **Baris 4 — Cohort Pembelian Ulang:** Tabel per bulan cohort berisi pelanggan pertama kali membayar, pelanggan dengan pembayaran ulang dalam 30 hari, tingkat repeat hanya untuk cohort matang, serta status matang/belum matang.

2. **Tab 2: Analisis Produk (Frame `Analisis Produk`)**
   - **Filter Bar:** Date Picker, Filter Game/Produk, Filter Denominasi.
   - **Baris 1 — Grid 5 Kartu KPI:** Nilai dibayar (`Rp884,6 jt`), Est. laba kotor (`Rp131,8 jt`), Margin kotor (`14,9%`), Pesanan dibayar (`19.660`), Produk di bawah ambang margin ($< 10\%$: `2 produk`).
   - **Baris 2 — Grafik Batang Horizontal:** Estimasi margin kotor per game/produk (MLBB, Free Fire, PUBG Mobile, Genshin Impact, dll.) dilengkapi garis batas ambang ilustratif 10%.
   - **Baris 3 — Panel Alarm:** `Produk yang perlu diperiksa` (produk margin $< 10\%$ atau laba negatif, diurutkan berdasarkan omzet terbesar sesuai prinsip Pareto).
   - **Baris 4 — Tabel Hierarki Produk & Denominasi:** Kolom Produk/Denominasi, Unit terjual, Pesanan unik, Nilai setelah diskon, Biaya snapshot, Est. laba, Est. margin %, dan Status data biaya.
   - **Baris 5 — Ranking Unit Terjual:** Tabel/batang horizontal produk dan denominasi menurut jumlah unit dari item order yang sudah dibayar. Ranking unit dipisahkan dari ranking nilai penjualan.
   - **State Interaktif Desain:** Jika filter produk/denominasi diterapkan, rata-rata memakai nilai item terpilih dibagi order unik yang memuat item tersebut.

3. **Tab 3: Pembayaran & Pemenuhan (Frame `Pembayaran & Pemenuhan`)**
   - **Filter Bar:** Date Picker, Filter Game, Filter Metode Pembayaran.
   - **Baris 1 — Grid Kartu Status Transaksi:**
     - `Keberhasilan pembayaran`: `94,8%`.
     - `Keberhasilan pemenuhan`: `99,4%`.
     - `Pesanan dibayar belum dipenuhi`: `118 pesanan`.
      - `Pembayaran gagal`: jumlah percobaan gagal dan persentase dari seluruh percobaan valid; pending dan status unknown tetap terlihat terpisah.
      - `Pesanan retry`: jumlah dan rasio order yang memiliki sedikitnya dua attempt pada metode yang sama.
   - **Baris 2 — Funnel Tahapan Pesanan (Kohort `created_at`):**
     - Dibuat: `21.000 pesanan` ($100\%$).
     - Dibayar: `19.660 pesanan` ($93,62\%$).
      - Terpenuhi: jumlah, persentase dari pesanan dibuat, dan persentase dari pesanan dibayar.
      - Tampilkan cutoff observasi; cohort terbaru memiliki waktu observasi lebih singkat.
   - **Baris 3 — Kinerja Metode Pembayaran:** Volume, sukses/gagal/pending/unknown, tingkat gagal, rasio order retry, serta rincian kode alasan gagal menurut metode. Kode kosong menjadi `Belum tercatat`.
   - **Baris 4 — Durasi Pemenuhan Berhasil:** Tren rata-rata dan median waktu dari permintaan pemenuhan sampai sukses pertama; hanya permintaan berhasil yang dihitung.
   - **Baris 5 — Antrean & Rincian Pesanan:** Ringkasan antrean per game + waktu snapshot; tabel detail memuat ID pesanan, Game & Denominasi, Waktu bayar, Waktu tunggu, Status bayar, Status pemenuhan, pembaruan terakhir, dan snapshot.

4. **Tab 4: Analisis Promo (Frame `Analisis Promo`)**
   - **Filter Bar:** Date Picker, Filter Game, Filter Denominasi, Filter Promo.
   - **Baris 1 — Grid 5 Kartu KPI Promo:** Pesanan promo (`4.120 pesanan`), Total diskon (`Rp24.720.000`), Nilai promo setelah diskon (`Rp185.300.000`), Est. laba kotor promo (`Rp18.530.000`), Est. margin kotor promo (`10,0%`).
   - **Baris 2 — Tabel Komparasi Promo vs Non-Promo:** Membandingkan baris `Dengan promo` vs `Tanpa promo` vs `Status tidak diketahui` (mengecualikan filter promo agar kelompok non-promo tetap muncul sebagai pembanding).
   - **Baris 3 — Panel Catatan & Interpretasi:** Keterangan kualitatif mengenai interpretasi margin deskriptif dan kelengkapan data biaya kampanye/ROI.
   - **Baris 4 — Tabel Rincian Promo:** Nama promo, Pesanan, Diskon, Nilai setelah diskon, Est. laba, Est. margin %, Penanggung diskon, dan Status data.

---

# Rancangan bisnis dashboard terbaru

## Tujuan dan alur

Dashboard membantu pemilik bisnis, tim komersial, dan tim operasional memahami penjualan yang sudah dibayar, unit produk yang terjual, pembelian ulang, kinerja pembayaran dan pemenuhan, estimasi laba kotor produk, serta pesanan yang perlu diperiksa.

Alur halaman:

1. **Ringkasan Bisnis** — melihat nilai dan jumlah pesanan dibayar, trennya, estimasi laba kotor, pembelian ulang, dan antrean pesanan.
2. **Analisis Produk** — membandingkan unit terjual, penjualan, dan estimasi margin produk, lalu menelusuri rinciannya sampai denominasi.
3. **Pembayaran & Pemenuhan** — memeriksa attempt/retry dan alasan gagal, tahapan pesanan, durasi pemenuhan berhasil, serta pesanan dibayar yang belum selesai dipenuhi.
4. **Analisis Promo** — melihat penggunaan promo, diskon, nilai setelah diskon, dan estimasi laba kotor promo.

Angka yang sudah ditampilkan di desain adalah **data ilustrasi**. Pertahankan angka tersebut sebagai contoh visual. Bila suatu angka belum dicontohkan, gunakan rumus metrik yang sesuai. State “tidak ada data”, “biaya belum lengkap”, atau “penyebut nol” hanya dipakai untuk kondisi tersebut, bukan sebagai pengganti angka ilustrasi di seluruh desain.

---

## 1. Ringkasan Bisnis

**Tujuan halaman:** menjawab berapa nilai dan jumlah pesanan yang sudah dibayar, bagaimana perkembangannya, berapa estimasi laba kotornya, dan transaksi mana yang perlu diperiksa.

**Urutan membaca:** kartu KPI → dua grafik tren → perhatian operasional → tabel kinerja produk dan total estimasi laba kotor.

### Kartu KPI

| Metrik | Pertanyaan bisnis | Rumus dan dasar hitung |
|---|---|---|
| Nilai pesanan dibayar | Berapa nilai barang dari pesanan yang sudah dibayar? | Total nilai barang setelah diskon pada pesanan dengan pembayaran sukses. Periode berdasarkan waktu pembayaran sukses (`paid_at`). Diskon dihitung satu kali; pajak dan biaya layanan dikecualikan; nilai ditampilkan sebelum refund. |
| Pesanan dibayar | Berapa pesanan unik yang berhasil dibayar? | `COUNT DISTINCT order_id` untuk pesanan dengan pembayaran sukses, berdasarkan `paid_at`. Beberapa item atau percobaan pembayaran ulang tidak menambah hitungan pesanan. |
| Rata-rata nilai pesanan (AOV) | Berapa nilai rata-rata setiap pesanan yang dibayar? | Nilai pesanan dibayar ÷ jumlah pesanan dibayar, memakai periode dan filter yang sama. Jika filter hanya mengambil produk atau denominasi tertentu, gunakan label **“Rata-rata nilai produk terpilih per pesanan”** dan hitung nilai item terpilih ÷ pesanan unik yang memuat item tersebut. |
| Tingkat keberhasilan pembayaran | Berapa bagian percobaan pembayaran yang berhasil? | Percobaan pembayaran unik yang sukses ÷ seluruh percobaan valid × 100%. Berdasarkan waktu percobaan dibuat; status diamati hingga waktu pembaruan data. Percobaan valid yang masih menunggu tetap masuk penyebut. |
| Tingkat keberhasilan pemenuhan | Berapa bagian pesanan eligible yang sudah selesai dipenuhi? | Pesanan unik dibayar dan eligible yang seluruh item fulfillment-nya selesai ÷ seluruh pesanan unik dibayar yang eligible × 100%. Kohort berdasarkan `paid_at`; ini bukan ukuran kepatuhan terhadap SLA. |

**Eligibility yang dipakai B-7:** order eligible bila dibayar dan memiliki sedikitnya satu item bertipe `topup` atau `voucher`, yaitu kategori fulfillment yang tersedia pada snapshot item/katalog. Top-up selesai jika fulfillment item sukses. Baris voucher selesai jika seluruh unit pada baris sudah terkirim. Order baru dihitung fulfilled bila semua baris item eligible selesai; item gagal atau unresolved tetap membuat order belum fulfilled. Antrean memiliki satu baris per item eligible yang masih perlu dipenuhi, sehingga game dan denominasi tidak dipilih arbitrer pada order multi-item; agregat order memakai hitung unik. Data pascapembayaran untuk refund/pembatalan belum tersedia, maka metrik ini bersifat pre-refund dan belum dapat mengecualikan penutupan pascapembayaran.

**Cara membaca:** nilai penjualan yang naik bersama jumlah pesanan menunjukkan pertumbuhan yang sejalan dengan volume. Jika nilai naik sementara pesanan relatif tetap, rata-rata nilai pesanan mungkin meningkat. Jika nilai turun sementara pesanan naik, rata-rata nilai pesanan mungkin menurun.

**Tindak lanjut:** periksa perubahan bauran game, denominasi, dan penggunaan promo. Tingkat keberhasilan pembayaran dan pemenuhan perlu dibaca terpisah karena penyebutnya berbeda.

### Cohort pembelian ulang 30 hari

- Bulan cohort mengikuti bulan pembayaran sukses pertama pelanggan terdaftar.
- Pelanggan repeat dihitung sekali bila memiliki order lain yang dibayar dalam 30 hari sejak pembayaran pertama.
- Tampilkan jumlah cohort, pelanggan repeat, tingkat repeat 30 hari, dan status kematangan.
- Cohort yang belum mencapai 30 hari tidak menampilkan tingkat repeat; checkout tamu tanpa `id_pelanggan` dikecualikan.
- Ini adalah deskripsi pembelian ulang, bukan lifetime value atau bukti loyalitas jangka panjang.

### Cohort pembelian ulang 30 hari

- Bulan cohort mengikuti bulan pembayaran sukses pertama pelanggan terdaftar.
- Pelanggan repeat dihitung sekali bila memiliki order lain yang dibayar dalam 30 hari sejak pembayaran pertama.
- Tampilkan jumlah cohort, pelanggan repeat, tingkat repeat 30 hari, dan status kematangan.
- Cohort yang belum mencapai 30 hari tidak menampilkan tingkat repeat; checkout tamu tanpa `id_pelanggan` dikecualikan.
- Ini adalah deskripsi pembelian ulang, bukan lifetime value atau bukti loyalitas jangka panjang.

### Dua grafik tren harian

- **Nilai pesanan dibayar per hari:** total nilai setelah diskon per hari berdasarkan `paid_at`.
- **Jumlah pesanan dibayar per hari:** jumlah `order_id` unik per hari berdasarkan `paid_at`.

Keduanya memakai rentang tanggal, interval, dan filter yang sama, tetapi sumbu dan satuannya tetap terpisah. Tooltip menampilkan tanggal serta nilai. Hari berjalan yang belum lengkap diberi penanda. Perubahan pola menjadi petunjuk untuk investigasi, bukan bukti penyebabnya. Pengguna dapat memilih tanggal untuk menelusuri transaksi penyusunnya.

### Panel pesanan dibayar belum dipenuhi

- **Jumlah antrean:** jumlah pesanan unik yang sudah dibayar, eligible untuk pemenuhan, tetapi belum fulfilled pada waktu snapshot.
- **Waktu tunggu:** waktu snapshot − `paid_at`.
- Tampilkan waktu snapshot dan jelaskan bahwa periode membatasi `paid_at`.
- Ambang 30 menit dalam desain adalah contoh pemeriksaan, bukan SLA.
- Pisahkan pesanan yang masih membutuhkan pemenuhan dari pesanan yang sudah ditutup melalui pembatalan atau refund.
- Gunakan label netral; antrean tidak dengan sendirinya menunjukkan penyebab gangguan.
- Tombol **“Lihat rincian pesanan”** membuka daftar operasional.

### Tabel produk dan total estimasi laba kotor

Kolom yang dibutuhkan:

- Produk.
- Pesanan dibayar yang mengandung produk.
- Nilai item setelah diskon.
- Biaya snapshot produk.
- Estimasi laba kotor.
- Persentase estimasi laba kotor.

Rumus:

- **Biaya item:** biaya snapshot per unit × kuantitas.
- **Estimasi laba kotor:** nilai item setelah diskon − biaya item.
- **Persentase estimasi laba kotor:** total estimasi laba kotor ÷ total nilai setelah diskon × 100%.

Baris **“Total / Margin agregat”** mencakup seluruh hasil filter, bukan hanya baris teratas yang terlihat. Jumlah pesanan total dihitung ulang secara unik; margin agregat dihitung dari jumlah laba dibagi jumlah penjualan, bukan rata-rata margin produk. Jika biaya tidak lengkap, tampilkan status cakupan biaya dan jangan menganggap biaya yang hilang bernilai nol. Batasan metrik ini: berbasis pesanan dibayar sebelum refund dan belum mencakup seluruh biaya usaha.

---

## 2. Analisis Produk

**Tujuan halaman:** membandingkan penjualan dan estimasi profitabilitas antarproduk, lalu menelusuri produk hingga denominasi dan transaksi.

**Urutan membaca:** kartu KPI → grafik margin → produk yang perlu diperiksa → tabel produk dan rincian denominasi.

### Kartu KPI

- **Nilai pesanan dibayar:** total nilai item produk terpilih setelah diskon, berdasarkan `paid_at`.
- **Estimasi laba kotor:** nilai setelah diskon − biaya snapshot produk.
- **Persentase estimasi laba kotor:** total estimasi laba ÷ total nilai setelah diskon × 100%.
- **Pesanan dibayar:** jumlah `order_id` unik yang memuat produk terpilih. Penjumlahan antarproduk dapat menghitung pesanan yang sama lebih dari sekali.
- **Produk di bawah ambang margin:** jumlah produk dengan margin valid di bawah ambang yang ditampilkan. Ambang 10% adalah ilustrasi. Produk tanpa biaya lengkap tidak diklasifikasikan sebagai margin rendah.

Kartu memberi ukuran skala penjualan, estimasi laba, dan banyaknya kandidat pemeriksaan. Produk yang terindikasi bermargin rendah perlu ditelusuri; sinyal ini bukan kesimpulan bahwa produk harus dihentikan.

### Grafik batang horizontal margin per produk

- Membandingkan **persentase estimasi laba kotor per produk**.
- Tooltip berisi margin, estimasi laba dalam Rupiah, nilai penjualan, dan jumlah pesanan.
- Sertakan legenda **“Di atas/di bawah ambang ilustratif”**; jangan memberi label “Sehat” hanya berdasarkan ambang contoh.
- Klik produk membuka rincian produk.

Grafik margin perlu dibaca bersama nilai penjualan dan estimasi laba nominal. Margin tinggi pada penjualan kecil belum tentu menjadi penyumbang laba terbesar. Jika nilai contoh margin belum tersedia, jangan mengarang peringkat atau panjang batang; gunakan angka ilustrasi yang sudah disepakati atau pertahankan struktur visual dengan rumus dan parameter yang jelas.

### Panel produk yang perlu diperiksa

Tampilkan produk yang margin validnya di bawah ambang, urut berdasarkan nilai penjualan, serta tandai estimasi laba negatif jika ada. Informasi yang digunakan: margin, estimasi laba, nilai penjualan, dan jumlah pesanan.

Panel menunjukkan kondisi teramati, bukan penyebab. Jika tidak ada produk yang memenuhi aturan, tampilkan kondisi kosong. Jika biaya belum lengkap, tampilkan status data dan jangan menggolongkan produk sebagai margin rendah.

### Tabel produk dan denominasi

Kolom: produk atau denominasi, pesanan dibayar, nilai setelah diskon, biaya snapshot, estimasi laba, persentase estimasi laba, dan status kelengkapan biaya.

Tabel membantu menjawab apakah margin rendah terjadi di seluruh produk atau terkonsentrasi pada denominasi tertentu. Jalur penelusuran yang dirancang adalah **produk → denominasi → transaksi**. Nilai penjualan kecil saja tidak menjelaskan margin rendah; margin ditentukan oleh hubungan biaya terhadap penjualan.

### Ranking unit terjual

Gunakan jumlah `jumlah` pada item dari order dengan pembayaran sukses, berdasarkan `paid_at`, lalu urutkan menurun menurut unit terjual. Tampilkan produk, denominasi, unit, dan order unik. Nilai penjualan tetap ditampilkan sebagai ukuran berbeda; unit terjual bukan unit pemenuhan.

---

## 3. Pembayaran & Pemenuhan

**Tujuan halaman:** menemukan tahap transaksi yang perlu diperiksa dan menyediakan daftar pesanan untuk ditindaklanjuti.

**Urutan membaca:** kartu status transaksi → funnel pesanan → pembayaran per metode → ringkasan antrean → detail pesanan.

### Kartu status transaksi

| Metrik | Rumus dan interpretasi |
|---|---|
| Tingkat keberhasilan pembayaran | Percobaan unik sukses ÷ seluruh percobaan valid × 100%; berdasarkan waktu percobaan dibuat. Percobaan menunggu dapat menurunkan rasio sementara. |
| Tingkat keberhasilan pemenuhan | Pesanan unik dibayar, eligible, dan fulfilled ÷ seluruh pesanan unik dibayar yang eligible; berdasarkan kohort `paid_at`. Percobaan ulang pemenuhan tidak menambah pesanan. |
| Pesanan dibayar belum dipenuhi | Jumlah pesanan unik dibayar dan eligible yang belum fulfilled pada snapshot. Ini tidak otomatis berarti terlambat. |
| Pembayaran gagal | Jumlah percobaan unik berstatus gagal. Tampilkan juga percobaan gagal ÷ seluruh percobaan valid × 100%. Pending bukan gagal; status kedaluwarsa dan dibatalkan dipisahkan. |

**Penting:** percobaan pembayaran tidak sama dengan pesanan. Angka 650 pada contoh yang sudah ada adalah percobaan **tidak sukses**, bukan otomatis percobaan gagal; label dan rumus jumlah gagal harus membedakannya.

### Funnel pesanan dibuat → dibayar → dipenuhi

Funnel menggunakan **kohort pesanan yang sama berdasarkan `created_at`**:

- **Dibuat:** jumlah pesanan unik yang dibuat pada periode.
- **Dibayar:** pesanan dalam kohort tersebut yang sudah dibayar.
- **Dipenuhi:** pesanan dari kohort yang sama yang sudah dibayar dan fulfilled.
- Persentase utama tiap tahap memakai jumlah pesanan dibuat sebagai penyebut. Tingkat fulfilled terhadap paid boleh ditampilkan sebagai informasi tambahan dengan penyebut tertulis.

Jangan masukkan percobaan pembayaran ke funnel pesanan. Cohort baru memiliki waktu observasi lebih pendek; cantumkan cutoff pengamatan. Selisih funnel tidak boleh dipakai untuk menghitung antrean, sebab antrean memakai status pada snapshot dan kohort `paid_at`.

### Pembayaran per metode

Tampilkan tingkat keberhasilan per metode serta jumlah percobaan total, sukses, gagal, pending, dan unknown agar rasio memiliki konteks volume. Grafik membandingkan rasio; tabel pendamping menampilkan hitungannya.

Analisis berdasarkan waktu percobaan. Status yang tersedia pada sumber B-7 (`pending`, `succeeded`, `failed`, `unknown`) harus tetap dibedakan; status tambahan tidak boleh disatukan menjadi gagal jika kelak tersedia di sumber. Jika satu pesanan dapat dibayar dengan beberapa pembayaran, aturan atribusi metode untuk metrik pesanan harus ditetapkan sebelum filter metode diterapkan pada nilai pesanan. Grafik ini tidak menunjukkan biaya metode, settlement, ataupun penyebab teknis.

### Retry dan kode alasan gagal

- Retry dihitung pada pasangan order-metode; order retry memiliki sedikitnya dua attempt pada metode yang sama.
- Rasio retry menggunakan seluruh order yang pernah mencoba metode itu sebagai penyebut.
- Rincian alasan hanya memakai attempt berstatus gagal dan dikelompokkan menurut metode serta `kode_alasan_gagal`. Kode kosong/null menjadi `Belum tercatat`; jangan menyimpulkan penyebab yang tidak ada di data.
- Jumlah gagal dan persentase gagal dipisahkan dari attempt pending dan unknown.

### Ringkasan antrean dan rincian pesanan

Ringkasan menunjukkan jumlah pesanan belum fulfilled per game. Klik game membuka daftar pesanan. Daftar diurutkan berdasarkan waktu tunggu terlama dan memuat:

- ID pesanan.
- Game dan denominasi.
- Waktu pembayaran.
- Waktu tunggu sampai snapshot.
- Status pembayaran.
- Status pemenuhan.
- Status penanganan atau penutupan bila tersedia.
- Waktu pembaruan status dan waktu snapshot yang terlihat.

Filter periode membatasi waktu pembayaran, sedangkan status menunjukkan keadaan pada snapshot. Filter status dan waktu tunggu hanya memengaruhi tabel antrean, bukan kartu KPI atau funnel.

---

## 4. Analisis Promo

**Tujuan halaman:** menjelaskan pemakaian promo, nilai diskon, nilai barang setelah diskon, dan estimasi laba kotor transaksi promo.

**Urutan membaca:** kartu KPI → tabel perbandingan promo/nonpromo → catatan interpretasi dan kelengkapan data → rincian promo.

### Kartu KPI promo

- **Pesanan menggunakan promo:** jumlah pesanan dibayar unik dengan promo teridentifikasi.
- **Total diskon promo:** total diskon yang dialokasikan ke item, dihitung sekali.
- **Nilai pesanan promo setelah diskon:** total nilai barang setelah diskon pada cakupan promo.
- **Estimasi laba kotor promo:** nilai setelah diskon − biaya snapshot produk pada cakupan yang sama.
- **Persentase estimasi laba kotor promo:** total estimasi laba ÷ total nilai setelah diskon × 100%.

Periode berdasarkan `paid_at`. Filter produk membatasi nilai dan biaya ke item terpilih. Jika promo bertumpuk, order per promo dapat tumpang tindih; penjualan dan laba harus memakai aturan atribusi agar tidak terhitung ganda. Penggantian diskon dari sponsor tidak termasuk rumus sederhana di atas kecuali cakupannya secara khusus dijelaskan.

Penggunaan promo yang tinggi bukan bukti bahwa promo menghasilkan tambahan pesanan. Margin positif hanya berlaku untuk komponen biaya yang dihitung.

### Tabel promo dibanding nonpromo

Kolom: kelompok, pesanan dibayar, diskon, nilai setelah diskon, estimasi laba, dan persentase estimasi laba. Kelompoknya adalah **menggunakan promo**, **tanpa promo**, dan **status promo tidak diketahui** jika ada.

Tabel mengikuti filter **periode, game, dan denominasi**, tetapi **mengabaikan pilihan kode promo** agar perbandingan kelompok tetap tersedia. Tampilkan keterangan pengecualian ini dekat tabel.

Perbandingan bersifat deskriptif. Perbedaan margin menjadi alasan pemeriksaan komposisi game, denominasi, diskon, dan biaya; bukan bukti promo menyebabkan perbedaan.

### Panel interpretasi dan kelengkapan data

Tampilkan status kelengkapan biaya produk, status penanggung diskon, serta batas kesimpulan kontribusi dan ROI.

- “Belum tersedia” tidak berarti nol.
- Kontribusi belum dapat dihitung jika biaya variabel belum lengkap.
- ROI tidak dapat disimpulkan dari penjualan promo saja.
- Diskon dan fee tidak boleh dikurangkan dua kali.
- Jangan menyebut suatu promo “paling efektif” hanya berdasarkan tabel ini.

### Tabel rincian promo

Kolom: nama promo, jumlah pesanan, diskon, nilai setelah diskon, estimasi laba, persentase estimasi laba, penanggung diskon, dan status data.

Gunakan **“Belum diketahui”** untuk penanggung diskon yang belum diketahui. Promo dengan pemakaian besar dan margin rendah dapat menjadi kandidat pemeriksaan, bukan otomatis promo yang tidak efektif. Jika nilai belum dicontohkan, tampilkan rumus, misalnya total diskon item teralokasi dan total nilai item setelah diskon.

---

## Filter dan perilakunya

| Halaman | Filter utama | Filter lokal |
|---|---|---|
| Ringkasan Bisnis | Periode, game/produk, denominasi, metode pembayaran | — |
| Analisis Produk | Periode, game/produk, denominasi | Pilihan produk untuk membuka rincian denominasi |
| Pembayaran & Pemenuhan | Periode, game/produk, metode pembayaran | Status pemenuhan dan waktu tunggu hanya pada tabel antrean; retry dan kode alasan hanya pada rincian pembayaran |
| Analisis Promo | Periode, game/produk, denominasi, promo | — |

### Periode

Desain filter mencakup tanggal tertentu, rentang kalender, periode relatif, pilihan bulan/tahun, dan semua waktu. Pilihan yang dirancang:

- Hari ini.
- Tujuh hari lengkap sebelumnya.
- Bulan berjalan.
- Satu, tiga, atau enam bulan lengkap sebelumnya.
- Tahun sebelumnya.
- Bulan dan tahun tertentu.
- Rentang tanggal mulai–selesai.
- Semua waktu.

Tampilkan rentang aktif dan zona waktu **WIB**. Pilihan yang belum diterapkan harus dibedakan dari rentang aktif. Setelah diterapkan, semua kartu, grafik, dan tabel yang terhubung mengikuti filter. Jika belum menggunakan tampilan native Metabase, popover periode ditandai sebagai wireframe konseptual di luar kanvas dashboard.

### Tanggal acuan tiap metrik

| Visual/metrik | Tanggal acuan |
|---|---|
| Penjualan, pesanan dibayar, rata-rata nilai pesanan, laba, produk, promo | `paid_at` |
| Keberhasilan dan kegagalan pembayaran | Waktu percobaan pembayaran dibuat |
| Funnel pesanan | `created_at` |
| Durasi pemenuhan berhasil | `waktu_diminta`; akhir waktu sukses pertama |
| Pembelian ulang 30 hari | Pembayaran sukses pertama per pelanggan; bulan cohort WIB |
| Antrean | `paid_at` untuk kohort; status pada waktu snapshot |

Tampilkan perbedaan basis tanggal pada subtitle atau tooltip. Hasil antarvisual dapat berbeda karena kohortnya berbeda. Snapshot antrean juga berbeda makna dari waktu pembaruan atau refresh data.

### Filter game, denominasi, metode, dan promo

- Game dapat dicari.
- Denominasi bergantung pada game yang dipilih. Jika pergantian game membuat denominasi pilihan tidak valid, pilihan tersebut dibersihkan dan pengguna diberi penanda.
- Hubungan item tidak boleh menggandakan nilai pesanan atau jumlah pesanan unik.
- Pada nilai pesanan, metode pembayaran merujuk pada pembayaran sukses paling awal berdasarkan `waktu_hasil_diketahui`; bila waktunya sama, urutkan dengan `nomor_percobaan` lalu `id_percobaan_pembayaran`. Ini selaras dengan `paid_at` dan memberi satu atribusi metode per order. Analisis pembayaran tetap memakai setiap attempt. Atribusi ini tidak menyatakan bahwa pembayaran sukses ganda telah direkonsiliasi.
- Filter promo memengaruhi KPI promo dan tabel rincian, tetapi tabel promo/nonpromo tetap mengikuti periode, game, dan denominasi sambil mengabaikan pilihan kode promo.
- Filter status dan waktu tunggu hanya mengubah tabel antrean; keduanya tidak mengubah penyebut KPI atau funnel.
- Implementasi B-7 memakai satu filter sumber data (`mysql`/`postgresql`, default `mysql`). Filter game dan denominasi hanya terhubung ke kartu yang memiliki dimensi item; kartu analisis attempt serta funnel Gold yang telah diagregasi tidak berubah olehnya. Filter metode membatasi atribusi order pada kartu terkait, sedangkan analisis attempt tetap mengikuti grain attempt. Batas cakupan ini dijelaskan dekat visual terkait.
- Tampilkan filter aktif serta kontrol reset ke default.

### Pembanding dan kondisi khusus

- Rentang pembanding ditulis eksplisit dan panjangnya sebanding untuk periode lengkap.
- Jangan membandingkan hari berjalan dengan hari penuh tanpa penjelasan.
- Perubahan nilai: `(nilai periode ini − nilai pembanding) ÷ nilai pembanding × 100%`.
- Perubahan rasio: selisih dalam poin persentase.
- Jika pembanding nol atau tidak tersedia, persentase perubahan tidak ditampilkan sebagai angka biasa.
- Tidak ada transaksi, biaya tidak lengkap, dan penyebut nol adalah keadaan yang berbeda, dengan pesan yang sesuai. Pertahankan filter aktif yang menyebabkan hasil tersebut.

---

## Batas cakupan dan kesiapan data

- Penjualan, rata-rata nilai pesanan, pembayaran, dan pemenuhan termasuk Scope A, tetapi definisi tetap perlu dicocokkan dengan model data aktual. Kontrak fulfillment dan atribusi metode untuk implementasi B-7 tercatat pada checkpoint 13 November di rencana teknis.
- Biaya snapshot sudah tersedia pada Silver item dan serving Gold B-7; kelengkapannya harus ditampilkan dari cakupan biaya aktual. NULL tidak dianggap nol.
- Pemakaian promo dan program promo tersedia di Silver Scope B. Penanggung diskon belum tersedia; gunakan label `Belum diketahui`. Promo tidak diperlakukan sebagai bukti sebab-akibat, ROI, atau efektivitas tambahan.
- Refund/pembatalan pascapembayaran belum tersedia di Silver/Gold. Penjualan dan fulfillment tetap berstatus pre-refund sampai sumber status tersebut tersedia; jangan tampilkan tingkat refund dari data kosong.
- **Batas B-7 setelah keputusan pengguna:** tidak ada KPI, saved question, serving model, atau kartu refund di dashboard B-7. Istilah pre-refund hanya menyatakan keterbatasan cakupan nilai penjualan/pemenuhan; jangan diubah menjadi metrik refund. Model yang mendukung ledger Scope C tetap berada di scope C.
- Fee dan settlement belum lengkap; jangan mengklaim kontribusi atau rekonsiliasi.
- Data supplier/reseller belum lengkap; jangan menjanjikan analisis pihak tersebut.
- Estimasi laba kotor di dashboard adalah nilai setelah diskon dikurangi biaya snapshot produk; bukan laba bersih.
- **Laba bersih, ROI, ROAS, CAC, LTV, dan settlement bukan keluaran dashboard ini.** Pembelian ulang disebut dalam Scope A, tetapi belum memiliki visual pada empat halaman, sehingga tidak ditambahkan diam-diam.

---

# Metabase — Scope A: Top-up Game

**Tahap:** 17 — Metabase.  
**Status:** Baseline Scope A dan redesign visual LULUS TEKNIS pada 20 Oktober 2026; dashboard bisnis ID 2 telah diarsipkan. Permukaan aktif adalah [dashboard analitik Game Commerce ID 4](http://localhost:13000/dashboard/4) (tahap B-7 disetujui 16 November 2026, 4 tab, 35 kartu query, 7 catatan teks) dan satu [dashboard monitoring CDC ID 3](http://localhost:13000/dashboard/3) dengan tiga kartu. Rancangan visual dan arsitektur 4 tab didokumentasikan pada [standar dashboard](23-dashboard-design-and-visualization.md#7-cetak-biru-revisi-dashboard-game-commerce-analytics-4-tab-metabase). Review visual dan validasi operasional dilakukan pengguna.
**Batas:** bagian 1–5 mendokumentasikan baseline historis; bagian 7 menerangkan desain visual Scope A yang menjadi fondasi, bukan dashboard aktif tersendiri. Rumus KPI, grain, populasi dan filter tidak berubah tanpa persetujuan. Detail E2E A/B/C ada di [panduan praktik](24-e2e-review-and-testing-guide.md#0-review-e2e-portofolio-ab-c-saat-ini) dan [C-6f](11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-ab-c-29-oktober-2026).

**Catatan versi:** bagian 1–5 di bawah menyimpan baseline Tahap 17 dan bukti historisnya. Penyajian aktif sejak 20 Oktober mengikuti bagian **7 — Redesign**; jumlah/jenis kartu dan default filter lama telah digantikan oleh bagian tersebut. Tidak ada perubahan kontrak KPI.

## 1. Keputusan dan alasan teknis

| Area | Rancangan Tahap 17 | Alasan dan batas |
|---|---|---|
| Image | `metabase/metabase:v0.63.18.x` | Tag rilis resmi Metabase 63.18, bukan `latest`. ClickHouse driver sudah termasuk pada Metabase 54+. |
| Penyimpanan aplikasi | H2 lokal pada volume Docker `metabase_data` | Dokumentasi Metabase menyebut H2 sebagai default untuk demo lokal. Volume menjaga akun, pertanyaan, dan dashboard saat container dibuat ulang. H2 bukan pilihan produksi; cadangkan volume sebelum upgrade atau pemindahan. |
| Data warehouse | ClickHouse `gold` melalui jaringan Compose, HTTP port 8123 | Metabase hanya membaca model serving; tidak diarahkan ke Bronze/Silver atau OLTP. |
| Identitas data | `metabase_reader` | Hak terbatas ke tabel Gold dan metadata katalog yang diperlukan untuk discovery; tidak memakai `porto_admin`. |
| Batas query | `readonly=2` dengan GRANT terbatas, maksimal 60 detik, 512 MiB, 2 thread | Driver Metabase perlu mengubah setting query saat menjalankan `SELECT`. Mode 2 tetap mengizinkan query baca dan perubahan setting, bukan DDL/DML; GRANT tetap hanya memberi SELECT pada Gold dan metadata katalog. Batas setting ditegakkan melalui constraints. |
| Jaringan/port | Host loopback `127.0.0.1:13000`; jaringan Compose `project-local` | Hanya untuk akses lokal. Tidak ada port publik atau koneksi hosted. |
| Service aktif | Profile `metabase`: Kafka, ClickHouse, Metabase | Kafka tetap dependency ClickHouse. OLTP, Debezium/Connect, dan seluruh service Airflow tidak diaktifkan. DAG tetap pause. |
| Zona waktu | Runtime Metabase `Asia/Jakarta` | Selaras dengan kalender laporan WIB di KPI Scope A. `zona_asal` tetap dimensi transaksi dari Gold. |

Driver ClickHouse Metabase dipelihara sebagai driver resmi dan telah menjadi bagian bundle Metabase sejak versi 54. Image 63.18 dipilih dari rilis resmi yang tersedia saat tahap dimulai. Lihat [rilis Metabase 63.18](https://github.com/metabase/metabase/releases) dan [panduan koneksi ClickHouse](https://www.metabase.com/docs/latest/databases/connections/clickhouse).

H2 dipilih untuk demonstrasi lokal agar tahap ini tidak menambah service PostgreSQL, image, container, atau volume database baru. Jika kebutuhan berubah menjadi deployment bersama/produksi, gunakan PostgreSQL khusus untuk aplikasi Metabase dan migrasikan metadata H2 mengikuti panduan resmi Metabase.

## 2. Batas akses ClickHouse

Konfigurasi `docker/clickhouse/users.d/metabase-reader.xml` mendefinisikan akun `metabase_reader` secara statis. Hak data hanya `SELECT` pada `gold.*`; hak baca metadata dibatasi ke `system.columns`, `system.tables`, dan `system.databases` untuk sinkronisasi katalog Metabase. Profil membatasi query ke mode baca, durasi, memori, dan thread. Akun admin ClickHouse tidak disimpan di Metabase.

Kredensial dihasilkan untuk lokal dan disimpan pada `.secrets/metabase_clickhouse_password`, yang dikecualikan dari Git oleh `.gitignore`. Berkas konfigurasi server hanya menyimpan hash SHA-256. Jangan salin isi secret ke dokumen, prompt, log, atau dashboard.

Kriteria verifikasi akses:

1. Autentikasi sebagai `metabase_reader` berhasil dan model Gold dapat ditemukan/dibaca.
2. `SHOW GRANTS` membuktikan tidak ada hak tulis atau akses data ke `bronze`/`silver`.
3. Pemeriksaan berizin baca ke model Gold berhasil; tidak menjalankan DDL atau DML.

## 3. Rancangan pertanyaan dan dashboard

Dashboard yang dibuat: **Ruang kendali bisnis — Scope A Top-up Game**. Tabel Gold tetap menjadi satu-satunya sumber pertanyaan; definisi metrik mengikuti [KPI Scope A](../scopes/scope-a-topup-game/README.md#9-kpi-dan-kebutuhan-analitik).

| Kartu/pertanyaan | Visualisasi dan grain | Tabel Gold | Metrik yang divisualkan | KPI |
|---|---|---|---|---|
| 01 — Penjualan harian | Line; nilai penjualan per tanggal WIB dengan `sistem_sumber` sebagai seri | `gold.penjualan_harian` | Tren nilai penjualan; hasil query juga menyertakan jumlah order dan AOV berbobot untuk detail pertanyaan | KPI-01, KPI-04 |
| 02 — Penjualan produk harian | Bar horizontal; 10 produk teratas berdasarkan nilai, label gabungan layanan/produk/denominasi dan sumber | `gold.penjualan_produk_harian` | Nilai item dibayar; jumlah unit dan order tetap disertakan dalam hasil | KPI-05 |
| 03 — Kinerja pembayaran | Line; tanggal WIB dan sistem sumber | `gold.pembayaran_harian` | Tingkat sukses attempt terminal, konversi pembayaran per order, dan rasio retry; rasio dihitung ulang secara berbobot setelah agregasi wilayah/metode | KPI-02 |
| 04 — Kinerja pemenuhan | Line; tanggal WIB dan sistem sumber | `gold.pemenuhan_harian` | Tingkat sukses item terminal; success rate dihitung sebagai sukses dibagi sukses + gagal akhir, tanpa item unresolved. Durasi rata-rata dibobot jumlah item sukses dan tetap tersedia pada hasil kartu | KPI-03 |
| 05 — Pelanggan baru yang kembali belanja dalam 30 hari | Bar; bulan pembelian pertama dan sistem sumber | `gold.pembelian_ulang_kohor_30_hari` | Tingkat pembelian ulang 30 hari; perhitungan hanya memakai bulan dengan masa pengamatan lengkap | KPI-06 |
| 06 — Nilai rata-rata pesanan (AOV) | Line; AOV per tanggal WIB dengan `sistem_sumber` sebagai seri | `gold.penjualan_harian` | Nilai pesanan dibayar dibagi jumlah pesanan dibayar (`aov_idr`); dipisah agar skala rupiah per pesanan terbaca | KPI-04 |
| Perbandingan sumber OLTP | Kelima tabel Gold sesuai metrik | MySQL dan PostgreSQL ditampilkan sebagai seri/kelompok terpisah; tidak dihitung sebagai satu total bisnis kanonis | Pemisahan teknis sumber |

Dashboard ID 2 dan enam pertanyaan (ID 40–45) tersimpan di H2 volume `metabase_data`. Filter dashboard memakai Field Filter: tanggal WIB dan sistem sumber pada keenam kartu; wilayah asal pada penjualan harian, penjualan produk harian, pembayaran harian, dan AOV. Pemenuhan dan pembelian ulang tidak memiliki filter wilayah karena tabel Gold-nya tidak menyediakan dimensi tersebut. Ketiganya diuji dengan parameter nyata; perubahan filter wilayah mengubah agregat penjualan dari Rp290.000/18 pesanan tanpa filter menjadi Rp190.000/10 pesanan (Asia/Jakarta), Rp40.000/4 pesanan (Asia/Makassar), dan Rp60.000/4 pesanan (Asia/Jayapura). Kartu pembelian ulang menggunakan ringkasan per bulan: filter tanggal satu hari dapat menghasilkan nol baris bila tidak mencakup tanggal pertama bulan pembelian pertama. Definisi Field Filter menjaga filter opsional tetap terikat ke metadata field, sesuai [panduan resmi Metabase](https://www.metabase.com/docs/latest/questions/native-editor/field-filters). Status pembayaran pending/unknown tidak dimasukkan ke denominator terminal; bulan dengan masa pengamatan yang belum lengkap tidak dimasukkan ke perhitungan tingkat pembelian ulang. KPI-07 (estimasi laba kotor) ditunda pada baseline Scope A; estimasi laba kotor berbasis snapshot untuk dashboard B-7 mengikuti kontrak PRD Bagian 18.

## 4. Compose dan operasi lokal

Service Metabase memakai profile `[metabase]`, volume named `metabase_data`, batas 1 GiB RAM/1 CPU, dan health check `/api/health`. Profile ini juga mengaktifkan Kafka dan ClickHouse sebagai dependency, tanpa mengaktifkan service lain.

Start tahap: `docker compose --profile metabase up -d metabase`.  
UI lokal: `http://localhost:13000`.  
Stop normal: `docker compose --profile metabase stop metabase clickhouse kafka`.

Jangan menjalankan `down -v`; volume `metabase_data` berisi metadata aplikasi dan volume ClickHouse/Kafka mempertahankan data scope. Jadwal Airflow tidak diaktifkan. Uji ini tidak menjalankan generator, connector, DAG, DDL OLTP, atau load dbt.

## 5. Pemeriksaan dan gate

| Kriteria | Bukti | Status |
|---|---|---|
| Compose valid; profile hanya mengaktifkan Kafka, ClickHouse, Metabase | `docker compose --profile metabase config --quiet` dan daftar service | LULUS — validasi statis |
| XML user valid | Parser XML Python standard library | LULUS — validasi statis |
| Profile Compose hanya Kafka, ClickHouse, Metabase; service sehat | Compose profile dan healthcheck ketiga service | LULUS; ketiganya sehat |
| Metabase mengakses Gold dan katalog hanya menampilkan schema gold | Validasi koneksi; katalog schema Metabase | LULUS; hanya schema `gold` terlihat |
| Query pertanyaan dashboard berhasil setelah visualisasi | Enam kartu menghasilkan 4/4/4/4/2/4 baris tanpa filter. Kartu penjualan dan AOV berbentuk line terpisah agar tren omzet dan nilai rata-rata per pesanan terbaca pada skala masing-masing; produk berupa bar horizontal; pembayaran/pemenuhan line; pembelian ulang bar. | LULUS |
| Filter tanggal WIB, sumber, dan wilayah | Tanggal dan sumber diuji pada semua enam kartu yang memiliki parameter; sumber `mysql` mengurangi hasil sesuai grain. Filter wilayah diuji pada empat kartu yang memiliki tag wilayah; agregat penjualan berubah menjadi Rp190.000/10 order (Jakarta), Rp40.000/4 (Makassar), Rp60.000/4 (Jayapura), dibanding baseline Rp290.000/18. Rentang satu hari dapat menghasilkan 0 baris karena ringkasan disimpan per bulan pembelian pertama. | LULUS dengan batas semantik ringkasan bulanan |
| Pembatasan hak akses | Query langsung sebagai `metabase_reader`: `SELECT count()` pada `gold.penjualan_harian` berhasil dan mengembalikan 12; query ke tabel valid `silver.pesanan_terkonformasi` ditolak HTTP 403. GRANT hanya SELECT Gold dan metadata katalog terbatas; tidak diberikan hak DDL/DML. Tidak ada probe tulis terhadap Gold. | LULUS; akses Silver ditolak dan DDL/DML tidak dijalankan |
| Database contoh bawaan Metabase | `Sample Database` bawaan tidak dipakai oleh dashboard/pertanyaan proyek; dibiarkan sebagai contoh aplikasi yang tidak terhubung ke laporan proyek. | LULUS; tidak perlu menghapus metadata bawaan |
| Kapasitas resource dan stop normal | Saat aktif Metabase sekitar 945 MiB/1 GiB, ClickHouse 692 MiB/1 GiB, Kafka 406 MiB/640 MiB; RAM bebas host sekitar 0,67 GiB. Ketiga service dihentikan normal; `docker compose ps` kosong; volume tetap ada. | LULUS dengan batas operasional: profile hanya dinyalakan saat diperlukan dan dihentikan setelah sesi |

**Status gate Tahap 17 (historis): LULUS untuk dashboard dan query baca-saja.** Rancangan awal menggunakan dashboard ID 2 dengan enam kartu; ID 2 kini diarsipkan. Untuk output aktif, buka [dashboard analitik Game Commerce ID 4](http://localhost:13000/dashboard/4) (4 tab B-7) dan [monitoring CDC ID 3](http://localhost:13000/dashboard/3). Bukti dan nilai release terkini ada di C-6f dan B-7.

### Pemulihan akses lokal (15 Oktober 2026)

Setelah pengguna membuka dashboard, browser melaporkan situs tidak dapat dijangkau karena profile telah dihentikan saat checkpoint Tahap 17. Start berikutnya gagal saat Metabase mendeteksi Liquibase migration lock pada H2. Mengikuti [panduan pemecahan masalah resmi Metabase](https://www.metabase.com/docs/latest/troubleshooting-guide/loading-from-h2), volume `porto-dwh_metabase_data` dicadangkan ke `.secrets/metabase-repair-backup-2026-10-15/` (folder lokal yang diabaikan Git), lalu perintah `migrate release-locks` dijalankan pada path database yang benar: `/metabase-data/metabase/metabase`. Metabase kemudian menyelesaikan migrasi dan `/api/health` memberi HTTP 200; browser menampilkan halaman login dengan redirect kembali ke dashboard. Profile Metabase, ClickHouse, dan Kafka **saat ini dibiarkan menyala atas permintaan pengguna** agar dashboard dapat dibuka. Cadangan H2 dipertahankan sampai pemulihan dinilai aman oleh pengguna.

## 6. Sumber resmi

- [Running Metabase on Docker](https://www.metabase.com/docs/latest/installation-and-operation/running-metabase-on-docker) — image dan pilihan aplikasi database untuk demo lokal.
- [Configuring the Metabase application database](https://www.metabase.com/docs/latest/installation-and-operation/configuring-application-database) — H2 untuk demo lokal dan PostgreSQL rekomendasi produksi.
- [ClickHouse Metabase driver](https://github.com/ClickHouse/metabase-clickhouse-driver) — driver kini dipaketkan dalam Metabase 54+.
- [ClickHouse access control](https://github.com/ClickHouse/clickhouse-docs/blob/main/docs/guides/sre/user-management/index.md) — RBAC, SQL grants, dan konfigurasi pengguna.

## 7. Redesign — 20 Oktober 2026

**Tahap aktif:** perbaikan penyajian dashboard Scope A, disetujui langsung pengguna. Tujuan: dashboard informatif, alur baca jelas, interaksi bermakna, dan tabel pendukung di bawah. Scope B/C tidak dibuka. Metrik tidak boleh berubah tanpa persetujuan pengguna.

Panduan umum yang diterapkan adalah `build-dashboard` dan `visualize-data`, melalui [standar lintas scope](23-dashboard-design-and-visualization.md). Pada 20 Oktober keduanya dipakai sebagai referensi baca; pada 21 Oktober penempatannya diperbaiki menjadi skill proyek lengkap di `.agents/skills/`, pada commit OpenAI yang sama, tanpa plugin/CLI/dependency runtime tambahan. Koreksi penempatan ini tidak mengubah dashboard atau metrik. Eksekusi redesign memakai API instance Metabase lokal sesuai OpenAPI instance, dan browser untuk QA. Tidak memakai skill transformasi Metabase atau mengubah pipeline/dbt.

### Susunan dan peta visual

| Bagian | Pertanyaan / penyajian | Query / batas |
|---|---|---|
| Pembuka + filter | Apa cakupan dashboard dan data yang dipilih? | Scope A, data sintetis, kalender WIB. Sumber wajib satu; default `mysql`, dapat diganti `postgresql`. Wilayah memiliki daftar Jakarta/Makassar/Jayapura. |
| Ringkasan | Berapa nilai dan jumlah pesanan dibayar serta AOV periode terpilih? | Kartu 46/47/48: `sum(nilai_pesanan_dibayar_idr)`, `sum(jumlah_pesanan_dibayar)`, dan pembagian kedua agregat tersebut. Filter sama dengan penjualan. Presisi mata uang mengikuti query/Decimal yang sudah ada; tampil nol desimal. |
| 01 — Penjualan dan nilai pesanan | Bagaimana perbandingan tanggal yang tersedia? | Kartu asli 40/45, batang berdampingan dalam layout 14/10 kolom. Hanya tiga tanggal tersedia; sumbu kategori tidak menyiratkan nilai nol pada tanggal tanpa data. |
| 02 — Kontribusi produk | Produk mana menghasilkan nilai item dibayar terbesar? | Kartu asli 41, batang horizontal selebar dashboard; query ranking top-10 tetap. Nama lengkap dan nilai/unit/pesanan di tabel. Tidak menyamakan ranking nilai dengan ranking unit. |
| 03 — Pembayaran dan pemenuhan | Bagaimana tingkat sukses percobaan dan item terminal? | Kartu asli 42/43, dua grafik persentase; denominator dijelaskan di dekat grafik. Pemenuhan tidak memiliki wilayah dan tetap mencakup seluruh wilayah. Konversi pembayaran dan retry tidak dihapus; tetap tersedia di tabel. |
| 04 — Angka di balik grafik | Berapa angka tepat setiap tanggal/produk? | Kartu 49/50/51/52 memakai salinan **identik** query 40/41/42/43, tanpa join antargrain. Penjualan/AOV, produk, tiga rasio pembayaran, durasi dan percobaan pemenuhan. |
| 05 — Pelanggan kembali belanja | Apakah pelanggan baru sudah melewati masa pengamatan 30 hari? | Kartu asli 44 diubah dari grafik kosong menjadi tabel; query tetap. Dua pelanggan per sumber kembali belanja, tetapi pelanggan yang pertama kali belanja pada Oktober belum menyelesaikan masa pengamatan: penanda 0 dan rasio `NULL`, bukan 0% atau 100%. Tanggal mengacu pada bulan pembelian pertama; wilayah tidak berlaku. |

Dashboard 2 adalah dashboard historis Scope A dan diarsipkan pada 28 Oktober 2026. Analitik aktif dipusatkan pada satu [dashboard e-commerce A/B/C ID 4](http://localhost:13000/dashboard/4?id_rilis=3b970ab707f413bb7ef645d7&sumber_data=mysql) dengan 15 kartu dan release eksplisit; seluruh kartu diverifikasi via API untuk MySQL dan PostgreSQL. Pemeriksaan visual desktop/mobile terdahulu menguji desain/layout, sedangkan nilai release terkini dapat ditinjau pengguna pada URL aktif. Bukti terbaru ada di [C-6f](11-technical-stage-plan.md#c-6f--release-dan-verifikasi-e2e-lokal-ab-c-29-oktober-2026). Dashboard monitoring ID 3 tetap terpisah.

### Bukti pemeriksaan

Pemeriksaan runnable: `python scripts/verify_scope_a_dashboard.py` dari root proyek. Script hanya membaca konfigurasi dan menjalankan SELECT melalui Metabase. Memerlukan instance lokal yang aktif, kredensial lokal yang sudah ada, serta baseline di `.secrets/dashboard-redesign-2026-10-20/`. Kredensial tidak dicetak.

| Pemeriksaan | Hasil |
|---|---|
| Kontrak metrik | Keenam `dataset_query` asli 40–45 sama persis dengan baseline; query empat tabel sama persis dengan grafik pasangannya. |
| MySQL, seluruh tanggal/wilayah | Rp205.000; 13 pesanan; AOV tampilan Rp15.769. |
| PostgreSQL, seluruh tanggal/wilayah | Rp205.000; 13 pesanan; AOV tampilan Rp15.769. Tidak dijumlahkan dengan MySQL. |
| MySQL, Jakarta | Rp130.000; 7 pesanan; AOV tampilan Rp18.571. |
| MySQL, 14 Oktober | Rp85.000; 5 pesanan; AOV Rp17.000. |
| MySQL, 1 Januari tanpa data | Tidak ada baris grafik/tabel; penjualan dan AOV `NULL`, jumlah pesanan 0. Tidak memaksa data kosong menjadi penjualan nol. |
| Filter dan rekonsiliasi | Lima skenario × 13 kartu selesai tanpa error; tabel/grafik sama, ringkasan periode cocok. Toleransi cek AOV maksimal Rp1 mengikuti presisi Decimal pembagian native dan tampilan nol desimal; tidak mengganti rumus dengan rata-rata AOV harian. |
| Browser | Tampilan 1280×720: ringkasan, seluruh grafik dan tabel diperiksa. Pilihan sumber, wilayah dan rentang tanggal dicoba; gabungan PostgreSQL + Jakarta + 14 Oktober menampilkan Rp60.000 / 3 pesanan / AOV Rp20.000. Reset mengembalikan MySQL dan seluruh tanggal/wilayah. |
| Menu tabel | Dialog unduh `.csv`, `.xlsx`, `.json` tersedia; tidak mengklaim file ekspor telah diunduh atau diuji. |
| Resource sesudah regresi | Metabase 938,8 MiB/1 GiB; ClickHouse 977,1 MiB/1 GiB; RAM host bebas 1.243,9 MiB. Snapshot sesaat, bukan bukti kapasitas multiuser atau benchmark. Tidak mengubah limit/service. |

**Batas QA:** ukuran laptop 1280×720 terverifikasi; viewport sempit/mobile belum diverifikasi pada revisi ini. Tidak ada data sintetis baru yang dibuat untuk memperbanyak titik grafik. Periode pembelian pertama dengan masa pengamatan 30 hari lengkap belum tersedia untuk membuktikan tampilan rasio non-`NULL`. RAM ClickHouse dekat batas; jangan menganggap seluruh stack atau banyak sesi simultan telah diuji.

### Pemulihan dan checkpoint

Baseline dashboard lengkap dan enam kartu berada di `.secrets/dashboard-redesign-2026-10-20/dashboard-before.json` serta `card-40-before.json` sampai `card-45-before.json`. Konfigurasi hasil dan daftar ID kartu tambahan juga disimpan di folder itu; cadangan H2 terdahulu tetap dipertahankan. Pemulihan presentasi dilakukan dengan mengembalikan `name`, `description`, `display`, dan `visualization_settings` keenam kartu dari baseline, kemudian `name`, `description`, `parameters`, `width`, dan layout `dashcards` dashboard dari baseline melalui API lokal yang sama. Jangan menimpa `dataset_query`; keenam query tersebut tidak diubah. Kartu tambahan dapat dibiarkan terlepas; tidak perlu menghapus data atau volume.

**Kriteria historis:** redesign dashboard Scope A lulus teknis; dashboard tersebut kemudian digantikan sebagai output bisnis oleh ID 4. Status release gabungan dan dua dashboard terkini dicatat pada C-6f. Penilaian visual/business terakhir tetap milik pengguna.


## Dashboard monitoring perubahan data

**Kontrak monitoring, dicatat 26 Oktober 2026:** [Scope A · Pemantauan perubahan data](http://localhost:13000/dashboard/3) tetap pada dashboard **3**, collection `Scope A · Pemantauan data`. Dashboard ini tetap menjadi output monitoring CDC; monitoring berisi **tiga kartu data**, dengan sumber dan tabel wajib dipilih; default PostgreSQL/pelanggan. Dashboard analitik bisnis Scope A ID 2 yang disebut pada catatan historis berikutnya telah diarsipkan pada 28 Oktober 2026 dan digantikan dashboard analitik gabungan ID 4.

| Kartu | Pertanyaan yang dijawab | Kapan query dijalankan |
|---|---|---|
| Ringkasan per tabel sumber | Berapa record terkini, peristiwa valid, update, duplikat transport, gagal parse, dan kapan pesan terakhir diterima? | Satu query untuk sumber/tabel terpilih. ID tidak memfilter ringkasan. |
| Data terkini — ID yang dipilih | Apa isi record sekarang? | Setelah ID record diisi; maksimal satu keadaan terkini untuk identitas yang urutannya tunggal dan belum dihapus. |
| Riwayat versi record | Bagaimana record dengan ID yang sama berubah dari A ke B, dengan operasi dan waktunya? | Setelah ID diisi; maksimal 200 peristiwa terakhir, ditampilkan berurutan menurut topik/partisi/offset. |

Tanpa ID, kedua kartu detail meminta filter melalui Metabase dan tidak mengirim SQL detail ke ClickHouse. ID tidak mempunyai nilai default. Histori menyertakan versi, nilai sebelum/sesudah, kolom berubah dan status urutan. Usia pesan terakhir adalah detik sejak pesan diterima, **bukan lag pipeline, SLA atau indikator outage**. Tidak ada threshold sehat/gagal yang diada-adakan. Semua data sintetis dan waktu memakai WIB; identitas pengubah belum dicatat.

### Alasan desain dan batasnya

Satu ringkasan tabel menggantikan hitungan yang diminta berulang lewat banyak kartu; angka monitoring tetap tersedia. Histori detail dibaca hanya ketika satu ID diminta, sehingga pembukaan awal tidak menghitung seluruh histori dan tidak menampilkan penelusuran lintas tabel yang bukan kebutuhan pengguna. Grafik/tabel pendukung berulang dilepas; 12 kartu lama diarsipkan secara reversibel setelah tiga kartu berhasil disimpan. Tidak membuat dashboard pengganti, tabel hasil, cache baru, dependency atau peningkatan limit resource.

Delapan view reguler menyediakan satu kontrak data baca dengan aturan deduplikasi, versi, NULL dan delete yang sama. Bronze tetap menjadi penyimpan histori. Dibanding tabel hasil/materialisasi baru, pilihan ini menghindari salinan persisten dan pengelolaan refresh tambahan yang belum dibutuhkan oleh hasil pengukuran lokal. Konsekuensinya, query tetap menghitung saat dibaca dan biayanya dapat tumbuh bersama data. Ini pilihan terukur untuk workload ini, bukan klaim universal “best practice”. [Dokumentasi view ClickHouse](https://clickhouse.com/docs/reference/statements/create/view) mendukung sifat pembacaan tersebut; alasan pemilihannya berasal dari kebutuhan dan pengujian proyek.

View dibuat saat definisi setup diterapkan; peristiwa baru terlihat setelah CDC masuk Bronze dan pembaca me-refresh. Tidak memerlukan build Airflow/dbt. Dashboard bisnis tetap memakai Gold yang diperbarui melalui Airflow/dbt. Akses `metabase_reader` hanya SELECT ke empat view publik pada [kontrak serving](18-clickhouse-ingestion-scope-a-poc.md#tampilan-data-terkini-dan-histori); tidak mendapat SELECT Bronze atau seluruh schema `pemantauan`. View memakai `DEFINER = porto_admin SQL SECURITY DEFINER`.

### Bukti resource, 26 Oktober 2026

Angka berikut diambil sebelum tambahan kolom label `Nama / record` pada tampilan histori. Label akhir sudah diuji correctness pada 27 Oktober; angka ini bukan pengukuran ulang SQL tampilan terakhir secara persis.

Pengukuran memakai sampel PostgreSQL/pelanggan yang sama, `max_threads=1`, `max_memory_usage=200000000`, `use_query_cache=0`, dijalankan berurutan satu kali. Waktu, pembacaan data, memori query dan CPU diambil dari [ClickHouse system.query_log](https://clickhouse.com/docs/reference/system-tables/query_log). CPU adalah jumlah `UserTimeMicroseconds` dan `SystemTimeMicroseconds`, bukan persentase CPU host.

| Mode pembacaan | Query | Total waktu database | Baris/byte dibaca | Memori query terbesar | Total waktu CPU |
|---|---:|---:|---:|---:|---:|
| Versi lama, dibuka tanpa ID | 15 | 50.424 ms | 2.972 / 1.901.915 | 199.810.434 byte | 17.973.215 µs |
| Versi baru, dibuka tanpa ID | 1 | 785 ms | 182 / 23.211 | 21.115.762 byte | 342.469 µs |
| Versi baru, satu ID dipilih | 3 | 2.225 ms | 362 / 411.458 | 24.274.546 byte | 1.220.927 µs |

Perbandingan ini mengukur pekerjaan yang dihilangkan dari alur awal, **bukan query dengan keluaran yang identik**: versi lama meminta 15 hasil luas, versi baru meminta satu ringkasan dan menunda dua detail hingga ID dipilih. Total waktu database adalah penjumlahan query serial, bukan waktu pemuatan browser. Cache hasil query dimatikan tetapi cache filesystem tidak dikosongkan; cache hangat, startup dan beban host dapat memengaruhi angka. Ini satu sampel lokal, bukan benchmark kapasitas multiuser, volume besar atau SLA. Memori di tabel adalah memori query terbesar, bukan RAM seluruh container; limit/service tidak dinaikkan. Pada alur detail, ID dipilih pada record pelanggan yang mempunyai dua versi.

### Pemeriksaan correctness dan operasi

Hash nilai 12 tabel Bronze dan empat view publik identik sebelum/sesudah optimasi, selain usia pesan yang sengaja tidak dibandingkan karena bergantung pada waktu. Fixture update NULL/delete/replay/before tidak tersedia/urutan ambigu dan lima tes offline lulus. Verifikasi API: masing-masing sumber memiliki 27 pelanggan terkini dan 45 event valid; contoh ID MySQL/PostgreSQL masing-masing menghasilkan satu keadaan terkini dan dua versi dengan update. Tanpa ID, helper verifikasi membuktikan tidak mengirim request detail. Dashboard 3 tetap dipakai dan 12 kartu usang diarsipkan; penerapan menjaga query dashboard bisnis 2. Pemeriksaan visual akhir dicatat pada [bukti tahap](22-scope-a-end-to-end.md).

Dari root proyek, `python scripts/setup_scope_a_monitoring_dashboard.py` memvalidasi rencana offline tanpa login/perubahan. Tambahan `--apply` menyimpan tiga kartu/layout pada Metabase dan mengarsipkan kartu usang yang dikelola script setelah layout tersimpan; membutuhkan view dan grant yang sudah ada. Untuk verifikasi baca gunakan:

```powershell
python scripts/setup_scope_a_monitoring_dashboard.py --verify --record mysql=UUID_PELANGGAN_MYSQL --record postgresql=UUID_PELANGGAN_POSTGRESQL
```

`python` menjalankan helper; `--verify` menjalankan SELECT melalui kartu tersimpan tanpa mengubah metadata. Setiap `--record` memasangkan sumber dengan UUID pelanggan nyata pada sumber tersebut; ganti kedua placeholder dengan ID yang mempunyai perubahan agar versi dan update dapat diuji. Ini tidak menambah pelanggan atau menjalankan generator. Helper memakai standard library sehingga venv tidak wajib; Metabase/ClickHouse harus aktif. Kredensial dibaca dalam memori dari `.secrets/metabase_admin_credentials`, tidak dicetak.

---

# Kontrak Desain UI Metabase — Game Commerce Analytics

**Status:** Acuan implementasi visual untuk revisi B-7. Tujuan, kebutuhan, dan definisi bisnis mengikuti [PRD](../non-technical/06-prd.md#18-dashboard-analitik-game-commerce--b-7); detail visual dan filter mengikuti [standar dashboard](23-dashboard-design-and-visualization.md). Jika ada perbedaan makna bisnis, PRD yang berlaku.

## Tujuan

Membuat dashboard lokal Metabase mudah dipindai oleh pemilik bisnis, tim komersial, dan tim operasional. Tampilkan empat halaman yang sudah ditetapkan, format Rupiah yang terbaca, tabel rincian selebar area dashboard, serta konteks seperlunya tanpa panel penjelasan teknis yang mendominasi.

## Susunan halaman (Arsitektur Piramida 4-Layer)

Pertahankan empat tab dan urutan berikut, dengan alur baca kiri ke kanan dan atas ke bawah (ringkas ke rinci) pada setiap tab:

1. **Layer 1: Filter Bar (paling atas):** filter global di baris atas dengan urutan prioritas kiri ke kanan.
2. **Layer 2: KPI Cards:** 5 kartu metrik ringkas sejajar satu baris sebagai jawaban cepat atas pertanyaan bisnis utama.
3. **Layer 3: Visualisasi & Panel Diagnostik:** kombinasi grafik dan tabel ringkas diagnostik (kiri ke kanan, 12+12 kolom atau 24 kolom) untuk membaca tren, perbandingan, dan kandidat pemeriksaan.
4. **Layer 4: Data Tabular Paling Bawah:** tabel rincian selebar penuh (24 kolom) di bagian paling bawah setiap tab untuk verifikasi angka dan unduh CSV/Excel.

Rincian susunan empat tab (selaras persetujuan pengguna 16 Desember 2026: satu kebenaran grain per halaman, visualisasi dulu, dan 1 tabel detail utama di Layer 4):

1. **Ringkasan Bisnis:** Layer 2: 5 KPI (`Penjualan dibayar`, `Pesanan dibayar`, `Rata-rata nilai pesanan`, `Keberhasilan pembayaran`, `Keberhasilan pemenuhan`). Layer 3: tren harian nilai & pesanan (12+12), lalu `Top game / layanan menurut nilai dibayar` dan panel diagnostik `Pesanan belum selesai per game / layanan`. Layer 4: 1 tabel utama `Kinerja produk` (`Pembelian ulang per cohort 30 hari` dikeluarkan dari Tab 1 agar alur transaksi dan operasional fokus).
2. **Analisis Produk:** Layer 2: 5 KPI (`Penjualan produk`, `Estimasi laba kotor`, `Margin produk`, `Unit terjual`, `Jumlah produk bermargin di bawah 10%`) agar KPI dan breakdown memakai satuan aditif yang sama. Layer 3: `Estimasi margin per produk` dan panel diagnostik `Produk dengan margin di bawah 10%`, lalu `Top 10 produk terlaris menurut unit terjual`. Layer 4: 1 tabel gabungan `Produk dan denominasi` (memuat unit terjual, pesanan unik, nilai, biaya, est. laba, dan margin).
3. **Pembayaran & Pemenuhan:** Layer 2: 5 KPI (`Total percobaan bayar`, `Keberhasilan pembayaran`, `Pembayaran gagal`, `Keberhasilan pemenuhan`, `Pesanan dibayar belum selesai`). Layer 3: `Perjalanan pesanan` (funnel) dan `Percobaan pembayaran per metode` (sukses vs gagal), lalu `Durasi pemenuhan berhasil` dan panel diagnostik `Kode alasan gagal per metode`. Layer 4: 1 tabel operasional utama `Rincian pesanan belum selesai`.
4. **Analisis Promo:** Layer 2: 5 KPI (`Pesanan promo`, `Diskon promo`, `Penjualan promo`, `Estimasi laba kotor promo`, `Margin promo`). Layer 3: `Perbandingan penjualan dan laba: dengan promo vs tanpa promo` dan `Penjualan dan diskon per program promo`. Layer 4: 1 tabel utama `Rincian promo dan biaya`.

Gunakan hierarki dan grid Metabase yang seimbang. Letakkan tabel rincian utama selebar grid dashboard (24 kolom) di Layer 4 agar nama, angka, dan kolom penting dapat dibaca dan diekspor tanpa pemotongan yang tidak perlu. Kartu KPI sejajar 1 baris di Layer 2.

## Format angka dan bahasa

- Tampilkan nilai uang dengan awalan **Rp** dan pemisah angka yang lazim untuk pembaca Indonesia. Hilangkan akhiran teknis `(IDR)` dari judul yang tampil kepada pengguna; gunakan nama bisnis seperti “Penjualan dibayar” atau “Nilai setelah diskon”.
- Pertahankan unit yang sesuai untuk jumlah, persentase, poin persentase, dan durasi. Jangan membulatkan sampai menyesatkan atau mengubah nilai sumber.
- Pakai judul dan label berbahasa bisnis. Pertahankan istilah teknis hanya jika diperlukan untuk membedakan makna, lalu jelaskan singkat di dekat visual.

## Catatan dan batas interpretasi

Hapus kartu teks besar yang mengulang cara kerja query, grain internal, atau pemetaan filter. Jangan menghilangkan konteks yang mencegah salah baca: ringkas menjadi subtitle, deskripsi, tooltip, atau catatan pendek pada visual terkait. Contohnya, jelaskan bahwa nilai penjualan belum dikurangi pengembalian dana, daftar pesanan belum selesai mengikuti kondisi terbaru saat data diperbarui, dan tabel promo/nonpromo tetap membandingkan seluruh promo walaupun satu kode promo dipilih. Hindari paragraf teknis terpisah pada setiap tab.

Tampilkan kondisi “tidak ada data”, biaya belum lengkap, atau penyebut nol hanya ketika kondisi tersebut benar pada hasil yang sedang ditampilkan. Jangan mengganti nilai yang dapat dihitung dengan “belum tersedia”. Data contoh pada desain hanya ilustrasi.

## Batas kontrak

Perubahan ini berfokus pada tata letak dan penyajian. Pertahankan query dan definisi yang telah disetujui: formula, grain, populasi, pengecualian, denominator, waktu acuan, dan cakupan filter. KPI yang sudah tercantum pada rancangan bisnis boleh dipulihkan bila sebelumnya belum muncul pada dashboard; pemulihan itu bukan penambahan KPI baru. Perubahan query yang diperlukan untuk menampilkan KPI yang telah disetujui harus tetap mengikuti definisinya dan dicocokkan dengan kontrak serta hasil yang diharapkan. Jangan membuat KPI baru, menganggap NULL sebagai nol, menjumlahkan sumber `mysql` dan `postgresql`, atau menyimpulkan sebab-akibat/ROI dari perbandingan deskriptif. Jika penyesuaian memerlukan perubahan makna metrik yang telah disetujui, hentikan bagian tersebut untuk keputusan pengguna.

## Kriteria penerimaan visual

- Empat tab tampil dalam urutan dan nama yang ditetapkan, dengan alur baca ringkasan → analisis → rincian.
- Nilai uang tampil dengan awalan Rp; judul dan label tidak menonjolkan akhiran `(IDR)`.
- Tabel utama menggunakan lebar penuh grid dan tetap dapat dibaca pada viewport laptop.
- Kartu penjelasan teknis berulang tidak tampil; konteks bisnis penting tetap dekat dengan metrik atau tabel terkait.
- Filter aktif, cakupan, dan batas data mudah dikenali tanpa mengubah perilaku filter atau metrik.
- Seluruh kartu selesai dimuat tanpa error; nilai tabel/grafik dan query cocok dengan baseline serta kontrak yang dirujuk di atas.
- Catat ukuran viewport yang benar-benar diperiksa, keterbatasan visual, dan bukti hasil pada dokumen Metabase Scope A.
