# Batasan Proyek dan Gerbang Tiap Tahap

**Status:** AKTIF dan berlaku; aturan kerja ditetapkan dan perubahan dicatat pada checkpoint.  
**Cakupan:** berlaku untuk discovery lanjutan, perencanaan, setup, coding, pengujian, dokumentasi, dan demo.  
**Dokumen terkait:** [PRD](../non-technical/06-prd.md), [discovery dan keputusan terbuka](../project/00-discovery-and-open-decisions.md), [roadmap](../project/03-planning-roadmap.md).

## 1. Prinsip sumber kebenaran

- PRD [`docs/non-technical/06-prd.md`](../non-technical/06-prd.md) adalah acuan utama tujuan bisnis, kebutuhan, scope, pertanyaan dashboard, definisi metrik yang disetujui, dan acceptance. Dokumen teknis menurunkan implementasi dari PRD dan tidak boleh mengubah maknanya. Tujuan/batas bisnis tetap berasal dari keputusan pengguna yang tercatat; rekomendasi agen bukan keputusan sampai pengguna menyetujuinya.
- Kode dan konfigurasi yang sudah ada, dokumentasi resmi versi yang dipilih, serta hasil pemeriksaan lokal menjadi bukti teknis. Graphify membantu menemukan hubungan; ia tidak mengalahkan isi source atau keputusan pengguna.
- Bedakan keputusan **DISETUJUI**, opsi **USULAN**, pertanyaan **TERBUKA**, dan keputusan **DIGANTIKAN** saat pembahasan di chat. Dalam dokumen utama, simpan keputusan yang disepakati beserta kontrak/status hasilnya; keputusan terbuka cukup ditandai singkat sebagai belum diputuskan, tanpa menyalin eksplorasi/usulan. Saat keputusan berubah, perbarui keputusan lama agar tidak ada dua arahan aktif. Draf usulan dalam file memerlukan permintaan eksplisit pengguna sesuai alur di bawah.

### Alur pembahasan di chat dan pencatatan keputusan

**Berlaku untuk semua AI/model, agent/subagent, dan sesi berikutnya pada seluruh scope dan tahap proyek. Ditegaskan pengguna 22 Oktober 2026.**

1. Eksplorasi, analisis, pilihan, usulan, alasan, bukti, trade-off, dampak, formula/grain/populasi, contoh angka, dan pertanyaan keputusan dibahas **di chat terlebih dahulu**, dengan detail yang cukup untuk dinilai. Jangan mengganti penjelasan dengan tautan atau ringkasan nama topik yang mengharuskan pengguna membuka/berpindah tab ke `.md`.
2. **`.md` menyimpan hasil keputusan yang sudah disepakati**, berikut kontrak/desain yang diturunkan dari keputusan tersebut dan statusnya. Jangan menulis eksplorasi, usulan KPI, opsi desain, atau formula yang belum disepakati ke dokumen terlebih dahulu lalu meminta pengguna mereview file.
3. Pengecualian hanya jika pengguna **secara eksplisit meminta artefak draf/usulan dalam file**. Izin “lanjut”, izin tahap, atau penjelasan agen tentang file yang hendak dibuat tidak otomatis memenuhi pengecualian ini. Walaupun artefak draf diminta, penjelasan keputusan tetap harus mandiri di chat.
4. Sesudah pengguna memutuskan, perbarui dokumen utama yang ada secara ringkas dan konsisten; simpan keputusan, alasan yang disepakati, kontrak hasilnya, status, serta referensi bukti yang perlu bertahan. Jangan menggandakan seluruh percakapan atau membuat file laporan eksplorasi baru.
5. Item yang belum diputuskan boleh ditandai singkat **TERBUKA** beserta input berikutnya pada status tahap; isi eksplorasi/usulannya tetap di chat. Jangan menyatakan persetujuan hanya karena pengguna mengizinkan melanjutkan pembahasan.
6. Agent utama wajib menyampaikan batas ini kepada subagent yang diberi tugas dan memeriksa keluaran sebelum ditulis. Skill, template checkpoint, atau tuntutan dokumentasi tidak mengesampingkan alur ini.

## 2. Larangan membuat asumsi

1. Jangan mengarang kebutuhan bisnis, actor, status transaksi, schema, formula metrik, cadence simulator, volume, SLA, versi, dependency, pola ingestion, atau pilihan infrastruktur.
2. Jika informasi yang belum tersedia memengaruhi kebenaran, biaya/resource, keamanan, desain, atau gerbang tahap aktif, tandai **TERBUKA** dan tanyakan pengguna sebelum mengambil keputusan atau menulis implementasi yang bergantung padanya.
3. Usulan disiapkan dan dijelaskan di chat untuk membantu keputusan, lengkap dengan alasan, trade-off, dan konsekuensi. Jangan menyimpannya ke dokumen sebelum disepakati kecuali artefak draf diminta eksplisit. Tunggu persetujuan sebelum mengubahnya menjadi requirement atau implementasi.
4. Pekerjaan yang tidak bergantung pada pertanyaan terbuka boleh berjalan, tetapi tidak boleh mengunci pilihan yang belum disepakati.
5. Jika source code, dokumentasi resmi, atau bukti graph tidak mendukung dugaan, jangan menebak. Telusuri lebih jauh atau berhenti dengan status **TERHALANG**.

## 3. Evaluasi kritis atas ide dan saran

- Jangan otomatis menyetujui ide, saran, atau pendapat pengguna hanya untuk menyenangkan atau mempercepat pekerjaan. Perlakukan itu sebagai masukan yang perlu dianalisis terhadap tujuan, batas scope, kondisi repo, kebutuhan bisnis, dan bukti yang relevan.
- Untuk usulan yang berdampak pada desain, scope, kualitas data, keamanan, biaya/resource, atau hasil bisnis, jelaskan kecocokan dan ketidakcocokannya, risiko/trade-off, serta bukti atau sumber yang mendukung penilaian. Gunakan dokumentasi resmi sesuai versi dan studi kasus yang benar-benar sebanding bila diperlukan; jelaskan batas relevansinya.
- Rekomendasi harus dapat ditelusuri ke bukti: utamakan dokumentasi primer/resmi versi yang relevan, standar yang berlaku, atau studi kasus implementasi nyata dengan konteks yang cukup. Untuk klaim tentang praktik di industri, cari bukti bahwa praktik tersebut memang digunakan dalam kasus nyata yang sebanding; jangan menyimpulkan “best practice” hanya dari kebiasaan model, satu contoh yang tidak sebanding, artikel opini, atau pola yang terdengar masuk akal.
- Saat merekomendasikan, cantumkan sumber/link, apa yang benar-benar didukung sumber, kesesuaian konteksnya, dan keterbatasan penerapannya pada proyek lokal/simulasi ini. Bedakan **praktik terdokumentasi**, **praktik pada studi kasus**, dan **rekomendasi/inferensi agent**. Jika bukti real case tidak tersedia atau tidak cukup, katakan demikian dan sajikan sebagai opsi/usulan terbuka—jangan mengarang atau memberi label “best practice”.
- Jika ide tidak cocok dengan real case atau praktik yang relevan, sampaikan secara sopan dan langsung, lalu berikan rekomendasi yang lebih sesuai beserta alasan dan konsekuensinya. Jika tidak ada bukti cukup, nyatakan hal itu dan tandai **TERBUKA**.
- Hormati keputusan pengguna yang sudah eksplisit disetujui. Jika bukti baru menunjukkan konsekuensi atau konflik material, paparkan dengan jelas dan minta arahan sebelum mengubah keputusan atau menjalankan pekerjaan dependen.
- Untuk pertanyaan sederhana atau preferensi yang tidak berdampak pada kebenaran desain, evaluasi secukupnya; aturan ini bukan alasan untuk memperlambat pekerjaan dengan analisis yang tidak perlu.

