"""Bounded Scope B simulator, SQL review output, and explicit local E2E fixture execution."""

from __future__ import annotations

import argparse
import copy
import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps
from threading import RLock

from generate_scope_a import GIVEN_NAMES, FAMILY_NAMES, insert_sql, quote, run_client


NAMESPACE = uuid.UUID("9a9ba680-447d-49ae-a226-3d11593c3c26")
OUTCOMES = {"pending", "unknown", "failed", "succeeded"}


def instant(value: datetime) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Waktu harus menyertakan zona/offset.")
    return value.astimezone(timezone.utc)


def money(value: Decimal) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("Nominal harus berupa angka finite non-negatif.") from None
    if not result.is_finite() or result < 0:
        raise ValueError("Nominal harus finite, non-negatif, maksimal empat desimal.")
    if result >= Decimal("1000000000000000"):
        raise ValueError("Nominal melebihi DECIMAL(19,4).")
    if result != result.quantize(Decimal("0.0001")):
        raise ValueError("Nominal harus finite, non-negatif, maksimal empat desimal.")
    return result


def code(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9_-]{1,64}", value):
        raise ValueError("Kode wajib ASCII lowercase, angka, underscore atau tanda hubung, 1–64 karakter.")
    return value


REAL_PRODUCT_LABELS = {
    "sim-topup-a-100": ("MLBB 86 Diamonds", "86 Diamonds"),
    "sim-topup-b-50": ("MCGG 50 Diamonds", "50 Diamonds"),
    "sim-voucher-50000": ("Steam Wallet Rp50.000", "Rp50.000"),
    "sim-voucher-100000": ("Google Play Rp100.000", "Rp100.000"),
}
REAL_SERVICE_LABELS = {"topup": "Top-up Game", "voucher": "Voucher Digital"}


def promo_display_name(promo_code: str) -> str:
    return "Promo Akhir Pekan Rp3.000" if "3000" in promo_code else "Diskon Top-up Rp1.000"


@dataclass(frozen=True)
class Product:
    code: str
    kind: str
    price: Decimal
    cost: Decimal

    def __post_init__(self):
        code(self.code)
        if self.kind not in {"topup", "voucher"}:
            raise ValueError("Jenis produk tidak didukung.")
        object.__setattr__(self, "price", money(self.price))
        object.__setattr__(self, "cost", money(self.cost))


@dataclass(frozen=True)
class Promo:
    code: str
    discount: Decimal
    minimum: Decimal
    starts_at: datetime
    ends_at: datetime

    def __post_init__(self):
        code(self.code)
        object.__setattr__(self, "discount", money(self.discount))
        object.__setattr__(self, "minimum", money(self.minimum))
        object.__setattr__(self, "starts_at", instant(self.starts_at))
        object.__setattr__(self, "ends_at", instant(self.ends_at))
        if self.discount <= 0 or self.ends_at <= self.starts_at:
            raise ValueError("Potongan positif dan akhir program sesudah awal wajib.")


def locked(function):
    @wraps(function)
    def call(self, *args, **kwargs):
        with self._lock:
            return function(self, *args, **kwargs)
    return call


