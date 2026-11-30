-- Scope A — Top-up Game: DDL MySQL (diterapkan dan divalidasi pada 2026-10-13)
-- Target dan hasil validasi: MySQL 8.4.11 LTS, InnoDB. Diterapkan ke database lokal oltp_topup_game pada 2026-10-13.
-- Revisi kontrak pelanggan 2026-10-19: diterapkan lewat migrasi 003 dan divalidasi runtime; fresh DDL keseluruhan tidak dijalankan ulang.
-- Jangan jalankan ulang pada database yang sudah berisi schema ini. UUID dibuat oleh generator aplikasi.
-- Session teknis WIB (+07:00); aplikasi mengubah instant ke UTC sebelum mengisi DATETIME.
-- Timestamp sengaja tanpa default/trigger agar DATETIME tidak terisi wall-clock WIB yang lalu dibaca CDC sebagai UTC.
-- Jalankan hanya setelah berkas ini direview dan tahap penerapan MySQL disetujui.
-- Pilih database target yang benar sebelum eksekusi; skrip ini tidak membuat/menghapus database.

SET NAMES utf8mb4;
SET time_zone = '+07:00';

-- MASTER / KATALOG
CREATE TABLE layanan_digital (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_layanan VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    status_aktif BOOLEAN NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_layanan_digital PRIMARY KEY (id),
    CONSTRAINT ck_layanan_digital_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_layanan_digital_kode UNIQUE (kode_layanan),
    CONSTRAINT ck_layanan_digital_kode CHECK (kode_layanan REGEXP '^[a-z0-9_-]+$'),
    CONSTRAINT ck_layanan_digital_aktif CHECK (status_aktif IN (0,1))
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE produk_digital (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_layanan_digital CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_produk VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jenis_produk VARCHAR(24) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    harga_jual_saat_ini DECIMAL(19,4) NOT NULL,
    status_aktif BOOLEAN NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_produk_digital PRIMARY KEY (id),
    CONSTRAINT ck_produk_digital_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_produk_digital_kode UNIQUE (kode_produk),
    CONSTRAINT ck_produk_digital_kode CHECK (kode_produk REGEXP '^[a-z0-9_-]+$'),
    CONSTRAINT ck_produk_digital_aktif CHECK (status_aktif IN (0,1)),
    CONSTRAINT ck_produk_digital_jenis CHECK (jenis_produk IN ('topup', 'voucher')),
    CONSTRAINT ck_produk_digital_harga CHECK (harga_jual_saat_ini >= 0),
    KEY ix_produk_digital_layanan (id_layanan_digital),
    CONSTRAINT fk_produk_digital_layanan FOREIGN KEY (id_layanan_digital)
        REFERENCES layanan_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE detail_produk_isi_ulang (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_produk_digital CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nilai_denominasi VARCHAR(64) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_detail_produk_isi_ulang PRIMARY KEY (id),
    CONSTRAINT ck_detail_produk_isi_ulang_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_detail_isi_ulang_produk UNIQUE (id_produk_digital),
    CONSTRAINT fk_detail_isi_ulang_produk FOREIGN KEY (id_produk_digital)
        REFERENCES produk_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE pelanggan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_pelanggan VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_pengguna VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_tampilan VARCHAR(160) NOT NULL,
    alamat_email VARCHAR(254) COLLATE utf8mb4_0900_bin NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_pelanggan PRIMARY KEY (id),
    CONSTRAINT ck_pelanggan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_pelanggan_kode UNIQUE (kode_pelanggan),
    CONSTRAINT uk_pelanggan_nama_pengguna UNIQUE (nama_pengguna),
    CONSTRAINT uk_pelanggan_alamat_email UNIQUE (alamat_email),
    CONSTRAINT ck_pelanggan_nama_pengguna CHECK (CHAR_LENGTH(nama_pengguna) BETWEEN 3 AND 64 AND NOT REGEXP_LIKE(nama_pengguna, '[^a-z0-9_]', 'c')),
    CONSTRAINT ck_pelanggan_nama_tampilan CHECK (CHAR_LENGTH(TRIM(nama_tampilan)) > 0),
    CONSTRAINT ck_pelanggan_alamat_email CHECK (CHAR_LENGTH(TRIM(alamat_email)) > 0 AND alamat_email = LOWER(alamat_email)),
    CONSTRAINT ck_pelanggan_kode CHECK (kode_pelanggan REGEXP '^[a-z0-9_-]+$')
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

-- DATA REFERENSI
CREATE TABLE metode_pembayaran (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_metode_pembayaran VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_tampilan VARCHAR(80) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_metode_pembayaran PRIMARY KEY (id),
    CONSTRAINT ck_metode_pembayaran_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_metode_pembayaran_kode UNIQUE (kode_metode_pembayaran),
    CONSTRAINT ck_metode_pembayaran_kode CHECK (kode_metode_pembayaran REGEXP '^[a-z0-9_-]+$')
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

-- TRANSAKSI
CREATE TABLE pesanan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_pesanan VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pelanggan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    zona_asal VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_mata_uang CHAR(3) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    total_tagihan DECIMAL(19,4) NOT NULL,
    email_kontak_saat_pesan VARCHAR(254) NULL,
    CONSTRAINT pk_pesanan PRIMARY KEY (id),
    CONSTRAINT ck_pesanan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_pesanan_kode UNIQUE (kode_pesanan),
    CONSTRAINT ck_pesanan_kode CHECK (kode_pesanan REGEXP '^[a-z0-9_-]+$'),
    CONSTRAINT ck_pesanan_zona CHECK (zona_asal IN ('Asia/Jakarta', 'Asia/Makassar', 'Asia/Jayapura')),
    CONSTRAINT ck_pesanan_mata_uang CHECK (kode_mata_uang = 'IDR'),
    CONSTRAINT ck_pesanan_total CHECK (total_tagihan >= 0),
    KEY ix_pesanan_pelanggan (id_pelanggan),
    CONSTRAINT fk_pesanan_pelanggan FOREIGN KEY (id_pelanggan)
        REFERENCES pelanggan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE rincian_pesanan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_produk_digital CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_produk_saat_pesan VARCHAR(160) NOT NULL,
    denominasi_saat_pesan VARCHAR(64) NULL,
    harga_jual_satuan_saat_pesan DECIMAL(19,4) NOT NULL,
    biaya_satuan_saat_pesan DECIMAL(19,4) NOT NULL,
    jumlah INT NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_rincian_pesanan PRIMARY KEY (id),
    CONSTRAINT ck_rincian_pesanan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT ck_rincian_harga CHECK (harga_jual_satuan_saat_pesan >= 0),
    CONSTRAINT ck_rincian_biaya CHECK (biaya_satuan_saat_pesan >= 0),
    CONSTRAINT ck_rincian_jumlah CHECK (jumlah > 0),
    KEY ix_rincian_pesanan_induk (id_pesanan),
    KEY ix_rincian_produk (id_produk_digital),
    CONSTRAINT fk_rincian_pesanan FOREIGN KEY (id_pesanan)
        REFERENCES pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_rincian_produk FOREIGN KEY (id_produk_digital)
        REFERENCES produk_digital (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE percobaan_pembayaran (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_percobaan INT NOT NULL,
    id_metode_pembayaran CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jumlah_pembayaran DECIMAL(19,4) NOT NULL,
    status_pembayaran VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_alasan_gagal VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_hasil_diketahui DATETIME(6) NULL,
    referensi_penyedia VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_percobaan_pembayaran PRIMARY KEY (id),
    CONSTRAINT ck_percobaan_pembayaran_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_pembayaran_pesanan_nomor UNIQUE (id_pesanan, nomor_percobaan),
    CONSTRAINT uk_pembayaran_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT ck_pembayaran_idempotensi_uuid CHECK (kunci_idempotensi REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT ck_pembayaran_nomor CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_pembayaran_jumlah CHECK (jumlah_pembayaran > 0),
    CONSTRAINT ck_pembayaran_status CHECK (status_pembayaran IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_pembayaran_waktu CHECK (status_pembayaran NOT IN ('succeeded', 'failed') OR waktu_hasil_diketahui IS NOT NULL),
    KEY ix_pembayaran_metode (id_metode_pembayaran),
    CONSTRAINT fk_pembayaran_pesanan FOREIGN KEY (id_pesanan)
        REFERENCES pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_pembayaran_metode FOREIGN KEY (id_metode_pembayaran)
        REFERENCES metode_pembayaran (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE permintaan_pemenuhan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_rincian_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_diminta DATETIME(6) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_permintaan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT ck_permintaan_pemenuhan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_permintaan_pemenuhan_rincian UNIQUE (id_rincian_pesanan),
    CONSTRAINT uk_permintaan_pemenuhan_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT ck_permintaan_idempotensi_uuid CHECK (kunci_idempotensi REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT fk_permintaan_pemenuhan_rincian FOREIGN KEY (id_rincian_pesanan)
        REFERENCES rincian_pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE percobaan_pemenuhan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_permintaan_pemenuhan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_percobaan INT NOT NULL,
    status_percobaan VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dimulai DATETIME(6) NOT NULL,
    waktu_selesai DATETIME(6) NULL,
    kode_alasan_gagal VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_percobaan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT ck_percobaan_pemenuhan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_pemenuhan_permintaan_nomor UNIQUE (id_permintaan_pemenuhan, nomor_percobaan),
    CONSTRAINT ck_pemenuhan_nomor CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_pemenuhan_status CHECK (status_percobaan IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_pemenuhan_waktu CHECK (status_percobaan NOT IN ('succeeded', 'failed') OR waktu_selesai IS NOT NULL),
    CONSTRAINT fk_percobaan_pemenuhan_permintaan FOREIGN KEY (id_permintaan_pemenuhan)
        REFERENCES permintaan_pemenuhan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE tujuan_pemenuhan (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_rincian_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jenis_tujuan VARCHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_tujuan_pemenuhan PRIMARY KEY (id),
    CONSTRAINT ck_tujuan_pemenuhan_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_tujuan_pemenuhan_rincian UNIQUE (id_rincian_pesanan),
    CONSTRAINT ck_tujuan_pemenuhan_jenis CHECK (jenis_tujuan = 'game_account'),
    CONSTRAINT fk_tujuan_pemenuhan_rincian FOREIGN KEY (id_rincian_pesanan)
        REFERENCES rincian_pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE detail_tujuan_isi_ulang (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_tujuan_pemenuhan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pemain_game VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_server_game VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_riot VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    tag_riot VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_detail_tujuan_isi_ulang PRIMARY KEY (id),
    CONSTRAINT ck_detail_tujuan_isi_ulang_id_uuid CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_detail_tujuan_isi_ulang_target UNIQUE (id_tujuan_pemenuhan),
    CONSTRAINT fk_detail_tujuan_isi_ulang_target FOREIGN KEY (id_tujuan_pemenuhan)
        REFERENCES tujuan_pemenuhan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;