## 4. Satu tahap aktif dan checkpoint pengguna

### Sebelum tahap

Tampilkan rencana ringkas yang menyebut:

- tujuan dan batas tahap;
- keputusan/prasyarat yang sudah disetujui;
- file, service, data lokal, dan resource yang akan disentuh;
- langkah implementasi dan pemeriksaan;
- kriteria lulus, risiko, dan tindakan yang memerlukan persetujuan tersendiri.

Mulai hanya tahap yang disetujui pengguna. Jangan menjalankan tahap lain, menyalakan service tambahan, atau memulai scope berikutnya secara paralel.

### Setelah tahap

Sampaikan artefak/diff, pemeriksaan yang benar-benar dilakukan, bukti untuk setiap kriteria, resource/risiko yang teramati, serta hal terbuka. Beri status **LULUS**, **BELUM LULUS**, atau **TERHALANG**.

- **BELUM LULUS:** perbaiki dan periksa kembali tahap aktif; jangan lompat ke tahap selanjutnya.
- **LULUS:** tetap berhenti. Persetujuan teknis agen tidak menggantikan penilaian pengguna. Tunggu instruksi eksplisit pengguna untuk lanjut.
- **TERHALANG:** jelaskan keputusan atau akses apa yang dibutuhkan; pekerjaan independen boleh diteruskan hanya bila aman dan tidak mengunci asumsi.
- Pada setiap laporan penyelesaian/checkpoint, tampilkan daftar **keputusan yang belum disepakati**. Pisahkan yang menghalangi tahap aktif dari yang baru diperlukan di tahap berikutnya; untuk setiap item tulis status, alasan singkat, dan input/tindakan berikut yang diperlukan. Jangan campur keputusan terbuka dengan hal yang memang ditunda atau di luar scope.

Persetujuan untuk satu tahap bukan persetujuan umum untuk tahapan berikutnya.

### Pembagian tugas, model, dan efisiensi token

Aturan ini berlaku untuk semua AI/model, agent/subagent, klien, dan sesi yang mengerjakan repository ini.

- Jika permintaan berisi beberapa tugas yang dapat dipisahkan, agent utama segera membagi pekerjaan ke beberapa agent yang tersedia; agent penerima dapat membagi lagi bagian independen ke subagent. Bagi menurut keluaran dan batas tanggung jawab yang jelas. Kerjakan bagian yang bergantung pada hasil bagian lain secara berurutan. Pembagian kerja tetap berada dalam **satu tahap aktif** yang telah diizinkan; jangan memulai tahap atau scope lain secara paralel.
- Nilai kesulitan, risiko, dan kebutuhan konteks tiap bagian. Untuk bagian yang lebih ringan atau mudah, pilih model yang lebih rendah/hemat daripada model yang dipilih pengguna atau model untuk bagian terberat, **jika klien menyediakan pilihan model tersebut**. Gunakan model yang cukup mampu untuk menjaga ketepatan, keamanan, dan pemeriksaan. Jika pemilihan model atau agent/subagent tidak tersedia, kerjakan dengan kemampuan yang ada dan laporkan batasnya; jangan mengklaim telah memakai model yang berbeda.
- Beri setiap agent/subagent hanya konteks, file, keputusan, batas tahap, dan kriteria hasil yang diperlukan. Hindari pembacaan berulang, laporan panjang antar-agent, dan duplikasi pekerjaan. Gunakan RTK untuk perintah terminal yang didukung, Caveman hanya pada komunikasi tahap implementasi teknis sesuai batas di bawah, serta skill atau alat penghemat token lain yang relevan dan tersedia di lingkungan masing-masing. Penghematan token tidak boleh menghilangkan bukti, validasi, keamanan, aksesibilitas, atau informasi keputusan yang wajib disampaikan di chat.
- Agent utama menyatukan hasil, memeriksa perubahan dan bukti dari tiap bagian, menyelesaikan konflik, lalu melaporkan hasil serta keterbatasan delegasi/model/alat pada checkpoint. Subagent mengikuti aturan chat-first, penambahan file, keselamatan data, dan gerbang tahap yang sama.

### ADR dan catatan tahap

- Buat ADR saat ada keputusan arsitektur penting yang memengaruhi desain atau tahap berikutnya, dan catat **sebelum** tahap yang bergantung pada keputusan itu dimulai.
- Tidak perlu membuat ADR untuk setiap tahap. Setiap tahap tetap wajib memiliki rencana, bukti pemeriksaan, status gerbang, dan penilaian pengguna tersendiri.
- Jika bukti saat implementasi menunjukkan keputusan arsitektur perlu berubah, hentikan pekerjaan yang terdampak, catat ADR pengganti atau perubahan keputusan beserta alasannya, lalu minta persetujuan sebelum menerapkan arah baru.
- ADR tidak mengubah kebutuhan bisnis atau keputusan pengguna yang sudah disetujui dengan sendirinya; dampak pada scope/requirement harus ditinjau dan dicatat terpisah.

## 5. Gerbang “aman” untuk setiap scope bisnis

Scope baru boleh diusulkan setelah scope aktif menunjukkan bukti bahwa:

1. Alur utama dan skenario gagal yang disepakati berjalan di lingkungan lokal.
2. Data dari MySQL dan PostgreSQL sampai ke model ClickHouse dengan asal sumber yang jelas.
3. Hasil model cocok dengan transaksi sintetis yang dihasilkan.
4. Latensi aktual dapat diamati dan memenuhi parameter konfigurasi yang sedang dipakai.
5. Rerun/restart yang masuk acceptance tidak menyebabkan kehilangan atau penggandaan data yang tidak dijelaskan.
6. Pertanyaan/dashboard Metabase menghasilkan metrik scope yang disepakati.

Setelah bukti dilaporkan, pengguna yang menilai scope cukup aman dan memberi izin untuk memulai scope selanjutnya.

## 6. Gerbang setup dan engineering

