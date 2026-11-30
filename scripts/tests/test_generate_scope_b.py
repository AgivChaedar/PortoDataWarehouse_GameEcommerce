"""Offline Scope B lifecycle regression checks. No database or email calls."""

import copy
import contextlib
import io
import json
import re
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import generate_scope_b as generator


class ScopeBContractTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 10, 26, tzinfo=timezone.utc)
        self.sim = generator.Simulator("mysql", "offline-contract", self.start)
        self.customer = self.sim.id("customer:one")
        self.topup = next(p for p in self.sim.products if p.kind == "topup")
        self.voucher = next(p for p in self.sim.products if p.kind == "voucher")
        self.promo = self.sim.promos[0]

    def order(self, key="one", kind="topup", customer=True, quantity=20, **kwargs):
        product = self.topup if kind == "topup" else self.voucher
        return self.sim.create_order(key, [(product.code, quantity)],
                                     customer_id=self.customer if customer else None, **kwargs)

    def promo_order(self):
        order = self.order()
        claim = self.sim.claim(self.customer, self.promo.code)
        self.sim.checkout(order, claim)
        return order, claim

    def paid_vouchers(self, quantity=3):
        order = self.order(kind="voucher", quantity=quantity)
        self.sim.checkout(order)
        self.sim.payment(order, "succeeded")
        return order, self.sim.create_units(order)

    def test_source_identity_is_stable_and_separate(self):
        same = generator.Simulator("mysql", "offline-contract", self.start)
        other = generator.Simulator("postgres", "offline-contract", self.start)
        self.assertEqual(self.customer, same.id("customer:one"))
        self.assertNotEqual(self.customer, other.id("customer:one"))

    def test_fixture_is_deterministic_for_same_run_and_start(self):
        for source in ("mysql", "postgres"):
            with self.subTest(source=source):
                one = generator.build_fixture(source, "repeatable", self.start)
                two = generator.build_fixture(source, "repeatable", self.start)
                self.assertEqual(one.summary(), two.summary())
                self.assertEqual(one.render_sql(), two.render_sql())

    def test_claim_once_owner_and_guest_boundary(self):
        claim = self.sim.claim(self.customer, self.promo.code)
        self.assertEqual(claim, self.sim.claim(self.customer, self.promo.code))
        with self.assertRaises(ValueError):
            self.sim.claim(None, self.promo.code)
        guest = self.order("guest", customer=False)
        with self.assertRaises(ValueError):
            self.sim.checkout(guest, claim)
        other = self.sim.create_order("other", [(self.topup.code, 20)],
                                      customer_id=self.sim.id("customer:two"))
        with self.assertRaises(ValueError):
            self.sim.checkout(other, claim)

    def test_competing_checkout_cannot_hold_same_claim(self):
        first, claim = self.promo_order()
        second = self.order("competitor")
        with self.assertRaises(ValueError):
            self.sim.checkout(second, claim)
        self.assertEqual(self.sim.order(first)["usage_status"], "held")
        self.assertIsNone(self.sim.order(second)["claim_id"])

    def test_voucher_mixed_and_reseller_orders_reject_promo(self):
        claim = self.sim.claim(self.customer, self.promo.code)
        orders = [self.order("voucher", kind="voucher"),
                  self.sim.create_order("mixed", [(self.topup.code, 20), (self.voucher.code, 1)],
                                        customer_id=self.customer),
                  self.order("reseller", reseller=True)]
        for order in orders:
            with self.subTest(order=order), self.assertRaises(ValueError):
                self.sim.checkout(order, claim)

    def test_program_start_inclusive_end_exclusive(self):
        sim = generator.Simulator("mysql", "time-boundary", self.promo.starts_at)
        self.assertTrue(sim.claim(sim.id("owner"), self.promo.code, at=self.promo.starts_at))
        for at in (self.promo.starts_at - timedelta(microseconds=1), self.promo.ends_at):
            with self.subTest(at=at), self.assertRaises(ValueError):
                sim.claim(sim.id(str(at)), self.promo.code, at=at)

    def test_below_minimum_rejected_without_claim_hold(self):
        self.assertLess(self.topup.price, self.promo.minimum)
        order = self.order("too-small", quantity=1)
        claim = self.sim.claim(self.customer, self.promo.code)
        with self.assertRaises(ValueError):
            self.sim.checkout(order, claim)
        self.assertIsNone(self.sim.order(order)["usage_status"])

    def test_exact_minimum_is_eligible(self):
        product = next(p for p in self.sim.products
                       if p.kind == "topup" and p.price == self.promo.minimum)
        order = self.sim.create_order("exact-minimum", [(product.code, 1)],
                                      customer_id=self.customer)
        claim = self.sim.claim(self.customer, self.promo.code)
        self.sim.checkout(order, claim)
        self.assertEqual(self.sim.order(order)["usage_status"], "held")

    def test_checkout_snapshot_is_defensive_and_reconciles(self):
        order, _ = self.promo_order()
        expected = copy.deepcopy(self.sim.order(order))
        returned = self.sim.order(order)
        returned["total"] = Decimal("1")
        returned["items"][0]["price"] = Decimal("1")
        self.assertEqual(self.sim.order(order), expected)
        self.assertEqual(expected["subtotal"] - expected["discount"], expected["total"])
        self.assertGreater(expected["total"], 0)

    def test_catalog_and_promo_changes_do_not_reprice_existing_checkout(self):
        order, claim = self.promo_order()
        before = self.sim.order(order)
        self.sim.products = tuple(generator.Product(p.code, p.kind, p.price * 2, p.cost * 2)
                                  for p in self.sim.products)
        self.sim.promos = (generator.Promo(self.promo.code, Decimal("1"), Decimal("1"),
                                          self.promo.starts_at, self.promo.ends_at),)
        self.sim.checkout(order, claim, at=self.promo.ends_at)
        self.assertEqual(self.sim.order(order), before)

    def test_discount_cannot_create_zero_or_negative_payment(self):
        for amount in (self.topup.price, self.topup.price + 1):
            with self.subTest(amount=amount):
                sim = generator.Simulator("mysql", "free-" + str(amount), self.start)
                sim.promos = (generator.Promo("free", amount, Decimal("0"),
                                             self.start, self.start + timedelta(days=1)),)
                order = sim.create_order("free", [(self.topup.code, 1)], customer_id=self.customer)
                claim = sim.claim(self.customer, "free")
                with self.assertRaises(ValueError):
                    sim.checkout(order, claim)
                self.assertIsNone(sim.order(order)["usage_status"])

    def test_money_config_rejects_nonfinite_and_invalid_values(self):
        for value in (Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity"), Decimal("-1")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                generator.Product("invalid-price", "topup", value, Decimal("0"))
            with self.subTest(cost=value), self.assertRaises(ValueError):
                generator.Product("invalid-cost", "topup", Decimal("10000"), value)
            with self.subTest(discount=value), self.assertRaises(ValueError):
                generator.Promo("invalid-discount", value, Decimal("0"),
                                self.start, self.start + timedelta(days=1))
            with self.subTest(minimum=value), self.assertRaises(ValueError):
                generator.Promo("invalid-minimum", Decimal("1"), value,
                                self.start, self.start + timedelta(days=1))
        with self.assertRaises(ValueError):
            generator.Promo("zero", Decimal("0"), Decimal("0"),
                            self.start, self.start + timedelta(days=1))

    def test_promo_window_must_be_aware_and_increasing(self):
        for start, end in ((self.start, self.start),
                           (self.start, self.start - timedelta(seconds=1)),
                           (self.start.replace(tzinfo=None), self.start + timedelta(days=1))):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                generator.Promo("invalid-time", Decimal("1"), Decimal("0"), start, end)

    def test_payment_retry_preserves_usage_and_terminal_callbacks(self):
        order, claim = self.promo_order()
        self.sim.payment(order, "failed", attempt=1)
        self.assertEqual(self.sim.order(order)["usage_status"], "held")
        self.sim.payment(order, "succeeded", attempt=2)
        before = self.sim.order(order)
        self.sim.payment(order, "succeeded", attempt=2)
        self.sim.payment(order, "failed", attempt=2)
        self.sim.payment(order, "succeeded", attempt=1)
        self.assertEqual(self.sim.order(order), before)
        self.assertEqual(before["claim_id"], claim)
        self.assertEqual(before["usage_status"], "consumed")

    def test_consumed_claim_cannot_be_reused(self):
        order, claim = self.promo_order()
        self.sim.payment(order, "succeeded")
        with self.assertRaises(ValueError):
            self.sim.checkout(self.order("reuse-consumed"), claim)

    def test_unknown_blocks_close_and_retry_until_reconciliation(self):
        order, _ = self.promo_order()
        self.sim.payment(order, "unknown")
        cutoff = self.sim.order(order)["deadline"]
        self.assertFalse(self.sim.close(order, at=cutoff))
        self.assertEqual(self.sim.order(order)["usage_status"], "held")
        with self.assertRaises(ValueError):
            self.sim.payment(order, "succeeded", attempt=2)
        with self.assertRaises(ValueError):
            self.sim.payment(order, "failed", attempt=1)
        self.sim.reconcile(order, "failed", at=cutoff)
        self.assertTrue(self.sim.close(order, at=cutoff))
        self.assertEqual(self.sim.order(order)["usage_status"], "released")
        with self.assertRaises(ValueError):
            self.sim.payment(order, "succeeded", attempt=2, at=cutoff + timedelta(seconds=1))

    def test_deadline_blocks_new_attempt_but_existing_can_reconcile_success(self):
        order, _ = self.promo_order()
        self.sim.payment(order, "unknown")
        cutoff = self.sim.order(order)["deadline"]
        with self.assertRaises(ValueError):
            self.sim.payment(order, "pending", attempt=2, at=cutoff)
        self.sim.reconcile(order, "succeeded", at=cutoff + timedelta(seconds=1))
        self.assertEqual(self.sim.order(order)["usage_status"], "consumed")
        self.assertFalse(self.sim.close(order, at=cutoff + timedelta(seconds=2)))

    def test_released_claim_can_reuse_while_program_active(self):
        order, claim = self.promo_order()
        cutoff = self.sim.order(order)["deadline"]
        self.assertLess(cutoff, self.promo.ends_at)
        self.assertTrue(self.sim.close(order, at=cutoff))
        new = self.order("reuse-released")
        self.sim.checkout(new, claim, at=cutoff)
        self.assertEqual(self.sim.order(new)["usage_status"], "held")

    def test_expired_released_claim_cannot_checkout_again(self):
        order, claim = self.promo_order()
        self.sim.close(order, at=self.promo.ends_at)
        with self.assertRaises(ValueError):
            self.sim.checkout(self.order("expired-reuse"), claim, at=self.promo.ends_at)

    def test_unpaid_order_cannot_create_units(self):
        order = self.order(kind="voucher")
        self.sim.checkout(order)
        with self.assertRaises(ValueError):
            self.sim.create_units(order)

    def test_guest_voucher_requires_explicit_dummy_contact(self):
        with self.assertRaises(ValueError):
            self.order("guest-no-contact", kind="voucher", customer=False)
        order = self.order("guest-contact", kind="voucher", customer=False,
                           contact_email="recipient@example.invalid")
        self.sim.checkout(order)
        self.sim.payment(order, "succeeded")
        self.assertEqual(len(self.sim.create_units(order)), 20)

    def test_unit_creation_preserves_purchased_count_and_identity(self):
        order, units = self.paid_vouchers(3)
        self.assertEqual(len(units), 3)
        self.assertEqual(len(set(units)), 3)
        self.assertEqual(self.sim.create_units(order), units)

    def test_issue_and_delivery_retries_keep_same_code(self):
        _, units = self.paid_vouchers(1)
        unit = units[0]
        self.sim.issue(unit, "succeeded")
        code = self.sim.unit(unit)["code"]
        self.sim.issue(unit, "succeeded")
        self.sim.ship(unit, "failed", attempt=1)
        self.sim.ship(unit, "succeeded", attempt=2)
        before = self.sim.unit(unit)
        self.sim.ship(unit, "failed", attempt=2)
        self.assertEqual(self.sim.unit(unit), before)
        self.assertEqual(before["code"], code)
        self.assertEqual(len(before["issues"]), 1)
        self.assertEqual(len(before["shipments"]), 2)

    def test_unknown_issue_must_reconcile_before_retry(self):
        _, units = self.paid_vouchers(1)
        unit = units[0]
        self.sim.issue(unit, "unknown")
        with self.assertRaises(ValueError):
            self.sim.issue(unit, "succeeded", attempt=2)
        with self.assertRaises(ValueError):
            self.sim.issue(unit, "failed")
        with self.assertRaises(ValueError):
            self.sim.ship(unit, "succeeded")
        self.sim.reconcile_issue(unit, "failed")
        self.sim.issue(unit, "succeeded", attempt=2)
        self.assertTrue(self.sim.unit(unit)["code"])

    def test_unknown_shipment_blocks_retry_without_new_code(self):
        _, units = self.paid_vouchers(1)
        unit = units[0]
        self.sim.issue(unit, "succeeded")
        self.sim.ship(unit, "unknown")
        with self.assertRaises(ValueError):
            self.sim.ship(unit, "succeeded", attempt=2)
        self.sim.reconcile_ship(unit, "succeeded")
        self.assertIsNotNone(self.sim.unit(unit)["delivered_at"])
        self.assertEqual(len(self.sim.unit(unit)["shipments"]), 1)

    def test_partial_delivery_is_not_full_order_success(self):
        _, units = self.paid_vouchers(3)
        for unit in units:
            self.sim.issue(unit, "succeeded")
        self.sim.ship(units[0], "succeeded")
        self.sim.ship(units[1], "failed")
        self.assertEqual(sum(self.sim.unit(u)["delivered_at"] is not None for u in units), 1)
        self.assertEqual(len({self.sim.unit(u)["code"] for u in units}), 3)

    def test_quantity_and_naive_time_rejected(self):
        for quantity in (0, -1, True, Decimal("1.5")):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                self.order(str(quantity), quantity=quantity)
        with self.assertRaises(ValueError):
            generator.Simulator("mysql", "bad-clock", self.start.replace(tzinfo=None))

    def test_close_never_precedes_reconciliation_and_old_callback_is_idempotent(self):
        order, _ = self.promo_order()
        self.sim.payment(order, "unknown")
        deadline = self.sim.order(order)["deadline"]
        resolved = deadline + timedelta(seconds=1)
        self.sim.reconcile(order, "failed", at=resolved)
        with self.assertRaises(ValueError):
            self.sim.close(order, at=deadline)
        self.assertEqual(self.sim.order(order)["usage_status"], "held")
        self.assertTrue(self.sim.close(order, at=resolved))
        before = self.sim.order(order)
        self.assertEqual(self.sim.payment(order, "succeeded", at=resolved)["status"], "failed")
        self.assertEqual(self.sim.order(order), before)

    def test_fulfillment_attempt_limit_does_not_create_replacement_codes(self):
        _, units = self.paid_vouchers(1)
        unit = units[0]
        for attempt in range(1, 4):
            self.sim.issue(unit, "failed", attempt=attempt)
        with self.assertRaises(ValueError):
            self.sim.issue(unit, "succeeded", attempt=4)
        self.assertIsNone(self.sim.unit(unit)["code"])

    def test_default_operation_time_follows_parent_and_huge_money_rejected(self):
        order = self.order(kind="voucher", quantity=1)
        self.sim.checkout(order)
        later = self.start + timedelta(seconds=30)
        self.sim.payment(order, "succeeded", at=later)
        unit = self.sim.create_units(order)[0]
        self.sim.issue(unit, "succeeded")
        self.sim.ship(unit, "succeeded")
        self.assertGreaterEqual(self.sim.unit(unit)["delivered_at"], later)
        with self.assertRaises(ValueError):
            generator.Product("too-large", "voucher", Decimal("1e1000"), Decimal("1"))

    def test_retry_timestamp_never_precedes_previous_attempt(self):
        order = self.order(kind="voucher", quantity=1)
        self.sim.checkout(order)
        later = self.start + timedelta(seconds=30)
        self.sim.payment(order, "failed", at=later)
        with self.assertRaises(ValueError):
            self.sim.payment(order, "succeeded", attempt=2, at=self.start)
        self.sim.payment(order, "succeeded", attempt=2)
        self.assertGreaterEqual(self.sim.order(order)["payments"][2]["started_at"], later)
        unit = self.sim.create_units(order)[0]
        self.sim.issue(unit, "failed", at=later + timedelta(seconds=5))
        with self.assertRaises(ValueError):
            self.sim.issue(unit, "succeeded", attempt=2, at=later)
        self.sim.issue(unit, "succeeded", attempt=2)
        self.sim.ship(unit, "failed", at=later + timedelta(seconds=10))
        with self.assertRaises(ValueError):
            self.sim.ship(unit, "succeeded", attempt=2, at=later)
        self.sim.ship(unit, "succeeded", attempt=2)
        self.assertGreaterEqual(self.sim.unit(unit)["delivered_at"], later + timedelta(seconds=10))

    def test_released_claim_cannot_be_reused_before_release_timestamp(self):
        order, claim = self.promo_order()
        deadline = self.sim.order(order)["deadline"]
        self.sim.close(order, at=deadline)
        new = self.order("new-after-release")
        with self.assertRaises(ValueError):
            self.sim.checkout(new, claim, at=self.start)
        self.sim.checkout(new, claim)
        self.assertGreaterEqual(self.sim.order(new)["checked_out_at"], deadline)

    def test_summary_redacts_contact_and_voucher_code(self):
        _, units = self.paid_vouchers(1)
        self.sim.issue(units[0], "succeeded")
        code = self.sim.unit(units[0])["code"]
        summary = json.dumps(self.sim.summary(), default=str)
        self.assertNotIn(code, summary)
        self.assertNotIn("@", summary)

    def test_sql_targets_expected_snapshot_and_lifecycle_columns(self):
        for source in ("mysql", "postgres"):
            with self.subTest(source=source):
                sql = generator.build_fixture(source, "sql-contract", self.start).render_sql()
                for table in ("pesanan", "rincian_pesanan", "unit_voucher", "kode_voucher",
                              "percobaan_penerbitan_voucher", "percobaan_pengiriman_voucher",
                              "program_promo", "klaim_promo", "penggunaan_promo"):
                    self.assertIn("INSERT INTO " + table, sql)
                for column in ("jenis_produk_saat_pesan", "subtotal", "total_potongan",
                               "waktu_batas_bayar", "waktu_pembayaran_ditutup"):
                    self.assertIn(column, sql)
                self.assertNotIn("CREATE TABLE", sql)
                self.assertNotIn("DROP ", sql)
                self.assertNotIn("ALTER TABLE", sql)

    def test_live_fixture_reuses_catalog_and_uses_run_scoped_promos(self):
        sim = generator.build_fixture("mysql", "live-contract", self.start, live=True)
        product_ids = {sim.id("product:" + product.code): "existing-" + product.code
                       for product in sim.products}
        remap = product_ids | {sim.id("method"): "existing-payment-method"}
        sql = generator.fixture_sql(sim, remap)
        self.assertNotIn("INSERT INTO layanan_digital", sql)
        self.assertNotIn("INSERT INTO produk_digital", sql)
        self.assertNotIn("INSERT INTO metode_pembayaran", sql)
        self.assertIn("sim-promo-1000-live-contract", sql)
        self.assertIn("existing-payment-method", sql)
        for old_id in product_ids:
            self.assertNotIn(old_id, sql)
        for product in sim.products:
            if product.code in {"sim-voucher-50000", "sim-topup-b-50"}:
                self.assertIn(product_ids[sim.id("product:" + product.code)], sql)
        self.assertIn("Local E2E fixture only", sql)

    def test_live_fixture_runner_aborts_on_existing_run_ids(self):
        sim = generator.build_fixture("mysql", "collision-check", self.start, live=True)
        calls = []
        def fake_client(source, sql):
            calls.append(sql)
            if sql.startswith("SELECT kode_layanan"):
                return "sim-b-topup\tservice-topup\nsim-b-voucher\tservice-voucher"
            if sql.startswith("SELECT p.kode_produk"):
                return "\n".join(f"b-{p.code}\tproduct-{p.code}\t{p.kind}\tsim-b-{p.kind}"
                                  for p in sim.products)
            if sql.startswith("SELECT kode_metode_pembayaran"):
                return "sim-b-qris\tmethod"
            if "UNION ALL" in sql and "COUNT(*)" in sql:
                tables = re.findall(r"SELECT '([^']+)', COUNT\(\*\) FROM ([a-z_]+)", sql)
                partial = next(table for _, table in tables
                               if sum(op == "insert" and event_table == table
                                      for op, event_table, _, _ in sim._events) > 1)
                return "\n".join(f"{table}\t{1 if table == partial else 0}" for _, table in tables)
            return "1"
        with patch.object(generator, "run_client", side_effect=fake_client):
            with self.assertRaisesRegex(RuntimeError, "Fixture memiliki row parsial"):
                generator.execute_fixture(sim, "b")
        self.assertFalse(any(sql.startswith("BEGIN") for sql in calls))

    def test_live_fixture_runner_is_idempotent_when_every_fixture_id_exists(self):
        sim = generator.build_fixture("mysql", "already-present", self.start, live=True)
        calls = []
        def fake_client(source, sql):
            calls.append(sql)
            if sql.startswith("SELECT kode_layanan"):
                return "sim-b-topup\tservice-topup\nsim-b-voucher\tservice-voucher"
            if sql.startswith("SELECT p.kode_produk"):
                return "\n".join(f"b-{p.code}\tproduct-{p.code}\t{p.kind}\tsim-b-{p.kind}"
                                  for p in sim.products)
            if sql.startswith("SELECT kode_metode_pembayaran"):
                return "sim-b-qris\tmethod"
            if "UNION ALL" in sql and "COUNT(*)" in sql:
                tables = re.findall(r"SELECT '([^']+)', COUNT\(\*\) FROM ([a-z_]+)", sql)
                return "\n".join(
                    f"{table}\t{sum(op == 'insert' and event_table == table for op, event_table, _, _ in sim._events)}"
                    for _, table in tables)
            self.fail("Unexpected query")
        with patch.object(generator, "run_client", side_effect=fake_client):
            result = generator.execute_fixture(sim, "b")
        self.assertFalse(result["executed"])
        self.assertTrue(result["already_present"])
        self.assertFalse(any(sql.startswith("BEGIN") for sql in calls))

    def test_live_fixture_runner_reconciles_a_concurrent_commit_after_unique_conflict(self):
        sim = generator.build_fixture("mysql", "concurrent-commit", self.start, live=True)
        calls = []
        write_failed = False

        def fake_client(source, sql):
            nonlocal write_failed
            calls.append(sql)
            if sql.startswith("SELECT kode_layanan"):
                return "sim-b-topup\tservice-topup\nsim-b-voucher\tservice-voucher"
            if sql.startswith("SELECT p.kode_produk"):
                return "\n".join(f"b-{p.code}\tproduct-{p.code}\t{p.kind}\tsim-b-{p.kind}"
                                  for p in sim.products)
            if sql.startswith("SELECT kode_metode_pembayaran"):
                return "sim-b-qris\tmethod"
            if "UNION ALL" in sql and "COUNT(*)" in sql:
                tables = re.findall(r"SELECT '([^']+)', COUNT\(\*\) FROM ([a-z_]+)", sql)
                return "\n".join(
                    f"{table}\t{sum(op == 'insert' and event_table == table for op, event_table, _, _ in sim._events) if write_failed else 0}"
                    for _, table in tables)
            if "BEGIN;" in sql and sql.rstrip().endswith("COMMIT;"):
                write_failed = True
                raise RuntimeError("MySQL duplicate primary key from competing writer")
            self.fail("Unexpected query")

        with patch.object(generator, "run_client", side_effect=fake_client):
            result = generator.execute_fixture(sim, "b")
        self.assertFalse(result["executed"])
        self.assertTrue(result["already_present"])
        self.assertEqual(sum("UNION ALL" in sql and "COUNT(*)" in sql for sql in calls), 2)

    def test_live_fixture_runner_does_not_hide_a_partial_concurrent_commit(self):
        sim = generator.build_fixture("mysql", "partial-concurrent", self.start, live=True)
        write_failed = False

        def fake_client(source, sql):
            nonlocal write_failed
            if sql.startswith("SELECT kode_layanan"):
                return "sim-b-topup\tservice-topup\nsim-b-voucher\tservice-voucher"
            if sql.startswith("SELECT p.kode_produk"):
                return "\n".join(f"b-{p.code}\tproduct-{p.code}\t{p.kind}\tsim-b-{p.kind}"
                                  for p in sim.products)
            if sql.startswith("SELECT kode_metode_pembayaran"):
                return "sim-b-qris\tmethod"
            if "UNION ALL" in sql and "COUNT(*)" in sql:
                tables = re.findall(r"SELECT '([^']+)', COUNT\(\*\) FROM ([a-z_]+)", sql)
                partial = next(table for _, table in tables
                               if sum(op == "insert" and event_table == table
                                      for op, event_table, _, _ in sim._events) > 1)
                return "\n".join(f"{table}\t{1 if write_failed and table == partial else 0}"
                                  for _, table in tables)
            if "BEGIN;" in sql and sql.rstrip().endswith("COMMIT;"):
                write_failed = True
                raise RuntimeError("MySQL write failure")
            self.fail("Unexpected query")

        with patch.object(generator, "run_client", side_effect=fake_client):
            with self.assertRaisesRegex(RuntimeError, "rekonsiliasi menemukan masalah"):
                generator.execute_fixture(sim, "b")

    def test_dry_run_cli_has_no_process_or_network_access(self):
        argv = ["generate_scope_b.py", "--source", "mysql", "--run-id", "cli-test",
                "--start-at", self.start.isoformat(), "--dry-run"]
        output = io.StringIO()
        with patch("sys.argv", argv), contextlib.redirect_stdout(output), \
             patch("subprocess.run", side_effect=AssertionError("Unexpected process")), \
             patch("subprocess.Popen", side_effect=AssertionError("Unexpected process")), \
             patch("socket.socket", side_effect=AssertionError("Unexpected network")):
            result = generator.main()
        self.assertIn(result, (None, 0))
        self.assertNotIn("@", output.getvalue())
        self.assertNotIn("INSERT INTO", output.getvalue())


if __name__ == "__main__":
    unittest.main()
