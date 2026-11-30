-- Scope A — Top-up Game: DDL PostgreSQL (diterapkan dan divalidasi pada 2026-10-13)
-- Target usulan: PostgreSQL 18.x (18.6 adalah minor terbaru saat rancangan diperiksa).
-- Revisi kontrak pelanggan 2026-10-19: diterapkan lewat migrasi 003 dan divalidasi runtime; fresh DDL keseluruhan tidak dijalankan ulang.
-- UUID dibuat oleh generator aplikasi agar kontrak MySQL/PostgreSQL setara.
-- Jalankan hanya setelah berkas ini direview dan tahap penerapan PostgreSQL disetujui.
-- Skrip ini tidak membuat/menghapus database atau schema.

BEGIN;
SET LOCAL TIME ZONE 'UTC';

-- MASTER / KATALOG
CREATE TABLE layanan_digital (
    id UUID NOT NULL,
    kode_layanan VARCHAR(64) COLLATE "C" NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    status_aktif BOOLEAN NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_layanan_digital PRIMARY KEY (id),
    CONSTRAINT uk_layanan_digital_kode UNIQUE (kode_layanan),
    CONSTRAINT ck_layanan_digital_kode_lower CHECK (kode_layanan ~ '^[a-z0-9_-]+$')
);

CREATE TABLE produk_digital (
    id UUID NOT NULL,
    id_layanan_digital UUID NOT NULL,
    kode_produk VARCHAR(64) COLLATE "C" NOT NULL,
    jenis_produk VARCHAR(24) COLLATE "C" NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    harga_jual_saat_ini NUMERIC(19,4) NOT NULL,
    status_aktif BOOLEAN NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_produk_digital PRIMARY KEY (id),
    CONSTRAINT uk_produk_digital_kode UNIQUE (kode_produk),
    CONSTRAINT ck_produk_digital_kode_lower CHECK (kode_produk ~ '^[a-z0-9_-]+$'),
    CONSTRAINT ck_produk_digital_jenis CHECK (jenis_produk IN ('topup', 'voucher')),
    CONSTRAINT ck_produk_digital_harga CHECK (harga_jual_saat_ini >= 0),
    CONSTRAINT fk_produk_digital_layanan FOREIGN KEY (id_layanan_digital)
        REFERENCES layanan_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);
CREATE INDEX ix_produk_digital_layanan ON produk_digital (id_layanan_digital);

