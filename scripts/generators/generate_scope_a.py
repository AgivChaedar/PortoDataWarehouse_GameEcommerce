"""Generate bounded or continuous synthetic Scope A transactions locally."""

from __future__ import annotations

import argparse
import math
import os
import re
import signal
import subprocess
import sys
import uuid
from threading import Event
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal


ZONES = ("Asia/Jakarta", "Asia/Makassar", "Asia/Jayapura")
SOURCES = ("mysql", "postgres")
SCENARIOS = ("happy_path", "payment_retry", "fulfillment_retry", "fulfillment_failed")
NAMESPACE = uuid.UUID("7c3a89f0-9974-4d92-8c1c-e6e38e3246f3")
CHILD_PROCESS_OPTIONS = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}


@dataclass(frozen=True)
class Product:
    code: str
    service_code: str
    name: str
    denomination: str
    price: Decimal
    cost: Decimal
    target_kind: str


PRODUCTS = (
    Product("sim-topup-a-100", "sim-game-a", "Top-up Simulasi A 100 Unit", "100 unit", Decimal("10000"), Decimal("8000"), "player_server"),
    Product("sim-topup-b-50", "sim-game-b", "Top-up Simulasi B 50 Unit", "50 unit", Decimal("15000"), Decimal("12000"), "riot_tag"),
)

SERVICES = (
    ("sim-game-a", "Game Simulasi A"),
    ("sim-game-b", "Game Simulasi B"),
)

PAYMENT_METHODS = (
    ("qris", "QRIS Simulasi"),
    ("e_wallet", "E-Wallet Simulasi"),
    ("bank_transfer", "Transfer Bank Simulasi"),
)

CUSTOMER_COLUMNS = ("id", "kode_pelanggan", "nama_pengguna", "nama_tampilan", "alamat_email", "waktu_dibuat", "waktu_diperbarui")
# Synthetic name components, not a fixed roster of customer identities.
GIVEN_NAMES = tuple("Aditya Bagus Cahya Dimas Eka Farhan Gilang Hadi Indra Joko Kevin Lukman Maya Nadia Putri Ratna Rina Sari Tiara Vina Wulan Yuni Zahra Anisa".split())
FAMILY_NAMES = tuple("Pratama Saputra Wijaya Permana Kurniawan Setiawan Hidayat Nugraha Ramadhan Firmansyah Kusuma Maulana Purnama Wibowo Santoso Gunawan Utama Lesmana Mahendra Anggraini Lestari Pertiwi Maharani Safitri".split())


def stable_id(source: str, run_id: str, entity: str) -> str:
    return str(uuid.uuid5(NAMESPACE, f"scope-a:{source}:{run_id}:{entity}"))


