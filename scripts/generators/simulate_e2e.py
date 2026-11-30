"""Run a continuous E2E simulation across Scope A, B, and C.

Generates synthetic transactions at a configurable interval, optionally
enabling the Airflow DAG so Silver/Gold refresh automatically. Data flows:

  Generator -> OLTP (MySQL/PostgreSQL) -> Debezium CDC -> Kafka -> Bronze (auto)
  Airflow DAG (periodic) -> dbt full-refresh -> Silver -> Gold -> Metabase

Stop with Ctrl+C.
"""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
from datetime import datetime, timezone
from threading import Event
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from generate_scope_a import CHILD_PROCESS_OPTIONS, SOURCES, set_analytics_enabled, trigger_analytics_refresh


def get_bronze_status() -> tuple[str, int]:
    """Query max(waktu_diterima) and count() from ClickHouse bronze.pesanan."""
    pw_path = os.path.join(ROOT, "..", "..", ".secrets", "clickhouse_password")
    if not os.path.exists(pw_path):
        return "", 0
    password = open(pw_path, encoding="utf-8").read().strip()
    url = "http://127.0.0.1:18123/?database=bronze&query=" + urllib.parse.quote(
        "SELECT max(waktu_diterima), count() FROM pesanan WHERE jenis_pesan = 'event'"
    )
    req = urllib.request.Request(url)
    req.add_header("X-ClickHouse-User", "porto_admin")
    req.add_header("X-ClickHouse-Key", password)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            text = resp.read().decode("utf-8").strip()
            parts = text.split("\t")
            return parts[0], int(parts[1]) if len(parts) > 1 else 0
    except Exception:
        return "", 0


def run_generator(script: str, extra_args: list[str]) -> None:
    """Execute one scope generator script and fail loudly on non-zero exit."""
    cmd = [sys.executable, "-B", os.path.join(ROOT, script), *extra_args]
    result = subprocess.run(cmd, check=False, **CHILD_PROCESS_OPTIONS)
    if result.returncode != 0:
        raise RuntimeError(f"{script} gagal dengan exit code {result.returncode}.")


def run_cycle(cycle: int, orders_per_cycle: int, dry_run: bool) -> None:
    """Execute one Scope A/B/C transaction cycle across MySQL and PostgreSQL."""
    now = datetime.now(timezone.utc)
    run_id = f"e2e-{now.strftime('%Y%m%d%H%M%S')}"[:24]
    start_iso = now.isoformat(timespec="seconds")

    print(f"\n{'='*60}", flush=True)
    print(f"Siklus {cycle} | {now.astimezone().strftime('%H:%M:%S %Z')} | run_id={run_id}", flush=True)
    print(f"{'='*60}", flush=True)

    for source in SOURCES:
        steps = (
            ("A", f"{orders_per_cycle} pesanan top-up game", "generate_scope_a.py",
             ["--source", source, "--run-id", run_id, "--orders", str(orders_per_cycle), "--event-step-seconds", "1.0"]),
            ("B", "voucher & promo", "generate_scope_b.py",
             ["--source", source, "--start-at", start_iso]),
            ("C", "deposit & pesanan reseller", "generate_scope_c.py",
             ["--source", source, "--deposit", "200000", "--topup-price", "9000", "--voucher-price", "48000", "--start-at", start_iso]),
        )
        for label, desc, script, script_args in steps:
            print(f"[{label}] {source}: {desc}", flush=True)
            if not dry_run:
                run_generator(script, script_args)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Simulasi E2E kontinu: generate transaksi Scope A/B/C, "
                    "streaming CDC ke Bronze, refresh Silver/Gold via Airflow."
    )
    parser.add_argument("--interval", type=int, default=90, help="Jeda detik antar siklus (default: 90).")
    parser.add_argument("--orders-per-cycle", type=int, default=2, help="Jumlah pesanan Scope A per sumber per siklus (default: 2).")
    parser.add_argument("--cycles", type=int, default=0, help="Jumlah siklus (0 = terus sampai Ctrl+C, default: 0).")
    parser.add_argument("--refresh-analytics", action="store_true", help="Picu refresh Airflow DAG secara event-driven setelah data masuk Bronze.")
    parser.add_argument("--watch-bronze", action="store_true", help="Mode daemon: pantau ClickHouse Bronze dan picu Airflow saat ada data baru.")
    parser.add_argument("--dry-run", action="store_true", help="Tampilkan rencana tanpa menulis ke database.")
    args = parser.parse_args()

    if args.interval < 10 and not args.dry_run:
        parser.error("Interval minimal 10 detik agar CDC sempat memproses.")

    stop = Event()
    previous_handlers: dict[int, object] = {}

    def request_stop(signum, frame):
        stop.set()
        print("\nBerhenti diminta; menyelesaikan siklus terakhir.", flush=True)

    for signum in (signal.SIGINT, signal.SIGTERM):
        previous_handlers[signum] = signal.signal(signum, request_stop)

    analytics_started = False
    cycle = 0
    try:
        if getattr(args, "watch_bronze", False):
            print("Mode Watcher Bronze aktif. Memantau ClickHouse Bronze pesanan untuk data baru...", flush=True)
            last_ts, last_count = get_bronze_status()
            print(f"Baseline Bronze: count={last_count}, max_ts={last_ts}", flush=True)
            while not stop.is_set():
                stop.wait(3)
                if stop.is_set():
                    break
                curr_ts, curr_count = get_bronze_status()
                if curr_count > last_count or (curr_ts and curr_ts != last_ts):
                    diff = curr_count - last_count
                    print(f"\n[EVENT-DRIVEN] Data baru terdeteksi di Bronze (+{diff} baris, max_ts={curr_ts})", flush=True)
                    print("Menunggu buffer flush CDC (3s)...", flush=True)
                    stop.wait(3)
                    trigger_analytics_refresh()
                    last_ts, last_count = get_bronze_status()
            print("Watcher Bronze dihentikan.", flush=True)
            return 0

        print(
            f"mode={'dry-run' if args.dry_run else 'live'} interval={args.interval}s "
            f"orders_per_cycle={args.orders_per_cycle} cycles={'∞' if args.cycles == 0 else args.cycles} "
            f"refresh_analytics={args.refresh_analytics}",
            flush=True,
        )

        while not stop.is_set() and (args.cycles == 0 or cycle < args.cycles):
            cycle += 1
            run_cycle(cycle, args.orders_per_cycle, args.dry_run)
            if args.dry_run:
                print(f"\nDry-run siklus {cycle} selesai.", flush=True)
                break

            print(f"\nSiklus {cycle} selesai. CDC streaming ke Bronze otomatis.", flush=True)
            if args.refresh_analytics and not args.dry_run:
                print("Event-driven: menunggu data CDC masuk ke Bronze (5s)...", flush=True)
                stop.wait(5)
                ts, cnt = get_bronze_status()
                print(f"Bronze terkini: count={cnt}, max_ts={ts}", flush=True)
                trigger_analytics_refresh()

            if not stop.is_set() and (args.cycles == 0 or cycle < args.cycles):
                print(f"Menunggu {args.interval} detik...", flush=True)
                stop.wait(args.interval)
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)

    print(f"\nSimulasi selesai: {cycle} siklus dijalankan.", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