class Simulator:
    """Local lifecycle proof, not a database writer or payment-provider emulator."""

    def __init__(self, source: str, run_id: str, start_at: datetime):
        if source not in {"mysql", "postgres"}:
            raise ValueError("Sumber harus mysql atau postgres.")
        self.source, self.run_id, self.start_at = source, code(run_id), instant(start_at)
        # ponytail: lock hanya satu proses; writer DB kelak wajib transaksi/constraint, bukan lock ini.
        self._lock = RLock()
        self._orders, self._claims, self._units, self._rows = {}, {}, {}, {}
        self._events = []
        self.products = (
            Product("sim-topup-a-100", "topup", Decimal("10000"), Decimal("8000")),
            Product("sim-topup-b-50", "topup", Decimal("15000"), Decimal("12000")),
            Product("sim-voucher-50000", "voucher", Decimal("50000"), Decimal("45000")),
            Product("sim-voucher-100000", "voucher", Decimal("100000"), Decimal("88000")),
        )
        self.promos = tuple(Promo(name, Decimal(discount), Decimal(minimum), self.start_at,
                                  self.start_at + timedelta(hours=24))
                            for name, discount, minimum in (("sim-promo-1000", "1000", "15000"),
                                                            ("sim-promo-3000", "3000", "25000")))
        self._seed()

    def id(self, entity: str) -> str:
        return str(uuid.uuid5(NAMESPACE, f"scope-b:{self.source}:{self.run_id}:{entity}"))

    def _time(self, value=None, earliest=None):
        result = instant((earliest or self.start_at) if value is None else value)
        if earliest is not None and result < earliest:
            raise ValueError("Waktu kejadian mendahului parent.")
        return result

    def _set(self, table, identity, **fields):
        previous = self._rows.get((table, identity))
        row = dict(previous or {"id": identity}) | fields
        if row != previous:
            self._rows[table, identity] = row
            self._events.append(("update" if previous else "insert", table, identity,
                                 copy.deepcopy(fields if previous else row)))

    def _seed(self):
        at = self.start_at
        for kind in ("topup", "voucher"):
            self._set("layanan_digital", self.id("service:" + kind), kode_layanan="sim-b-" + kind,
                      nama_tampilan=REAL_SERVICE_LABELS[kind], status_aktif=True,
                      waktu_dibuat=at, waktu_diperbarui=at)
        for p in self.products:
            label_name, _ = REAL_PRODUCT_LABELS.get(p.code, (p.code, p.code))
            self._set("produk_digital", self.id("product:" + p.code), id_layanan_digital=self.id("service:" + p.kind),
                      kode_produk="b-" + p.code, jenis_produk=p.kind, nama_tampilan=label_name,
                      harga_jual_saat_ini=p.price, status_aktif=True, waktu_dibuat=at, waktu_diperbarui=at)
        self._set("metode_pembayaran", self.id("method"), kode_metode_pembayaran="sim-b-qris",
                  nama_tampilan="QRIS", waktu_dibuat=at, waktu_diperbarui=at)
        for p in self.promos:
            self._set("program_promo", self.id("promo:" + p.code), kode_program=p.code, nama_program=promo_display_name(p.code),
                      nominal_potongan=p.discount, minimum_subtotal=p.minimum, waktu_mulai=p.starts_at,
                      waktu_akhir=p.ends_at, waktu_dibuat=at, waktu_diperbarui=at)

    def _customer(self, identity):
        if ("pelanggan", identity) not in self._rows:
            seed = uuid.UUID(identity).int
            first, last = GIVEN_NAMES[seed % len(GIVEN_NAMES)], FAMILY_NAMES[seed % len(FAMILY_NAMES)]
            handle = first.lower() + "_" + last.lower() + "_" + uuid.UUID(identity).hex[:12]
            self._set("pelanggan", identity, kode_pelanggan="sim-b-" + identity, nama_pengguna=handle,
                      nama_tampilan=first + " " + last, alamat_email=handle + "@example.invalid",
                      waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)
        return self._rows["pelanggan", identity]["alamat_email"]

    @locked
    def create_order(self, key, items, customer_id=None, reseller=False, contact_email=None):
        identity = self.id("order:" + code(key))
        if customer_id is not None:
            customer_id = str(uuid.UUID(customer_id))
        catalog = {p.code: p for p in self.products}
        lines = []
        for index, (product_code, quantity) in enumerate(items, 1):
            if type(quantity) is not int or quantity <= 0 or product_code not in catalog:
                raise ValueError("Produk dan jumlah unit positif wajib valid.")
            p = catalog[product_code]
            lines.append(dict(id=self.id(f"item:{key}:{index}"), product_code=p.code, kind=p.kind,
                              price=p.price, cost=p.cost, quantity=quantity))
        if not lines:
            raise ValueError("Pesanan memerlukan item.")
        if identity in self._orders:
            old = self._orders[identity]
            if (old["items"], old["customer_id"], old["reseller"]) != (tuple(lines), customer_id, bool(reseller)):
                raise ValueError("Identitas order sudah dipakai dengan kontrak berbeda.")
            return identity
        if reseller and not customer_id:
            raise ValueError("Reseller harus pelanggan terdaftar.")
        if customer_id:
            contact_email = self._customer(customer_id)
        if any(i["kind"] == "voucher" for i in lines) and not contact_email:
            raise ValueError("Voucher memerlukan email kontak dummy.")
        if contact_email and not re.fullmatch(r"[a-z0-9_.+-]+@example\.invalid", contact_email):
            raise ValueError("Kontak hanya alamat dummy example.invalid.")
        subtotal = money(sum((i["price"] * i["quantity"] for i in lines), Decimal(0)))
        order = dict(id=identity, items=tuple(lines), customer_id=customer_id, reseller=bool(reseller),
                     created_at=self.start_at, checked_out_at=None, deadline=None, closed_at=None,
                     subtotal=subtotal, discount=Decimal(0), total=subtotal, claim_id=None,
                     promo_snapshot=None, usage_status=None, payments={})
        self._orders[identity] = order
        self._set("pesanan", identity, kode_pesanan="sim-b-" + identity, id_pelanggan=customer_id,
                  waktu_dibuat=self.start_at, zona_asal="Asia/Jakarta", kode_mata_uang="IDR",
                  total_tagihan=subtotal, email_kontak_saat_pesan=contact_email, subtotal=subtotal,
                  total_potongan=Decimal(0), waktu_batas_bayar=None, waktu_pembayaran_ditutup=None)
        for i in lines:
            label_name, label_denom = REAL_PRODUCT_LABELS.get(i["product_code"], (i["product_code"], i["product_code"]))
            self._set("rincian_pesanan", i["id"], id_pesanan=identity,
                      id_produk_digital=self.id("product:" + i["product_code"]),
                      nama_produk_saat_pesan=label_name, denominasi_saat_pesan=label_denom,
                      jenis_produk_saat_pesan=i["kind"], harga_jual_satuan_saat_pesan=i["price"],
                      biaya_satuan_saat_pesan=i["cost"], jumlah=i["quantity"], waktu_dibuat=self.start_at)
        return identity

    @locked
    def claim(self, customer, promo, at=None):
        if not customer:
            raise ValueError("Guest tidak memiliki hak klaim.")
        customer = str(uuid.UUID(customer))
        at = self._time(at)
        program = next((p for p in self.promos if p.code == promo), None)
        if program is None or not program.starts_at <= at < program.ends_at:
            raise ValueError("Program tidak aktif.")
        identity = self.id(f"claim:{customer}:{promo}")
        if identity not in self._claims:
            self._customer(customer)
            self._claims[identity] = dict(customer=customer, program=promo, active_order=None, at=at, available_at=at)
            self._set("klaim_promo", identity, id_pelanggan=customer, id_program_promo=self.id("promo:" + promo),
                      waktu_diklaim=at, waktu_dibuat=at)
        return identity

    @locked
    def checkout(self, order, claim=None, at=None):
        o = self._orders[order]
        earliest = max(o["created_at"], self._claims[claim]["available_at"]) if claim else o["created_at"]
        at = self._time(at, earliest)
        if o["checked_out_at"] is not None:
            if claim != o["claim_id"] or o["closed_at"] is not None:
                raise ValueError("Checkout tidak dapat diganti atau dibuka kembali.")
            return copy.deepcopy(o)
        discount, snapshot = Decimal(0), None
        if claim:
            c = self._claims[claim]
            p = next(p for p in self.promos if p.code == c["program"])
            if (c["customer"] != o["customer_id"] or o["reseller"] or c["active_order"] is not None
                    or any(i["kind"] != "topup" for i in o["items"]) or at < c["at"]
                    or not p.starts_at <= at < p.ends_at or o["subtotal"] < p.minimum):
                raise ValueError("Pesanan tidak memenuhi hak, periode, atau syarat promo.")
            discount, snapshot = p.discount, p
        if o["subtotal"] - discount <= 0:
            raise ValueError("Tagihan harus positif.")
        o.update(checked_out_at=at, discount=discount, total=o["subtotal"]-discount, claim_id=claim,
                 promo_snapshot=snapshot, deadline=at+timedelta(minutes=15) if claim else None,
                 usage_status="held" if claim else None)
        self._set("pesanan", order, total_tagihan=o["total"], total_potongan=discount,
                  waktu_batas_bayar=o["deadline"])
        if claim:
            self._claims[claim]["active_order"] = order
            self._set("penggunaan_promo", self.id("usage:"+order), id_klaim_promo=claim, id_pesanan=order,
                      status_penggunaan="held", nominal_potongan_saat_pesan=discount,
                      minimum_subtotal_saat_pesan=snapshot.minimum,
                      waktu_mulai_program_saat_pesan=snapshot.starts_at, waktu_akhir_program_saat_pesan=snapshot.ends_at,
                      waktu_ditahan=at, waktu_dikonsumsi=None, waktu_dilepas=None,
                      waktu_dibuat=at, waktu_diperbarui=at)
        return copy.deepcopy(o)

    def _attempt(self, attempts, identity, outcome, number, at, reconcile):
        if outcome not in OUTCOMES or type(number) is not int or number <= 0:
            raise ValueError("Outcome/nomor attempt tidak valid.")
        previous = attempts.get(number)
        if previous and previous["status"] in {"failed", "succeeded"}:
            return previous, False
        if attempts and at < max(a["updated_at"] for a in attempts.values()):
            raise ValueError("Attempt tidak boleh mendahului hasil attempt sebelumnya.")
        if previous and at < previous["updated_at"]:
            raise ValueError("Waktu attempt mundur.")
        if previous and previous["status"] == "unknown" and not reconcile:
            raise ValueError("Hasil ambigu wajib direkonsiliasi.")
        if not previous and (reconcile or number != len(attempts)+1
                             or any(a["status"] in {"pending", "unknown", "succeeded"} for a in attempts.values())):
            raise ValueError("Attempt aktif/sukses harus diselesaikan sebelum attempt baru.")
        row = dict(previous or dict(id=identity, started_at=at))
        row.update(status=outcome, updated_at=at,
                   finished_at=at if outcome in {"failed", "succeeded"} else None)
        changed = row != previous
        attempts[number] = row
        return row, changed

    @locked
    def payment(self, order, outcome, attempt=1, at=None, _reconcile=False):
        o = self._orders[order]
        if o["checked_out_at"] is None:
            raise ValueError("Checkout belum dibuat.")
        earliest = max([o["checked_out_at"]] + [a["updated_at"] for a in o["payments"].values()])
        at = self._time(at, earliest)
        if o["closed_at"] is not None:
            previous = o["payments"].get(attempt)
            if previous and previous["status"] in {"failed", "succeeded"}:
                return copy.deepcopy(previous)
            raise ValueError("Pembayaran order sudah ditutup.")
        if attempt not in o["payments"] and o["deadline"] is not None and at >= o["deadline"]:
            raise ValueError("Batas membuat attempt pembayaran sudah berakhir.")
        a, changed = self._attempt(o["payments"], self.id(f"payment:{order}:{attempt}"), outcome, attempt, at, _reconcile)
        if changed:
            self._set("percobaan_pembayaran", a["id"], id_pesanan=order, nomor_percobaan=attempt,
                      id_metode_pembayaran=self.id("method"), jumlah_pembayaran=o["total"],
                      status_pembayaran=a["status"], waktu_dibuat=a["started_at"], waktu_diperbarui=at,
                      waktu_hasil_diketahui=a["finished_at"], referensi_penyedia="sim-b-"+a["id"],
                      kunci_idempotensi=a["id"], kode_alasan_gagal="insufficient_balance" if a["status"]=="failed" else None)
            if a["status"] == "succeeded" and o["claim_id"]:
                o["usage_status"] = "consumed"
                self._set("penggunaan_promo", self.id("usage:"+order), status_penggunaan="consumed",
                          waktu_dikonsumsi=at, waktu_diperbarui=at)
        return copy.deepcopy(a)

    def reconcile(self, order, outcome, attempt=1, at=None):
        return self.payment(order, outcome, attempt, at, _reconcile=True)

    @locked
    def close(self, order, at=None):
        o = self._orders[order]
        at = self._time(at, o["created_at"])
        if o["deadline"] is None or at < o["deadline"]:
            return False
        if any(a["status"] != "failed" for a in o["payments"].values()):
            return False
        if any(at < a["updated_at"] for a in o["payments"].values()):
            raise ValueError("Penutupan tidak boleh mendahului hasil rekonsiliasi.")
        if o["closed_at"] is None:
            o["closed_at"], o["usage_status"] = at, "released"
            self._claims[o["claim_id"]]["active_order"] = None
            self._claims[o["claim_id"]]["available_at"] = at
            self._set("pesanan", order, waktu_pembayaran_ditutup=at)
            self._set("penggunaan_promo", self.id("usage:"+order), status_penggunaan="released",
                      waktu_dilepas=at, waktu_diperbarui=at)
        return True

    @locked
    def create_units(self, order):
        o = self._orders[order]
        successes = [a for a in o["payments"].values() if a["status"] == "succeeded"]
        if not successes:
            raise ValueError("Penerbitan hanya setelah pembayaran berhasil.")
        paid_at = min(a["finished_at"] for a in successes)
        identities = []
        for item in o["items"]:
            if item["kind"] != "voucher":
                continue
            request = self.id("request:"+item["id"])
            self._set("permintaan_pemenuhan", request, id_rincian_pesanan=item["id"],
                      kunci_idempotensi=request, waktu_diminta=paid_at, waktu_dibuat=paid_at)
            for number in range(1, item["quantity"]+1):
                identity = self.id(f"unit:{item['id']}:{number}")
                identities.append(identity)
                if identity not in self._units:
                    self._units[identity] = dict(id=identity, order_id=order, item_id=item["id"], number=number,
                                                code=None, issued_at=None, delivered_at=None,
                                                issues={}, shipments={}, created_at=paid_at)
                    self._set("unit_voucher", identity, id_permintaan_pemenuhan=request, nomor_unit=number,
                              kunci_idempotensi=identity, waktu_dibuat=paid_at)
        return tuple(identities)

    @locked
    def issue(self, unit, outcome, attempt=1, at=None, _reconcile=False):
        u = self._units[unit]
        if type(attempt) is int and attempt > 3:
            raise ValueError("Maksimum tiga attempt penerbitan pada fixture lokal.")
        earliest = max([u["created_at"]] + [a["updated_at"] for a in u["issues"].values()])
        at = self._time(at, earliest)
        a, changed = self._attempt(u["issues"], self.id(f"issue:{unit}:{attempt}"), outcome, attempt, at, _reconcile)
        if changed:
            self._set("percobaan_penerbitan_voucher", a["id"], id_unit_voucher=unit, nomor_percobaan=attempt,
                      status_percobaan=a["status"], waktu_dimulai=a["started_at"], waktu_selesai=a["finished_at"],
                      kode_alasan_gagal="sim_issue_failed" if a["status"]=="failed" else None,
                      referensi_penyedia="sim-b-"+unit, waktu_dibuat=a["started_at"], waktu_diperbarui=at)
            if a["status"] == "succeeded" and u["code"] is None:
                u["code"], u["issued_at"] = "DUMMY-"+uuid.UUID(unit).hex.upper(), at
                self._set("kode_voucher", self.id("code:"+unit), id_unit_voucher=unit,
                          kode_voucher=u["code"], waktu_diperoleh=at, waktu_dibuat=at)
        return copy.deepcopy(a)

    def reconcile_issue(self, unit, outcome, attempt=1, at=None):
        return self.issue(unit, outcome, attempt, at, _reconcile=True)

    @locked
    def ship(self, unit, outcome, attempt=1, at=None, _reconcile=False):
        u = self._units[unit]
        if type(attempt) is int and attempt > 3:
            raise ValueError("Maksimum tiga attempt pengiriman pada fixture lokal.")
        if not u["code"]:
            raise ValueError("Kode belum tersedia.")
        earliest = max([u["issued_at"]] + [a["updated_at"] for a in u["shipments"].values()])
        at = self._time(at, earliest)
        a, changed = self._attempt(u["shipments"], self.id(f"ship:{unit}:{attempt}"), outcome, attempt, at, _reconcile)
        if changed:
            self._set("percobaan_pengiriman_voucher", a["id"], id_kode_voucher=self.id("code:"+unit),
                      nomor_percobaan=attempt, status_percobaan=a["status"], waktu_dimulai=a["started_at"],
                      waktu_selesai=a["finished_at"], kode_alasan_gagal="sim_send_failed" if a["status"]=="failed" else None,
                      waktu_dibuat=a["started_at"], waktu_diperbarui=at)
            if a["status"] == "succeeded":
                u["delivered_at"] = at
        return copy.deepcopy(a)

    def reconcile_ship(self, unit, outcome, attempt=1, at=None):
        return self.ship(unit, outcome, attempt, at, _reconcile=True)

    @locked
    def order(self, identity):
        return copy.deepcopy(self._orders[identity])

    @locked
    def unit(self, identity):
        return copy.deepcopy(self._units[identity])

    @locked
    def summary(self):
        return dict(source=self.source, run_id=self.run_id, start_at=self.start_at.isoformat(),
                    orders=len(self._orders), claims=len(self._claims), units=len(self._units),
                    codes_issued=sum(u["code"] is not None for u in self._units.values()),
                    units_delivered=sum(u["delivered_at"] is not None for u in self._units.values()),
                    promo_consumed=sum(o["usage_status"]=="consumed" for o in self._orders.values()),
                    promo_released=sum(o["usage_status"]=="released" for o in self._orders.values()),
                    tables={table: sum(t==table for t,_ in self._rows) for table in sorted({t for t,_ in self._rows})})

    @locked
    def render_sql(self):
        parts = ["-- DRAFT fixture Scope B: review only; no durable restart/concurrency guarantee.\n",
                 "-- Waktu lifecycle sintetis; bukan pengukuran freshness CDC. Jangan rerun pada database berisi fixture.\n",
                 "BEGIN;\n"]
        for operation, table, identity, fields in self._events:
            if operation == "insert":
                parts.append(insert_sql(self.source, table, tuple(fields), [tuple(fields.values())]))
            else:
                parts.append("UPDATE "+table+" SET "+", ".join(k+"="+quote(v,self.source) for k,v in fields.items())
                             +" WHERE id="+quote(identity,self.source)+";\n")
        return "".join(parts)+"COMMIT;\n"

    def namespace_promos(self):
        """Use fresh run-scoped promo keys for a live fixture, preserving offline defaults."""
        old = self.promos
        self._events = [event for event in self._events if event[1] != "program_promo"]
        self._rows = {key: row for key, row in self._rows.items() if key[0] != "program_promo"}
        self.promos = tuple(Promo(p.code + "-" + self.run_id, p.discount, p.minimum,
                                  p.starts_at, p.ends_at) for p in old)
        for p in self.promos:
            self._set("program_promo", self.id("promo:" + p.code), kode_program=p.code,
                      nama_program=promo_display_name(p.code), nominal_potongan=p.discount, minimum_subtotal=p.minimum,
                      waktu_mulai=p.starts_at, waktu_akhir=p.ends_at,
                      waktu_dibuat=self.start_at, waktu_diperbarui=self.start_at)


