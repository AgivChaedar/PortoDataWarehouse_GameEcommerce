-- Scope B: diterapkan dan diverifikasi pada MySQL proyek 2026-10-27.
-- Target: oltp_topup_game, MySQL 8.4.11, server_id 5401; data A dipertahankan.
-- Jangan jalankan ulang pada target ini; DDL MySQL dapat implicit commit.
-- Prasyarat: schema Scope A beserta revisi pelanggan sudah tersedia.
-- Jalankan hanya pada target lokal yang disetujui dalam tahap penerapan vendor ini.
-- Tidak membuat database, backfill, menghapus data, atau mengaktifkan B2.
-- Jangan rerun buta. Periksa metadata aktual setelah kegagalan parsial.
-- MySQL DDL dapat implicit commit; PostgreSQL dibungkus satu transaksi.
-- Instant MySQL DATETIME wajib UTC; tampilan/sesi teknis WIB.
SET NAMES utf8mb4;
SET time_zone = '+07:00';

-- Fase expand: nullable agar writer Scope A lama tetap dapat menulis.
ALTER TABLE pesanan
    ADD COLUMN subtotal DECIMAL(19,4) NULL,
    ADD COLUMN total_potongan DECIMAL(19,4) NULL,
    ADD COLUMN waktu_batas_bayar DATETIME(6) NULL,
    ADD COLUMN waktu_pembayaran_ditutup DATETIME(6) NULL,
    ADD CONSTRAINT ck_pesanan_nominal_scope_b CHECK (
        (subtotal IS NULL AND total_potongan IS NULL)
        OR (subtotal IS NOT NULL AND total_potongan IS NOT NULL
            AND subtotal >= 0 AND total_potongan >= 0
            AND total_potongan <= subtotal
            AND total_tagihan = subtotal - total_potongan)
    ),
    ADD CONSTRAINT ck_pesanan_batas_scope_b CHECK (
        waktu_batas_bayar IS NULL OR waktu_batas_bayar > waktu_dibuat
    ),
    ADD CONSTRAINT ck_pesanan_tutup_scope_b CHECK (
        waktu_pembayaran_ditutup IS NULL
        OR (waktu_batas_bayar IS NOT NULL
            AND waktu_pembayaran_ditutup >= waktu_batas_bayar)
    );

-- ADR-006: snapshot jenis saat checkout; NULL historis tidak ditebak dari master kini.
ALTER TABLE rincian_pesanan
    ADD COLUMN jenis_produk_saat_pesan VARCHAR(24) CHARACTER SET ascii COLLATE ascii_bin NULL,
    ADD CONSTRAINT ck_rincian_jenis_produk_scope_b CHECK (
        jenis_produk_saat_pesan IS NULL
        OR jenis_produk_saat_pesan IN ('topup', 'voucher')
    );