CREATE TABLE detail_produk_isi_ulang (
    id UUID NOT NULL,
    id_produk_digital UUID NOT NULL,
    nilai_denominasi VARCHAR(64) NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_detail_produk_isi_ulang PRIMARY KEY (id),
    CONSTRAINT uk_detail_isi_ulang_produk UNIQUE (id_produk_digital),
    CONSTRAINT fk_detail_isi_ulang_produk FOREIGN KEY (id_produk_digital)
        REFERENCES produk_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE pelanggan (
    id UUID NOT NULL,
    kode_pelanggan VARCHAR(64) COLLATE "C" NOT NULL,
    nama_pengguna VARCHAR(64) COLLATE "C" NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    alamat_email VARCHAR(254) COLLATE "C" NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_pelanggan PRIMARY KEY (id),
    CONSTRAINT uk_pelanggan_kode UNIQUE (kode_pelanggan),
    CONSTRAINT uk_pelanggan_nama_pengguna UNIQUE (nama_pengguna),
    CONSTRAINT uk_pelanggan_alamat_email UNIQUE (alamat_email),
    CONSTRAINT ck_pelanggan_nama_pengguna CHECK (CHAR_LENGTH(nama_pengguna) BETWEEN 3 AND 64 AND nama_pengguna !~ '[^a-z0-9_]'),
    CONSTRAINT ck_pelanggan_nama_tampilan CHECK (CHAR_LENGTH(TRIM(nama_tampilan)) > 0),
    CONSTRAINT ck_pelanggan_alamat_email CHECK (CHAR_LENGTH(TRIM(alamat_email)) > 0 AND alamat_email = LOWER(alamat_email)),
    CONSTRAINT ck_pelanggan_kode_lower CHECK (kode_pelanggan ~ '^[a-z0-9_-]+$')
);

-- DATA REFERENSI
CREATE TABLE metode_pembayaran (
    id UUID NOT NULL,
    kode_metode_pembayaran VARCHAR(32) COLLATE "C" NOT NULL,
    nama_tampilan VARCHAR(80) NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_metode_pembayaran PRIMARY KEY (id),
    CONSTRAINT uk_metode_pembayaran_kode UNIQUE (kode_metode_pembayaran),
    CONSTRAINT ck_metode_pembayaran_kode_lower CHECK (kode_metode_pembayaran ~ '^[a-z0-9_-]+$')
);

-- TRANSAKSI
CREATE TABLE pesanan (
    id UUID NOT NULL,
    kode_pesanan VARCHAR(64) COLLATE "C" NOT NULL,
    id_pelanggan UUID,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    zona_asal VARCHAR(64) COLLATE "C" NOT NULL,
    kode_mata_uang CHAR(3) COLLATE "C" NOT NULL,
    total_tagihan NUMERIC(19,4) NOT NULL,
    email_kontak_saat_pesan VARCHAR(254),
    CONSTRAINT pk_pesanan PRIMARY KEY (id),
    CONSTRAINT uk_pesanan_kode UNIQUE (kode_pesanan),
    CONSTRAINT ck_pesanan_kode_lower CHECK (kode_pesanan ~ '^[a-z0-9_-]+$'),
    CONSTRAINT ck_pesanan_zona CHECK (zona_asal IN ('Asia/Jakarta', 'Asia/Makassar', 'Asia/Jayapura')),
    CONSTRAINT ck_pesanan_mata_uang CHECK (kode_mata_uang = 'IDR'),
    CONSTRAINT ck_pesanan_total CHECK (total_tagihan >= 0),
    CONSTRAINT fk_pesanan_pelanggan FOREIGN KEY (id_pelanggan)
        REFERENCES pelanggan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);
CREATE INDEX ix_pesanan_pelanggan ON pesanan (id_pelanggan);

CREATE TABLE rincian_pesanan (
    id UUID NOT NULL,
    id_pesanan UUID NOT NULL,
    id_produk_digital UUID NOT NULL,
    nama_produk_saat_pesan VARCHAR(160) NOT NULL,
    denominasi_saat_pesan VARCHAR(64),
    harga_jual_satuan_saat_pesan NUMERIC(19,4) NOT NULL,
    biaya_satuan_saat_pesan NUMERIC(19,4) NOT NULL,
    jumlah INTEGER NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_rincian_pesanan PRIMARY KEY (id),
    CONSTRAINT ck_rincian_harga CHECK (harga_jual_satuan_saat_pesan >= 0),
    CONSTRAINT ck_rincian_biaya CHECK (biaya_satuan_saat_pesan >= 0),
    CONSTRAINT ck_rincian_jumlah CHECK (jumlah > 0),
    CONSTRAINT fk_rincian_pesanan FOREIGN KEY (id_pesanan)
        REFERENCES pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_rincian_produk FOREIGN KEY (id_produk_digital)
        REFERENCES produk_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);
CREATE INDEX ix_rincian_pesanan_induk ON rincian_pesanan (id_pesanan);
CREATE INDEX ix_rincian_produk ON rincian_pesanan (id_produk_digital);

CREATE TABLE percobaan_pembayaran (
    id UUID NOT NULL,
    id_pesanan UUID NOT NULL,
    nomor_percobaan INTEGER NOT NULL,
    id_metode_pembayaran UUID NOT NULL,
    jumlah_pembayaran NUMERIC(19,4) NOT NULL,
    status_pembayaran VARCHAR(16) COLLATE "C" NOT NULL,
    kode_alasan_gagal VARCHAR(64) COLLATE "C",
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_hasil_diketahui TIMESTAMPTZ(6),
    referensi_penyedia VARCHAR(128) COLLATE "C",
    kunci_idempotensi UUID NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_percobaan_pembayaran PRIMARY KEY (id),
    CONSTRAINT uk_pembayaran_pesanan_nomor UNIQUE (id_pesanan, nomor_percobaan),
    CONSTRAINT uk_pembayaran_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT ck_pembayaran_nomor CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_pembayaran_jumlah CHECK (jumlah_pembayaran > 0),
    CONSTRAINT ck_pembayaran_status CHECK (status_pembayaran IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_pembayaran_waktu CHECK (status_pembayaran NOT IN ('succeeded', 'failed') OR waktu_hasil_diketahui IS NOT NULL),
    CONSTRAINT fk_pembayaran_pesanan FOREIGN KEY (id_pesanan)
        REFERENCES pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_pembayaran_metode FOREIGN KEY (id_metode_pembayaran)
        REFERENCES metode_pembayaran (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);
CREATE INDEX ix_pembayaran_metode ON percobaan_pembayaran (id_metode_pembayaran);

CREATE TABLE permintaan_pemenuhan (
    id UUID NOT NULL,
    id_rincian_pesanan UUID NOT NULL,
    kunci_idempotensi UUID NOT NULL,
    waktu_diminta TIMESTAMPTZ(6) NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_permintaan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT uk_permintaan_pemenuhan_rincian UNIQUE (id_rincian_pesanan),
    CONSTRAINT uk_permintaan_pemenuhan_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT fk_permintaan_pemenuhan_rincian FOREIGN KEY (id_rincian_pesanan)
        REFERENCES rincian_pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE percobaan_pemenuhan (
    id UUID NOT NULL,
    id_permintaan_pemenuhan UUID NOT NULL,
    nomor_percobaan INTEGER NOT NULL,
    status_percobaan VARCHAR(16) COLLATE "C" NOT NULL,
    waktu_dimulai TIMESTAMPTZ(6) NOT NULL,
    waktu_selesai TIMESTAMPTZ(6),
    kode_alasan_gagal VARCHAR(64) COLLATE "C",
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    waktu_diperbarui TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_percobaan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT uk_pemenuhan_permintaan_nomor UNIQUE (id_permintaan_pemenuhan, nomor_percobaan),
    CONSTRAINT ck_pemenuhan_nomor CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_pemenuhan_status CHECK (status_percobaan IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_pemenuhan_waktu CHECK (status_percobaan NOT IN ('succeeded', 'failed') OR waktu_selesai IS NOT NULL),
    CONSTRAINT fk_percobaan_pemenuhan_permintaan FOREIGN KEY (id_permintaan_pemenuhan)
        REFERENCES permintaan_pemenuhan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE tujuan_pemenuhan (
    id UUID NOT NULL,
    id_rincian_pesanan UUID NOT NULL,
    jenis_tujuan VARCHAR(32) COLLATE "C" NOT NULL,
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_tujuan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT uk_tujuan_pemenuhan_rincian UNIQUE (id_rincian_pesanan),
    CONSTRAINT ck_tujuan_pemenuhan_jenis CHECK (jenis_tujuan = 'game_account'),
    CONSTRAINT fk_tujuan_pemenuhan_rincian FOREIGN KEY (id_rincian_pesanan)
        REFERENCES rincian_pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

CREATE TABLE detail_tujuan_isi_ulang (
    id UUID NOT NULL,
    id_tujuan_pemenuhan UUID NOT NULL,
    id_pemain_game VARCHAR(128) COLLATE "C",
    id_server_game VARCHAR(128) COLLATE "C",
    id_riot VARCHAR(128) COLLATE "C",
    tag_riot VARCHAR(64) COLLATE "C",
    waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    CONSTRAINT pk_detail_tujuan_isi_ulang PRIMARY KEY (id),
    CONSTRAINT uk_detail_tujuan_isi_ulang_target UNIQUE (id_tujuan_pemenuhan),
    CONSTRAINT fk_detail_tujuan_isi_ulang_target FOREIGN KEY (id_tujuan_pemenuhan)
        REFERENCES tujuan_pemenuhan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
);

COMMIT;
