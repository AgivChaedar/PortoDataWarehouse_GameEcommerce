# ADR-001: Bronze source-shaped CDC history

**Status:** **Arah DISETUJUI pengguna pada 2026-10-10 dan ditegaskan kembali pada 2026-10-15; implementasi kolom source-aligned diterapkan 2026-10-20.** Detail bukti runtime berada di [catatan end-to-end](../22-scope-a-end-to-end.md).  
**Tahap terkait:** 5 — Arsitektur ClickHouse Medallion untuk Scope A — Top-up Game.  
**Dokumen terkait:** [arsitektur dan standar](../02-architecture-and-standards.md), [keputusan dan roadmap](../../project/00-decisions-and-roadmap.md).

## Konteks

Portofolio memiliki dua OLTP sintetis independen, MySQL dan PostgreSQL, dengan kontrak bisnis yang dirancang setara. Pengguna ingin Bronze mempertahankan bentuk tabel sumber dan histori perubahan CDC agar perubahan dapat ditelusuri untuk analisis. Identitas UUID pada kedua sumber tidak boleh dianggap global unik tanpa identitas sumber.

Ada dua kebutuhan berbeda:

1. Mempertahankan tabel dan kolom domain yang mengikuti struktur sumber.
2. Menyimpan lebih dari satu versi row saat terjadi perubahan.

Karena histori disimpan, Bronze tidak akan memiliki jumlah row yang sama dengan keadaan terkini OLTP. “1:1” pada keputusan ini berarti pemetaan tabel/kolom per entitas atau kontrak logis, bukan kesamaan jumlah row fisik.

## Keputusan

1. Bronze menyimpan histori perubahan CDC secara append-only, dekat dengan bentuk row sumber.
2. Untuk entitas yang memiliki nama, tipe logis, dan semantik kolom yang setara di MySQL dan PostgreSQL, gunakan satu tabel Bronze per entitas logis dan tambahkan `sistem_sumber` untuk membedakan asal event.
3. Tambahkan metadata teknis CDC secukupnya, dengan penamaan mengikuti standar bahasa proyek, termasuk operasi, posisi/urutan sumber, waktu perubahan, waktu penerimaan, serta penanda snapshot.
4. Gunakan `MergeTree` sebagai engine histori Bronze. Engine ini mempertahankan event sebagai baris histori; Bronze tidak memakai `ReplacingMergeTree` untuk melebur versi satu entitas menjadi kondisi terakhir.
5. Silver dapat membangun model histori terkurasi dan model keadaan terkini secara terpisah. Engine fisik Silver belum diputuskan.
6. Untuk data sintetis portofolio, pertahankan kolom kontak sintetis di Bronze agar capture tetap source-aligned. Jangan teruskan nama/email ke Silver atau Gold secara default; akses Bronze dibatasi ke pipeline dan pengelola yang membutuhkannya.

**Klarifikasi keputusan pengguna (15 Oktober 2026):** bentuk source-aligned + metadata + `sistem_sumber` sudah disetujui dan bukan keputusan terbuka. Satu tabel Bronze per entitas logis tetap digunakan bila kontrak MySQL/PostgreSQL setara. POC Tahap 14 menyimpan envelope JSON dan metadata transport; pada 20 Oktober tindak lanjut aditif menambahkan 86 kolom domain bertipe di 12 tabel, mempertahankan envelope dan histori. Verifikasi dan batasnya dicatat pada [catatan streaming CDC Bronze](../04-streaming-cdc-bronze.md).

## Bentuk event dan batas keputusan

Kolom domain Bronze mewakili row sesudah perubahan untuk snapshot/create/update. Untuk delete, event harus tetap dapat menandai penghapusan dan mempertahankan nilai sebelum hapus yang tersedia. Dukungan lengkap untuk data `before`, format payload, metadata posisi khusus connector, pemetaan tipe, dan kontrak penghapusan ditetapkan setelah versi Debezium/connector dipilih dan event uji diperiksa.

