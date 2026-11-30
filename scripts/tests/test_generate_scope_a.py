"""Offline regression checks for synthetic customer catalog data."""

import unittest
import sqlite3
from argparse import Namespace
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from generate_scope_a import SOURCES, CUSTOMER_COLUMNS, customer_profile, resolve_customer_profile, purchase_kind, order_sql, catalog_rows, catalog_seed_sql, insert_sql, stable_id, run_orders, parse_args, main, set_analytics_enabled


class ContinuousGeneratorTests(unittest.TestCase):
    def args(self, **overrides):
        return Namespace(**(dict(run_id="continuous-test", continuous=True, orders=None,
                         interval_seconds=60, event_step_seconds=1) | overrides))

    def test_stop_during_commit_prevents_next_source_and_wait(self):
        from threading import Event
        stop = Event()
        def commit(source, sql):
            if sql.startswith('BEGIN;'):
                stop.set()
            return ''
        with patch("generate_scope_a.existing_codes", return_value=set()), patch("generate_scope_a.run_client", side_effect=commit) as client:
            run_orders(self.args(), SOURCES, stop)
        self.assertEqual(client.call_count, 2)
        self.assertTrue(client.call_args.args[1].startswith('BEGIN;'))

    def test_analytics_schedule_is_paused_even_when_generation_fails(self):
        args = self.args(source="both", dry_run=False, refresh_analytics=True)
        with patch("generate_scope_a.parse_args", return_value=args), patch("generate_scope_a.require_running"), patch("generate_scope_a.catalog_rows", return_value={}), patch("generate_scope_a.run_client"), patch("generate_scope_a.run_orders", side_effect=RuntimeError("database unavailable")), patch("generate_scope_a.set_analytics_enabled") as schedule:
            with self.assertRaisesRegex(RuntimeError, "database unavailable"):
                main()
        self.assertEqual([call.args[0] for call in schedule.call_args_list], [True, False])

    def test_analytics_control_fails_explicitly_when_airflow_is_unavailable(self):
        result = Namespace(returncode=1, stdout="", stderr="service is not running")
        with patch("generate_scope_a.subprocess.run", return_value=result):
            with self.assertRaisesRegex(RuntimeError, "service is not running"):
                set_analytics_enabled(True)

    def test_repeat_resolves_persisted_first_customer_on_restart(self):
        from threading import Event
        stop = Event()
        legacy_id = stable_id("mysql", "catalog", "customer:sim-customer-repeat")
        existing = {"sim-mysql-continuous-test-0001", "sim-mysql-continuous-test-0002"}
        calls = []
        def client(source, sql):
            calls.append(sql)
            if sql.startswith("SELECT id_pelanggan"):
                return legacy_id
            stop.set()
            return ""
        with patch("generate_scope_a.existing_codes", return_value=existing), patch("generate_scope_a.run_client", side_effect=client):
            run_orders(self.args(), ("mysql",), stop)
        self.assertIn("sim-mysql-continuous-test-0001", calls[0])
        self.assertIn(legacy_id, calls[1])
        self.assertNotIn("INSERT INTO pelanggan", calls[1])

    def test_continuous_advances_both_sources_then_waits_and_stops(self):
        class StopAfterTwoCycles:
            waits = []
            def is_set(self):
                return len(self.waits) >= 2
            def wait(self, interval):
                self.waits.append(interval)
        stop = StopAfterTwoCycles()
        with patch("generate_scope_a.existing_codes", return_value=set()), patch("generate_scope_a.run_client", return_value="") as client:
            run_orders(self.args(), SOURCES, stop)
        writes = [call for call in client.call_args_list if call.args[1].startswith("BEGIN;")]
        self.assertEqual([call.args[0] for call in writes], ["mysql", "postgres", "mysql", "postgres"])
        self.assertEqual(stop.waits, [60, 60])

    def test_restart_fills_partial_source_without_reinserting_committed_orders(self):
        class StopAfterWrite:
            stopped = False
            def is_set(self):
                return self.stopped
            def wait(self, interval):
                self.stopped = True
        existing = {"mysql": {"sim-mysql-continuous-test-0001"}, "postgres": set()}
        with patch("generate_scope_a.existing_codes", side_effect=lambda source, *args: existing[source]), patch("generate_scope_a.run_client", return_value="") as client:
            run_orders(self.args(), SOURCES, StopAfterWrite())
        self.assertEqual(client.call_count, 2)
        self.assertEqual(client.call_args.args[0], "postgres")
        self.assertIn("sim-postgres-continuous-test-0001", client.call_args.args[1])

    def test_database_failure_stops_instead_of_advancing_to_a_new_order(self):
        from threading import Event
        with patch("generate_scope_a.existing_codes", return_value=set()), patch("generate_scope_a.run_client", side_effect=RuntimeError("database unavailable")) as client:
            with self.assertRaisesRegex(RuntimeError, "database unavailable"):
                run_orders(self.args(), SOURCES, Event())
        self.assertEqual(client.call_count, 1)

    def test_default_interval_and_invalid_continuous_intervals(self):
        base = ["generate_scope_a.py", "--source", "both", "--run-id", "continuous-test", "--continuous", "--event-step-seconds", "1"]
        with patch("sys.argv", base):
            self.assertEqual(parse_args().interval_seconds, 60)
        for value in ("0", "-1", "nan", "inf"):
            with self.subTest(value=value), patch("sys.argv", base + ["--interval-seconds", value]):
                with self.assertRaises(SystemExit):
                    parse_args()


