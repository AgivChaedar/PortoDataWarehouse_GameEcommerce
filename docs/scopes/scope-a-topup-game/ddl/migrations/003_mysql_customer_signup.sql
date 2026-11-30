-- REVIEW ONLY: MySQL 8.4. Existing baseline schema only; not for fresh revised DDL.
-- Run each numbered section separately after approval; do not execute the whole file blindly.
-- DDL AUTO-COMMITS. ROLLBACK DOES NOT undo ADD/MODIFY COLUMN or constraints.
-- Stop generator/other writers during the approved maintenance window. Back up the
-- full pelanggan table, SHOW CREATE TABLE output, and CDC position before migration.

-- 1. Preflight: inspect all rows; duplicate lowercase email must return zero rows.
-- Unknown/non-catalog customers require an explicit username/profile mapping first.
SELECT id, kode_pelanggan, nama_tampilan, alamat_email FROM pelanggan;
SELECT LOWER(alamat_email) COLLATE utf8mb4_0900_bin AS email_canonical, COUNT(*) AS jumlah
FROM pelanggan WHERE alamat_email IS NOT NULL
GROUP BY LOWER(alamat_email) COLLATE utf8mb4_0900_bin HAVING COUNT(*) > 1;

-- 2. Expand (DDL auto-commit). On rerun inspect SHOW CREATE TABLE and skip if present.
ALTER TABLE pelanggan ADD COLUMN nama_pengguna VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL;

-- 3. Backfill (transaction). Review SELECT then replace ROLLBACK with COMMIT only
-- when every row is populated; otherwise ROLLBACK and resolve mappings first.
BEGIN;
UPDATE pelanggan
SET nama_pengguna = COALESCE(nama_pengguna, 'sim_customer_repeat'),
    nama_tampilan = CASE
        WHEN nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
        THEN 'Pelanggan Simulasi Repeat' ELSE nama_tampilan END,
    alamat_email = CASE
        WHEN alamat_email IS NULL OR TRIM(alamat_email) = ''
        THEN 'sim-customer-repeat@example.invalid' ELSE alamat_email END,
    waktu_diperbarui = UTC_TIMESTAMP(6)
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
    waktu_diperbarui = UTC_TIMESTAMP(6)
WHERE kode_pelanggan = 'sim-sim-customer-single'
  AND id IN ('4aa6b7c0-0a5a-5749-a79e-16ba208fd754', 'd2330305-7225-58e7-8c60-30b53c39c5aa')
  AND (nama_pengguna IS NULL OR nama_tampilan IS NULL OR TRIM(nama_tampilan) = ''
       OR alamat_email IS NULL OR TRIM(alamat_email) = '');


UPDATE pelanggan SET alamat_email = LOWER(alamat_email), waktu_diperbarui = UTC_TIMESTAMP(6)
WHERE BINARY alamat_email <> BINARY LOWER(alamat_email);

SELECT id, nama_pengguna, nama_tampilan, alamat_email FROM pelanggan;
SELECT id FROM pelanggan WHERE nama_pengguna IS NULL OR nama_tampilan IS NULL
 OR TRIM(nama_tampilan) = '' OR alamat_email IS NULL OR TRIM(alamat_email) = '';
ROLLBACK;

-- 4. Contract: execute ONLY after section 3 was reviewed and committed,
-- no unresolved rows/collisions remain, and the MySQL apply stage is approved.
-- Kept commented so the default file cannot accidentally contract after ROLLBACK.
-- ALTER TABLE pelanggan
--   MODIFY nama_pengguna VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
--   MODIFY nama_tampilan VARCHAR(160) NOT NULL,
--   MODIFY alamat_email VARCHAR(254) COLLATE utf8mb4_0900_bin NOT NULL,
--   ADD CONSTRAINT uk_pelanggan_nama_pengguna UNIQUE (nama_pengguna),
--   ADD CONSTRAINT uk_pelanggan_alamat_email UNIQUE (alamat_email),
--   ADD CONSTRAINT ck_pelanggan_nama_pengguna CHECK (CHAR_LENGTH(nama_pengguna) BETWEEN 3 AND 64 AND NOT REGEXP_LIKE(nama_pengguna, '[^a-z0-9_]', 'c')),
--   ADD CONSTRAINT ck_pelanggan_nama_tampilan CHECK (CHAR_LENGTH(TRIM(nama_tampilan)) > 0),
--   ADD CONSTRAINT ck_pelanggan_alamat_email CHECK (CHAR_LENGTH(TRIM(alamat_email)) > 0 AND alamat_email = LOWER(alamat_email));

-- Recovery: leave writers stopped; inspect schema to resume from the first incomplete
-- section. Before reverting schema, export newly created usernames. After separate
-- approval, drop the five new constraints, restore nullable name/email and original
-- email collation from saved DDL, restore saved rows/timestamps, then drop nama_pengguna.
-- Do not restore whole-table snapshots over newer transactions without reconciliation.
