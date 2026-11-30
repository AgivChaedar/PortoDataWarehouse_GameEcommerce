-- REVIEW ONLY: PostgreSQL. Existing baseline schema only; do not run on fresh revised DDL.
-- Inspect preflight below before applying. Back up pelanggan including timestamps.
-- Default ROLLBACK: preview only. COMMIT requires a separate approved PostgreSQL stage.
SELECT id, kode_pelanggan, nama_tampilan, alamat_email FROM pelanggan;
SELECT LOWER(alamat_email) AS email_canonical, COUNT(*) AS jumlah
FROM pelanggan WHERE alamat_email IS NOT NULL
GROUP BY LOWER(alamat_email) HAVING COUNT(*) > 1;

BEGIN;
ALTER TABLE pelanggan ADD COLUMN nama_pengguna VARCHAR(64) COLLATE "C";
UPDATE pelanggan
SET nama_pengguna = COALESCE(nama_pengguna, 'sim_customer_repeat'),
    nama_tampilan = CASE
        WHEN nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
        THEN 'Pelanggan Simulasi Repeat' ELSE nama_tampilan END,
    alamat_email = CASE
        WHEN alamat_email IS NULL OR TRIM(alamat_email) = ''
        THEN 'sim-customer-repeat@example.invalid' ELSE alamat_email END,
    waktu_diperbarui = CURRENT_TIMESTAMP
WHERE kode_pelanggan = 'sim-sim-customer-repeat'
  AND id IN ('f37e4131-e522-5e6b-9db3-6372a062445a', '753ff668-beb2-535a-9d80-bd0c253ee5d7')
  AND (nama_pengguna IS NULL OR nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
       OR alamat_email IS NULL OR TRIM(alamat_email) = '');

UPDATE pelanggan
SET nama_pengguna = COALESCE(nama_pengguna, 'sim_customer_single'),
    nama_tampilan = CASE
        WHEN nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
        THEN 'Pelanggan Simulasi Single' ELSE nama_tampilan END,
    alamat_email = CASE
        WHEN alamat_email IS NULL OR TRIM(alamat_email) = ''
        THEN 'sim-customer-single@example.invalid' ELSE alamat_email END,
    waktu_diperbarui = CURRENT_TIMESTAMP
WHERE kode_pelanggan = 'sim-sim-customer-single'
  AND id IN ('4aa6b7c0-0a5a-5749-a79e-16ba208fd754', 'd2330305-7225-58e7-8c60-30b53c39c5aa')
  AND (nama_pengguna IS NULL OR nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
       OR alamat_email IS NULL OR TRIM(alamat_email) = '');


UPDATE pelanggan SET alamat_email = LOWER(alamat_email), waktu_diperbarui = CURRENT_TIMESTAMP
WHERE alamat_email <> LOWER(alamat_email);

ALTER TABLE pelanggan
    ALTER COLUMN nama_pengguna SET NOT NULL,
    ALTER COLUMN nama_tampilan SET NOT NULL,
    ALTER COLUMN alamat_email TYPE VARCHAR(254) COLLATE "C",
    ALTER COLUMN alamat_email SET NOT NULL,
    ADD CONSTRAINT uk_pelanggan_nama_pengguna UNIQUE (nama_pengguna),
    ADD CONSTRAINT uk_pelanggan_alamat_email UNIQUE (alamat_email),
    ADD CONSTRAINT ck_pelanggan_nama_pengguna CHECK (CHAR_LENGTH(nama_pengguna) BETWEEN 3 AND 64 AND nama_pengguna !~ '[^a-z0-9_]'),
    ADD CONSTRAINT ck_pelanggan_nama_tampilan CHECK (CHAR_LENGTH(TRIM(nama_tampilan)) > 0),
    ADD CONSTRAINT ck_pelanggan_alamat_email CHECK (CHAR_LENGTH(TRIM(alamat_email)) > 0 AND alamat_email = LOWER(alamat_email));

SELECT id, nama_pengguna, nama_tampilan, alamat_email FROM pelanggan;
ROLLBACK;

-- Rollback after an approved COMMIT (separate destructive approval required):
-- Restore the saved pelanggan data/timestamps; drop uk_pelanggan_nama_pengguna,
-- uk_pelanggan_alamat_email, ck_pelanggan_nama_pengguna, ck_pelanggan_nama_tampilan,
-- ck_pelanggan_alamat_email; restore nullable nama_tampilan/alamat_email and original
-- email collation; drop nama_pengguna only after exporting any newly created names.
