-- Scope C: sumber DDL migrasi; sudah diterapkan pada MySQL portofolio A/B pada 27 Oktober 2026.
-- Jangan jalankan ulang seluruh file pada database yang sudah memiliki tabel/kolom C.
-- Target: enam tabel C dan tiga kolom nullable tambahan; tidak membuat database, seed, atau backfill.
-- Backup dan bukti penerapan/preservasi data ada pada D-C14/C-6f di docs/technical/11-technical-stage-plan.md.
-- MySQL DDL dapat implicit commit; gunakan checkpoint recovery, bukan rollback asumtif.
-- Waktu MySQL DATETIME wajib UTC; tidak ada default/trigger saldo.


SET NAMES utf8mb4;


CREATE TABLE reseller (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_pelanggan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    status_aktif TINYINT NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_reseller_pelanggan UNIQUE (id_pelanggan),
    CONSTRAINT fk_reseller_pelanggan FOREIGN KEY (id_pelanggan) REFERENCES pelanggan (id),
    CONSTRAINT ck_reseller_aktif CHECK (status_aktif IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE harga_reseller (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_produk_digital CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    harga_jual DECIMAL(19,4) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_harga_reseller_produk UNIQUE (id_produk_digital),
    CONSTRAINT fk_harga_reseller_produk FOREIGN KEY (id_produk_digital) REFERENCES produk_digital (id),
    CONSTRAINT ck_harga_reseller_positif CHECK (harga_jual > 0)
) ENGINE=InnoDB;

CREATE TABLE rekening_saldo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_reseller CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    kode_mata_uang CHAR(3) NOT NULL,
    jumlah_saldo DECIMAL(19,4) NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_rekening_reseller UNIQUE (id_reseller),
    CONSTRAINT fk_rekening_reseller FOREIGN KEY (id_reseller) REFERENCES reseller (id),
    CONSTRAINT ck_rekening_idr CHECK (kode_mata_uang = 'IDR'),
    CONSTRAINT ck_rekening_nonnegatif CHECK (jumlah_saldo >= 0)
) ENGINE=InnoDB;

CREATE TABLE deposit_saldo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_rekening_saldo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jumlah_deposit DECIMAL(19,4) NOT NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_deposit_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT fk_deposit_rekening FOREIGN KEY (id_rekening_saldo) REFERENCES rekening_saldo (id),
    CONSTRAINT ck_deposit_positif CHECK (jumlah_deposit > 0)
) ENGINE=InnoDB;

CREATE INDEX ix_c_deposit_saldo_id_rekening_saldo ON deposit_saldo (id_rekening_saldo);

CREATE TABLE percobaan_pembayaran_deposit (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_deposit_saldo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    nomor_percobaan INTEGER NOT NULL,
    id_metode_pembayaran CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jumlah_pembayaran DECIMAL(19,4) NOT NULL,
    status_pembayaran VARCHAR(16) NOT NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    referensi_penyedia VARCHAR(128) NULL,
    kode_alasan_gagal VARCHAR(64) NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    waktu_hasil_diketahui DATETIME(6) NULL,
    waktu_diperbarui DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_attempt_deposit_nomor UNIQUE (id_deposit_saldo, nomor_percobaan),
    CONSTRAINT uq_attempt_deposit_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT fk_attempt_deposit FOREIGN KEY (id_deposit_saldo) REFERENCES deposit_saldo (id),
    CONSTRAINT fk_attempt_deposit_metode FOREIGN KEY (id_metode_pembayaran) REFERENCES metode_pembayaran (id),
    CONSTRAINT ck_attempt_deposit_nomor CHECK (nomor_percobaan > 0),
    CONSTRAINT ck_attempt_deposit_nominal CHECK (jumlah_pembayaran > 0),
    CONSTRAINT ck_attempt_deposit_status CHECK (status_pembayaran IN ('pending', 'unknown', 'succeeded', 'failed')),
    CONSTRAINT ck_attempt_deposit_waktu CHECK (status_pembayaran IN ('pending', 'unknown') OR waktu_hasil_diketahui IS NOT NULL)
) ENGINE=InnoDB;

CREATE INDEX ix_c_percobaan_pembayaran_deposit_id_metode_pembayaran ON percobaan_pembayaran_deposit (id_metode_pembayaran);