class CustomerCatalogTests(unittest.TestCase):
    def test_account_collision_changes_suffix_without_changing_customer_or_name(self):
        now = datetime(2026, 10, 22, tzinfo=timezone.utc)
        original = customer_profile('mysql', 'collision-test', 0, now)
        with patch('generate_scope_a.run_client', side_effect=['occupied', '']) as client:
            resolved = resolve_customer_profile('mysql', 'collision-test', 0, now)
        self.assertEqual(resolved[:2], original[:2])
        self.assertEqual(resolved[3], original[3])
        self.assertNotEqual(resolved[2], original[2])
        self.assertNotEqual(resolved[4], original[4])
        self.assertEqual(resolved, customer_profile('mysql', 'collision-test', 0, now, 1))
        self.assertIn('nama_pengguna =', client.call_args_list[0].args[1])
        self.assertIn('OR alamat_email =', client.call_args_list[0].args[1])
        legacy_id = stable_id('mysql', 'catalog', 'customer:sim-customer-repeat')
        with patch('generate_scope_a.run_client', return_value='') as client:
            resolve_customer_profile('mysql', 'collision-test', 0, now, legacy_id)
        self.assertIn("id <> '" + legacy_id + "'", client.call_args.args[1])

    def test_collision_exhaustion_fails_before_order_write(self):
        now = datetime(2026, 10, 22, tzinfo=timezone.utc)
        with patch('generate_scope_a.run_client', return_value='occupied') as client:
            with self.assertRaisesRegex(RuntimeError, '1000 kandidat'):
                resolve_customer_profile('postgres', 'collision-test', 0, now)
        self.assertEqual(client.call_count, 1000)
        self.assertTrue(all(call.args[1].startswith('SELECT') for call in client.call_args_list))

    def test_resolved_signup_is_written_with_matching_foreign_key(self):
        now = datetime(2026, 10, 22, tzinfo=timezone.utc)
        profile = customer_profile('mysql', 'collision-test', 0, now, 1)
        _, sql, _ = order_sql('mysql', 'collision-test', 0, now, 1, signup_profile=profile)
        with sqlite3.connect(':memory:') as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('CREATE TABLE pelanggan (id TEXT PRIMARY KEY, kode_pelanggan TEXT, nama_pengguna TEXT, nama_tampilan TEXT, alamat_email TEXT, waktu_dibuat TEXT, waktu_diperbarui TEXT)')
            db.execute('CREATE TABLE pesanan (id TEXT, kode_pesanan TEXT, id_pelanggan TEXT REFERENCES pelanggan(id), waktu_dibuat TEXT, zona_asal TEXT, kode_mata_uang TEXT, total_tagihan NUMERIC, email_kontak_saat_pesan TEXT, subtotal NUMERIC, total_potongan NUMERIC)')
            db.executescript(sql.split('INSERT INTO rincian_pesanan', 1)[0] + 'COMMIT;')
            self.assertEqual(db.execute('SELECT nama_pengguna, nama_tampilan, alamat_email FROM pelanggan').fetchone(), profile[2:5])
            self.assertEqual(db.execute('SELECT id_pelanggan FROM pesanan').fetchone()[0], profile[0])
        db.close()

    def test_generated_profiles_use_human_names_and_name_based_usernames(self):
        now = datetime(2026, 10, 22, tzinfo=timezone.utc)
        profiles = [customer_profile(source, 'human-name-test', index, now)
                    for source in SOURCES for index in range(400) if purchase_kind(index) == 'first_purchase']
        self.assertGreater(len({row[3] for row in profiles}), 100)
        self.assertEqual(len({row[2] for row in profiles}), len(profiles))
        for profile in profiles:
            self.assertRegex(profile[3], r'^[A-Z][a-z]+ [A-Z][a-z]+$')
            self.assertNotIn('Simulasi', profile[3])
            self.assertRegex(profile[2], '^' + profile[3].lower().replace(' ', '_') + r'_\d{6}$')
            self.assertEqual(profile[4], profile[2] + '@example.invalid')
            self.assertLessEqual(len(profile[2]), 64)

    def test_signup_catalog_satisfies_required_unique_profile_contract(self):
        for source in SOURCES:
            with self.subTest(source=source), sqlite3.connect(":memory:") as db:
                db.execute("""CREATE TABLE pelanggan (
                    id TEXT PRIMARY KEY, kode_pelanggan TEXT UNIQUE NOT NULL,
                    nama_pengguna TEXT UNIQUE NOT NULL CHECK (
                        length(nama_pengguna) BETWEEN 3 AND 64
                        AND nama_pengguna NOT GLOB '*[^a-z0-9_]*'),
                    nama_tampilan TEXT NOT NULL CHECK(length(trim(nama_tampilan)) > 0),
                    alamat_email TEXT UNIQUE NOT NULL CHECK (
                        length(trim(alamat_email)) > 0 AND alamat_email = lower(alamat_email)),
                    waktu_dibuat TEXT NOT NULL, waktu_diperbarui TEXT NOT NULL)""")
                columns = CUSTOMER_COLUMNS
                rows = [customer_profile(source, "signup-test", index, datetime.now(timezone.utc)) for index in (0, 3, 4, 7)]
                db.executescript(insert_sql(source, "pelanggan", columns, rows))
                original = dict(zip(columns, rows[0]))
                for overrides in (
                    {"nama_pengguna": rows[1][columns.index("nama_pengguna")]},
                    {"alamat_email": rows[1][columns.index("alamat_email")]},
                    {"nama_pengguna": "UPPER"}, {"nama_pengguna": "ab"},
                    {"nama_pengguna": "valid_name\n"},
                    {"nama_pengguna": "a" * 65}, {"nama_tampilan": " "},
                    {"alamat_email": "UPPER@example.invalid"},
                    {"alamat_email": None}, {"nama_pengguna": None},
                ):
                    profile = original | {"id": "new", "kode_pelanggan": "new", "nama_pengguna": "new_customer", "alamat_email": "new@example.invalid"} | overrides
                    with self.assertRaises(sqlite3.IntegrityError):
                        db.execute("INSERT INTO pelanggan VALUES (?,?,?,?,?,?,?)", tuple(str(profile[column]) if isinstance(profile[column], datetime) else profile[column] for column in columns))

    def test_mysql_backfill_uses_explicit_utc_instead_of_session_time(self):
        migration = (Path(__file__).resolve().parents[2] / "docs/scopes/scope-a-topup-game/ddl/migrations/003_mysql_customer_signup.sql").read_text()
        script = "BEGIN;\nUPDATE pelanggan" + migration.split("UPDATE pelanggan", 1)[1].split("UPDATE pelanggan SET alamat_email", 1)[0] + "ROLLBACK;"
        with sqlite3.connect(":memory:") as db:
            db.create_function("UTC_TIMESTAMP", 1, lambda precision: "2026-10-19 01:02:03.123456")
            db.execute("CREATE TABLE pelanggan (id TEXT, kode_pelanggan TEXT, nama_pengguna TEXT, nama_tampilan TEXT, alamat_email TEXT, waktu_diperbarui TEXT)")
            db.execute("INSERT INTO pelanggan VALUES (?, 'sim-sim-customer-repeat', NULL, NULL, NULL, 'original')", (stable_id("mysql", "catalog", "customer:sim-customer-repeat"),))
            db.commit()
            db.executescript(script)
            self.assertEqual(db.execute("SELECT waktu_diperbarui FROM pelanggan").fetchone()[0], "original")
            db.executescript(script.rsplit("ROLLBACK;", 1)[0] + "COMMIT;")
            self.assertEqual(db.execute("SELECT waktu_diperbarui FROM pelanggan").fetchone()[0], "2026-10-19 01:02:03.123456")

    def test_profiles_are_populated_without_changing_identity_or_existing_rows(self):
        now = datetime(2026, 10, 19, tzinfo=timezone.utc)
        for source in SOURCES:
            with self.subTest(source=source):
                profiles = [customer_profile(source, "dynamic-test", index, now) for index in range(40)]
                identities = {profile[0] for profile in profiles if profile}
                self.assertEqual(len(identities), 20)
                self.assertEqual(profiles[0], profiles[2])
                self.assertIsNone(profiles[1])
                self.assertNotEqual(profiles[0][0], profiles[4][0])
                self.assertNotEqual(profiles[0][0], customer_profile(source, "another-run", 0, now)[0])
                self.assertNotIn("pelanggan", catalog_rows(source, now))
                self.assertNotIn("INSERT INTO pelanggan", catalog_seed_sql(source, now, {}))

    def test_first_repeat_and_guest_orders_preserve_customer_foreign_keys(self):
        now = datetime(2026, 10, 21, tzinfo=timezone.utc)
        with sqlite3.connect(":memory:") as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE pelanggan (id TEXT PRIMARY KEY, kode_pelanggan TEXT UNIQUE, nama_pengguna TEXT UNIQUE, nama_tampilan TEXT, alamat_email TEXT UNIQUE, waktu_dibuat TEXT, waktu_diperbarui TEXT)")
            db.execute("CREATE TABLE pesanan (id TEXT PRIMARY KEY, kode_pesanan TEXT UNIQUE, id_pelanggan TEXT REFERENCES pelanggan(id), waktu_dibuat TEXT, zona_asal TEXT, kode_mata_uang TEXT, total_tagihan NUMERIC, email_kontak_saat_pesan TEXT, subtotal NUMERIC, total_potongan NUMERIC)")
            for source in SOURCES:
                for index in range(12):
                    _, sql, _ = order_sql(source, "flow-test", index, now, 1)
                    # Execute the actual signup/order portion; item lifecycle is unchanged.
                    db.executescript(sql.split("INSERT INTO rincian_pesanan", 1)[0] + "COMMIT;")
            self.assertEqual(db.execute("SELECT count(*) FROM pelanggan").fetchone()[0], 12)
            self.assertEqual(db.execute("SELECT count(*) FROM pesanan WHERE id_pelanggan IS NULL").fetchone()[0], 6)
            self.assertEqual(db.execute("SELECT count(*) FROM (SELECT id_pelanggan FROM pesanan WHERE id_pelanggan IS NOT NULL GROUP BY id_pelanggan HAVING count(*)=2)").fetchone()[0], 6)

    def test_legacy_customer_is_reused_without_changing_its_profile(self):
        now = datetime.now(timezone.utc)
        legacy_id = stable_id("mysql", "catalog", "customer:sim-customer-repeat")
        _, sql, _ = order_sql("mysql", "old-run", 2, now, 1, legacy_id)
        self.assertIn(legacy_id, sql)
        self.assertNotIn("INSERT INTO pelanggan", sql)
        self.assertEqual([purchase_kind(i) for i in range(4)], ["first_purchase", "guest", "repeat_purchase", "first_purchase"])

    def test_backfill_targets_known_rows_preserves_values_and_defaults_to_rollback(self):
        migration = (Path(__file__).resolve().parents[2] / "docs/scopes/scope-a-topup-game/ddl/migrations/003_postgresql_customer_signup.sql").read_text()
        script = "BEGIN;\nUPDATE pelanggan" + migration.split("UPDATE pelanggan", 1)[1].split("\nALTER TABLE pelanggan\n", 1)[0] + "ROLLBACK;"
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE pelanggan (id TEXT, kode_pelanggan TEXT, nama_pengguna TEXT, nama_tampilan TEXT, alamat_email TEXT, waktu_diperbarui TEXT)")
            for source in SOURCES:
                for kind in ("repeat", "single"):
                    db.execute("INSERT INTO pelanggan VALUES (?, ?, NULL, ?, ?, 'original')", (
                        stable_id(source, "catalog", f"customer:sim-customer-{kind}"),
                        f"sim-sim-customer-{kind}", None if kind == "repeat" else "Nama Pilihan", "",
                    ))
            db.execute("INSERT INTO pelanggan VALUES ('other', 'sim-sim-customer-repeat', NULL, NULL, NULL, 'original')")
            db.commit()
            read = lambda: db.execute("SELECT * FROM pelanggan ORDER BY id").fetchall()
            before = read()
            db.executescript(script)
            self.assertEqual(read(), before)
            apply_script = script.rsplit("ROLLBACK;", 1)[0] + "COMMIT;"
            db.executescript(apply_script)
            after = read()
            for row in after:
                if row[0] == "other":
                    self.assertEqual(row[2:], (None, None, None, "original"))
                else:
                    self.assertEqual(row[2], "sim_customer_repeat" if row[1].endswith("repeat") else "sim_customer_single")
                    self.assertEqual(row[3], "Pelanggan Simulasi Repeat" if row[1].endswith("repeat") else "Nama Pilihan")
                    self.assertTrue(row[4].endswith("@example.invalid"))
            db.executescript(apply_script)
            self.assertEqual(read(), after)


if __name__ == "__main__":
    unittest.main()
