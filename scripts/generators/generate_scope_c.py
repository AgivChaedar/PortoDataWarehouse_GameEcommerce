"""Bounded reseller lifecycle proof, SQL review output, and explicit local E2E execution."""

from __future__ import annotations

import argparse
import copy
import json
import uuid
from dataclasses import replace
from datetime import datetime
from decimal import Decimal, InvalidOperation

from generate_scope_b import OUTCOMES, Simulator as VoucherSimulator, code, instant, locked, money, execute_fixture


class Simulator(VoucherSimulator):
    """Reuse B orders, attempts and voucher units; add only prepaid operations.

    ponytail: the inherited process lock proves only local serialization. A DB writer
    must use row locks, constraints and durable transactions before live use.
    """

    def id(self, entity):
        return str(uuid.uuid5(uuid.NAMESPACE_URL,
                             f"scope-c:{self.source}:{self.run_id}:{entity}"))

    def _set(self, table, identity, **fields):
        if table == "program_promo":
            return  # Reseller checkout has no promo on this MVP.
        if table == "produk_digital" and fields.get("kode_produk", "").startswith("b-"):
            fields["kode_produk"] = "c-" + fields["kode_produk"][2:]
        fields = {k: v.replace("sim-b-", "sim-c-", 1)
                  if isinstance(v, str) and v.startswith("sim-b-") else v
                  for k, v in fields.items()}
        super()._set(table, identity, **fields)

    def __init__(self, source, run_id, start_at, prices):
        super().__init__(source, run_id, start_at)
        catalog = {p.code for p in self.products}
        if not prices or set(prices) - catalog:
            raise ValueError("Harga reseller wajib merujuk produk katalog B.")
        self.prices = {k: money(v) for k, v in prices.items()}
        if any(v <= 0 for v in self.prices.values()):
            raise ValueError("Harga reseller harus positif.")
        self.products = tuple(replace(p, price=self.prices.get(p.code, p.price))
                              for p in self.products)
        self._deposits, self._topups = {}, {}
        self._set("metode_pembayaran", self.id("balance-method"),
                  kode_metode_pembayaran="saldo_reseller", nama_tampilan="Saldo Reseller",
                  waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)
        for product, price in self.prices.items():
            self._set("harga_reseller", self.id("price:" + product),
                      id_produk_digital=self.id("product:" + product), harga_jual=price,
                      waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)

    @locked
    def register(self, key):
        identity = self.id("reseller:" + code(key))
        if ("reseller", identity) not in self._rows:
            customer = self.id("customer:" + key)
            self._customer(customer)
            self._set("reseller", identity, id_pelanggan=customer, status_aktif=True,
                      waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)
            self._set("rekening_saldo", self.id("account:" + identity), id_reseller=identity,
                      kode_mata_uang="IDR", jumlah_saldo=Decimal(0),
                      waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)
        return identity

    def _account(self, reseller):
        return self._rows["rekening_saldo", self.id("account:" + reseller)]

    def _book(self, reseller, identity, kind, amount, at, **references):
        existing = self._rows.get(("mutasi_saldo", identity))
        if existing:
            return copy.deepcopy(existing)
        account = self._account(reseller)
        at = self._time(at, account["waktu_diperbarui"])
        amount = money(amount)
        if amount <= 0:
            raise ValueError("Mutasi harus positif.")
        balance = money(account["jumlah_saldo"] + (-amount if kind == "pembelian" else amount))
        self._set("mutasi_saldo", identity, id_rekening_saldo=account["id"],
                  jenis_mutasi=kind, jumlah_mutasi=amount, kunci_idempotensi=identity,
                  waktu_dibuat=at, **references)
        self._set("rekening_saldo", account["id"], jumlah_saldo=balance, waktu_diperbarui=at)
        return copy.deepcopy(self._rows["mutasi_saldo", identity])

    @locked
    def deposit(self, reseller, key, amount, outcome, attempt=1, at=None, reconcile=False):
        if outcome not in OUTCOMES or type(attempt) is not int or attempt <= 0:
            raise ValueError("Outcome/nomor attempt tidak valid.")
        account = self._account(reseller)
        amount = money(amount)
        if amount <= 0:
            raise ValueError("Deposit harus positif.")
        identity = self.id("deposit:" + code(key))
        previous = self._deposits.get(identity)
        if previous and (previous["reseller"], previous["amount"]) != (reseller, amount):
            raise ValueError("Identitas deposit sudah dipakai dengan kontrak berbeda.")
        if ("mutasi_saldo", self.id("credit:" + identity)) in self._rows:
            return copy.deepcopy(previous)
        at = self._time(at, max([account["waktu_diperbarui"]] +
                               [a["updated_at"] for a in (previous or {}).get("attempts", {}).values()]))
        candidate = copy.deepcopy(previous or dict(reseller=reseller, amount=amount, attempts={}))
        a, changed = self._attempt(candidate["attempts"], self.id(f"deposit-attempt:{identity}:{attempt}"),
                                   outcome, attempt, at, reconcile)
        if a["status"] == "succeeded":
            money(account["jumlah_saldo"] + amount)  # Validate overflow before any mutation.
        self._deposits[identity] = candidate
        if not previous:
            self._set("deposit_saldo", identity, id_rekening_saldo=account["id"],
                      jumlah_deposit=amount, kunci_idempotensi=identity, waktu_dibuat=at)
        if changed:
            self._set("percobaan_pembayaran_deposit", a["id"], id_deposit_saldo=identity,
                      nomor_percobaan=attempt, id_metode_pembayaran=self.id("method"),
                      jumlah_pembayaran=amount, status_pembayaran=a["status"],
                      kunci_idempotensi=a["id"], referensi_penyedia=None, kode_alasan_gagal=None,
                      waktu_dibuat=a["started_at"], waktu_hasil_diketahui=a["finished_at"],
                      waktu_diperbarui=at)
        if a["status"] == "succeeded":
            self._book(reseller, self.id("credit:" + identity), "deposit", amount, at,
                       id_deposit_saldo=identity, id_percobaan_pembayaran_deposit=a["id"])
        return copy.deepcopy(candidate)

    @locked
    def create_order(self, key, items, reseller):
        profile = self._rows["reseller", reseller]
        if not profile["status_aktif"]:
            raise ValueError("Reseller tidak aktif.")
        items = tuple(items)
        if any(product not in self.prices for product, _ in items):
            raise ValueError("Harga reseller produk belum dikonfigurasi.")
        identity = super().create_order(key, items, customer_id=profile["id_pelanggan"], reseller=True)
        self._set("pesanan", identity, id_reseller=reseller)
        return identity

    def payment(self, *args, **kwargs):
        raise ValueError("Pembelian reseller wajib melalui pay(), bukan pembayaran eksternal.")

    def claim(self, *args, **kwargs):
        raise ValueError("Promo tidak berlaku pada simulator reseller.")

    @locked
    def pay(self, order, attempt=1, at=None):
        o = self._orders[order]
        reseller = self._rows["pesanan", order]["id_reseller"]
        debit = self.id("debit:" + order)
        if ("mutasi_saldo", debit) in self._rows:
            return copy.deepcopy(self._rows["mutasi_saldo", debit])
        if not self._rows["reseller", reseller]["status_aktif"]:
            raise ValueError("Reseller tidak aktif.")
        account = self._account(reseller)
        at = self._time(at, account["waktu_diperbarui"])
        outcome = "succeeded" if account["jumlah_saldo"] >= o["total"] else "failed"
        a = super().payment(order, outcome, attempt=attempt, at=at)
        self._set("percobaan_pembayaran", a["id"], id_metode_pembayaran=self.id("balance-method"))
        if a["status"] != "succeeded":
            return a
        return self._book(reseller, debit, "pembelian", o["total"], at,
                          id_pesanan=order, id_percobaan_pembayaran=a["id"])

    @locked
    def topup(self, order, item, outcome, attempt=1, at=None, reconcile=False):
        o = self._orders[order]
        line = next(i for i in o["items"] if i["id"] == item and i["kind"] == "topup")
        debit = self._rows.get(("mutasi_saldo", self.id("debit:" + order)))
        if debit is None:
            raise ValueError("Top-up hanya setelah debit berhasil.")
        state = self._topups.get(item, dict(order=order, attempts={}, final_at=None))
        if state["final_at"] is not None:
            if attempt in state["attempts"]:
                return copy.deepcopy(state["attempts"][attempt])
            raise ValueError("Pemenuhan sudah ditutup gagal final.")
        at = self._time(at, max([debit["waktu_dibuat"]] +
                               [a["updated_at"] for a in state["attempts"].values()]))
        if type(attempt) is not int or attempt > 3:
            raise ValueError("Fixture mendukung maksimal tiga attempt.")
        a, changed = self._attempt(state["attempts"], self.id(f"topup:{item}:{attempt}"),
                                   outcome, attempt, at, reconcile)
        self._topups[item] = state
        request = self.id("request:" + line["id"])
        if ("permintaan_pemenuhan", request) not in self._rows:
            target = self.id("target:" + item)
            self._set("tujuan_pemenuhan", target, id_rincian_pesanan=item,
                      jenis_tujuan="game_account", waktu_dibuat=debit["waktu_dibuat"])
            self._set("detail_tujuan_isi_ulang", self.id("target-detail:" + item),
                      id_tujuan_pemenuhan=target, id_pemain_game="DUMMY-" + item,
                      id_server_game=None, waktu_dibuat=debit["waktu_dibuat"])
            self._set("permintaan_pemenuhan", request, id_rincian_pesanan=item,
                      kunci_idempotensi=request, waktu_diminta=debit["waktu_dibuat"],
                      waktu_dibuat=debit["waktu_dibuat"])
        if changed:
            self._set("percobaan_pemenuhan", a["id"], id_permintaan_pemenuhan=request,
                      nomor_percobaan=attempt, status_percobaan=a["status"],
                      waktu_dimulai=a["started_at"], waktu_selesai=a["finished_at"],
                      kode_alasan_gagal=None, waktu_dibuat=a["started_at"], waktu_diperbarui=at)
        return copy.deepcopy(a)

    @locked
    def issue(self, unit, outcome, attempt=1, at=None, _reconcile=False):
        if self._units[unit].get("final_at") is not None:
            if attempt in self._units[unit]["issues"]:
                return copy.deepcopy(self._units[unit]["issues"][attempt])
            raise ValueError("Unit sudah ditutup gagal final.")
        return super().issue(unit, outcome, attempt, at, _reconcile)

    @locked
    def close_failed(self, target, at=None):
        voucher = target in self._units
        state = self._units[target] if voucher else self._topups[target]
        if state.get("final_at") is not None:
            return state["final_at"]
        attempts = state["issues"] if voucher else state["attempts"]
        if not attempts or any(a["status"] != "failed" for a in attempts.values()) or state.get("code"):
            raise ValueError("Gagal final membutuhkan hasil gagal definitif tanpa produk.")
        at = self._time(at, max(a["updated_at"] for a in attempts.values()))
        state["final_at"] = at
        self._set("unit_voucher" if voucher else "permintaan_pemenuhan",
                  target if voucher else self.id("request:" + target), waktu_gagal_final=at)
        return at

    @locked
    def refund(self, target, at=None):
        identity = self.id("refund:" + target)
        if ("mutasi_saldo", identity) in self._rows:
            return copy.deepcopy(self._rows["mutasi_saldo", identity])
        voucher = target in self._units
        state = self._units[target] if voucher else self._topups[target]
        if state.get("final_at") is None:
            raise ValueError("Refund menunggu gagal final, bukan timeout atau attempt gagal saja.")
        order = state["order_id"] if voucher else state["order"]
        item = state["item_id"] if voucher else target
        o = self._orders[order]
        line = next(i for i in o["items"] if i["id"] == item)
        debit = self._rows["mutasi_saldo", self.id("debit:" + order)]
        amount = line["price"] * (1 if voucher else line["quantity"])
        returned = sum((r["jumlah_mutasi"] for (t, _), r in self._rows.items()
                        if t == "mutasi_saldo" and r.get("id_mutasi_saldo_asal") == debit["id"]), Decimal(0))
        if returned + amount > debit["jumlah_mutasi"]:
            raise ValueError("Pengembalian melebihi debit asal.")
        reseller = self._rows["pesanan", order]["id_reseller"]
        at = self._time(at, max(state["final_at"], self._account(reseller)["waktu_diperbarui"]))
        return self._book(reseller, identity, "pengembalian", amount, at,
                          id_mutasi_saldo_asal=debit["id"],
                          **{"id_unit_voucher" if voucher else "id_rincian_pesanan": target})

    @locked
    def summary(self):
        result = super().summary()
        movements = [r for (t, _), r in self._rows.items() if t == "mutasi_saldo"]
        balances = sum((r["jumlah_saldo"] for (t, _), r in self._rows.items()
                        if t == "rekening_saldo"), Decimal(0))
        ledger = sum(((-r["jumlah_mutasi"] if r["jenis_mutasi"] == "pembelian" else r["jumlah_mutasi"])
                      for r in movements), Decimal(0))
        reconciled = all(account["jumlah_saldo"] == sum(
            (-m["jumlah_mutasi"] if m["jenis_mutasi"] == "pembelian" else m["jumlah_mutasi"]
             for m in movements if m["id_rekening_saldo"] == account["id"]), Decimal(0))
            for (table, _), account in self._rows.items() if table == "rekening_saldo")
        result.update(balance=str(balances), ledger_balance=str(ledger), reconciled=reconciled,
                      mutations=len(movements))
        return result

    def render_sql(self):
        return super().render_sql().replace("DRAFT fixture Scope B", "DRAFT fixture Scope C", 1)