def build_fixture(source, run_id, start_at, *, live=False):
    sim = Simulator(source, run_id, start_at)
    if live:
        sim.namespace_promos()
    customer = sim.id("customer:fixture")
    order = sim.create_order("voucher", [("sim-voucher-50000", 3)], customer_id=customer)
    sim.checkout(order)
    sim.payment(order, "failed")
    sim.payment(order, "succeeded", attempt=2)
    units = sim.create_units(order)
    for unit in units:
        sim.issue(unit, "succeeded")
    sim.ship(units[0], "succeeded")
    sim.ship(units[1], "failed")
    sim.ship(units[1], "succeeded", attempt=2)
    sim.ship(units[2], "unknown")
    claim = sim.claim(customer, sim.promos[0].code)
    old = sim.create_order("promo-expired", [("sim-topup-b-50", 1)], customer_id=customer)
    sim.checkout(old, claim)
    sim.payment(old, "unknown")
    cutoff = sim.order(old)["deadline"]
    sim.reconcile(old, "failed", at=cutoff)
    sim.close(old, at=cutoff)
    new = sim.create_order("promo-paid", [("sim-topup-b-50", 1)], customer_id=customer)
    sim.checkout(new, claim, at=cutoff)
    sim.payment(new, "succeeded", at=cutoff)
    return sim