def customer_profile(source: str, run_id: str, index: int, now: datetime, username_attempt: int = 0) -> tuple[object, ...] | None:
    """First purchase creates an identity; the third order reuses the first."""
    if index % len(SCENARIOS) == 1:
        return None
    first_index = index - 2 if index % len(SCENARIOS) == 2 else index
    identity = stable_id(source, run_id, f"customer:{first_index + 1}")
    seed = uuid.UUID(identity).int
    name = GIVEN_NAMES[seed % len(GIVEN_NAMES)] + " " + FAMILY_NAMES[(seed // len(GIVEN_NAMES)) % len(FAMILY_NAMES)]
    suffix = (seed // (len(GIVEN_NAMES) * len(FAMILY_NAMES)) + username_attempt) % 1_000_000
    handle = name.lower().replace(" ", "_") + f"_{suffix:06d}"
    return (identity, "sim-customer-" + identity, handle,
            name, handle + "@example.invalid", now, now)


def resolve_customer_profile(source: str, run_id: str, index: int, now: datetime, existing_customer_id: str | None = None) -> tuple[object, ...]:
    """Resolve short account handles against both unique fields; preserve customer identity."""
    for attempt in range(1000):
        profile = customer_profile(source, run_id, index, now, attempt)
        if profile is None:
            raise ValueError("Pembeli tanpa akun tidak memiliki profil pelanggan.")
        occupied = run_client(source, "SELECT id FROM pelanggan WHERE id <> " + quote(existing_customer_id or profile[0])
                              + " AND (nama_pengguna = " + quote(profile[2]) + " OR alamat_email = " + quote(profile[4]) + ");")
        if not occupied:
            return profile
    raise RuntimeError("Tidak ditemukan username dan email unik setelah 1000 kandidat; transaksi belum ditulis.")


def purchase_kind(index: int) -> str:
    return ("first_purchase", "guest", "repeat_purchase", "first_purchase")[index % len(SCENARIOS)]


def quote(value: object, source: str | None = None) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, datetime):
        if source == "mysql":
            value = value.astimezone(timezone.utc).replace(tzinfo=None).isoformat(sep=" ", timespec="microseconds")
        else:
            value = value.astimezone(timezone.utc).isoformat(timespec="microseconds")
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, bool):
        if source == "postgres":
            return "TRUE" if value else "FALSE"
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def sql_time(value: datetime, source: str) -> str:
    if source == "mysql":
        return quote(value.astimezone(timezone.utc).replace(tzinfo=None).isoformat(sep=" ", timespec="microseconds"))
    return quote(value.astimezone(timezone.utc).isoformat(timespec="microseconds")) + "::timestamptz"


def insert_sql(source: str, table: str, columns: tuple[str, ...], rows: list[tuple[object, ...]]) -> str:
    if not rows:
        return ""
    values = ",\n".join("(" + ", ".join(quote(value, source) for value in row) + ")" for row in rows)
    return f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n{values};\n"


def item_scenarios(index: int) -> tuple[str, list[str], str]:
    scenario = SCENARIOS[index % len(SCENARIOS)]
    if scenario == "happy_path":
        return scenario, [PRODUCTS[0].code, PRODUCTS[1].code], "qris"
    if scenario == "payment_retry":
        return scenario, [PRODUCTS[0].code], "e_wallet"
    if scenario == "fulfillment_retry":
        return scenario, [PRODUCTS[1].code], "bank_transfer"
    return scenario, [PRODUCTS[0].code], "qris"


def scenario_counts(order_count: int) -> dict[str, int]:
    counts = {name: 0 for name in SCENARIOS}
    for index in range(order_count):
        counts[SCENARIOS[index % len(SCENARIOS)]] += 1
    return counts


def expected_shape(order_count: int) -> dict[str, int]:
    counts = scenario_counts(order_count)
    item_count = order_count + counts["happy_path"]
    payment_count = order_count + counts["payment_retry"]
    fulfillment_attempt_count = item_count + counts["fulfillment_retry"]
    return {
        "pesanan": order_count,
        "rincian_pesanan": item_count,
        "percobaan_pembayaran": payment_count,
        "permintaan_pemenuhan": item_count,
        "percobaan_pemenuhan": fulfillment_attempt_count,
        "tujuan_pemenuhan": item_count,
        "detail_tujuan_isi_ulang": item_count,
    }


def catalog_rows(source: str, now: datetime) -> dict[str, tuple[tuple[str, ...], list[tuple[object, ...]], str]]:
    service_ids = {code: stable_id(source, "catalog", f"service:{code}") for code, _ in SERVICES}
    product_ids = {product.code: stable_id(source, "catalog", f"product:{product.code}") for product in PRODUCTS}
    method_ids = {code: stable_id(source, "catalog", f"method:{code}") for code, _ in PAYMENT_METHODS}
    created = lambda: now
    return {
        "layanan_digital": (
            ("id", "kode_layanan", "nama_tampilan", "status_aktif", "waktu_dibuat", "waktu_diperbarui"),
            [(service_ids[code], code, name, True, created(), created()) for code, name in SERVICES],
            "kode_layanan",
        ),
        "produk_digital": (
            ("id", "id_layanan_digital", "kode_produk", "jenis_produk", "nama_tampilan", "harga_jual_saat_ini", "status_aktif", "waktu_dibuat", "waktu_diperbarui"),
            [(product_ids[p.code], service_ids[p.service_code], p.code, "topup", p.name, p.price, True, created(), created()) for p in PRODUCTS],
            "kode_produk",
        ),
        "detail_produk_isi_ulang": (
            ("id", "id_produk_digital", "nilai_denominasi", "waktu_dibuat", "waktu_diperbarui"),
            [(stable_id(source, "catalog", f"topup:{p.code}"), product_ids[p.code], p.denomination, created(), created()) for p in PRODUCTS],
            "id_produk_digital",
        ),
        "metode_pembayaran": (
            ("id", "kode_metode_pembayaran", "nama_tampilan", "waktu_dibuat", "waktu_diperbarui"),
            [(method_ids[code], code, name, created(), created()) for code, name in PAYMENT_METHODS],
            "kode_metode_pembayaran",
        ),
    }


def catalog_seed_sql(source: str, now: datetime, existing: dict[str, set[str]]) -> str:
    parts = ["BEGIN;\n"]
    for table, (columns, rows, key_column) in catalog_rows(source, now).items():
        missing = [row for row in rows if str(row[columns.index(key_column)]) not in existing.get(table, set())]
        parts.append(insert_sql(source, table, columns, missing))
    parts.append("COMMIT;\n")
    return "".join(parts)


def order_sql(source: str, run_id: str, index: int, now: datetime, event_step: float, existing_customer_id: str | None = None, signup_profile: tuple[object, ...] | None = None) -> tuple[str, str, dict[str, int]]:
    scenario, product_codes, payment_code = item_scenarios(index)
    order_code = f"sim-{source}-{run_id}-{index + 1:04d}"
    order_id = stable_id(source, run_id, f"order:{index + 1}")
    zone = ZONES[index % len(ZONES)]
    product_by_code = {product.code: product for product in PRODUCTS}
    product_ids = {p.code: stable_id(source, "catalog", f"product:{p.code}") for p in PRODUCTS}
    method_id = stable_id(source, "catalog", f"method:{payment_code}")
    profile = signup_profile or customer_profile(source, run_id, index, now)
    customer_id = existing_customer_id or (profile[0] if profile else None)
    signup = insert_sql(source, "pelanggan", CUSTOMER_COLUMNS, [profile]) if profile and purchase_kind(index) == "first_purchase" else ""
    step = timedelta(seconds=event_step)

    lines = []
    total = Decimal("0")
    for line_no, product_code in enumerate(product_codes, 1):
        product = product_by_code[product_code]
        line_id = stable_id(source, run_id, f"order:{index + 1}:line:{line_no}")
        lines.append((line_id, product, line_no))
        total += product.price

    order = insert_sql(source, "pesanan", ("id", "kode_pesanan", "id_pelanggan", "waktu_dibuat", "zona_asal", "kode_mata_uang", "total_tagihan", "email_kontak_saat_pesan", "subtotal", "total_potongan"), [
        (order_id, order_code, customer_id, now, zone, "IDR", total, None, total, 0)
    ])
    detail_rows = [
        (line_id, order_id, product_ids[product.code], product.name, product.denomination, product.price, product.cost, 1, now + step, "topup")
        for line_id, product, _ in lines
    ]
    detail = insert_sql(source, "rincian_pesanan", ("id", "id_pesanan", "id_produk_digital", "nama_produk_saat_pesan", "denominasi_saat_pesan", "harga_jual_satuan_saat_pesan", "biaya_satuan_saat_pesan", "jumlah", "waktu_dibuat", "jenis_produk_saat_pesan"), detail_rows)

    statements = ["BEGIN;\n", signup, order, detail]
    attempt_count = 0
    payment_outcomes = ["failed", "succeeded"] if scenario == "payment_retry" else ["succeeded"]
    payment_rows = []
    payment_ids = []
    for attempt_no, outcome in enumerate(payment_outcomes, 1):
        payment_id = stable_id(source, run_id, f"order:{index + 1}:payment:{attempt_no}")
        payment_ids.append(payment_id)
        created_at = now + step * (attempt_no + 1)
        result_at = created_at + step
        payment_rows.append((payment_id, order_id, attempt_no, method_id, total, "pending", None, created_at, None, None, stable_id(source, run_id, f"payment-key:{index + 1}:{attempt_no}"), created_at))
        payment_table = insert_sql(source, "percobaan_pembayaran", ("id", "id_pesanan", "nomor_percobaan", "id_metode_pembayaran", "jumlah_pembayaran", "status_pembayaran", "kode_alasan_gagal", "waktu_dibuat", "waktu_hasil_diketahui", "referensi_penyedia", "kunci_idempotensi", "waktu_diperbarui"), [payment_rows[-1]])
        statements.append(payment_table)
        reason = "simulated_payment_declined" if outcome == "failed" else None
        reference = f"sim-pay-{run_id}-{index + 1:04d}-{attempt_no}"
        statements.append(
            f"UPDATE percobaan_pembayaran SET status_pembayaran={quote(outcome)}, kode_alasan_gagal={quote(reason)}, "
            f"waktu_hasil_diketahui={sql_time(result_at, source)}, referensi_penyedia={quote(reference)}, "
            f"waktu_diperbarui={sql_time(result_at, source)} WHERE id={quote(payment_id)};\n"
        )
        attempt_count += 1

    fulfill_rows = []
    target_rows = []
    target_detail_rows = []
    fulfillment_attempts = []
    fulfillment_count = 0
    for line_index, (line_id, product, _) in enumerate(lines, 1):
        request_id = stable_id(source, run_id, f"order:{index + 1}:request:{line_index}")
        request_time = now + step * 5
        fulfill_rows.append((request_id, line_id, stable_id(source, run_id, f"fulfillment-key:{index + 1}:{line_index}"), request_time, request_time))
        target_id = stable_id(source, run_id, f"order:{index + 1}:target:{line_index}")
        target_rows.append((target_id, line_id, "game_account", request_time))
        if product.target_kind == "player_server":
            target_detail_rows.append((stable_id(source, run_id, f"order:{index + 1}:target-detail:{line_index}"), target_id, f"player-{run_id}-{index + 1:04d}-{line_index}", "server-simulasi-1", None, None, request_time))
        else:
            target_detail_rows.append((stable_id(source, run_id, f"order:{index + 1}:target-detail:{line_index}"), target_id, None, None, f"player{index + 1:04d}", f"SIM{line_index}", request_time))

        attempt_outcomes = ["failed", "succeeded"] if scenario == "fulfillment_retry" and line_index == 1 else ["failed"] if scenario == "fulfillment_failed" else ["succeeded"]
        for attempt_no, outcome in enumerate(attempt_outcomes, 1):
            attempt_id = stable_id(source, run_id, f"order:{index + 1}:fulfillment:{line_index}:{attempt_no}")
            started_at = request_time + step * attempt_no
            finished_at = started_at + step
            reason = "simulated_fulfillment_timeout" if outcome == "failed" else None
            fulfillment_attempts.append((attempt_id, request_id, attempt_no, "pending", started_at, None, None, started_at, started_at, outcome, reason, finished_at))
            fulfillment_count += 1

    statements.append(insert_sql(source, "permintaan_pemenuhan", ("id", "id_rincian_pesanan", "kunci_idempotensi", "waktu_diminta", "waktu_dibuat"), fulfill_rows))
    statements.append(insert_sql(source, "tujuan_pemenuhan", ("id", "id_rincian_pesanan", "jenis_tujuan", "waktu_dibuat"), target_rows))
    statements.append(insert_sql(source, "detail_tujuan_isi_ulang", ("id", "id_tujuan_pemenuhan", "id_pemain_game", "id_server_game", "id_riot", "tag_riot", "waktu_dibuat"), target_detail_rows))
    for attempt in fulfillment_attempts:
        (attempt_id, request_id, attempt_no, _, started_at, _, _, created_at, updated_at, outcome, reason, finished_at) = attempt
        statements.append(insert_sql(source, "percobaan_pemenuhan", ("id", "id_permintaan_pemenuhan", "nomor_percobaan", "status_percobaan", "waktu_dimulai", "waktu_selesai", "kode_alasan_gagal", "waktu_dibuat", "waktu_diperbarui"), [
            (attempt_id, request_id, attempt_no, "pending", started_at, None, None, created_at, updated_at)
        ]))
        statements.append(
            f"UPDATE percobaan_pemenuhan SET status_percobaan={quote(outcome)}, waktu_selesai={sql_time(finished_at, source)}, "
            f"kode_alasan_gagal={quote(reason)}, waktu_diperbarui={sql_time(finished_at, source)} WHERE id={quote(attempt_id)};\n"
        )
    statements.append("COMMIT;\n")

    counts = {
        "pesanan": 1,
        "rincian_pesanan": len(lines),
        "percobaan_pembayaran": attempt_count,
        "permintaan_pemenuhan": len(fulfill_rows),
        "percobaan_pemenuhan": fulfillment_count,
        "tujuan_pemenuhan": len(target_rows),
        "detail_tujuan_isi_ulang": len(target_detail_rows),
    }
    return order_code, "".join(statements), counts


def run_client(source: str, sql: str) -> str:
    # ponytail: local-only execution reuses each database image's native CLI to avoid DB-driver dependencies; replace with a least-privilege application identity before any non-local deployment.
    if source == "postgres":
        command = ["docker", "compose", "--profile", "oltp-postgres", "exec", "-T", "-u", "postgres", "postgres-oltp", "psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1", "-d", "oltp_topup_game"]
    else:
        mysql_shell = 'export MYSQL_PWD="$(cat /run/secrets/mysql_root_password)"; exec mysql --user=root --database=oltp_topup_game --batch --skip-column-names'
        command = ["docker", "compose", "--profile", "oltp-mysql", "exec", "-T", "mysql-oltp", "sh", "-c", mysql_shell]
    # Keep Ctrl+C on the supervisor: finish the current atomic order before stopping.
    result = subprocess.run(command, input=sql, text=True, capture_output=True, check=False, **CHILD_PROCESS_OPTIONS)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"{source} command gagal ({result.returncode}): {detail}")
    return result.stdout.strip()