Setiap komponen—fondasi lokal, MySQL, PostgreSQL, Kafka, Debezium/Connect, ClickHouse, dbt, Airflow, Metabase—adalah tahap yang terpisah dalam urutan yang disetujui. Masing-masing wajib memiliki pemeriksaan readiness/konfigurasi lokal yang relevan sebelum komponen berikutnya disentuh.

Untuk database OLTP, ERD dan rancangan schema adalah hasil tahap desain tersendiri sebelum setup schema fisik:

- Setujui dulu domain, entitas/relasi, cardinality, identifier, dan lifecycle dalam ERD logis.
- Turunkan ERD logis menjadi rancangan fisik terpisah untuk MySQL dan PostgreSQL setelah versi/constraint terkait diketahui. Tampilkan kesetaraan kontrak dan setiap perbedaan DB yang disengaja.
- DDL/migration disiapkan dan direview sebagai artefak; jangan menjalankannya sebelum pengguna menyetujui tahap penerapan pada database lokal yang benar.
- Penerapan dan verifikasi MySQL dan PostgreSQL dilakukan sebagai dua tahap terpisah. Jika hasil aktual berbeda dari ERD/schema yang disetujui, hentikan dan perbarui desain sebelum lanjut.

Sebelum memilih arsitektur analytics dan menyiapkan ClickHouse:

- Susun pertanyaan keputusan bisnis, formula KPI, grain, populasi/pengecualian, dimensi, serta contoh output; pastikan kebutuhan field dapat ditelusuri ke ERD/event. Metrik yang belum didukung data menjadi gap terbuka.
- Turunkan model ClickHouse dari ERD, CDC contract, dan KPI yang disetujui. Medallion Bronze/Silver/Gold adalah pola kandidat; gunakan hanya layer yang tanggung jawabnya jelas dan bermanfaat pada resource lokal.
- Setup service tidak dimulai sebelum desain domain, schema OLTP, metrik, model analitik, dan ADR yang menjadi prasyaratnya ditinjau sesuai urutan roadmap.

### Studi kasus publik dan desain pembanding

- Periksa alur publik VocaGame terlebih dahulu. Jika bukti publik tidak menyediakan struktur data, telusuri studi kasus publik yang paling dekat dengan lifecycle produk (top-up game, kode voucher/barang digital, pembayaran, fulfillment, atau reseller).
- Catat URL, tanggal pemeriksaan, jenis sumber (dokumentasi primer, kode/schema publik, atau contoh komunitas), bagian yang benar-benar terlihat, tingkat kedekatan, dan keterbatasannya dalam dokumen riset.
- Gunakan kasus analog sebagai bukti pembanding untuk mengusulkan kandidat pola saja. Jangan menyatakan schema pihak lain sebagai schema VocaGame, jangan menyalin desain tanpa penilaian, dan jangan mengubah inferensi menjadi keputusan portofolio tanpa tinjauan pengguna.
- Jika sumber berbeda, dokumentasikan variasinya dan tanyakan keputusan yang berdampak ke scope aktif; jangan memilih diam-diam.

- Pemeriksaan read-only/statik tidak sama dengan menjalankan service, query, migrasi, connector, DAG, atau penulisan data.
- Jangan membuat topic/schema registry, mendaftarkan atau merestart connector, menjalankan DAG, mengubah schema/database, memutar ulang data, atau melakukan DDL/mutasi ClickHouse kecuali tindakan tersebut termasuk tahap aktif dan telah disetujui.
- Sebelum command yang menulis atau memutasi data, jelaskan target lokal, dampak, cara verifikasi, dan cara pemulihan di rencana tahap.
- Jalur CDC kontinu berada di Debezium/Kafka sesuai ADR; Airflow hanya mengorkestrasi pekerjaan berbatas yang disepakati dan tidak menggantikan stream dengan polling tanpa keputusan.

## 7. Graphify untuk grounding terhadap codebase

Graphify CLI telah ditemukan secara lokal. Penggunaan proyek mengikuti batas ini:

1. Repo sekarang belum memiliki source code aplikasi. Jangan menghasilkan graph kosong atau mengklaim sudah memakai Graphify untuk implementasi yang belum ada.
2. Pada tahap code pertama yang disetujui, tinjau cakupan input/ignore agar secret, cache, build output, environment, dan data lokal tidak ikut diproses. Mulai dengan ekstraksi code-only lokal; tidak menggunakan semantic/hosted backend, hook, atau upload.
3. Bangun/perbarui graph pada tahap terkait, lalu gunakan query/path/affected bila membantu menemukan dependency dan caller.
4. Buka dan baca file sumber yang ditemukan sebelum mengubah kode. Graphify hanya indeks/navigasi dan bisa melewatkan atau salah menghubungkan simbol.
5. Setelah perubahan satu tahap, perbarui graph dan gunakan diff graph sebagai alat bantu review. Bukti kebenaran tetap berupa source aktual dan pemeriksaan tahap.
6. Jangan menggunakan `install`, `hook`, `clone`, `add`, `watch`, backend eksternal, atau integrasi lain tanpa tahap dan keputusan terpisah.

## 8. Disiplin coding Ponytail

Semua perubahan kode wajib mengikuti prinsip Ponytail yang tercantum di [`AGENTS.md`](../../AGENTS.md):

1. Pahami masalah dan alur yang disentuh sampai ujung-ke-ujung sebelum mengedit.
2. Telusuri caller/pemakai dan cari helper, pola, fasilitas native, standard library, atau dependency yang sudah tersedia sebelum menambah kode.
3. Pilih perubahan terkecil yang memperbaiki akar masalah; hindari abstraksi, dependency, boilerplate, dan refactor yang tidak diminta.
4. Tetap teliti pada validasi trust boundary, error handling yang mencegah kehilangan data, keamanan, dan accessibility.
5. Untuk logika non-trivial, sediakan satu pemeriksaan runnable yang gagal jika logika rusak; pemeriksaan tersebut masuk ke gate tahap dan dijalankan sebelum menyatakan lulus. Perubahan trivial satu baris tidak memerlukan test khusus.
6. Jika implementasi memotong corner secara sengaja, tandai batas dan jalur upgrade dengan komentar `ponytail:` sesuai instruksi repo.

Ponytail berarti efisien setelah pemahaman cukup, bukan melewati investigasi atau pemeriksaan.

## 9. Pemakaian RTK dan Caveman

Bedakan pemicu RTK dari Caveman: RTK mengikuti penggunaan terminal, sedangkan Caveman mengikuti tahap pelaksanaan teknis. Jangan aktifkan Caveman hanya karena tugas membahas topik teknis.

