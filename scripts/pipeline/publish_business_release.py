"""Validate A/B/C CDC and publish one immutable business fact release.

Run after dbt has built gold.kandidat_bagian_penjualan. Default is read-only.
Source IDs and raw CDC envelopes never leave local subprocess memory or output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from decimal import Decimal
from pathlib import Path

from bronze_source_columns import contract


ROOT = Path(__file__).resolve().parents[2]
FACT = "gold.rilis_bagian_penjualan"
MANIFEST = "gold.manifest_rilis"
ACCOUNT_SOURCE = "silver.rekening_saldo_terkonformasi"
LEDGER_SOURCE = "silver.mutasi_saldo_terkonformasi"
ACCOUNT = "gold.rilis_rekening_saldo"
LEDGER = "gold.rilis_mutasi_saldo"
FUNDS_MANIFEST = "gold.manifest_rilis_dana"
ORDER_SOURCE = "silver.pesanan_terkonformasi"
PAYMENT_SOURCE = "silver.percobaan_pembayaran_terkonformasi"
FULFILLMENT_SOURCE = "silver.pemenuhan_item_terkonformasi"
ORDER_SNAPSHOT = "gold.rilis_pesanan"
PAYMENT_SNAPSHOT = "gold.rilis_percobaan_pembayaran"
FULFILLMENT_SNAPSHOT = "gold.rilis_pemenuhan_item"
COMMERCE_MANIFEST = "gold.manifest_rilis_ecommerce"


def run(command: list[str], sql: str) -> str:
    result = subprocess.run(command, input=sql, text=True, capture_output=True, encoding="utf-8")
    if result.returncode:
        # Neither SQL nor stderr is safe to print: both might contain secret paths or values.
        raise RuntimeError("Local database command failed; inspect service health privately")
    return result.stdout.strip()


def mysql(sql: str) -> str:
    return run([
        "docker", "compose", "exec", "-T", "mysql-oltp", "sh", "-c",
        'export MYSQL_PWD="$(cat /run/secrets/mysql_root_password)"; '
        'exec mysql -uroot -N -B --raw oltp_topup_game',
    ], sql)


def postgres(sql: str) -> str:
    return run([
        "docker", "compose", "exec", "-T", "postgres-oltp", "psql", "-U",
        "postgres", "-d", "oltp_topup_game", "-X", "-A", "-t", "-F", "\t",
        "-v", "ON_ERROR_STOP=1",
    ], sql)


def clickhouse(sql: str) -> str:
    return run([
        "docker", "exec", "porto-dwh-clickhouse-1", "sh", "-c",
        'exec clickhouse-client --user="$CLICKHOUSE_USER" '
        '--password="$(cat /run/secrets/clickhouse_password)" --query "$1"',
        "sh", sql,
    ], "")


def rows(output: str, columns: int) -> list[tuple[str, ...]]:
    result = [tuple(line.split("\t")) for line in output.splitlines() if line]
    if any(len(row) != columns for row in result):
        raise RuntimeError("Unexpected local database result shape")
    return result


def tables() -> tuple[str, ...]:
    names = tuple(sorted(contract()))
    if len(names) != 25:
        raise RuntimeError("Source contract is not the approved 25 tables")
    return names


def source_ids(source: str, names: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    statements = [f"SELECT '{name}' AS table_name, CAST(id AS CHAR(36)) AS id FROM {name}"
                  if source == "mysql" else
                  f"SELECT '{name}' AS table_name, id::text AS id FROM {name}"
                  for name in names]
    query = " UNION ALL ".join(statements) + ";"
    found = {name: [] for name in names}
    for name, identity in rows(mysql(query) if source == "mysql" else postgres(query), 2):
        if name not in found:
            raise RuntimeError("Unexpected source table")
        found[name].append(identity.lower())
    return {name: tuple(sorted(identities)) for name, identities in found.items()}


def bronze_ids(names: tuple[str, ...]) -> dict[str, dict[str, tuple[str, ...]]]:
    statements = []
    for name in names:
        statements.append(f"""SELECT '{name}' AS table_name, sistem_sumber,
            toString(id_sumber) AS id
            FROM (SELECT sistem_sumber, id_sumber,
                argMax(operasi, tuple(partisi, offset_kafka)) AS latest_op
                FROM bronze.{name}
                WHERE jenis_pesan='event' AND id_sumber IS NOT NULL
                GROUP BY sistem_sumber, id_sumber)
            WHERE latest_op != 'd'""")
    result = {source: {name: [] for name in names} for source in ("mysql", "postgresql")}
    for name, source, identity in rows(clickhouse(" UNION ALL ".join(statements) + " FORMAT TSVRaw"), 3):
        if source not in result or name not in result[source]:
            raise RuntimeError("Unexpected Bronze table or source")
        result[source][name].append(identity.lower())
    return {source: {name: tuple(sorted(identities)) for name, identities in by_table.items()}
            for source, by_table in result.items()}


def reconcile_baseline(names: tuple[str, ...]) -> dict[str, dict[str, int]]:
    landed = bronze_ids(names)
    counts = {}
    for source in ("mysql", "postgresql"):
        source_state = source_ids(source, names)
        label = "postgresql" if source == "postgresql" else source
        if source_state != landed[label]:
            raise RuntimeError("Source and Bronze active IDs differ: " + source)
        counts[source] = {name: len(ids) for name, ids in source_state.items()}
    return counts


def watermarks(names: tuple[str, ...]) -> dict[str, tuple[int, int, int, int]]:
    statements = [f"SELECT topik,partisi,min(offset_kafka),max(offset_kafka),"
                  f"count(),uniqExact(offset_kafka) FROM bronze.{name} "
                  f"GROUP BY topik,partisi" for name in names]
    statements.append("SELECT topik,partisi,min(offset_kafka),max(offset_kafka),"
                      "count(),uniqExact(offset_kafka) FROM bronze.transaksi_cdc "
                      "GROUP BY topik,partisi")
    result = {}
    for topic, partition, low, high, count, unique in rows(
            clickhouse(" UNION ALL ".join(statements) + " FORMAT TSVRaw"), 6):
        values = tuple(map(int, (low, high, count, unique)))
        key = f"{topic}:{partition}"
        if key in result or values[2] != values[3]:
            raise RuntimeError("Duplicate captured Kafka offset: " + key)
        # Data topics can have null tombstones, which JSONAsString does not land.
        # END event_count and total_order below cover non-null business events.
        if topic.endswith(".transaction") and values[3] != values[1] - values[0] + 1:
            raise RuntimeError("Missing transaction metadata offset: " + key)
        result[key] = values
    return result


def transaction_counts(names: tuple[str, ...]) -> tuple[dict[tuple[str, str], int], dict[tuple[str, str], int]]:
    seen: dict[tuple[str, str], list[int]] = {}
    # Same transaction can span tables. Count distinct total_order across all tables
    # below, rather than adding per-table distinct counts as a substitute for uniqueness.
    event_queries = [f"SELECT sistem_sumber,"
                     f"JSONExtractString(amplop_json,'payload','transaction','id') AS txid,"
                     f"JSONExtractString(amplop_json,'payload','transaction','total_order') AS event_order "
                     f"FROM bronze.{name} WHERE jenis_pesan='event' AND txid != ''" for name in names]
    for source, txid, event_order in rows(clickhouse(" UNION ALL ".join(event_queries) + " FORMAT TSVRaw"), 3):
        if not txid or not event_order.isdecimal():
            raise RuntimeError("Invalid captured transaction event")
        seen.setdefault((source, normalized_transaction(source, txid)), []).append(int(event_order))
    expected = {}
    query = ("SELECT sistem_sumber,JSONExtractString(amplop_json,'payload','id'),"
             "JSONExtractUInt(amplop_json,'payload','event_count') "
             "FROM bronze.transaksi_cdc WHERE JSONExtractString(amplop_json,'payload','status')='END' "
             "FORMAT TSVRaw")
    for source, txid, count in rows(clickhouse(query), 3):
        key = (source, normalized_transaction(source, txid))
        if not txid:
            raise RuntimeError("Duplicate or invalid transaction END")
        event_count = int(count)
        if key in expected:
            if event_count == 0:
                continue
            if expected[key] == 0:
                expected[key] = event_count
                continue
            raise RuntimeError("Duplicate or invalid transaction END")
        expected[key] = event_count
    if not expected and seen:
        raise RuntimeError("Transaction END metadata absent")
    for key, orders in seen.items():
        if (key not in expected or len(orders) != expected[key]
                or sorted(orders) != list(range(1, expected[key] + 1))):
            raise RuntimeError("Incomplete transaction: " + key[0])
    for key, count in expected.items():
        if len(seen.get(key, [])) != count:
            raise RuntimeError("END event count differs from captured data: " + key[0])
    return {key: len(value) for key, value in seen.items()}, expected


def normalized_transaction(source: str, identity: str) -> str:
    # PostgreSQL event IDs include WAL position after XID; END uses a different
    # position for the same XID. MySQL IDs already match their END marker.
    return identity.split(":", 1)[0] if source == "postgresql" else identity


def paid_source_totals() -> dict[str, tuple[int, Decimal, Decimal]]:
    order_query = """SELECT count(*),coalesce(sum(o.total_tagihan),0) FROM pesanan o
        WHERE EXISTS (SELECT 1 FROM percobaan_pembayaran p
            WHERE p.id_pesanan=o.id AND p.status_pembayaran='succeeded');"""
    cost_query = """SELECT coalesce(sum(i.biaya_satuan_saat_pesan*i.jumlah),0)
        FROM rincian_pesanan i JOIN pesanan o ON o.id=i.id_pesanan
        WHERE EXISTS (SELECT 1 FROM percobaan_pembayaran p
            WHERE p.id_pesanan=o.id AND p.status_pembayaran='succeeded');"""
    result = {}
    for source, client in (("mysql", mysql), ("postgresql", postgres)):
        count, value = rows(client(order_query), 2)[0]
        result[source] = int(count), Decimal(value), Decimal(client(cost_query))
    return result


def candidate_totals() -> dict[str, tuple[int, Decimal, Decimal, int, int, int]]:
    query = """SELECT sistem_sumber,uniqExact(id_pesanan),sum(nilai_setelah_potongan),
        sum(biaya_snapshot),countIf(biaya_snapshot IS NULL),count(),uniqExact(id_bagian)
        FROM gold.kandidat_bagian_penjualan GROUP BY sistem_sumber FORMAT TSVRaw"""
    return {source: (int(orders), Decimal(total), Decimal(cost), int(missing),
                     int(parts), int(unique))
            for source, orders, total, cost, missing, parts, unique in rows(clickhouse(query), 7)}


def validate_candidate() -> dict[str, tuple[int, Decimal, Decimal, int, int, int]]:
    current = candidate_totals()
    source = paid_source_totals()
    for key in ("mysql", "postgresql"):
        fact = current.get(key, (0, Decimal(0), Decimal(0), 0, 0, 0))
        if (fact[0] != source[key][0] or fact[1] != source[key][1]
                or fact[2] != source[key][2] or fact[3] != 0 or fact[4] != fact[5]):
            raise RuntimeError("Candidate orders, nominal, or cost differ from source: " + key)
    # Full order-level test is also run by dbt; repeat it here to block manual bypass.
    discrepancy = clickhouse("""SELECT count() FROM (
        SELECT b.sistem_sumber,b.id_pesanan
        FROM (SELECT sistem_sumber,id_pesanan,sum(potongan) AS diskon,
              sum(nilai_setelah_potongan) AS tagihan FROM gold.kandidat_bagian_penjualan
              GROUP BY sistem_sumber,id_pesanan) b
        INNER JOIN silver.pesanan_terkonformasi o USING (sistem_sumber,id_pesanan)
        WHERE b.diskon != o.total_potongan OR b.tagihan != o.total_tagihan
        ) FORMAT TSVRaw""")
    if discrepancy != "0":
        raise RuntimeError("Candidate order-level amounts do not reconcile")
    return current


def fact_digest(table: str, where: str = "") -> str:
    ordering = {
        "gold.kandidat_bagian_penjualan": "sistem_sumber,id_pesanan,id_bagian",
        FACT: "sistem_sumber,id_pesanan,id_bagian",
        ACCOUNT_SOURCE: "sistem_sumber,id_rekening_saldo",
        ACCOUNT: "sistem_sumber,id_rekening_saldo",
        LEDGER_SOURCE: "sistem_sumber,id_mutasi_saldo",
        LEDGER: "sistem_sumber,id_mutasi_saldo",
        ORDER_SOURCE: "sistem_sumber,id_pesanan",
        ORDER_SNAPSHOT: "sistem_sumber,id_pesanan",
        PAYMENT_SOURCE: "sistem_sumber,id_percobaan_pembayaran",
        PAYMENT_SNAPSHOT: "sistem_sumber,id_percobaan_pembayaran",
        FULFILLMENT_SOURCE: "sistem_sumber,id_permintaan_pemenuhan",
        FULFILLMENT_SNAPSHOT: "sistem_sumber,id_permintaan_pemenuhan",
    }
    if table not in ordering:
        raise ValueError("Unknown fact table")
    database, name = table.split(".")
    columns = [column for (column,) in rows(clickhouse(
        f"SELECT name FROM system.columns WHERE database='{database}' "
        f"AND table='{name}' ORDER BY position FORMAT TSVRaw"), 1)
        if column != "id_rilis"]
    if not columns or any(not column.replace("_", "").isalnum() for column in columns):
        raise RuntimeError("Fact column metadata invalid")
    query = ("SELECT hex(SHA256(toJSONString(tuple(" + ",".join(columns) + ")))) "
             f"FROM {table} {where} ORDER BY {ordering[table]} FORMAT TSVRaw")
    return hashlib.sha256("\n".join(row[0] for row in rows(clickhouse(query), 1)).encode()).hexdigest()


def funds_state(client, source: str) -> tuple[tuple, tuple]:
    if client is clickhouse:
        accounts = rows(client(f"SELECT sistem_sumber,toString(id_rekening_saldo),"
                               f"toString(id_reseller),kode_mata_uang,toString(jumlah_saldo) "
                               f"FROM {ACCOUNT_SOURCE} WHERE sistem_sumber='{source}' FORMAT TSVRaw"), 5)
        ledger = rows(client(f"SELECT sistem_sumber,toString(id_mutasi_saldo),"
                             f"toString(id_rekening_saldo),jenis_mutasi,toString(jumlah_mutasi) "
                             f"FROM {LEDGER_SOURCE} WHERE sistem_sumber='{source}' FORMAT TSVRaw"), 5)
        accounts = tuple(sorted((r[1].lower(), r[2].lower(), r[3], Decimal(r[4])) for r in accounts
                                if r[0] == source))
        ledger = tuple(sorted((r[1].lower(), r[2].lower(), r[3], Decimal(r[4])) for r in ledger
                              if r[0] == source))
    else:
        accounts = tuple(sorted((r[0].lower(), r[1].lower(), r[2], Decimal(r[3])) for r in rows(
            client("SELECT id,id_reseller,kode_mata_uang,jumlah_saldo FROM rekening_saldo"), 4)))
        ledger = tuple(sorted((r[0].lower(), r[1].lower(), r[2], Decimal(r[3])) for r in rows(
            client("SELECT id,id_rekening_saldo,jenis_mutasi,jumlah_mutasi FROM mutasi_saldo"), 4)))
    if len({r[0] for r in accounts}) != len(accounts) or len({r[0] for r in ledger}) != len(ledger):
        raise RuntimeError("Duplicate account or ledger ID: " + source)
    balances = {r[0]: Decimal(0) for r in accounts}
    for _, account_id, kind, amount in ledger:
        if account_id not in balances or kind not in ("deposit", "pembelian", "pengembalian") or amount <= 0:
            raise RuntimeError("Invalid ledger entry or account reference: " + source)
        balances[account_id] += amount * (-1 if kind == "pembelian" else 1)
    if any(balance != balances[account_id] or currency != "IDR"
           for account_id, _, currency, balance in accounts):
        raise RuntimeError("Account balance differs from complete ledger: " + source)
    return accounts, ledger


def validate_funds() -> dict[str, tuple[int, int, Decimal, Decimal, Decimal]]:
    result = {}
    for source, client in (("mysql", mysql), ("postgresql", postgres)):
        account_source, ledger_source = funds_state(client, source)
        account_silver, ledger_silver = funds_state(clickhouse, source)
        if (account_source, ledger_source) != (account_silver, ledger_silver):
            raise RuntimeError("Source and Silver account or ledger IDs/amounts differ: " + source)
        totals = {kind: sum((r[3] for r in ledger_source if r[2] == kind), Decimal(0))
                  for kind in ("deposit", "pembelian", "pengembalian")}
        result[source] = (len(account_source), len(ledger_source), totals["deposit"],
                          totals["pembelian"], totals["pengembalian"])
    return result


def commerce_state() -> dict[str, tuple[int, int, int]]:
    """Capture approved order, payment, and fulfillment populations per source."""
    result = {}
    for source in ("mysql", "postgresql"):
        result[source] = tuple(int(clickhouse(
            f"SELECT count() FROM {table} WHERE sistem_sumber='{source}' FORMAT TSVRaw"))
            for table in (ORDER_SOURCE, PAYMENT_SOURCE, FULFILLMENT_SOURCE))
    return result


def commerce_digests() -> dict[str, str]:
    return {target: fact_digest(source) for source, target in (
        (ORDER_SOURCE, ORDER_SNAPSHOT), (PAYMENT_SOURCE, PAYMENT_SNAPSHOT),
        (FULFILLMENT_SOURCE, FULFILLMENT_SNAPSHOT))}


def release_id(watermark: dict, current: dict, digest: str,
               funds: dict, account_digest: str, ledger_digest: str,
               commerce: dict, commerce_hashes: dict) -> str:
    models = ("dbt/models/gold/kandidat_bagian_penjualan.sql",
              "dbt/models/silver/rekening_saldo_terkonformasi.sql",
              "dbt/models/silver/mutasi_saldo_terkonformasi.sql")
    payload = json.dumps({"watermark": watermark,
                          "current": {key: [str(x) for x in value]
                                      for key, value in current.items()},
                          "funds": {key: [str(x) for x in value] for key, value in funds.items()},
                          "model_sha256": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
                                           for path in models},
                          "fact_sha256": digest,
                          "account_sha256": account_digest,
                          "ledger_sha256": ledger_digest,
                          "commerce": {key: list(value) for key, value in commerce.items()},
                          "commerce_sha256": commerce_hashes},
                         sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


def assert_frozen(names: tuple[str, ...], watermark: dict, baseline: dict,
                  source_totals: dict, digest: str, funds: dict,
                  account_digest: str, ledger_digest: str,
                  commerce: dict, commerce_hashes: dict) -> None:
    if (watermarks(names) != watermark or reconcile_baseline(names) != baseline
            or paid_source_totals() != source_totals
            or fact_digest("gold.kandidat_bagian_penjualan") != digest
            or validate_funds() != funds
            or fact_digest(ACCOUNT_SOURCE) != account_digest
            or fact_digest(LEDGER_SOURCE) != ledger_digest):
        raise RuntimeError("Input changed before publication; leave release unpublished")
    if commerce_state() != commerce or commerce_digests() != commerce_hashes:
        raise RuntimeError("E-commerce KPI inputs changed; leave release unpublished")


def publish(identity: str, watermark: dict, current: dict, digest: str,
            names: tuple[str, ...], baseline: dict, source_totals: dict,
            funds: dict, account_digest: str, ledger_digest: str,
            commerce: dict, commerce_hashes: dict) -> bool:
    if (not re.fullmatch(r"[0-9a-f]{24}", identity)
            or any(not re.fullmatch(r"[0-9a-f]{64}", value)
                   for value in (digest, account_digest, ledger_digest))):
        raise ValueError("Invalid local release identity or digest")
    # ponytail: this is a single-operator local publisher, not safe for two
    # concurrent --publish processes. A partial INSERT requires manual repair;
    # never replay or delete its rows automatically.
    clickhouse(f"""CREATE TABLE IF NOT EXISTS {FACT}
        ENGINE=MergeTree ORDER BY (id_rilis,sistem_sumber,id_pesanan,id_bagian)
        AS SELECT CAST('' AS String) AS id_rilis,* FROM gold.kandidat_bagian_penjualan WHERE 0""")
    clickhouse(f"""CREATE TABLE IF NOT EXISTS {MANIFEST}
        (id_rilis String,waktu_terbit DateTime64(6,'Asia/Jakarta'),
        watermark_json String,jumlah_bagian UInt64,nilai_dibayar Decimal(19,4),
        fact_sha256 String)
        ENGINE=MergeTree ORDER BY id_rilis""")
    for target, source, key in ((ACCOUNT, ACCOUNT_SOURCE, "id_rekening_saldo"),
                                (LEDGER, LEDGER_SOURCE, "id_mutasi_saldo")):
        clickhouse(f"""CREATE TABLE IF NOT EXISTS {target}
            ENGINE=MergeTree ORDER BY (id_rilis,sistem_sumber,{key})
            AS SELECT CAST('' AS String) AS id_rilis,* FROM {source} WHERE 0""")
    clickhouse(f"""CREATE TABLE IF NOT EXISTS {FUNDS_MANIFEST}
        (id_rilis String,waktu_terbit DateTime64(6,'Asia/Jakarta'),
         jumlah_rekening UInt64,jumlah_mutasi UInt64,
         jumlah_deposit Decimal(19,4),jumlah_debit Decimal(19,4),
         jumlah_pengembalian Decimal(19,4),rekening_sha256 String,mutasi_sha256 String)
        ENGINE=MergeTree ORDER BY id_rilis""")
    for target, source, key in ((ORDER_SNAPSHOT, ORDER_SOURCE, "id_pesanan"),
                                (PAYMENT_SNAPSHOT, PAYMENT_SOURCE, "id_percobaan_pembayaran"),
                                (FULFILLMENT_SNAPSHOT, FULFILLMENT_SOURCE, "id_permintaan_pemenuhan")):
        clickhouse(f"""CREATE TABLE IF NOT EXISTS {target}
            ENGINE=MergeTree ORDER BY (id_rilis,sistem_sumber,{key})
            AS SELECT CAST('' AS String) AS id_rilis,* FROM {source} WHERE 0""")
    clickhouse(f"""CREATE TABLE IF NOT EXISTS {COMMERCE_MANIFEST}
        (id_rilis String,waktu_terbit DateTime64(6,'Asia/Jakarta'),
         jumlah_pesanan_mysql UInt64,jumlah_pesanan_postgresql UInt64,
         jumlah_attempt_mysql UInt64,jumlah_attempt_postgresql UInt64,
         jumlah_request_mysql UInt64,jumlah_request_postgresql UInt64,
         pesanan_sha256 String,pembayaran_sha256 String,pemenuhan_sha256 String)
        ENGINE=MergeTree ORDER BY id_rilis""")
    manifest_count = int(clickhouse(f"SELECT count() FROM {MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw"))
    funds_manifest_count = int(clickhouse(
        f"SELECT count() FROM {FUNDS_MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw"))
    commerce_manifest_count = int(clickhouse(
        f"SELECT count() FROM {COMMERCE_MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw"))
    if manifest_count > 1 or funds_manifest_count > 1 or commerce_manifest_count > 1:
        raise RuntimeError("Duplicate manifest ID")
    existing = rows(clickhouse(f"SELECT count(),coalesce(sum(nilai_setelah_potongan),0) "
                               f"FROM {FACT} WHERE id_rilis='{identity}' FORMAT TSVRaw"), 2)[0]
    required_count = sum(value[4] for value in current.values())
    required_total = sum((value[1] for value in current.values()), Decimal(0))
    account_count = sum(value[0] for value in funds.values())
    ledger_count = sum(value[1] for value in funds.values())
    fund_totals = tuple(sum((value[i] for value in funds.values()), Decimal(0))
                        for i in (2, 3, 4))
    expected_funds_manifest = (account_count, ledger_count, *fund_totals,
                               account_digest, ledger_digest)
    if funds_manifest_count:
        record = rows(clickhouse(f"SELECT jumlah_rekening,jumlah_mutasi,jumlah_deposit,"
                                 f"jumlah_debit,jumlah_pengembalian,rekening_sha256,mutasi_sha256 "
                                 f"FROM {FUNDS_MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw"), 7)[0]
        actual = (int(record[0]), int(record[1]), *(Decimal(x) for x in record[2:5]),
                  record[5], record[6])
        if actual != expected_funds_manifest:
            raise RuntimeError("Funds manifest differs from verified candidate")
    if manifest_count == 1:
        if ((int(existing[0]), Decimal(existing[1])) != (required_count, required_total)
                or fact_digest(FACT, f"WHERE id_rilis='{identity}'") != digest
                or not funds_manifest_count or not commerce_manifest_count):
            raise RuntimeError("Published release differs from verified candidate")
        verify_snapshot(identity, ACCOUNT, account_count, account_digest)
        verify_snapshot(identity, LEDGER, ledger_count, ledger_digest)
        for target, source in ((ORDER_SNAPSHOT, ORDER_SOURCE),
                               (PAYMENT_SNAPSHOT, PAYMENT_SOURCE),
                               (FULFILLMENT_SNAPSHOT, FULFILLMENT_SOURCE)):
            count = sum(value[{ORDER_SOURCE: 0, PAYMENT_SOURCE: 1,
                               FULFILLMENT_SOURCE: 2}[source]] for value in commerce.values())
            verify_snapshot(identity, target, count, commerce_hashes[target])
        return False
    if int(existing[0]) == 0:
        clickhouse(f"INSERT INTO {FACT} SELECT '{identity}' AS id_rilis,* "
                   "FROM gold.kandidat_bagian_penjualan")
        existing = rows(clickhouse(f"SELECT count(),coalesce(sum(nilai_setelah_potongan),0) "
                                   f"FROM {FACT} WHERE id_rilis='{identity}' FORMAT TSVRaw"), 2)[0]
    if ((int(existing[0]), Decimal(existing[1])) != (required_count, required_total)
            or fact_digest(FACT, f"WHERE id_rilis='{identity}'") != digest):
        raise RuntimeError("Release insert incomplete; preserve rows for manual repair")
    if funds_manifest_count:
        verify_snapshot(identity, ACCOUNT, account_count, account_digest)
        verify_snapshot(identity, LEDGER, ledger_count, ledger_digest)
    else:
        insert_snapshot(identity, ACCOUNT, ACCOUNT_SOURCE, account_count, account_digest)
        insert_snapshot(identity, LEDGER, LEDGER_SOURCE, ledger_count, ledger_digest)
    for target, source, idx in ((ORDER_SNAPSHOT, ORDER_SOURCE, 0),
                                (PAYMENT_SNAPSHOT, PAYMENT_SOURCE, 1),
                                (FULFILLMENT_SNAPSHOT, FULFILLMENT_SOURCE, 2)):
        insert_snapshot(identity, target, source,
                        sum(value[idx] for value in commerce.values()), commerce_hashes[target])
    assert_frozen(names, watermark, baseline, source_totals, digest,
                  funds, account_digest, ledger_digest, commerce, commerce_hashes)
    if not funds_manifest_count:
        clickhouse(f"INSERT INTO {FUNDS_MANIFEST} VALUES ('{identity}',now64(6),"
                   f"{account_count},{ledger_count},{fund_totals[0]},{fund_totals[1]},"
                   f"{fund_totals[2]},'{account_digest}','{ledger_digest}')")
    if int(clickhouse(f"SELECT count() FROM {FUNDS_MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw")) != 1:
        raise RuntimeError("Funds manifest publication not confirmed")
    if not commerce_manifest_count:
        counts = tuple(sum(value[idx] for value in commerce.values()) for idx in range(3))
        clickhouse(f"INSERT INTO {COMMERCE_MANIFEST} VALUES ('{identity}',now64(6),"
                   f"{commerce['mysql'][0]},{commerce['postgresql'][0]},"
                   f"{commerce['mysql'][1]},{commerce['postgresql'][1]},"
                   f"{commerce['mysql'][2]},{commerce['postgresql'][2]},"
                   f"'{commerce_hashes[ORDER_SNAPSHOT]}','{commerce_hashes[PAYMENT_SNAPSHOT]}',"
                   f"'{commerce_hashes[FULFILLMENT_SNAPSHOT]}')")
    if int(clickhouse(f"SELECT count() FROM {COMMERCE_MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw")) != 1:
        raise RuntimeError("E-commerce manifest publication not confirmed")
    frozen = json.dumps(watermark, sort_keys=True, separators=(",", ":")).replace("'", "''")
    clickhouse(f"INSERT INTO {MANIFEST} VALUES ('{identity}',now64(6),'{frozen}',"
               f"{required_count},{required_total},'{digest}')")
    if int(clickhouse(f"SELECT count() FROM {MANIFEST} WHERE id_rilis='{identity}' FORMAT TSVRaw")) != 1:
        raise RuntimeError("Manifest publication not confirmed")
    return True


def verify_snapshot(identity: str, target: str, required_count: int, digest: str) -> int:
    existing = int(clickhouse(
        f"SELECT count() FROM {target} WHERE id_rilis='{identity}' FORMAT TSVRaw"))
    if existing != required_count or fact_digest(target, f"WHERE id_rilis='{identity}'") != digest:
        raise RuntimeError("Release snapshot incomplete; preserve rows for manual repair")
    return existing


def insert_snapshot(identity: str, target: str, source: str,
                    required_count: int, digest: str) -> None:
    existing = int(clickhouse(
        f"SELECT count() FROM {target} WHERE id_rilis='{identity}' FORMAT TSVRaw"))
    if existing == 0 and required_count:
        clickhouse(f"INSERT INTO {target} SELECT '{identity}' AS id_rilis,* FROM {source}")
    verify_snapshot(identity, target, required_count, digest)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true", help="Append validated local release")
    args = parser.parse_args(argv)
    names = tables()
    before = watermarks(names)
    baseline = reconcile_baseline(names)
    source_totals_before = paid_source_totals()
    _observed, ended = transaction_counts(names)
    current = validate_candidate()
    funds = validate_funds()
    digest = fact_digest("gold.kandidat_bagian_penjualan")
    account_digest = fact_digest(ACCOUNT_SOURCE)
    ledger_digest = fact_digest(LEDGER_SOURCE)
    commerce = commerce_state()
    commerce_hashes = commerce_digests()
    assert_frozen(names, before, baseline, source_totals_before, digest,
                  funds, account_digest, ledger_digest, commerce, commerce_hashes)
    identity = release_id(before, current, digest, funds, account_digest, ledger_digest,
                          commerce, commerce_hashes)
    created = (publish(identity, before, current, digest, names, baseline,
                       source_totals_before, funds, account_digest, ledger_digest,
                       commerce, commerce_hashes)
               if args.publish else False)
    print(json.dumps({"id_rilis": identity, "published_now": created,
                      "checked_tables_per_source": len(names),
                      "checked_transactions": len(ended),
                      "paid_orders": {k: v[0] for k, v in current.items()},
                      "parts": {k: v[4] for k, v in current.items()},
                      "accounts": {k: v[0] for k, v in funds.items()},
                      "ledger_entries": {k: v[1] for k, v in funds.items()},
                      "orders_all": {k: v[0] for k, v in commerce.items()},
                      "payment_attempts": {k: v[1] for k, v in commerce.items()},
                      "fulfillment_requests": {k: v[2] for k, v in commerce.items()},
                      "baseline_rows": {k: sum(v.values()) for k, v in baseline.items()}},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, IndexError) as exc:
        raise SystemExit("ERROR: " + str(exc)) from None
