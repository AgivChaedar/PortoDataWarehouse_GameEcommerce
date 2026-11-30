"""Bounded full-refresh orchestration for Scope A/B/C analytics."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import subprocess
from pathlib import Path

import pendulum
from airflow.sdk import dag, task, get_current_context

LOG = logging.getLogger(__name__)
PROJECT_DIR = Path(os.environ.get("DBT_PROJECT_DIR", "/opt/porto/dbt"))
DBT = Path("/opt/dbt-venv/bin/dbt")
INTERVAL_ENV = (os.environ.get("DWH_ANALYTICS_INTERVAL_SECONDS") or os.environ.get("SCOPE_A_ANALYTICS_INTERVAL_SECONDS", "")).strip()
# Default: None (Event-driven pipeline triggered upon Bronze data arrival).
# Jika diset integer > 0, fallback ke timer interval berkala.
if INTERVAL_ENV and INTERVAL_ENV not in ("0", "none", "event"):
    REFRESH_SCHEDULE = pendulum.duration(seconds=int(INTERVAL_ENV))
else:
    REFRESH_SCHEDULE = None

MODELS = {
    "silver": (
        "pesanan_terkonformasi",
        "rincian_pesanan_terkonformasi",
        "percobaan_pembayaran_terkonformasi",
        "pemenuhan_item_terkonformasi",
        "produk_layanan_terkonformasi",
        "layanan_terkonformasi",
        "metode_pembayaran_terkonformasi",
        "penggunaan_promo_terkonformasi",
        "pengiriman_voucher_terkonformasi",
        "program_promo_terkonformasi",
        "rekening_saldo_terkonformasi",
        "unit_voucher_terkonformasi",
        "mutasi_saldo_terkonformasi",
    ),
    "gold": (
        "pembayaran_harian",
        "pembelian_ulang_kohor_30_hari",
        "pemenuhan_harian",
        "penjualan_harian",
        "penjualan_produk_harian",
        "game_commerce_item_terbayar",
        "game_commerce_percobaan_pembayaran",
        "game_commerce_item_pemenuhan",
        "antrean_pemenuhan_operasional",
        "funnel_tahapan_pesanan",
        "analisis_promo_harian",
        "kandidat_bagian_penjualan",
    ),
}

SINGULAR_TESTS = {
    "silver": ("no_pii_in_silver",),
    "gold": (
        "gold_paid_orders_reconcile_to_silver",
        "game_commerce_item_terbayar_rekonsiliasi",
        "kandidat_bagian_penjualan_rekonsiliasi",
    ),
}

EXPECTED_NODES = {
    "run_silver": len(MODELS["silver"]),
    "test_silver": 51,
    "run_gold": len(MODELS["gold"]),
    "test_gold": 55,
}


def run_dbt_step(action: str, layer: str) -> None:
    """Run one layer stage and audit fresh, complete dbt results."""
    context = get_current_context()
    task_id = context["task"].task_id
    run_hash = hashlib.sha256(context["run_id"].encode("utf-8")).hexdigest()[:16]
    target_dir = Path("/tmp/dbt-target") / run_hash / task_id
    log_dir = Path("/tmp/dbt-logs") / run_hash / task_id
    target_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    results_file = target_dir / "run_results.json"
    results_file.unlink(missing_ok=True)

    env = os.environ.copy()
    env["CLICKHOUSE_PASSWORD"] = Path("/run/secrets/clickhouse_password").read_text(
        encoding="utf-8"
    ).strip()
    env["DBT_LOG_PATH"] = str(log_dir)

    command = [
        str(DBT), action,
        "--project-dir", str(PROJECT_DIR),
        "--profiles-dir", str(PROJECT_DIR),
        "--target", "local",
        "--target-path", str(target_dir),
        "--select", *MODELS[layer],
    ]
    if action == "run":
        command.append("--full-refresh")
    else:
        command.extend(SINGULAR_TESTS[layer])
        command.extend(["--indirect-selection", "cautious"])
    LOG.info("Menjalankan %s; run_id=%s; task_id=%s", " ".join(command), context["run_id"], task_id)
    result = subprocess.run(command, cwd=PROJECT_DIR, env=env, check=False)

    if not results_file.exists():
        raise RuntimeError("dbt selesai tanpa run_results.json baru; hasil task belum dapat diaudit.")
    results = json.loads(results_file.read_text(encoding="utf-8")).get("results", [])
    statuses: dict[str, int] = {}
    for item in results:
        status = item.get("status", "unknown")
        statuses[status] = statuses.get(status, 0) + 1
    LOG.info("dbt run_results task=%s: %s", task_id, statuses)
    expected_status = "success" if action == "run" else "pass"
    expected_nodes = EXPECTED_NODES[f"{action}_{layer}"]
    if result.returncode or len(results) != expected_nodes or any(item.get("status") != expected_status for item in results):
        raise RuntimeError(
            f"dbt {action} {layer} gagal: exit={result.returncode}, "
            f"node={len(results)}/{expected_nodes}, status={statuses}; "
            "periksa log task dan run_results.json sebelum rerun manual."
        )


@dag(
    dag_id="dwh_analytics_refresh",
    description="Full refresh Silver/Gold Scope A/B/C beserta tes dan rekonsiliasi dbt.",
    start_date=pendulum.datetime(2026, 10, 15, tz="Asia/Jakarta"),
    schedule=REFRESH_SCHEDULE,
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    is_paused_upon_creation=False,
    default_args={"owner": "porto-dwh", "retries": 0},
    tags=["dwh", "scope-a", "scope-b", "scope-c", "dbt", "full-refresh"],
)
def dwh_analytics_refresh():
    @task
    def build_silver() -> None:
        run_dbt_step("run", "silver")

    @task
    def test_silver() -> None:
        run_dbt_step("test", "silver")

    @task
    def build_gold() -> None:
        run_dbt_step("run", "gold")

    @task
    def test_gold() -> None:
        run_dbt_step("test", "gold")

    build_silver() >> test_silver() >> build_gold() >> test_gold()


dwh_analytics_refresh()