- **RTK lintas klien:** setiap agen wajib memakai wrapper RTK yang tersedia untuk setiap perintah terminal yang didukung, pada semua tahap dan klien AI (Codex, Claude, Antigravity, atau lainnya). Jangan menganggap hook aktif hanya karena ada konfigurasi: cakupan hook bergantung pada klien dan shell. Di awal tugas, periksa ketersediaan RTK dan kemampuan rewrite/wrapper di lingkungan terminal aktif; jika wrapper command tidak jelas, gunakan `rtk rewrite "<command>"` dan daftar resmi `rtk --help`. Jalankan wrapper langsung; jangan jalankan command biasa lebih dulu bila itu akan mengeluarkan output yang sama tanpa filter. Jangan gunakan `rtk proxy` sebagai cara normal: proxy meneruskan output tanpa filter dan bukan optimasi. Pakai hanya untuk memulihkan output kosong/rusak/bertentangan dengan exit code atau mengambil detail yang dielisi. Untuk command tanpa wrapper atau lingkungan tanpa RTK, jalankan biasa dengan batas output aman, nyatakan keterbatasannya, dan jangan mengklaim penghematan RTK. Verifikasi pemakaian dengan `rtk gain --history` pada checkpoint tugas; hanya penghematan yang tercatat yang menjadi bukti. Entri proxy atau konfigurasi hook saja bukan bukti. Catat keterbatasan klien/shell pada handoff agar agen berikutnya tidak menganggap integrasi otomatis sudah bekerja. RTK tidak mensyaratkan Git.
- **Git bersyarat:** sebelum `git status`, `git diff`, atau pemeriksaan Git lain, pastikan metadata `.git` dapat diakses dan `git -C <workspace> rev-parse --show-toplevel` menunjukkan repository yang memang menaungi workspace. Jangan menerima metadata di folder induk yang tidak terkait sebagai repository proyek. Jika syarat ini tidak terpenuhi, jangan jalankan Git checks; gunakan pemeriksaan file langsung. GitHub/remote tidak diperlukan untuk Git lokal, tetapi Git memerlukan metadata repository lokal. Jangan membuat repository dengan `git init` hanya demi pemeriksaan tanpa keputusan pengguna. RTK tetap dapat digunakan tanpa Git.
- **Caveman:** bila skill tersedia, aktifkan otomatis hanya saat mulai membuat, mengubah, atau men-debug implementasi teknis—misalnya code, SQL, konfigurasi, DAG, pipeline, atau test. Gunakan hanya untuk komunikasi/progress percakapan. Jangan gunakan saat tugas berupa eksplorasi, analisis, review, audit, atau laporan meskipun objeknya code/teknologi. Dalam tahap non-implementasi itu, jawaban harus cukup rinci untuk menjelaskan kesimpulan, bukti, alasan, asumsi/ketidakpastian, risiko, dan rekomendasi yang relevan; tetap langsung ke inti dan hindari pengulangan/latar belakang yang tidak perlu. Jika task berpindah ke implementasi, Caveman mulai berlaku pada tahap tersebut saja. Kembali ke bahasa normal bila pemadatan mengaburkan bukti, ketidakpastian, risiko, keselamatan, atau urutan langkah. Jangan kompres source code, SQL, konfigurasi, dokumentasi permanen, error string, maupun artefak untuk manusia.
- **Ponytail:** terapkan pada keputusan implementasi: pahami alur dahulu, cari reuse, lalu pilih perubahan terkecil yang benar; pertahankan validasi, error handling, keamanan, dan pemeriksaan runnable untuk logika non-trivial.

RTK berlaku setiap kali perintah terminal dijalankan; Caveman berlaku pada komunikasi selama pelaksanaan teknis; Ponytail berlaku saat merancang atau mengubah kode. Analisis/review/laporan tetap detail secukupnya dan fokus, tanpa Caveman. Ketiganya membantu efisiensi dan konsistensi, bukan pengganti pembacaan source, bukti berbasis real case, review, atau pemeriksaan tahap. Jika suatu alat tidak tersedia atau gagal, sebutkan batasannya dan lanjutkan dengan cara aman yang tersedia; jangan mengklaim alat telah digunakan.

## 10. Pemakaian skill yang sudah tersedia

Panggil skill per-repo yang relevan pada tahapnya; jangan memuat seluruh checklist sebagai pengganti pembacaan source:

| Tahap terkait | Skill | Batas penerapan |
|---|---|---|
| Topik, schema, Connect, Debezium, replay, CDC | `kafka-cdc-review` | Review berkas lokal; jangan mengakses cluster/secret atau mengubah topic/connector saat review. Cocokkan rekomendasi dengan versi dan docs resmi. |
| Tabel, tipe, sort key, ingestion, query | `clickhouse-best-practices` | Baca Compose/schema/query dan workload yang disetujui dulu; jangan DDL/mutasi saat review. |
| Model, test, docs, transform | `using-dbt-for-analytics-engineering` | Ikuti adapter/version dan konvensi repo; jangan query target atau install packages tanpa izin tahap. |
| DAG, dependency, retry, backfill/maintenance | `airflow-authoring-dags` | Periksa Airflow/providers/pins; usulkan DAG lebih dulu; jangan trigger/deploy/pause konfigurasi tanpa izin terpisah. |

Skill adalah panduan, bukan bukti bahwa suatu dependency atau pola diperlukan. Jangan memasang skill tambahan, MCP, hook, plugin, CLI bundle, atau gateway tanpa alasan dan persetujuan yang tercatat.

## 11. Batas data, privasi, dan resource

- Gunakan data sintetis; jangan memasukkan data pelanggan nyata atau secret ke prompt, graph, log, atau artefak.
- Default adalah local-only. Tidak ada service hosted/cloud, transfer data, atau koneksi remote kecuali diputuskan pengguna.
- Jangan menampilkan credential atau seluruh environment variable. Simpan secret melalui mekanisme lokal yang ditinjau, bukan literal di source atau dokumen.
- Catat konsumsi RAM/disk saat tahap setup dan demo; jangan mengklaim batas laptop aman berdasarkan perkiraan saja.
- Nilai 60 detik adalah target freshness awal yang dapat diubah, bukan SLA produksi atau hasil benchmark.

## 12. Format catatan tahap

### Penambahan file dan folder

Aturan ini berlaku untuk semua AI/model, agent/subagent, dan sesi berikutnya; mencakup semua jenis file dan folder, termasuk keluaran perintah/tool, bukan hanya `.md` atau `.py`.

