"""Offline reseller contracts. No database, API or email calls."""

import contextlib
import io
import re
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from generate_scope_c import Simulator, build_fixture, main
import generate_scope_b as base_generator
from generate_scope_b import Simulator as VoucherSimulator


class ResellerTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2026, 10, 27, tzinfo=timezone.utc)
        self.prices = {"sim-topup-a-100": Decimal("9000"), "sim-voucher-50000": Decimal("48000")}
        self.sim = Simulator("mysql", "test-c", self.start, self.prices)
        self.reseller = self.sim.register("one")

    def fund(self, amount="100000"):
        return self.sim.deposit(self.reseller, "fund", Decimal(amount), "succeeded")

    def order(self, key="one", product="sim-topup-a-100", quantity=1):
        order = self.sim.create_order(key, [(product, quantity)], self.reseller)
        self.sim.checkout(order)
        return order

    def paid_units(self, quantity=2):
        self.fund("200000")
        order = self.order(product="sim-voucher-50000", quantity=quantity)
        self.sim.pay(order)
        return order, self.sim.create_units(order)

    def test_zero_balance_registration_is_idempotent(self):
        self.assertEqual(self.reseller, self.sim.register("one"))
        self.assertEqual(self.sim.summary()["balance"], "0")
        self.assertEqual(self.sim.summary()["mutations"], 0)

    def test_b_and_c_catalogs_can_coexist_without_unique_key_collisions(self):
        other = VoucherSimulator("mysql", "test-b", self.start)
        for table, column in (("produk_digital", "kode_produk"),
                              ("layanan_digital", "kode_layanan"),
                              ("metode_pembayaran", "kode_metode_pembayaran")):
            b = {row[column] for (name, _), row in other._rows.items() if name == table}
            c = {row[column] for (name, _), row in self.sim._rows.items() if name == table}
            self.assertFalse(b & c, (table, b & c))

    def test_deposit_duplicate_callback_credits_once(self):
        self.fund()
        events = len(self.sim._events)
        self.fund()
        self.assertEqual(events, len(self.sim._events))
        self.assertEqual(self.sim.summary()["mutations"], 1)
        self.assertEqual(self.sim.summary()["balance"], "100000")

    def test_pending_unknown_deposit_needs_reconciliation(self):
        self.sim.deposit(self.reseller, "fund", 100, "unknown")
        with self.assertRaises(ValueError):
            self.sim.deposit(self.reseller, "fund", 100, "succeeded", attempt=2)
        self.assertEqual(self.sim.summary()["balance"], "0")
        self.sim.deposit(self.reseller, "fund", 100, "succeeded", reconcile=True)
        self.assertEqual(self.sim.summary()["balance"], "100")

    def test_deposit_key_cannot_change_amount_or_owner(self):
        self.fund()
        other = self.sim.register("two")
        for owner, amount in [(self.reseller, 5), (other, 100000)]:
            with self.assertRaises(ValueError):
                self.sim.deposit(owner, "fund", amount, "succeeded")

    def test_invalid_callback_is_rejected_even_after_credit(self):
        self.fund()
        with self.assertRaises(ValueError):
            self.sim.deposit(self.reseller, "fund", 100000, "invalid")

    def test_failed_deposit_retry_credits_once(self):
        self.sim.deposit(self.reseller, "fund", 100, "failed")
        self.sim.deposit(self.reseller, "fund", 100, "succeeded", attempt=2)
        self.assertEqual(self.sim.summary()["balance"], "100")
        self.assertEqual(self.sim.summary()["mutations"], 1)

    def test_invalid_amount_does_not_write(self):
        for amount in ("NaN", "Infinity", "-1", "0", "0.00001", "1000000000000000"):
            before = len(self.sim._events)
            with self.assertRaises((ValueError, ArithmeticError)):
                self.sim.deposit(self.reseller, "bad", amount, "succeeded")
            self.assertEqual(before, len(self.sim._events))

    def test_overflow_deposit_leaves_no_partial_state(self):
        self.fund("999999999999999")
        before = len(self.sim._events)
        with self.assertRaises(ValueError):
            self.sim.deposit(self.reseller, "overflow", 1, "succeeded")
        self.assertEqual(before, len(self.sim._events))

    def test_insufficient_funds_then_retry_debits_once(self):
        order = self.order()
        self.assertEqual(self.sim.pay(order)["status"], "failed")
        with self.assertRaises(ValueError):
            self.sim.topup(order, self.sim.order(order)["items"][0]["id"], "succeeded")
        self.fund()
        self.sim.pay(order, attempt=2)
        events = len(self.sim._events)
        self.sim.pay(order, attempt=2)
        self.assertEqual(events, len(self.sim._events))
        self.assertEqual(self.sim.summary()["balance"], "91000")

    def test_competing_purchases_cannot_overdraw_in_one_process(self):
        self.fund("9000")
        orders = [self.order(key) for key in ("first", "second")]
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(self.sim.pay, orders))
        debits = [r for (t, _), r in self.sim._rows.items()
                  if t == "mutasi_saldo" and r["jenis_mutasi"] == "pembelian"]
        self.assertEqual(len(debits), 1)
        self.assertEqual(self.sim.summary()["balance"], "0")
        self.assertTrue(self.sim.summary()["reconciled"])

    def test_missing_price_and_external_payment_are_rejected(self):
        with self.assertRaises(ValueError):
            self.order(product="sim-topup-b-50")
        order = self.order()
        with self.assertRaises(ValueError):
            self.sim.payment(order, "succeeded")
        with self.assertRaises(ValueError):
            self.sim.claim(self.sim.id("customer:one"), self.sim.promos[0].code)

    def test_failed_attempt_alone_does_not_allow_refund(self):
        self.fund()
        order = self.order()
        self.sim.pay(order)
        item = self.sim.order(order)["items"][0]["id"]
        self.sim.topup(order, item, "failed")
        with self.assertRaises(ValueError):
            self.sim.refund(item)
        self.sim.close_failed(item)
        self.sim.refund(item)
        before = len(self.sim._events)
        self.sim.refund(item)
        self.assertEqual(before, len(self.sim._events))
        self.assertEqual(self.sim.summary()["balance"], "100000")

    def test_unknown_or_successful_topup_cannot_close_failed(self):
        self.fund()
        for key, outcome in [("unknown", "unknown"), ("success", "succeeded")]:
            order = self.order(key)
            self.sim.pay(order)
            item = self.sim.order(order)["items"][0]["id"]
            self.sim.topup(order, item, outcome)
            with self.assertRaises(ValueError):
                self.sim.close_failed(item)

    def test_final_failure_blocks_new_attempt_and_keeps_terminal_callback(self):
        order, units = self.paid_units(1)
        unit = units[0]
        self.sim.issue(unit, "failed")
        self.sim.close_failed(unit)
        self.assertEqual(self.sim.issue(unit, "succeeded")["status"], "failed")
        with self.assertRaises(ValueError):
            self.sim.issue(unit, "succeeded", attempt=2)
        self.sim.refund(unit)

    def test_partial_voucher_failure_refunds_only_one_unit(self):
        _, units = self.paid_units()
        self.sim.issue(units[0], "succeeded")
        self.sim.ship(units[0], "succeeded")
        self.sim.issue(units[1], "failed")
        self.sim.close_failed(units[1])
        self.sim.refund(units[1])
        self.assertEqual(self.sim.summary()["balance"], "152000")
        self.assertEqual(self.sim.summary()["units_delivered"], 1)

    def test_issued_code_with_shipping_failure_cannot_refund(self):
        _, units = self.paid_units(1)
        unit = units[0]
        self.sim.issue(unit, "succeeded")
        original = self.sim.unit(unit)["code"]
        self.sim.ship(unit, "failed")
        with self.assertRaises(ValueError):
            self.sim.close_failed(unit)
        with self.assertRaises(ValueError):
            self.sim.refund(unit)
        self.sim.ship(unit, "succeeded", attempt=2)
        self.assertEqual(self.sim.unit(unit)["code"], original)

    def test_source_separation_and_fixture_repeatability(self):
        for source in ("mysql", "postgres"):
            first = build_fixture(source, "fixture", self.start, 100000, self.prices)
            again = build_fixture(source, "fixture", self.start, 100000, self.prices)
            self.assertEqual(first.render_sql(), again.render_sql())
            self.assertTrue(first.summary()["reconciled"])
            self.assertEqual(first.summary()["balance"], "91000")
            self.assertEqual(first.summary()["mutations"], 3)
            self.assertNotIn("INSERT INTO program_promo", first.render_sql())
            self.assertIn("waktu_gagal_final", first.render_sql())
        other = Simulator("postgres", "test-c", self.start, self.prices)
        self.assertNotEqual(self.sim.id("one"), other.id("one"))

    def test_execute_cli_uses_scope_c_catalog_contract(self):
        args = ["generate_scope_c.py", "--source", "mysql", "--run-id", "execute-contract",
                "--start-at", self.start.isoformat(), "--deposit", "200000",
                "--topup-price", "9000", "--voucher-price", "48000", "--execute"]
        with patch("sys.argv", args), patch("generate_scope_c.execute_fixture",
                                             return_value={"source": "mysql", "mutations": 3,
                                                           "executed": True, "already_present": False}) as execute:
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                main()
        execute.assert_called_once()
        self.assertEqual(execute.call_args.args[1], "c")
        self.assertIn('"executed": true', output.getvalue())

    def test_live_catalog_reuses_matching_reseller_prices(self):
        fixture = build_fixture("mysql", "c-catalog", self.start, 200000, self.prices)
        service_rows = "sim-c-topup\tservice-topup\nsim-c-voucher\tservice-voucher"
        product_rows = "\n".join(f"c-{p.code}\tproduct-{p.code}\t{p.kind}\tsim-c-{p.kind}"
                                   for p in fixture.products)
        price_rows = "\n".join(f"c-{p}\tproduct-{p}\t{price:.4f}"
                                 for p, price in fixture.prices.items())
        def fake_client(source, sql):
            if sql.startswith("SELECT kode_layanan"):
                return service_rows
            if sql.startswith("SELECT p.kode_produk,p.id,p.jenis_produk"):
                return product_rows
            if sql.startswith("SELECT kode_metode_pembayaran"):
                return "sim-c-qris\tmethod-qris\nsaldo_reseller\tmethod-balance"
            if sql.startswith("SELECT p.kode_produk,p.id,h.harga_jual"):
                return price_rows
            self.fail("Unexpected query")
        with patch("generate_scope_b.run_client", side_effect=fake_client):
            remap = base_generator.existing_catalog(fixture, "c")
        self.assertEqual(remap["__skip_price_products__"],
                         {f"product-{p}" for p in self.prices})
        self.assertEqual(remap[fixture.id("method")], "method-qris")
        self.assertEqual(remap[fixture.id("balance-method")], "method-balance")
        sql = base_generator.fixture_sql(fixture, remap)
        self.assertNotIn("INSERT INTO harga_reseller", sql)
        self.assertNotIn("INSERT INTO produk_digital", sql)

    def test_backward_time_is_rejected_without_balance_change(self):
        self.sim.deposit(self.reseller, "later", 100, "succeeded", at=self.start + timedelta(seconds=2))
        before = len(self.sim._events)
        with self.assertRaises(ValueError):
            self.sim.deposit(self.reseller, "earlier", 100, "succeeded", at=self.start)
        self.assertEqual(before, len(self.sim._events))

    def test_reconciliation_checks_each_account_not_only_grand_total(self):
        other = self.sim.register("two")
        self.fund()
        self.sim._account(self.reseller)["jumlah_saldo"] -= 1
        self.sim._account(other)["jumlah_saldo"] += 1
        self.assertFalse(self.sim.summary()["reconciled"])

    def test_sql_rows_match_actual_review_ddl_columns(self):
        root = Path(__file__).resolve().parents[2]
        for vendor in ("mysql", "postgresql"):
            columns = {}
            for scope in ("scope-a-topup-game", "scope-b-voucher", "scope-c-reseller"):
                sql = (root / "docs/scopes" / scope / "ddl" / (vendor + ".sql")).read_text(encoding="utf-8")
                for table, body in re.findall(r"CREATE TABLE\s+(\w+)\s*\((.*?)\)\s*(?:ENGINE[^;]*)?;", sql, re.S):
                    columns[table] = set(re.findall(r"^\s*(\w+)\s+[A-Z]", body, re.M))
                for table, body in re.findall(r"ALTER TABLE\s+(\w+)\s+(.*?);", sql, re.S):
                    columns.setdefault(table, set()).update(re.findall(r"ADD COLUMN\s+(\w+)", body))
            sim = build_fixture("postgres" if vendor == "postgresql" else vendor,
                                "column-check", self.start, 100000, self.prices)
            for (table, _), row in sim._rows.items():
                self.assertFalse(set(row) - columns.get(table, set()), (vendor, table))

    def test_mysql_uuid_collation_matches_shared_parent_keys(self):
        root = Path(__file__).resolve().parents[2]
        for scope in ("scope-a-topup-game", "scope-b-voucher", "scope-c-reseller"):
            sql = (root / "docs/scopes" / scope / "ddl/mysql.sql").read_text(encoding="utf-8")
            definitions = re.findall(r"CHAR\(36\)([^,;\n]*)", sql)
            self.assertTrue(definitions, scope)
            for definition in definitions:
                self.assertIn("CHARACTER SET ascii COLLATE ascii_bin", definition, scope)

    def test_cli_is_offline_and_summary_hides_contacts(self):
        args = ["--source", "both", "--run-id", "cli", "--start-at", self.start.isoformat(),
                "--deposit", "100000", "--topup-price", "9000", "--voucher-price", "48000",
                "--dry-run"]
        output = io.StringIO()
        with patch("socket.socket", side_effect=AssertionError("Network not allowed")), \
             patch("subprocess.run", side_effect=AssertionError("Process not allowed")), \
             contextlib.redirect_stdout(output):
            main(args)
        self.assertNotIn("@", output.getvalue())
        self.assertNotIn("INSERT INTO", output.getvalue())


if __name__ == "__main__":
    unittest.main()