def require_running(source: str) -> None:
    profile = "oltp-postgres" if source == "postgres" else "oltp-mysql"
    service = "postgres-oltp" if source == "postgres" else "mysql-oltp"
    result = subprocess.run(["docker", "compose", "--profile", profile, "ps", "--status", "running", "-q", service], text=True, capture_output=True, check=False)
    if result.returncode or not result.stdout.strip():
        raise RuntimeError(f"Service {service} belum berjalan. Jalankan profile {profile} sesuai docker/README.md.")


def existing_codes(source: str, table: str, key_column: str, codes: list[str]) -> set[str]:
    if not codes:
        return set()
    if table == "pesanan":
        prefix = re.sub(r"-\d+$", "", codes[0])
        output = run_client(source, f"SELECT {key_column} FROM {table} WHERE {key_column} LIKE {quote(prefix + '-%')};\n")
    else:
        condition = " OR ".join(f"{key_column}={quote(code)}" for code in codes)
        output = run_client(source, f"SELECT {key_column} FROM {table} WHERE {condition};\n")
    return {line.strip() for line in output.splitlines() if line.strip()}


def validate_run_id(value: str) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,23}", value):
        raise argparse.ArgumentTypeError("run-id harus 1–24 karakter: huruf kecil, angka, dan tanda hubung.")
    return value