- Sebelum membuat tambahan apa pun, periksa struktur dan isi yang relevan. Utamakan memakai, memperbarui, atau menggabungkan file yang sudah ada. Jangan membuat folder atau abstraksi baru hanya untuk merapikan satu pekerjaan.
- **Folder baru memerlukan persetujuan eksplisit pengguna.** Penjelasan di chat atau izin mengerjakan tahap tidak menggantikan persetujuan tersebut. Tanpa persetujuan, gunakan folder yang sudah ada atau berhenti bila tidak ada lokasi yang sesuai.
- **Sebelum menulis atau menjalankan perintah yang menghasilkan file/folder baru**, jelaskan di chat: nama/path, tujuan dan fungsi, input/output (untuk dokumen: cakupan isi, pembaca, dan sumber), efek samping, alasan file/folder baru diperlukan dan yang sudah ada tidak mencukupi, serta apakah sementara atau dipakai berulang/permanen. Untuk yang sementara, jelaskan rencana pembersihannya. Keluaran otomatis yang sejenis boleh dijelaskan sebagai satu kelompok dengan lokasi, jenis, dan kegunaannya; tidak perlu merinci setiap file cache/build.
- **Khusus `.md`:** periksa indeks dan dokumen bertopik serupa terlebih dahulu. Perbarui/gabungkan dokumen utama yang ada; jangan membuat laporan, checklist, handoff, atau salinan penjelasan yang redundan. Jika kebutuhan cukup dijawab di chat, jawab di chat. Dokumen baru hanya dibuat bila ada kebutuhan tersendiri yang tidak tercakup dokumen yang ada dan alasannya telah dijelaskan.
- **Khusus `.py` dan script lain:** gunakan script/helper/perintah/tool yang sudah tersedia bila mencukupi. Jelaskan mengapa script baru diperlukan, termasuk data yang dibaca/ditulis, akses database/API, dependency, dan cara menjalankannya. Jangan membuat script permanen hanya untuk pemeriksaan sekali pakai yang dapat dilakukan langsung dengan tool/perintah yang tersedia.
- Bukti pemeriksaan disampaikan di chat secara default. Jangan membuat folder/file evidence tanpa permintaan eksplisit pengguna. Simpan hanya keputusan, kontrak, dan status yang memang perlu bertahan pada dokumen utama yang relevan.
- Saat menggabungkan dokumen, pertahankan urutan onboarding AI, keputusan dan statusnya, serta informasi unik yang masih relevan; perbarui tautan dan indeks yang terdampak. Jangan mengubah usulan menjadi keputusan yang disetujui.
- Penjelasan awal wajib diberikan, tetapi bukan permintaan konfirmasi tambahan untuk setiap file yang sudah termasuk lingkup pekerjaan yang diizinkan. Batas izin perubahan data, layanan, dan tahap proyek tetap berlaku. Agent utama memastikan subagent mengikuti aturan yang sama sebelum membuat tambahan.

### Status dokumentasi

- Gunakan status eksplisit di bagian atas dokumen dan selaraskan dengan gerbang tahapnya.
- Begitu satu deliverable selesai dalam batas tahap yang disepakati, perbarui status dokumen terkait dan indeks [`README.md`](../README.md) pada checkpoint yang sama.
- `SELESAI` berarti deliverable itu lengkap dalam batas tahapnya; tidak berarti keputusan terbuka yang tercatat telah disetujui atau tahap berikutnya mendapat izin otomatis.
- Jika satu keputusan berubah, perbarui decision log, PRD/roadmap yang terdampak, dokumen desain terkait, dan indeks secara bersamaan.

Untuk setiap tahap, sampaikan informasi berikut di chat dan perbarui dokumen utama yang relevan jika perlu disimpan lintas sesi. Format ini tidak mewajibkan file `.md` atau folder baru per tahap:

```text
Tahap:
Status keputusan: DISETUJUI / USULAN / TERBUKA / DIGANTIKAN
Tujuan dan batas:
Prasyarat:
Perubahan/artefak:
Pemeriksaan dan bukti:
Kriteria: LULUS / BELUM LULUS / TERHALANG
Risiko/keputusan terbuka:
Penilaian pengguna:
Izin tahap berikutnya:
```

Status PRD, discovery, roadmap, dan catatan tahap harus konsisten. Jika ada ketidaksesuaian, jangan memilih sendiri dokumen mana yang menang: tandai konflik dan minta pengguna menentukan.

---

# Aturan Operasional AI Agent

**Status:** AKTIF. Berlaku untuk AI agent/model apa pun yang mengerjakan repository ini.
**Tujuan:** Menjaga keputusan, alur kerja, dan kualitas engineering konsisten saat model atau sesi berganti.
**Sumber aturan proyek:** [`AGENTS.md`](../../AGENTS.md) dan [`batas proyek dan gerbang`](07-project-boundaries-and-gates.md). Jika ringkasan ini berbeda dari aturan rinci tersebut, hentikan pekerjaan yang terdampak dan laporkan konflik; jangan memilih sendiri.

**Sumber kebutuhan bisnis:** PRD [`docs/non-technical/06-prd.md`](../non-technical/06-prd.md) menjadi acuan utama kebutuhan, pertanyaan dashboard, metric contract, dan acceptance. Dokumen teknis/dashboard adalah turunan dan tidak boleh mengubah kebutuhan bisnis. Folder baru hanya boleh dibuat setelah persetujuan eksplisit pengguna.

## Alur wajib pembahasan dan dokumentasi untuk semua AI