CREATE TABLE unit_voucher (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_permintaan_pemenuhan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_unit INTEGER NOT NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_unit_voucher PRIMARY KEY (id),
    CONSTRAINT ck_unit_voucher_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT ck_unit_voucher_kunci_idempotensi CHECK (kunci_idempotensi REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_unit_voucher_1 UNIQUE (id_permintaan_pemenuhan, nomor_unit),
    CONSTRAINT uk_unit_voucher_2 UNIQUE (kunci_idempotensi),
    CONSTRAINT ck_unit_voucher_1 CHECK (nomor_unit > 0),
    CONSTRAINT fk_unit_voucher_1 FOREIGN KEY (id_permintaan_pemenuhan) REFERENCES permintaan_pemenuhan (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE percobaan_penerbitan_voucher (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_unit_voucher CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_percobaan INTEGER NOT NULL,
    status_percobaan VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dimulai DATETIME(6) NOT NULL,
    waktu_selesai DATETIME(6) NULL,
    kode_alasan_gagal VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    referensi_penyedia VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_percobaan_penerbitan_voucher PRIMARY KEY (id),
    CONSTRAINT ck_percobaan_penerbitan_voucher_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_percobaan_penerbitan_voucher_1 UNIQUE (id_unit_voucher, nomor_percobaan),
    CONSTRAINT ck_percobaan_penerbitan_voucher_1 CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_percobaan_penerbitan_voucher_2 CHECK (status_percobaan IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_percobaan_penerbitan_voucher_3 CHECK (status_percobaan NOT IN ('succeeded', 'failed') OR waktu_selesai IS NOT NULL),
    CONSTRAINT ck_percobaan_penerbitan_voucher_4 CHECK (waktu_selesai IS NULL OR waktu_selesai >= waktu_dimulai),
    CONSTRAINT fk_percobaan_penerbitan_voucher_1 FOREIGN KEY (id_unit_voucher) REFERENCES unit_voucher (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE kode_voucher (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_unit_voucher CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_voucher VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_diperoleh DATETIME(6) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_kode_voucher PRIMARY KEY (id),
    CONSTRAINT ck_kode_voucher_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_kode_voucher_1 UNIQUE (id_unit_voucher),
    CONSTRAINT uk_kode_voucher_2 UNIQUE (kode_voucher),
    CONSTRAINT ck_kode_voucher_1 CHECK (CHAR_LENGTH(TRIM(kode_voucher)) > 0),
    CONSTRAINT fk_kode_voucher_1 FOREIGN KEY (id_unit_voucher) REFERENCES unit_voucher (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE percobaan_pengiriman_voucher (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_kode_voucher CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_percobaan INTEGER NOT NULL,
    status_percobaan VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dimulai DATETIME(6) NOT NULL,
    waktu_selesai DATETIME(6) NULL,
    kode_alasan_gagal VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_percobaan_pengiriman_voucher PRIMARY KEY (id),
    CONSTRAINT ck_percobaan_pengiriman_voucher_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_percobaan_pengiriman_voucher_1 UNIQUE (id_kode_voucher, nomor_percobaan),
    CONSTRAINT ck_percobaan_pengiriman_voucher_1 CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_percobaan_pengiriman_voucher_2 CHECK (status_percobaan IN ('pending', 'succeeded', 'failed', 'unknown')),
    CONSTRAINT ck_percobaan_pengiriman_voucher_3 CHECK (status_percobaan NOT IN ('succeeded', 'failed') OR waktu_selesai IS NOT NULL),
    CONSTRAINT ck_percobaan_pengiriman_voucher_4 CHECK (waktu_selesai IS NULL OR waktu_selesai >= waktu_dimulai),
    CONSTRAINT fk_percobaan_pengiriman_voucher_1 FOREIGN KEY (id_kode_voucher) REFERENCES kode_voucher (id) ON UPDATE RESTRICT ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE program_promo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_program VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nama_program VARCHAR(160) NOT NULL,
    nominal_potongan DECIMAL(19,4) NOT NULL,
    minimum_subtotal DECIMAL(19,4) NOT NULL,
    waktu_mulai DATETIME(6) NOT NULL,
    waktu_akhir DATETIME(6) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_program_promo PRIMARY KEY (id),
    CONSTRAINT ck_program_promo_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_program_promo_1 UNIQUE (kode_program),
    CONSTRAINT ck_program_promo_1 CHECK (nominal_potongan > 0),
    CONSTRAINT ck_program_promo_2 CHECK (minimum_subtotal >= 0),
    CONSTRAINT ck_program_promo_3 CHECK (waktu_akhir > waktu_mulai),
    CONSTRAINT ck_program_promo_4 CHECK (CHAR_LENGTH(TRIM(kode_program)) > 0),
    CONSTRAINT ck_program_promo_5 CHECK (CHAR_LENGTH(TRIM(nama_program)) > 0)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE klaim_promo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pelanggan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_program_promo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_diklaim DATETIME(6) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    CONSTRAINT pk_klaim_promo PRIMARY KEY (id),
    CONSTRAINT ck_klaim_promo_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_klaim_promo_1 UNIQUE (id_pelanggan, id_program_promo),
    CONSTRAINT fk_klaim_promo_1 FOREIGN KEY (id_pelanggan) REFERENCES pelanggan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_klaim_promo_2 FOREIGN KEY (id_program_promo) REFERENCES program_promo (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    KEY ix_klaim_promo_2 (id_program_promo)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;

CREATE TABLE penggunaan_promo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_klaim_promo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    status_penggunaan VARCHAR(16) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nominal_potongan_saat_pesan DECIMAL(19,4) NOT NULL,
    minimum_subtotal_saat_pesan DECIMAL(19,4) NOT NULL,
    waktu_mulai_program_saat_pesan DATETIME(6) NOT NULL,
    waktu_akhir_program_saat_pesan DATETIME(6) NOT NULL,
    waktu_ditahan DATETIME(6) NOT NULL,
    waktu_dikonsumsi DATETIME(6) NULL,
    waktu_dilepas DATETIME(6) NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    CONSTRAINT pk_penggunaan_promo PRIMARY KEY (id),
    CONSTRAINT ck_penggunaan_promo_id CHECK (id REGEXP '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'),
    CONSTRAINT uk_penggunaan_promo_1 UNIQUE (id_pesanan),
    CONSTRAINT ck_penggunaan_promo_1 CHECK (status_penggunaan IN ('held', 'consumed', 'released')),
    CONSTRAINT ck_penggunaan_promo_2 CHECK (nominal_potongan_saat_pesan > 0),
    CONSTRAINT ck_penggunaan_promo_3 CHECK (minimum_subtotal_saat_pesan >= 0),
    CONSTRAINT ck_penggunaan_promo_4 CHECK (waktu_akhir_program_saat_pesan > waktu_mulai_program_saat_pesan),
    CONSTRAINT ck_penggunaan_promo_5 CHECK (waktu_ditahan >= waktu_mulai_program_saat_pesan AND waktu_ditahan < waktu_akhir_program_saat_pesan),
    CONSTRAINT ck_penggunaan_promo_6 CHECK ((status_penggunaan = 'held' AND waktu_dikonsumsi IS NULL AND waktu_dilepas IS NULL) OR (status_penggunaan = 'consumed' AND waktu_dikonsumsi IS NOT NULL AND waktu_dilepas IS NULL) OR (status_penggunaan = 'released' AND waktu_dikonsumsi IS NULL AND waktu_dilepas IS NOT NULL)),
    CONSTRAINT ck_penggunaan_promo_7 CHECK (waktu_dikonsumsi IS NULL OR waktu_dikonsumsi >= waktu_ditahan),
    CONSTRAINT ck_penggunaan_promo_8 CHECK (waktu_dilepas IS NULL OR waktu_dilepas >= waktu_ditahan),
    CONSTRAINT fk_penggunaan_promo_1 FOREIGN KEY (id_klaim_promo) REFERENCES klaim_promo (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_penggunaan_promo_2 FOREIGN KEY (id_pesanan) REFERENCES pesanan (id) ON UPDATE RESTRICT ON DELETE RESTRICT,
    klaim_aktif CHAR(36) CHARACTER SET ascii COLLATE ascii_bin GENERATED ALWAYS AS (CASE WHEN status_penggunaan IN ('held', 'consumed') THEN id_klaim_promo ELSE NULL END) VIRTUAL,
    CONSTRAINT uk_penggunaan_promo_klaim_aktif UNIQUE (klaim_aktif),
    KEY ix_penggunaan_promo_1 (id_klaim_promo)
) ENGINE=InnoDB DEFAULT CHARACTER SET=utf8mb4;
