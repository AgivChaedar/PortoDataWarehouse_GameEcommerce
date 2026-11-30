-- Koreksi DDL Scope A: lengkapi waktu audit yang terlewat pada PostgreSQL 18.6.
-- Aman diterapkan setelah memastikan tabel belum berisi data bisnis.
-- Jalankan pada database oltp_topup_game; kolom diisi eksplisit oleh aplikasi.

BEGIN;
SET LOCAL TIME ZONE 'UTC';

ALTER TABLE layanan_digital
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE produk_digital
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE detail_produk_isi_ulang
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE pelanggan
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE metode_pembayaran
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE rincian_pesanan
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE percobaan_pembayaran
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE permintaan_pemenuhan
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE percobaan_pemenuhan
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL,
    ADD COLUMN IF NOT EXISTS waktu_diperbarui TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE tujuan_pemenuhan
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL;

ALTER TABLE detail_tujuan_isi_ulang
    ADD COLUMN IF NOT EXISTS waktu_dibuat TIMESTAMPTZ(6) NOT NULL;

COMMIT;
