-- REVIEW ONLY — PostgreSQL 18. Updates only the four known synthetic catalog profiles.
-- Back up pelanggan first. This DML does not alter IDs, foreign keys, or orders.
-- Preview the rows, then replace ROLLBACK with COMMIT only in an approved apply step.
BEGIN;

UPDATE pelanggan
SET nama_pengguna = 'alya_prameswari', nama_tampilan = 'Alya Prameswari',
    alamat_email = 'alya.prameswari.postgres@example.invalid',
    waktu_diperbarui = CURRENT_TIMESTAMP
WHERE id = '753ff668-beb2-535a-9d80-bd0c253ee5d7'
  AND kode_pelanggan = 'sim-sim-customer-repeat'
  AND nama_pengguna = 'sim_customer_repeat'
  AND nama_tampilan = 'Pelanggan Simulasi Repeat'
  AND alamat_email = 'sim-customer-repeat@example.invalid';

UPDATE pelanggan
SET nama_pengguna = 'dimas_saputra', nama_tampilan = 'Dimas Saputra',
    alamat_email = 'dimas.saputra.postgres@example.invalid',
    waktu_diperbarui = CURRENT_TIMESTAMP
WHERE id = 'd2330305-7225-58e7-8c60-30b53c39c5aa'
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