CREATE TABLE mutasi_saldo (
    id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_rekening_saldo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    jenis_mutasi VARCHAR(24) NOT NULL,
    jumlah_mutasi DECIMAL(19,4) NOT NULL,
    kunci_idempotensi CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    id_deposit_saldo CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_percobaan_pembayaran_deposit CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_percobaan_pembayaran CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_mutasi_saldo_asal CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_rincian_pesanan CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    id_unit_voucher CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
    waktu_dibuat DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_mutasi_idempotensi UNIQUE (kunci_idempotensi),
    CONSTRAINT uq_mutasi_deposit UNIQUE (id_deposit_saldo),
    CONSTRAINT uq_mutasi_deposit_attempt UNIQUE (id_percobaan_pembayaran_deposit),
    CONSTRAINT uq_mutasi_pesanan UNIQUE (id_pesanan),
    CONSTRAINT uq_mutasi_bayar UNIQUE (id_percobaan_pembayaran),
    CONSTRAINT uq_mutasi_refund_topup UNIQUE (id_rincian_pesanan),
    CONSTRAINT uq_mutasi_refund_voucher UNIQUE (id_unit_voucher),
    CONSTRAINT fk_mutasi_rekening FOREIGN KEY (id_rekening_saldo) REFERENCES rekening_saldo (id),
    CONSTRAINT fk_mutasi_deposit FOREIGN KEY (id_deposit_saldo) REFERENCES deposit_saldo (id),
    CONSTRAINT fk_mutasi_deposit_attempt FOREIGN KEY (id_percobaan_pembayaran_deposit) REFERENCES percobaan_pembayaran_deposit (id),
    CONSTRAINT fk_mutasi_pesanan FOREIGN KEY (id_pesanan) REFERENCES pesanan (id),
    CONSTRAINT fk_mutasi_bayar FOREIGN KEY (id_percobaan_pembayaran) REFERENCES percobaan_pembayaran (id),
    CONSTRAINT fk_mutasi_asal FOREIGN KEY (id_mutasi_saldo_asal) REFERENCES mutasi_saldo (id),
    CONSTRAINT fk_mutasi_rincian FOREIGN KEY (id_rincian_pesanan) REFERENCES rincian_pesanan (id),
    CONSTRAINT fk_mutasi_unit FOREIGN KEY (id_unit_voucher) REFERENCES unit_voucher (id),
    CONSTRAINT ck_mutasi_positif CHECK (jumlah_mutasi > 0),
    CONSTRAINT ck_mutasi_referensi CHECK (
        (jenis_mutasi = 'deposit'
         AND id_deposit_saldo IS NOT NULL AND id_percobaan_pembayaran_deposit IS NOT NULL
         AND id_pesanan IS NULL AND id_percobaan_pembayaran IS NULL
         AND id_mutasi_saldo_asal IS NULL AND id_rincian_pesanan IS NULL AND id_unit_voucher IS NULL)
        OR (jenis_mutasi = 'pembelian'
         AND id_deposit_saldo IS NULL AND id_percobaan_pembayaran_deposit IS NULL
         AND id_pesanan IS NOT NULL AND id_percobaan_pembayaran IS NOT NULL
         AND id_mutasi_saldo_asal IS NULL AND id_rincian_pesanan IS NULL AND id_unit_voucher IS NULL)
        OR (jenis_mutasi = 'pengembalian'
         AND id_deposit_saldo IS NULL AND id_percobaan_pembayaran_deposit IS NULL
         AND id_pesanan IS NULL AND id_percobaan_pembayaran IS NULL
         AND id_mutasi_saldo_asal IS NOT NULL
         AND ((id_rincian_pesanan IS NOT NULL AND id_unit_voucher IS NULL)
           OR (id_rincian_pesanan IS NULL AND id_unit_voucher IS NOT NULL)))
    ),
    CONSTRAINT ck_mutasi_bukan_diri CHECK (id_mutasi_saldo_asal IS NULL OR id_mutasi_saldo_asal <> id)
) ENGINE=InnoDB;

CREATE INDEX ix_c_mutasi_saldo_id_rekening_saldo ON mutasi_saldo (id_rekening_saldo);

CREATE INDEX ix_c_mutasi_saldo_id_mutasi_saldo_asal ON mutasi_saldo (id_mutasi_saldo_asal);

ALTER TABLE pesanan ADD COLUMN id_reseller CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL;
ALTER TABLE pesanan ADD CONSTRAINT fk_pesanan_reseller FOREIGN KEY (id_reseller) REFERENCES reseller (id);
CREATE INDEX ix_pesanan_reseller ON pesanan (id_reseller);