def existing_catalog(sim, scope):
    """Resolve stable fixture catalog keys to already-installed OLTP IDs."""
    services = {f"sim-{scope}-{kind}" for kind in ("topup", "voucher")}
    products = {f"{scope}-{p.code}": p for p in sim.products}
    service_sql = "SELECT kode_layanan,id FROM layanan_digital WHERE kode_layanan IN (" + ",".join(
        quote(value, sim.source) for value in sorted(services)) + ")"
    product_sql = ("SELECT p.kode_produk,p.id,p.jenis_produk,l.kode_layanan "
                   "FROM produk_digital p JOIN layanan_digital l ON l.id=p.id_layanan_digital "
                   "WHERE p.kode_produk IN (" + ",".join(
                       quote(value, sim.source) for value in sorted(products)) + ")")
    method_codes = {f"sim-{scope}-qris"}
    if scope == "c":
        method_codes.add("saldo_reseller")
    method_sql = ("SELECT kode_metode_pembayaran,id FROM metode_pembayaran WHERE kode_metode_pembayaran IN (" +
                  ",".join(quote(value, sim.source) for value in sorted(method_codes)) + ")")
    separator = "\t" if sim.source == "mysql" else "|"
    service_rows = [line.split(separator) for line in run_client(sim.source, service_sql + ";").splitlines()]
    product_rows = [line.split(separator) for line in run_client(sim.source, product_sql + ";").splitlines()]
    method_rows = [line.split(separator) for line in run_client(sim.source, method_sql + ";").splitlines()]
    service_ids = {row[0]: row[1] for row in service_rows if len(row) == 2}
    if set(service_ids) != services:
        raise RuntimeError("Katalog layanan B/C tidak lengkap atau ambigu; fixture dibatalkan.")
    product_ids = {}
    for row in product_rows:
        if len(row) != 4:
            raise RuntimeError("Hasil katalog produk tidak valid; fixture dibatalkan.")
        product_code, identity, kind, service_code = row
        expected = products.get(product_code)
        if expected is None or expected.kind != kind or service_code != f"sim-{scope}-{kind}":
            raise RuntimeError("Jenis/layanan produk katalog tidak cocok; fixture dibatalkan.")
        product_ids[sim.id("product:" + expected.code)] = identity
    if set(product_ids) != {sim.id("product:" + p.code) for p in sim.products}:
        raise RuntimeError("Katalog produk B/C tidak lengkap atau ambigu; fixture dibatalkan.")
    method_ids = {row[0]: row[1] for row in method_rows if len(row) == 2}
    if set(method_ids) != method_codes:
        raise RuntimeError("Metode pembayaran fixture tidak lengkap atau ambigu; fixture dibatalkan.")
    remap = dict(product_ids)
    remap[sim.id("method")] = method_ids[f"sim-{scope}-qris"]
    if scope == "c":
        remap[sim.id("balance-method")] = method_ids["saldo_reseller"]
    if scope == "c":
        price_sql = ("SELECT p.kode_produk,p.id,h.harga_jual FROM harga_reseller h "
                     "JOIN produk_digital p ON p.id=h.id_produk_digital WHERE p.kode_produk IN (" + ",".join(
                         quote(f"c-{product.code}", sim.source) for product in sim.products
                         if product.code in sim.prices) + ")")
        price_rows = [line.split(separator) for line in run_client(sim.source, price_sql + ";").splitlines()]
        expected = {f"c-{product}": (remap[sim.id("product:" + product)], price)
                    for product, price in sim.prices.items()}
        skip_prices = set()
        for row in price_rows:
            if len(row) != 3 or row[0] not in expected:
                raise RuntimeError("Harga reseller terpasang tidak valid; fixture dibatalkan.")
            product_id, expected_price = expected[row[0]]
            if row[1] != product_id or Decimal(row[2]) != expected_price:
                raise RuntimeError("Harga reseller berbeda dari fixture; perubahan harga ditolak.")
            skip_prices.add(product_id)
        remap["__skip_price_products__"] = skip_prices
    return remap


