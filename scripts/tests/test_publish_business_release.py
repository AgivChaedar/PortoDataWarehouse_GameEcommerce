"""Safety checks for release publication; no Docker/database access."""

import unittest
from decimal import Decimal
from unittest.mock import patch

import publish_business_release as release


class ReleaseSafetyTests(unittest.TestCase):
    def test_postgres_event_position_joins_end_by_xid(self):
        self.assertEqual(release.normalized_transaction("postgresql", "899:35795520"), "899")
        self.assertEqual(release.normalized_transaction("postgresql", "899:35815176"), "899")
        self.assertEqual(release.normalized_transaction("mysql", "file=mysql-bin,pos=10"),
                         "file=mysql-bin,pos=10")

    def test_missing_business_event_blocks_complete_transaction(self):
        events = "postgresql\t899:35795520\t1\npostgresql\t899:35795530\t3"
        ending = "postgresql\t899:35815176\t3"
        with patch.object(release, "clickhouse", side_effect=(events, ending)):
            with self.assertRaisesRegex(RuntimeError, "Incomplete transaction"):
                release.transaction_counts(("pesanan",))

    def test_complete_postgres_transaction_accepts_distinct_order(self):
        events = "postgresql\t899:35795520\t1\npostgresql\t899:35795530\t2"
        ending = "postgresql\t899:35815176\t2"
        with patch.object(release, "clickhouse", side_effect=(events, ending)):
            observed, expected = release.transaction_counts(("pesanan",))
        self.assertEqual(observed, {("postgresql", "899"): 2})
        self.assertEqual(expected, observed)

    def test_zero_event_duplicate_end_is_ignored_in_either_order(self):
        events = "mysql\ttx-1\t1"
        endings = ("mysql\ttx-1\t0\nmysql\ttx-1\t1",
                   "mysql\ttx-1\t1\nmysql\ttx-1\t0")
        for ending in endings:
            with self.subTest(ending=ending), patch.object(
                    release, "clickhouse", side_effect=(events, ending)):
                observed, expected = release.transaction_counts(("pesanan",))
            self.assertEqual(observed, {("mysql", "tx-1"): 1})
            self.assertEqual(expected, observed)

    def test_duplicate_nonzero_end_and_invalid_txid_are_rejected(self):
        events = "mysql\ttx-1\t1"
        for ending in ("mysql\ttx-1\t1\nmysql\ttx-1\t2", "mysql\t\t0"):
            with self.subTest(ending=ending), patch.object(
                    release, "clickhouse", side_effect=(events, ending)):
                with self.assertRaisesRegex(RuntimeError, "Duplicate or invalid transaction END"):
                    release.transaction_counts(("pesanan",))

    def test_transaction_order_must_start_at_one(self):
        events = "mysql\tfile=mysql-bin,pos=8\t2\nmysql\tfile=mysql-bin,pos=8\t3"
        ending = "mysql\tfile=mysql-bin,pos=8\t2"
        with patch.object(release, "clickhouse", side_effect=(events, ending)):
            with self.assertRaisesRegex(RuntimeError, "Incomplete transaction"):
                release.transaction_counts(("pesanan",))

    def test_null_tombstone_gap_allowed_but_transaction_gap_rejected(self):
        data = "porto.mysql.scope_a.oltp_topup_game.pesanan\t0\t0\t7\t6\t6"
        with patch.object(release, "clickhouse", return_value=data):
            self.assertEqual(len(release.watermarks(("pesanan",))), 1)
        metadata = "porto.mysql.scope_a.transaction\t0\t0\t7\t6\t6"
        with patch.object(release, "clickhouse", return_value=metadata):
            with self.assertRaisesRegex(RuntimeError, "Missing transaction metadata offset"):
                release.watermarks(("pesanan",))

    def test_cost_mismatch_blocks_candidate_even_when_sales_match(self):
        candidate = {"mysql": (1, Decimal("100"), Decimal("75"), 0, 1, 1),
                     "postgresql": (1, Decimal("100"), Decimal("75"), 0, 1, 1)}
        source = {"mysql": (1, Decimal("100"), Decimal("76")),
                  "postgresql": (1, Decimal("100"), Decimal("75"))}
        with patch.object(release, "candidate_totals", return_value=candidate), patch.object(
                release, "paid_source_totals", return_value=source):
            with self.assertRaisesRegex(RuntimeError, "cost differ"):
                release.validate_candidate()

    def test_release_id_changes_with_fact_even_at_same_watermark(self):
        current = {"mysql": (1, Decimal("100"), Decimal("75"), 0, 1, 1)}
        funds = {"mysql": (1, 1, Decimal(100), Decimal(0), Decimal(0))}
        commerce = {"mysql": (2, 2, 2)}
        hashes = {release.ORDER_SNAPSHOT: "e" * 64,
                  release.PAYMENT_SNAPSHOT: "f" * 64,
                  release.FULFILLMENT_SNAPSHOT: "1" * 64}
        args = ({"topic:0": (0, 2, 3, 3)}, current)
        first = release.release_id(*args, "a" * 64, funds, "c" * 64, "d" * 64, commerce, hashes)
        second = release.release_id(*args, "b" * 64, funds, "c" * 64, "d" * 64, commerce, hashes)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first, release.release_id(*args, "a" * 64, funds, "e" * 64, "d" * 64, commerce, hashes))
        self.assertNotEqual(first, release.release_id(*args, "a" * 64, funds, "c" * 64, "e" * 64, commerce, hashes))
        changed = hashes | {release.ORDER_SNAPSHOT: "2" * 64}
        self.assertNotEqual(first, release.release_id(*args, "a" * 64, funds, "c" * 64, "d" * 64, commerce, changed))
        self.assertEqual(first, release.release_id(*args, "a" * 64, funds, "c" * 64, "d" * 64, commerce, hashes))

    def test_input_change_blocks_publication_before_manifest(self):
        with patch.object(release, "watermarks", return_value={"topic:0": (0, 3, 4, 4)}), \
                patch.object(release, "reconcile_baseline") as baseline:
            with self.assertRaisesRegex(RuntimeError, "Input changed"):
                release.assert_frozen(("pesanan",), {"topic:0": (0, 2, 3, 3)}, {}, {},
                                      "a" * 64, {}, "b" * 64, "c" * 64, {}, {})
            baseline.assert_not_called()

    def test_source_and_silver_ledger_mismatch_blocks_release(self):
        source = ((('a', 'r', 'IDR', Decimal(91)),),
                  (('m1', 'a', 'deposit', Decimal(100)),
                   ('m2', 'a', 'pembelian', Decimal(9))))
        silver = (source[0], (('m1', 'a', 'deposit', Decimal(100)),))
        with patch.object(release, 'funds_state', side_effect=(source, silver)):
            with self.assertRaisesRegex(RuntimeError, 'Source and Silver'):
                release.validate_funds()

    def test_funds_state_rejects_balance_that_excludes_refund(self):
        accounts = 'a\tr\tIDR\t52'
        ledger = ('m1\ta\tdeposit\t100\n'
                  'm2\ta\tpembelian\t57\n'
                  'm3\ta\tpengembalian\t48')
        with patch.object(release, 'mysql', side_effect=(accounts, ledger)):
            with self.assertRaisesRegex(RuntimeError, 'Account balance differs'):
                release.funds_state(release.mysql, 'mysql')

    def test_partial_snapshot_is_preserved_and_blocks_manifest(self):
        with patch.object(release, 'clickhouse', return_value='1') as client, \
                patch.object(release, 'fact_digest') as digest:
            with self.assertRaisesRegex(RuntimeError, 'snapshot incomplete'):
                release.insert_snapshot('a' * 24, release.ACCOUNT, release.ACCOUNT_SOURCE,
                                        2, 'b' * 64)
            digest.assert_not_called()
            self.assertFalse(any('INSERT INTO' in call.args[0] for call in client.call_args_list))

    def test_retry_of_complete_snapshot_does_not_duplicate_rows(self):
        with patch.object(release, 'clickhouse', return_value='2') as client, \
                patch.object(release, 'fact_digest', return_value='b' * 64):
            release.insert_snapshot('a' * 24, release.ACCOUNT, release.ACCOUNT_SOURCE,
                                    2, 'b' * 64)
            self.assertFalse(any('INSERT INTO' in call.args[0] for call in client.call_args_list))

    def test_global_manifest_is_last_after_funds_snapshot_and_validation(self):
        commands = []
        fact_checks = iter(('0\t0', '2\t100'))
        manifest_checks = iter(('0', '1'))
        funds_checks = iter(('0', '1'))
        commerce_checks = iter(('0', '1'))

        def database(sql):
            commands.append(sql)
            if sql.startswith('SELECT count(),coalesce'):
                return next(fact_checks)
            if sql.startswith(f'SELECT count() FROM {release.FUNDS_MANIFEST}'):
                return next(funds_checks)
            if sql.startswith(f'SELECT count() FROM {release.COMMERCE_MANIFEST}'):
                return next(commerce_checks)
            if sql.startswith(f'SELECT count() FROM {release.MANIFEST}'):
                return next(manifest_checks)
            return ''

        current = {'mysql': (1, Decimal(100), Decimal(75), 0, 2, 2)}
        funds = {'mysql': (1, 3, Decimal(100), Decimal(57), Decimal(48))}
        commerce = {'mysql': (2, 2, 2), 'postgresql': (0, 0, 0)}
        hashes = {release.ORDER_SNAPSHOT: 'b' * 64,
                  release.PAYMENT_SNAPSHOT: 'c' * 64,
                  release.FULFILLMENT_SNAPSHOT: 'd' * 64}
        with patch.object(release, 'clickhouse', side_effect=database), \
                patch.object(release, 'fact_digest', return_value='a' * 64), \
                patch.object(release, 'insert_snapshot') as snapshot, \
                patch.object(release, 'assert_frozen') as frozen:
            self.assertTrue(release.publish('b' * 24, {}, current, 'a' * 64,
                                            ('pesanan',), {}, {}, funds, 'c' * 64, 'd' * 64,
                                            commerce, hashes))
        self.assertEqual(snapshot.call_count, 5)
        frozen.assert_called_once()
        writes = [sql for sql in commands if sql.startswith('INSERT INTO')]
        targets = [sql.split()[2] for sql in writes]
        self.assertEqual(release.FACT, targets[0])
        self.assertEqual([release.FUNDS_MANIFEST, release.COMMERCE_MANIFEST, release.MANIFEST],
                         targets[-3:])


if __name__ == "__main__":
    unittest.main()
