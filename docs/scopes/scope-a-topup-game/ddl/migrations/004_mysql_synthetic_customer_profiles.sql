-- REVIEW ONLY — MySQL 8.4. Updates only the four known synthetic catalog profiles.
-- Back up pelanggan first. This DML does not alter IDs, foreign keys, or orders.
-- Preview the rows, then replace ROLLBACK with COMMIT only in an approved apply step.
BEGIN;

UPDATE pelanggan
SET nama_pengguna = 'nadia_putri', nama_tampilan = 'Nadia Putri',
    alamat_email = 'nadia.putri.mysql@example.invalid',
    waktu_diperbarui = UTC_TIMESTAMP(6)
WHERE id = 'f37e4131-e522-5e6b-9db3-6372a062445a'
  AND kode_pelanggan = 'sim-sim-customer-repeat'
  AND nama_pengguna = 'sim_customer_repeat'
  AND nama_tampilan = 'Pelanggan Simulasi Repeat'
  AND alamat_email = 'sim-customer-repeat@example.invalid';

UPDATE pelanggan
SET nama_pengguna = 'raka_pratama', nama_tampilan = 'Raka Pratama',
    alamat_email = 'raka.pratama.mysql@example.invalid',
    waktu_diperbarui = UTC_TIMESTAMP(6)
WHERE id = '4aa6b7c0-0a5a-5749-a79e-16ba208fd754'
  AND kode_pelanggan = 'sim-sim-customer-single'
  AND nama_pengguna = 'sim_customer_single'
  AND nama_tampilan = 'Pelanggan Simulasi Single'
  AND alamat_email = 'sim-customer-single@example.invalid';

SELECT id, kode_pelanggan, nama_pengguna, nama_tampilan, alamat_email
FROM pelanggan ORDER BY kode_pelanggan;
ROLLBACK;

-- Apply procedure: back up affected rows, run above, check exactly one updated row
-- per expected UUID and uniqueness, then commit. To roll back after commit, restore
-- the captured values; do not overwrite edits made after this migration.