Jika schema dua sumber berbeda secara material, jangan memasukkan keduanya ke tabel bersama dengan konversi diam-diam. Tinjau tabel terpisah atau kontrak konformasi dahulu. Posisi sumber hanya membandingkan urutan dalam sumber masing-masing; tidak membentuk urutan global lintas MySQL dan PostgreSQL.

## Alasan

- Mempertahankan nama dan semantik entitas sumber membantu lineage dan membuat Bronze mudah ditelusuri kembali ke OLTP.
- Kolom `sistem_sumber` menghindari benturan UUID serta mempertahankan pemisahan dua stream sintetis independen tanpa menggandakan semua tabel bila kontraknya setara.
- Histori append-only mendukung analisis perubahan yang benar-benar tercatat di OLTP. `MergeTree` sesuai dengan tujuan ini; `ReplacingMergeTree` mempunyai semantik penggantian versi saat background merge sehingga lebih tepat dinilai untuk kondisi terkini, bukan histori kanonis. [ClickHouse CDC dengan PostgreSQL](https://clickhouse.com/blog/clickhouse-postgresql-change-data-capture-cdc-part-1).
- Debezium menyediakan event perubahan dengan operasi, before/after, dan metadata sumber, tetapi kelengkapan pre-image bergantung pada konfigurasi/kemampuan database. [Debezium PostgreSQL](https://debezium.io/documentation/reference/stable/connectors/postgresql.html), [Debezium MySQL](https://debezium.io/documentation/reference/stable/connectors/mysql.html).

## Konsekuensi dan risiko

- Key analitik untuk satu row sumber minimal `(sistem_sumber, id)`; identitas event juga perlu memasukkan posisi/metadata perubahan yang stabil.
- `MergeTree` tidak menegakkan keunikan event. Retry/replay dapat menghasilkan duplikasi; deduplikasi/idempotensi harus dirancang dan dibuktikan pada tahap CDC/Silver.
- Histori tumbuh lebih cepat daripada tabel keadaan terkini. Retensi, arsip, ukuran lokal, dan kebijakan penghapusan belum diputuskan.
- Bronze menyimpan perubahan data, bukan otomatis seluruh aktivitas pengguna. Aktivitas fraud yang tidak pernah dicatat di OLTP memerlukan event sumber tersendiri. Fraud belum menjadi KPI Scope A yang disetujui.
- Kolom kontak sintetis berada di Bronze tetapi dikeluarkan dari Silver/Gold secara default. Metabase dan konsumen analitik tidak mendapat akses langsung ke Bronze; detail role/privilege aktual diuji saat setup.
- Kebijakan ini hanya untuk data dummy lokal. Untuk data nyata, data minimization mengharuskan tujuan dan kebutuhan setiap kolom dinilai sebelum capture; kolom yang tak diperlukan harus dikecualikan atau dilindungi di area terbatas. [ICO: data minimisation](https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/data-protection-principles/a-guide-to-the-data-protection-principles/data-minimisation/), [NIST SP 800-122: PII confidentiality](https://csrc.nist.gov/pubs/sp/800/122/final).
- `ORDER BY`, partitioning, TTL, format before/after, sink Kafka, dan konfigurasi ClickHouse/connector tidak ditetapkan oleh ADR ini.

## Pemeriksaan sebelum implementasi

- Bandingkan schema MySQL/PostgreSQL untuk setiap entitas dan buktikan kontrak setara.
- Periksa event snapshot/create/update/delete dari kedua connector, termasuk pre-image, source position, waktu sumber, retry dan replay.
- Pastikan hanya data sintetis yang digunakan dan Silver/Gold tidak menerima kolom kontak tanpa requirement yang disetujui.
- Uji role/privilege agar akses Bronze dibatasi ke pipeline/pengelola; tetapkan retensi sebelum demonstrasi jangka panjang.
- Pilih `ORDER BY`, partisi, format payload, retention, dan strategi deduplikasi berdasarkan query, versi ClickHouse, dan resource lokal.
- Jangan menjalankan DDL atau menyalakan service sebelum tahap fisik aktif dan disetujui.