Eksplorasi, analisis, usulan, alternatif, alasan, trade-off, formula/contoh, dan pertanyaan keputusan harus dijelaskan lengkap **di chat dahulu**. Pengguna harus bisa menilai tanpa membuka file atau berpindah tab. `.md` hanya mencatat keputusan yang disepakati beserta kontrak/status hasilnya; usulan belum disepakati tidak ditulis ke file kecuali pengguna secara eksplisit meminta artefak draf. Izin melanjutkan tahap bukan permintaan artefak draf dan bukan persetujuan otomatis atas pilihan yang belum dibahas. Item terbuka cukup dicatat singkat sebagai belum diputuskan. Setelah keputusan diberikan, perbarui dokumen utama, bukan salinan eksplorasi. Berlaku bagi semua model, agent/subagent, dan sesi berikutnya. Rincian otoritatif: [alur pembahasan di chat](07-project-boundaries-and-gates.md#alur-pembahasan-di-chat-dan-pencatatan-keputusan).

## 1. Mulai dari konteks repo, bukan ingatan model

Sebelum pekerjaan yang mengubah file:

1. Baca `AGENTS.md` dan aturan/dokumen yang relevan dengan tugas. Ikuti tautan secara selektif; jangan membaca seluruh repo untuk perubahan kecil.
2. Periksa struktur dan isi file yang benar-benar terkait, status perubahan lokal, serta bukti dari source/config aktual. Jangan menimpa perubahan pengguna.
   Sebelum membuat file/folder jenis apa pun, termasuk `.md`, `.py`, dan keluaran tool, wajib mengikuti [aturan penambahan file dan folder](07-project-boundaries-and-gates.md#penambahan-file-dan-folder): utamakan reuse/penggabungan dan jelaskan tambahan di chat sebelum dibuat. Berlaku juga bagi subagent; bukti pemeriksaan cukup di chat secara default.
3. Untuk tugas pada tahap proyek, periksa roadmap, tahap aktif, keputusan yang disetujui/terbuka, dan gerbangnya.
4. Gunakan Graphify sesuai batas proyek untuk menavigasi source yang sudah ada. Buka file sumber sebelum mengubahnya; graph bukan sumber kebenaran.
5. Gunakan skill repo yang relevan untuk tahap dan teknologi yang disentuh. Cocokkan panduan skill dengan versi dan konfigurasi nyata repo.
6. Baca bagian inventaris server database pengguna pada [`panduan Docker lokal`](../../docker/README.md) sebelum menambah service database. Status konfigurasi yang dilaporkan pengguna belum tentu sama dengan runtime; inventarisasi read-only dahulu dan jangan sentuh service/data pengguna tanpa izin.

### Delegasi dan pemilihan model lintas klien

- Jika ada beberapa tugas yang dapat dipisahkan, segera bagi ke agent yang tersedia; agent tersebut dapat membagi bagian independen ke subagent. Tetapkan keluaran, batas file, dan kriteria pemeriksaan tiap bagian. Pertahankan satu tahap aktif serta urutan untuk pekerjaan yang saling bergantung.
- Pilih model yang lebih rendah/hemat untuk bagian yang lebih mudah daripada model pilihan pengguna atau model bagian terberat bila klien mendukung pemilihan model. Kecukupan kemampuan, risiko, dan kualitas pemeriksaan tetap menentukan pilihan. Jika agent atau pilihan model tidak tersedia, lanjutkan dengan kemampuan yang ada dan sebutkan batasnya secara jujur.
- Batasi konteks delegasi pada yang relevan, hindari kerja dan pembacaan berulang, lalu gunakan RTK, Caveman, dan skill/alat penghemat token yang tersedia sesuai pemicunya. Agent utama memverifikasi keluaran setiap agent sebelum menggabungkan dan melaporkan hasil. Rincian otoritatif: [pembagian tugas, model, dan efisiensi token](07-project-boundaries-and-gates.md#pembagian-tugas-model-dan-efisiensi-token).

### Pemeriksaan Git bersyarat

- Sebelum menjalankan `git status`, `git diff`, atau pemeriksaan Git lain, pastikan workspace berada di dalam repository yang memang dimaksud dan metadata `.git` dapat diakses. Verifikasi dengan `git -C <workspace> rev-parse --show-toplevel`; jangan menerima `.git` induk yang tidak terkait sebagai root repo proyek.
- Jika metadata `.git` tidak ada, tidak dapat diakses, atau root yang ditemukan tidak sesuai repository yang dimaksud, jangan jalankan pemeriksaan Git dan jangan menganggapnya wajib. Periksa file secara langsung dan laporkan bahwa status/diff Git tidak tersedia pada workspace tersebut.
- Folder lokal tidak harus terhubung ke GitHub agar Git dapat digunakan; yang dibutuhkan ialah metadata repository lokal yang dapat diakses. Jangan menjalankan `git init` hanya untuk meloloskan pemeriksaan tanpa keputusan pengguna.
- RTK tidak mensyaratkan Git. Gunakan RTK pada perintah terminal yang didukung dan tersedia; bila perintah tidak didukung atau gagal, gunakan fallback yang sesuai tanpa mengubah kegagalan itu menjadi alasan untuk menjalankan `git init`.

## 2. Tidak membuat asumsi atau keputusan diam-diam

- Jangan mengubah dugaan model, pola umum industri, contoh publik, atau rekomendasi teknis menjadi fakta/requirement proyek.
- Bedakan **FAKTA** (punya bukti/link/lokasi), **DISETUJUI** (diputuskan pengguna), **USULAN** (rekomendasi beserta trade-off), **TERBUKA** (butuh jawaban), dan **DIGANTIKAN**.
- Jika jawaban yang hilang dapat mengubah kebenaran, scope, data, keamanan, biaya/resource, atau kelulusan tahap, tanyakan pengguna sebelum pekerjaan dependen. Kerjakan hanya bagian independen yang tidak mengunci pilihan itu.
- Bila sumber bertentangan atau bukti tidak cukup, tunjukkan konflik/batas bukti dan berhenti pada bagian yang terdampak.
- Jangan menyatakan desain analog sebagai desain internal VocaGame; dokumentasikan sumber, tanggal, kedekatan, dan keterbatasannya.

## 3. Evaluasi ide pengguna secara kritis

- Jangan otomatis menyetujui ide, saran, atau pendapat pengguna. Uji kesesuaiannya dengan tujuan, konteks nyata, batas proyek, kondisi repo, bukti, dan praktik relevan.
- Untuk usulan yang berdampak, jelaskan bagian yang cocok/tidak cocok, alasan, trade-off, risiko, dan sumber bukti. Jika tidak cocok dengan real case, sampaikan dengan hormat dan berikan rekomendasi yang lebih sesuai beserta alasan dan konsekuensinya.
- Rekomendasi harus berbasis sumber yang dapat diperiksa: utamakan dokumentasi primer/resmi versi relevan, standar berlaku, atau studi kasus implementasi nyata yang cukup sebanding. Klaim bahwa sesuatu dipakai di real case harus didukung sumber; jangan menyimpulkannya dari ingatan model, opini, atau contoh yang konteksnya berbeda.
- Sebutkan link, klaim spesifik yang didukung sumber, kecocokan konteks, dan batas penerapan pada proyek ini. Bedakan praktik yang terdokumentasi, praktik dari studi kasus, dan inferensi/rekomendasi agent. Jangan menyebut “best practice” jika bukti tidak menunjukkan itu; tandai **TERBUKA** atau **USULAN** dan jelaskan keterbatasan bukti.
- Keputusan eksplisit pengguna tetap menjadi keputusan proyek. Jika temuan baru menunjukkan konflik atau konsekuensi material, jelaskan dan minta arahan sebelum mengubah keputusan atau menjalankan pekerjaan yang bergantung padanya.
- Sesuaikan kedalaman evaluasi dengan dampaknya; preferensi ringan tidak memerlukan riset panjang.

## 4. Aturan data engineering

Untuk setiap pipeline/model yang masuk scope, buat kontrak yang dapat ditinjau sebelum implementasi: sumber dan pemilik data, grain, key, waktu/event ordering, semantik insert/update/delete, schema evolution, target, serta perilaku retry/restart/replay/backfill. Nilai yang belum disepakati tetap **TERBUKA**.

Turunkan pemeriksaan dari kontrak dan kebutuhan bisnis yang disetujui. Sesuai datanya, pertimbangkan uniqueness, not-null, referential integrity, validitas domain, freshness/latency, kelengkapan, serta rekonsiliasi source-to-target. Jangan menambahkan ambang atau SLA tanpa keputusan/bukti.

Jaga transformasi dan task aman untuk pengulangan jika platform mendukung retry: input dan interval harus terdefinisi, rerun tidak boleh menggandakan atau merusak hasil secara tak terjelaskan, dan hasil parsial harus ditangani. Perilaku spesifik tetap mengikuti desain tahap, bukan diasumsikan universal.

Setiap metrik bisnis harus punya definisi/formula, grain, populasi dan pengecualian, sumber field, serta contoh hasil yang ditinjau. Jangan membuat KPI hanya karena mudah dihitung.

Untuk semua dashboard/visualisasi di setiap scope, ikuti [standar dashboard lintas scope](23-dashboard-design-and-visualization.md): kebutuhan scope dahulu, kemudian panduan skill umum; ringkasan, alur baca, interaksi bermakna, dan tabel angka pendukung di bawah. Jangan mengubah metrik yang sudah dibuat—termasuk formula, grain, denominator, populasi, pengecualian, dan window—tanpa persetujuan eksplisit pengguna. Periksa hasil pada dashboard aktual, bukan hanya payload konfigurasi.

## 5. Perubahan dan pembuktian

- Patuhi satu tahap aktif, rencana sebelum perubahan, gerbang pemeriksaan, dan checkpoint pengguna dalam dokumen batas proyek.
- Pada setiap laporan penyelesaian/checkpoint, sertakan daftar keputusan yang belum disepakati, dikelompokkan menjadi blocker tahap aktif dan keputusan tahap berikutnya. Cantumkan status, alasan singkat, serta input/tindakan berikut agar pengguna dapat melanjutkan tanpa mencari sendiri di dokumen.
- Ikuti prinsip Ponytail di `AGENTS.md`: pahami alur, cari reuse, lalu buat perubahan sekecil yang menyelesaikan kebutuhan.
- **RTK lintas klien mengikuti pemakaian terminal, bukan jenis tugas, dan tidak mensyaratkan Git:** semua agen wajib memakai wrapper RTK yang didukung untuk setiap command terminal yang sesuai, termasuk di Codex, Claude, Antigravity, dan klien lain. Periksa RTK serta wrapper di lingkungan terminal aktif; jangan menganggap hook/config berlaku lintas klien atau shell. Gunakan `rtk rewrite "<command>"` dan `rtk --help` untuk menemukan wrapper, lalu jalankan wrapper langsung agar keluaran tersaring sebelum masuk konteks. Jangan jalankan command biasa lebih dulu bila wrapper dapat dipakai. `rtk proxy` meneruskan output tanpa filter; hanya gunakan untuk pemulihan output kosong/rusak/bertentangan atau mengambil detail yang dielisi. Jika command tidak didukung atau lingkungan tidak menyediakan RTK, jalankan command biasa dengan batas output aman dan nyatakan keterbatasannya. Periksa `rtk gain --history` pada checkpoint tugas; hanya penghematan tercatat membuktikan pemakaian. Konfigurasi hook atau entri proxy saja bukan bukti. Sertakan batas klien/shell dalam handoff agar agen berikutnya dapat menilai integrasi aktual. Berlaku untuk eksplorasi, analisis, review, audit/laporan, dan implementasi.
- **Caveman mengikuti tahap implementasi teknis, bukan topik:** jika skill tersedia, aktifkan otomatis saat mulai membuat, mengubah, atau men-debug code, SQL, konfigurasi, DAG, pipeline, atau test. Jangan gunakan saat eksplorasi, analisis, review, audit, atau laporan. Pada tahap tersebut jelaskan kesimpulan, bukti, alasan, asumsi/ketidakpastian, dan risiko secukupnya agar bisa dinilai; tetap fokus dan hindari pengulangan. Jika task berpindah ke implementasi, Caveman hanya berlaku mulai tahap itu. Batasi gaya ringkas pada komunikasi/progress; jangan kompres artefak teknis/dokumentasi permanen dan gunakan bahasa normal bila pemadatan mengurangi kejelasan.
- Jangan mengklaim memakai RTK atau Caveman jika tool/skill tidak tersedia atau tidak digunakan.
- Jalankan pemeriksaan yang sesuai dan diizinkan untuk tahap aktif. Laporkan pemeriksaan yang benar-benar dijalankan, hasilnya, dan yang belum diverifikasi; jangan mengklaim lulus berdasarkan niat atau review saja.
- Perbarui status/dokumen terkait pada checkpoint yang sama. Catat keputusan arsitektur penting sebagai ADR sebelum tahap yang bergantung padanya.
- Saat menyerahkan pekerjaan ke model/sesi lain, sertakan tujuan, tahap aktif, keputusan disetujui/terbuka, file yang berubah, bukti pemeriksaan, risiko, dan tindakan berikut yang memerlukan persetujuan. Model berikutnya harus memverifikasi konteks di repo, bukan menganggap ringkasan sebagai kebenaran terbaru.

### Handoff proyek — 19 Oktober 2026

Status, prasyarat, hasil pemeriksaan, dan keputusan terbuka dipelihara pada [rencana teknis](11-technical-stage-plan.md). Ringkasan run dan batas teknis ada di [catatan E2E](22-scope-a-end-to-end.md); kontrak pelanggan ada di [acuan Scope A](../scopes/scope-a-topup-game/README.md#8-profil-pelanggan). Jangan menyalin status tahap atau bukti panjang ke handoff lain; tautkan sumber ini agar tidak cepat kedaluwarsa.

Prosedur spesifik tetap ada di [Airflow](20-airflow-scope-a.md), [dbt](19-dbt-models-scope-a.md), dan [Metabase](21-metabase-scope-a.md). Lindungi backup lokal dan secret di `.secrets`; jangan mencetak password atau isi data profil.

## 6. Sumber praktik

Aturan ini mengambil prinsip umum dari dokumentasi resmi berikut; sumber ini bukan keputusan otomatis untuk desain proyek:

- OpenAI, [Rethinking skills and prompts](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra): instruksi repo perlu relevan dan tidak membebani setiap tugas dengan daftar baca yang tidak perlu.
- Apache Airflow, [Best Practices](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html): task yang dapat di-retry sebaiknya menghasilkan keluaran konsisten, menggunakan input/partisi terdefinisi, dan menghindari efek samping duplikatif.
- dbt, [Data tests](https://docs.getdbt.com/docs/build/data-tests): nyatakan ekspektasi data melalui pemeriksaan yang dapat dijalankan, termasuk nullability, uniqueness, relasi, dan aturan bisnis.
- Debezium, [Storing connector state](https://debezium.io/documentation/reference/3.4/configuration/storage.html): offset dan schema history memengaruhi kemampuan connector melanjutkan proses setelah restart.

Periksa kembali dokumentasi resmi yang sesuai versi saat pekerjaan teknis berlangsung; tautan ini memberi dasar praktik, bukan pengganti pemeriksaan versi.

---

# Panduan Skill dan Efisiensi Agen

**Status:** AKTIF. Review paket skill proyek selesai; commit sumber dan lisensi berada di [UPSTREAM.md](../../.agents/skills/UPSTREAM.md). Dokumen ini menggabungkan hasil seleksi skill dan panduan tooling; aturan otoritatif tetap [batas proyek](07-project-boundaries-and-gates.md).

## Skill yang dipakai

| Skill proyek | Saat digunakan | Batas |
|---|---|---|
| `kafka-cdc-review` | Kafka, Debezium, Connect, schema, replay | Review file lokal; akses cluster, connector, atau mutasi memerlukan tahap yang sesuai. |
| `clickhouse-best-practices` | Tipe, engine, sort key, ingestion, query | Fokus ClickHouse OSS; tidak otomatis memakai Cloud/chdb/MCP atau credential discovery. |
| `using-dbt-for-analytics-engineering` | Model, source, test, lineage, dokumentasi | Cocokkan adapter/versi dan target; dbt dapat menulis warehouse/menjalankan hook. |
| `airflow-authoring-dags` | DAG, dependency, retry, recovery | Adaptasi OSS/Compose; tidak memasang `af` CLI atau trigger DAG hanya karena skill mengusulkannya. |
| `build-dashboard` dan `visualize-data` | Semua dashboard/visualisasi di setiap scope | Terpasang sebagai skill proyek di `.agents/skills/` pada 21 Oktober 2026, dipatok commit upstream. Kebutuhan dan KPI yang disetujui mendahului panduan; tidak mengubah metrik atau mengganti Metabase. Bukan instalasi plugin/runtime. Lihat [standar desain dan provenance](23-dashboard-design-and-visualization.md). |

Review ini memeriksa instruksi dan referensi, bukan audit keamanan seluruh kode upstream atau sertifikasi hasil. Format `SKILL.md`, lisensi, maintainer resmi, bintang, dan klaim benchmark tidak membuktikan bahwa semua tindakan aman atau berguna. Lokasi discovery berbeda antaragen; validasi salinan proyek terhadap versi sumber saat memperbarui.

## Dasar seleksi dan kandidat yang tidak diadopsi

Prioritaskan sumber maintainer resmi, cakupan sempit, kompatibilitas stack lokal, dan pemisahan inspeksi dari mutasi. Kebutuhan lintas stack—requirement, grain/key, data contract, quality/reconciliation, recovery, observability, privacy, dan handoff—dipenuhi melalui aturan proyek, kontrak, ADR, serta pemeriksaan; tidak perlu satu skill baru untuk setiap topik.

| Sumber | Hasil review dan batas |
|---|---|
| [ClickHouse](https://github.com/ClickHouse/agent-skills) | Panduan OSS dipilih; instruksi Cloud/chdb, MCP, atau akses credential tidak otomatis diadopsi. Architecture advisor hanya kandidat bila workload membutuhkan. |
| [dbt Labs](https://github.com/dbt-labs/dbt-agent-skills) | Model/test dipilih; Cloud/MCP/migrasi yang tidak diminta dikecualikan. |
| [Astronomer](https://github.com/astronomer/agents) | Authoring diadaptasi; `testing-dags` yang langsung trigger tidak digunakan apa adanya. |
| [Lenses](https://github.com/lensesio/agentic-engineering-for-apache-kafka) | Referensi review Kafka lokal, bukan pemasangan bundle/MCP atau remediasi otomatis. |
| [Confluent](https://github.com/confluentinc/agent-skills) | Bundle berfokus Cloud/Tableflow/Flink tidak cocok sebagai default stack OSS ini. |
| [Katalog lintas data engineering](https://github.com/vaquarkhan/data-engineering-agent-skills) | Referensi cakupan; installer/hooks/MCP/preset luas tidak dibutuhkan. Tidak ada bukti bahwa repo ini paling banyak dipakai industri. |
| Debezium | Review awal tidak menemukan skill first-party yang sebanding; gunakan dokumentasi connector versi terkait dan skill proyek yang sempit. |

Sebelum menambah/memperbarui skill: pin commit/tag, baca instruksi dan rujukan/script/dependency, periksa alur secret/telemetry dan mutasi, pertahankan batas local-only, lalu uji manfaat pada pekerjaan representatif. Jangan memasang bundle, proxy, gateway, hook, plugin, MCP, atau CLI tambahan tanpa keputusan yang sesuai.

## RTK: keluaran terminal

RTK digunakan setiap kali terminal dipakai, termasuk eksplorasi, analisis, review, audit, dan implementasi. Jalankan command biasa agar hook aktif dapat melakukan rewrite. Jika hook tidak aktif, gunakan `rtk rewrite "<command>"` dan wrapper resmi yang tersedia. Jika tidak ada wrapper, jalankan command biasa dengan output terbatasi. `rtk proxy` hanya untuk memulihkan keluaran kosong/rusak/bertentangan atau mengambil detail yang dielisi; proxy bukan optimasi.

Verifikasi melalui `rtk gain --history`: keberadaan binary, konfigurasi hook, atau entri proxy tidak membuktikan penghematan. RTK tidak memerlukan Git. Periksa status/diff Git hanya jika root repository yang dimaksud dan metadata lokal dapat diakses; jangan membuat repo untuk meloloskan pemeriksaan.

Baseline instalasi terdahulu: Windows/WSL RTK 0.51.0 ditemukan; hook Codex dan Claude mencocokkan tool `Bash`, sehingga tidak membuktikan pemrosesan PowerShell. Plugin Antigravity sempat mencatat 19 command proxy dengan penghematan 0; wrapper terfilter masih perlu diverifikasi per sesi. Global Codex mengacu pada `C:\Users\agivc\.codex\RTK.md`; keberadaan referensi `RTK.md` root bukan bukti file tersedia. Ini catatan pemeriksaan terdahulu, bukan inventaris runtime terkini.

## Caveman: komunikasi implementasi

Gunakan skill Caveman yang tersedia saat mulai membuat, mengubah, atau men-debug code, SQL, konfigurasi, DAG, pipeline, atau test. Batasi pada komunikasi/progress. Jangan terapkan pada eksplorasi, analisis, review, audit, laporan, source, dokumentasi permanen, error string, atau artefak untuk manusia. Bila pemadatan mengaburkan bukti, risiko, ketidakpastian, atau urutan keselamatan, pakai bahasa normal. Skill gaya tulisan tidak otomatis mengurangi pembacaan source/tool calls; proxy/gateway bukan bagian yang telah diizinkan.

## Graphify dan Ponytail

Graphify code-only lokal membantu menemukan dependency/caller setelah source tersedia. Baca source aslinya; graph bukan bukti correctness. Jangan memproses secret, data lokal, cache/build output atau memakai semantic/hosted backend, hooks/upload tanpa keputusan terpisah. Batas parser (termasuk SQL yang tidak tersedia pada pemeriksaan terdahulu) harus dilaporkan.

Ponytail mengikuti [AGENTS.md](../../AGENTS.md): pahami flow, reuse/native/stdlib/dependency terpasang sebelum menulis, pilih diff minimum yang memperbaiki akar masalah, dan tinggalkan pemeriksaan runnable untuk logika non-trivial. RTK memadatkan input terminal; Caveman memadatkan komunikasi; Ponytail mengurangi implementasi yang tidak dibutuhkan. Ukur manfaatnya tanpa menurunkan bukti atau verifikasi.

## Referensi format

[OpenAI Agent Skills](https://developers.openai.com/plugins/concepts/skills), [Claude Code Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview), [Antigravity Skills](https://www.antigravity.google/docs/skills?tab=ide). Format portabel tidak menjamin semua frontmatter/invocation dikenali setiap agen.