def fixture_sql(sim, remap):
    """Build one atomic fixture transaction while reusing catalog rows by business key."""
    ignored = {"layanan_digital", "produk_digital", "metode_pembayaran"}
    events = []
    for operation, table, identity, fields in sim._events:
        if table in ignored:
            continue
        updated = {key: remap.get(value, value) if key in {"id_produk_digital", "id_metode_pembayaran"}
                   else value for key, value in fields.items()}
        if table == "harga_reseller" and updated.get("id_produk_digital") in remap.get("__skip_price_products__", set()):
            continue
        events.append((operation, table, identity, updated))
    original = sim._events
    try:
        sim._events = events
        sql = sim.render_sql()
        sql = re.sub(r"-- DRAFT fixture Scope [BC]: review only; no durable restart/concurrency guarantee\.\n",
                     "-- Local E2E fixture only; one atomic transaction, not a production/concurrency-safe writer.\n", sql, count=1)
        return sql
    finally:
        sim._events = original


def execute_fixture(sim, scope):
    remap = existing_catalog(sim, scope)
    ignored = {"layanan_digital", "produk_digital", "metode_pembayaran"}
    ids_by_table = {}
    skip_prices = remap.get("__skip_price_products__", set())
    for operation, table, identity, fields in sim._events:
        mapped_product = remap.get(fields.get("id_produk_digital"))
        is_existing_price = table == "harga_reseller" and mapped_product in skip_prices
        if operation == "insert" and table not in ignored and not is_existing_price:
            ids_by_table.setdefault(table, set()).add(identity)
    def fixture_is_present():
        checks = []
        for table, identities in sorted(ids_by_table.items()):
            checks.append("SELECT " + quote(table, sim.source) + ", COUNT(*) FROM " + table
                          + " WHERE id IN (" + ",".join(
                              quote(identity, sim.source) for identity in sorted(identities)) + ")")
        separator = "\t" if sim.source == "mysql" else "|"
        rows = [line.split(separator) for line in run_client(
            sim.source, "\nUNION ALL\n".join(checks) + ";").splitlines()]
        if len(rows) != len(checks) or any(len(row) != 2 for row in rows):
            raise RuntimeError("Hasil rekonsiliasi fixture tidak lengkap; hentikan untuk pemeriksaan manual.")
        counts = {table: int(count) for table, count in rows}
        if set(counts) != set(ids_by_table):
            raise RuntimeError("Hasil rekonsiliasi fixture tidak lengkap; hentikan untuk pemeriksaan manual.")
        if any(count not in {0, len(ids_by_table[table])} for table, count in counts.items()):
            raise RuntimeError("Fixture memiliki row parsial; hentikan dan rekonsiliasi manual sebelum melanjutkan.")
        present = any(counts.values())
        if present and not all(counts[table] == len(identities) for table, identities in ids_by_table.items()):
            raise RuntimeError("Fixture hanya tersimpan sebagian; hentikan dan rekonsiliasi manual sebelum melanjutkan.")
        return present

    if fixture_is_present():
        return dict(sim.summary(), executed=False, already_present=True)
    try:
        run_client(sim.source, fixture_sql(sim, remap))
    except RuntimeError as write_error:
        # A competing process or lost commit acknowledgement may have completed the same run.
        # Unique constraints keep a conflicting transaction from creating a second fixture.
        try:
            if fixture_is_present():
                return dict(sim.summary(), executed=False, already_present=True)
        except RuntimeError as reconcile_error:
            raise RuntimeError(f"Penulisan fixture gagal dan rekonsiliasi menemukan masalah: {reconcile_error}") from write_error
        raise
    return dict(sim.summary(), executed=True, already_present=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("mysql", "postgres", "both"), required=True)
    parser.add_argument("--run-id", default=None, help="ID batch stabil. Jika tidak diisi, otomatis dibuat dari waktu sekarang.")
    parser.add_argument("--start-at", default="now", help="ISO instant dengan offset, atau 'now' untuk waktu sekarang.")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--dry-run", action="store_true", help="Ringkasan offline tanpa kode/kontak/database.")
    output.add_argument("--sql", action="store_true", help="Cetak SQL DRAFT; tidak mengeksekusinya.")
    output.add_argument("--execute", action="store_true", help="Jalankan satu fixture sintetis atomik per sumber pada OLTP lokal (perilaku default jika tanpa --dry-run/--sql).")
    args = parser.parse_args(argv)
    if not args.run_id:
        args.run_id = f"auto-b-{datetime.now().strftime('%Y%m%d%H%M%S')}"[:64]
    is_execute = not (args.dry_run or args.sql)
    try:
        if args.start_at.strip().lower() == "now":
            start = instant(datetime.now().astimezone())
        else:
            start = instant(datetime.fromisoformat(args.start_at))
        sims = [build_fixture(source, args.run_id, start, live=is_execute) for source in
                (("mysql", "postgres") if args.source == "both" else (args.source,))]
    except (ValueError, InvalidOperation) as exc:
        parser.error(str(exc))
    if is_execute:
        print(json.dumps([execute_fixture(sim, "b") for sim in sims], sort_keys=True))
    elif args.sql:
        print("\n".join("-- SOURCE: " + s.source + "\n" + s.render_sql() for s in sims))
    else:
        print(json.dumps([s.summary() for s in sims], sort_keys=True))


if __name__ == "__main__":
    main()