def build_fixture(source, run_id, start_at, deposit, prices):
    sim = Simulator(source, run_id, start_at, prices)
    reseller = sim.register("one")
    sim.deposit(reseller, "opening", deposit, "succeeded")
    sim.deposit(reseller, "opening", deposit, "succeeded")
    order = sim.create_order("mixed", [(p, 1) for p in prices], reseller)
    sim.checkout(order)
    sim.pay(order)
    if ("mutasi_saldo", sim.id("debit:" + order)) not in sim._rows:
        return sim
    sim.pay(order)
    for item in sim.order(order)["items"]:
        if item["kind"] == "topup":
            sim.topup(order, item["id"], "succeeded")
    for unit in sim.create_units(order):
        sim.issue(unit, "failed")
        sim.close_failed(unit)
        sim.refund(unit)
        sim.refund(unit)
    return sim


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("mysql", "postgres", "both"), required=True)
    parser.add_argument("--run-id", default=None, help="ID batch stabil. Jika tidak diisi, otomatis dibuat dari waktu sekarang.")
    parser.add_argument("--start-at", default="now", help="ISO instant dengan offset, atau 'now' untuk waktu sekarang.")
    parser.add_argument("--deposit", required=True)
    parser.add_argument("--topup-price", required=True)
    parser.add_argument("--voucher-price", required=True)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--dry-run", action="store_true", help="Ringkasan offline tanpa database.")
    output.add_argument("--sql", action="store_true", help="SQL review only; never executed.")
    output.add_argument("--execute", action="store_true", help="Jalankan satu fixture sintetis atomik per sumber pada OLTP lokal (perilaku default jika tanpa --dry-run/--sql).")
    args = parser.parse_args(argv)
    if not args.run_id:
        args.run_id = f"auto-c-{datetime.now().strftime('%Y%m%d%H%M%S')}"[:64]
    is_execute = not (args.dry_run or args.sql)
    try:
        if args.start_at.strip().lower() == "now":
            start = instant(datetime.now().astimezone())
        else:
            start = instant(datetime.fromisoformat(args.start_at))
        prices = {"sim-topup-a-100": money(args.topup_price),
                  "sim-voucher-50000": money(args.voucher_price)}
        sims = [build_fixture(source, args.run_id, start,
                              money(args.deposit), prices)
                for source in (("mysql", "postgres") if args.source == "both" else (args.source,))]
    except (ValueError, InvalidOperation) as exc:
        parser.error(str(exc))
    if is_execute:
        print(json.dumps([execute_fixture(sim, "c") for sim in sims], sort_keys=True))
    elif args.sql:
        print("\n".join("-- SOURCE: " + s.source + "\n" + s.render_sql() for s in sims))
    else:
        print(json.dumps([s.summary() for s in sims], sort_keys=True))


if __name__ == "__main__":
    main()