-- Penutupan pemenuhan minimum: NULL historis tidak diisi dari jumlah attempt.
-- Writer wajib menolak penutupan saat sukses/produk/attempt aktif atau ambigu ada.
-- Sesudah ditutup, tidak ada attempt baru; callback duplikat memakai hasil tersimpan.
ALTER TABLE permintaan_pemenuhan
    ADD COLUMN waktu_gagal_final DATETIME(6) NULL,
    ADD CONSTRAINT ck_request_gagal_final_waktu CHECK (
        waktu_gagal_final IS NULL OR waktu_gagal_final >= waktu_diminta
    );
ALTER TABLE unit_voucher
    ADD COLUMN waktu_gagal_final DATETIME(6) NULL,
    ADD CONSTRAINT ck_unit_gagal_final_waktu CHECK (
        waktu_gagal_final IS NULL OR waktu_gagal_final >= waktu_dibuat
    );

-- Pemeriksaan read-only setelah penerapan yang mendapat izin: hasil harus kosong.
-- Ledger mulai dari nol; tanpa mutasi saldo awal tersembunyi.
SELECT r.id, r.jumlah_saldo,
       COALESCE(SUM(CASE WHEN m.jenis_mutasi = 'pembelian'
                         THEN -m.jumlah_mutasi ELSE m.jumlah_mutasi END), 0) AS saldo_histori
FROM rekening_saldo r LEFT JOIN mutasi_saldo m ON m.id_rekening_saldo = r.id
GROUP BY r.id, r.jumlah_saldo
HAVING r.jumlah_saldo <> COALESCE(SUM(CASE WHEN m.jenis_mutasi = 'pembelian'
                                          THEN -m.jumlah_mutasi ELSE m.jumlah_mutasi END), 0);

-- Pengembalian harus pada rekening yang sama dan tidak melampaui debit pembelian.
SELECT a.id
FROM mutasi_saldo a JOIN mutasi_saldo p ON p.id_mutasi_saldo_asal = a.id
GROUP BY a.id, a.jenis_mutasi, a.jumlah_mutasi, a.id_rekening_saldo
HAVING a.jenis_mutasi <> 'pembelian' OR SUM(p.jumlah_mutasi) > a.jumlah_mutasi
    OR SUM(CASE WHEN p.id_rekening_saldo <> a.id_rekening_saldo THEN 1 ELSE 0 END) > 0;


-- Penutupan top-up tidak boleh berkonflik dengan hasil/attempt aktif atau baru.
-- Hasil harus kosong. Ini membaca saja; bukan enforcement transaksi writer.
SELECT DISTINCT r.id
FROM permintaan_pemenuhan r
JOIN percobaan_pemenuhan a ON a.id_permintaan_pemenuhan = r.id
WHERE r.waktu_gagal_final IS NOT NULL
  AND (a.status_percobaan IN ('succeeded', 'pending', 'unknown')
       OR a.waktu_dimulai > r.waktu_gagal_final);

-- Unit gagal final tidak boleh memiliki kode, attempt ambigu/aktif/sukses atau baru.
SELECT DISTINCT u.id
FROM unit_voucher u
LEFT JOIN kode_voucher k ON k.id_unit_voucher = u.id
LEFT JOIN percobaan_penerbitan_voucher a ON a.id_unit_voucher = u.id
WHERE u.waktu_gagal_final IS NOT NULL
  AND (k.id IS NOT NULL OR a.status_percobaan IN ('succeeded', 'pending', 'unknown')
       OR a.waktu_dimulai > u.waktu_gagal_final);

-- Refund harus punya bukti penutupan pada grain yang dirujuk.
SELECT m.id
FROM mutasi_saldo m
LEFT JOIN permintaan_pemenuhan r ON r.id_rincian_pesanan = m.id_rincian_pesanan
LEFT JOIN unit_voucher u ON u.id = m.id_unit_voucher
WHERE m.jenis_mutasi = 'pengembalian'
  AND ((m.id_rincian_pesanan IS NOT NULL
        AND (r.waktu_gagal_final IS NULL OR m.waktu_dibuat < r.waktu_gagal_final))
       OR (m.id_unit_voucher IS NOT NULL
        AND (u.waktu_gagal_final IS NULL OR m.waktu_dibuat < u.waktu_gagal_final)));