def nonnegative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("nilai harus berupa angka.") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("nilai harus terbatas dan tidak boleh negatif.")
    return parsed


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("jumlah harus berupa bilangan bulat.") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("jumlah minimal 1.")
    return parsed


def set_analytics_enabled(enabled: bool) -> None:
    action = "unpause" if enabled else "pause"
    command = ["docker", "compose", "--profile", "airflow", "exec", "-T", "airflow-scheduler",
               "airflow", "dags", action, "dwh_analytics_refresh"]
    result = subprocess.run(command, text=True, capture_output=True, check=False, **CHILD_PROCESS_OPTIONS)
    if result.returncode:
        raise RuntimeError(f"Jadwal analytics gagal {action}; periksa service Airflow: {result.stderr.strip() or result.stdout.strip()}")
    print(f"analytics_schedule={'enabled' if enabled else 'paused'}", flush=True)


def trigger_analytics_refresh() -> None:
    """Trigger Airflow DAG dwh_analytics_refresh upon event arrival (Event-Driven)."""
    command = ["docker", "compose", "--profile", "airflow", "exec", "-T", "airflow-scheduler",
               "airflow", "dags", "trigger", "dwh_analytics_refresh"]
    result = subprocess.run(command, text=True, capture_output=True, check=False, **CHILD_PROCESS_OPTIONS)
    if result.returncode:
        raise RuntimeError(f"Gagal memicu Airflow DAG: {result.stderr.strip() or result.stdout.strip()}")
    print("Event-driven trigger: Airflow DAG dwh_analytics_refresh berhasil dipicu.", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Buat transaksi sintetis Scope A dalam batch atau secara kontinu.")
    parser.add_argument("--source", required=True, choices=("mysql", "postgres", "both"), help="Sumber OLTP tujuan. 'both' membuat stream independen.")
    parser.add_argument("--run-id", default=None, help="ID batch stabil (1–24 karakter). Jika tidak diisi, otomatis dibuat dari waktu sekarang.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--orders", type=positive_int, help="Jumlah order per sumber untuk batch terbatas.")
    mode.add_argument("--continuous", action="store_true", help="Terus membuat order hingga Ctrl+C; jalankan ulang ID yang sama untuk melanjutkan.")
    parser.add_argument("--interval-seconds", type=nonnegative_float, default=60, help="Jeda antarorder per sumber; default 60 detik. Gunakan interval lebih lambat bila diperlukan.")
    parser.add_argument("--event-step-seconds", default=1, type=nonnegative_float, help="Durasi sintetis antar perubahan lifecycle; default 1 detik.")
    parser.add_argument("--dry-run", action="store_true", help="Validasi bentuk batch tanpa menyentuh database.")
    parser.add_argument("--refresh-analytics", action="store_true", help="Saat kontinu: hidupkan jadwal Airflow yang ada, lalu pause saat generator berhenti. Service Airflow harus siap.")
    args = parser.parse_args()
    if not args.run_id:
        args.run_id = f"auto-a-{datetime.now().strftime('%Y%m%d%H%M%S')}"[:24]
    else:
        args.run_id = validate_run_id(args.run_id)
    if args.continuous and args.interval_seconds <= 0:
        parser.error("mode kontinu memerlukan interval lebih besar dari 0; default simulasi 60 detik.")
    if args.refresh_analytics and not args.continuous:
        parser.error("--refresh-analytics hanya digunakan bersama --continuous.")
    return args


def run_orders(args: argparse.Namespace, targets: tuple[str, ...], stop: Event) -> None:
    """Advance both sources together; a resumed ID fills partial commits first."""
    # ponytail: resume scans this run's order codes once; use a persistent checkpoint if demo history outgrows memory.
    existing = {source: existing_codes(source, "pesanan", "kode_pesanan", [f"sim-{source}-{args.run_id}-0001"]) for source in targets}
    totals = {source: 0 for source in targets}
    skipped = {source: 0 for source in targets}
    index = 0
    while not stop.is_set() and (args.continuous or index < args.orders):
        inserted = False
        for source in targets:
            if stop.is_set():
                break
            code = f"sim-{source}-{args.run_id}-{index + 1:04d}"
            if code in existing[source]:
                skipped[source] += 1
                continue
            customer_id = None
            if purchase_kind(index) == "repeat_purchase":
                first_code = f"sim-{source}-{args.run_id}-{index - 1:04d}"
                customer_id = run_client(source, f"SELECT id_pelanggan FROM pesanan WHERE kode_pesanan={quote(first_code)};")
                if not customer_id:
                    raise RuntimeError(f"Pembelian pertama {first_code} belum memiliki pelanggan; hentikan sebelum membuat pembelian ulang.")
                uuid.UUID(customer_id)
            now = datetime.now(timezone.utc)
            signup_profile = resolve_customer_profile(source, args.run_id, index, now) if purchase_kind(index) == "first_purchase" else None
            if stop.is_set():
                break
            _, sql, counts = order_sql(source, args.run_id, index, now, args.event_step_seconds, customer_id, signup_profile)
            run_client(source, sql)
            totals[source] += 1
            inserted = True
            print(f"source={source} run_id={args.run_id} order={index + 1} purchase={purchase_kind(index)} committed=1 inserted_rows={counts}", flush=True)
        index += 1
        if inserted and (args.continuous or index < args.orders):
            stop.wait(args.interval_seconds)
    for source in targets:
        print(f"source={source} run_id={args.run_id} inserted_orders={totals[source]} skipped_existing={skipped[source]}", flush=True)


def main() -> int:
    args = parse_args()
    targets = SOURCES if args.source == "both" else (args.source,)
    preview_orders = len(SCENARIOS) if args.continuous else args.orders
    if args.dry_run:
        for source in targets:
            sample_count = min(preview_orders, len(SCENARIOS))
            generated = [order_sql(source, args.run_id, index, datetime.now(timezone.utc), args.event_step_seconds) for index in range(sample_count)]
            if any(not sql.startswith("BEGIN;") or not sql.rstrip().endswith("COMMIT;") for _, sql, _ in generated):
                raise RuntimeError("Rencana transaksi tidak tertutup dalam satu transaksi database.")
            if sample_count == len(SCENARIOS):
                generated_shape = {name: sum(counts[name] for _, _, counts in generated) for name in expected_shape(sample_count)}
                if generated_shape != expected_shape(sample_count):
                    raise RuntimeError(f"Rekonsiliasi bentuk batch gagal: {generated_shape}")
        print(f"mode=dry-run source={args.source} run_id={args.run_id} continuous={args.continuous} preview_orders_per_source={preview_orders}")
        print(f"interval_seconds={args.interval_seconds} event_step_seconds={args.event_step_seconds}")
        print(f"scenario_counts={scenario_counts(preview_orders)}")
        print(f"purchase_cycle={[purchase_kind(index) for index in range(len(SCENARIOS))]}")
        print(f"expected_new_customers_per_source={sum(purchase_kind(index) == 'first_purchase' for index in range(preview_orders))}")
        print(f"expected_rows_per_source={expected_shape(preview_orders)}")
        return 0

    for source in targets:
        require_running(source)

    for source in targets:
        now = datetime.now(timezone.utc)
        catalog = catalog_rows(source, now)
        existing_catalog = {
            table: existing_codes(source, table, key_column, [str(row[columns.index(key_column)]) for row in rows])
            for table, (columns, rows, key_column) in catalog.items()
        }
        run_client(source, catalog_seed_sql(source, now, existing_catalog))

    stop = Event()
    previous = {}
    analytics_started = False
    def request_stop(signum, frame):
        stop.set()
        print("Berhenti diminta; menyelesaikan operasi database yang sedang berjalan.", flush=True)
    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, request_stop)
        if args.refresh_analytics:
            set_analytics_enabled(True)
            analytics_started = True
        run_orders(args, targets, stop)
    finally:
        try:
            if analytics_started:
                set_analytics_enabled(False)
        finally:
            for signum, handler in previous.items():
                signal.signal(signum, handler)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
