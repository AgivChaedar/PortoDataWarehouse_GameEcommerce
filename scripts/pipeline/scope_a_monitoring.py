"""Generate read-only monitoring views from the approved Scope A source contract.

This command writes SQL only; applying it is a separate authorized operation.
Views retain synthetic domain values for local inspection, without inventing actors.
"""

import argparse
import json
from pathlib import Path

from bronze_source_columns import ROOT, column_type, contract, expression

OUTPUT = ROOT / "docker/clickhouse/poc/003-scope-a-readable-history.sql"


def literal(value):
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def json_map(columns, before=False):
    names = "[" + ",".join(literal(name) for name, _ in columns) + "]"
    values = []
    for name, kind in columns:
        value = expression(name, kind).replace("if(operasi = 'd', 'before', 'after')", "'before'") if before else f"`{name}`"
        values.append(f"toString({value})")
    return f"toJSONString(mapFromArrays({names}, [{','.join(values)}]))"


def event_select(table, columns):
    return f"""SELECT sistem_sumber, '{table}' AS tabel, topik, partisi, offset_kafka,
    waktu_diterima, waktu_sumber_ms, id_sumber, operasi, jenis_pesan,
    {json_map(columns)} AS data_json,
    JSONExtractKeys(amplop_json, 'payload', if(operasi = 'd', 'before', 'after')) AS kolom_diketahui,
    {json_map(columns, before=True)} AS sebelum_cdc_json,
    if(sistem_sumber = 'mysql', JSONExtractKeys(amplop_json, 'payload', 'before'), CAST([], 'Array(String)')) AS kolom_sebelum_cdc
FROM bronze.{table}"""


def unique_query(source):
    return f"""SELECT * EXCEPT (nomor_transport) FROM
(
    SELECT *, row_number() OVER (
        PARTITION BY sistem_sumber,tabel,topik,partisi,offset_kafka
        ORDER BY waktu_diterima DESC, data_json DESC) AS nomor_transport
    FROM {source}
) WHERE nomor_transport = 1"""


def ordered_query(source):
    return f"""SELECT *,
    uniqExact(tuple(topik,partisi)) OVER (PARTITION BY sistem_sumber,tabel,id_sumber) AS jumlah_aliran_identitas,
    row_number() OVER w AS versi,
    lagInFrame(tuple(data_json,kolom_diketahui,operasi), 1,
        tuple('{{}}', CAST([], 'Array(String)'), '')) OVER w AS rekaman_sebelumnya
FROM {source}
WHERE jenis_pesan = 'event' AND operasi IN ('r','c','u','d') AND id_sumber IS NOT NULL
WINDOW w AS (PARTITION BY sistem_sumber,tabel,id_sumber,topik,partisi
    ORDER BY offset_kafka ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)"""


def history_query(source):
    return f"""WITH asal AS
(
    SELECT *,
        multiIf(operasi NOT IN ('u','d'), CAST(NULL, 'Nullable(String)'),
            notEmpty(kolom_sebelum_cdc), sebelum_cdc_json,
            rekaman_sebelumnya.3 IN ('r','c','u'), rekaman_sebelumnya.1,
            CAST(NULL, 'Nullable(String)')) AS sebelum_json,
        multiIf(operasi NOT IN ('u','d'), CAST([], 'Array(String)'),
            notEmpty(kolom_sebelum_cdc), kolom_sebelum_cdc,
            rekaman_sebelumnya.3 IN ('r','c','u'), rekaman_sebelumnya.2,
            CAST([], 'Array(String)')) AS kolom_sebelum,
        multiIf(operasi NOT IN ('u','d'), 'Tidak berlaku untuk pencatatan awal',
            notEmpty(kolom_sebelum_cdc), 'Dari before CDC',
            rekaman_sebelumnya.3 IN ('r','c','u'), 'Dari event sebelumnya dalam partisi yang sama',
            'Tidak tersedia') AS kondisi_sebelum
    FROM {source}
), nilai AS
(
    SELECT *, JSONExtract(ifNull(sebelum_json,'{{}}'), 'Map(String,Nullable(String))') AS nilai_sebelum,
        JSONExtract(data_json, 'Map(String,Nullable(String))') AS nilai_sesudah
    FROM asal
), perubahan AS
(
    SELECT *, arrayFilter(k -> has(kolom_sebelum,k) AND
        tuple(isNull(nilai_sebelum[k]),ifNull(nilai_sebelum[k],'')) !=
        tuple(isNull(nilai_sesudah[k]),ifNull(nilai_sesudah[k],'')), kolom_diketahui) AS beda,
        if(operasi = 'd', ifNull(sebelum_json, data_json), data_json) AS data_dibaca_json
    FROM nilai
)
SELECT sistem_sumber,tabel,id_sumber,operasi,
    multiIf(operasi='r','Snapshot awal',operasi='c','Ditambahkan',operasi='u','Diubah','Dihapus') AS aksi,
    fromUnixTimestamp64Milli(toInt64(waktu_sumber_ms), 'Asia/Jakarta') AS waktu_sumber,
    waktu_diterima,topik,partisi,offset_kafka,versi,jumlah_aliran_identitas,
    if(jumlah_aliran_identitas=1,'Satu aliran; urutan offset dapat dibandingkan',
        'Ambigu lintas topik/partisi; urutan hanya berlaku dalam masing-masing aliran') AS status_urutan,
    kondisi_sebelum, if(operasi IN ('r','c'),kolom_diketahui,if(operasi='d',kolom_sebelum,beda)) AS kolom_berubah,
    multiIf(operasi='d',concat('Baris dihapus. Nilai sebelum: ',ifNull(sebelum_json,'[tidak tersedia]')),
        operasi IN ('r','c'),concat('Pencatatan ',if(operasi='r','snapshot','baris baru'),': ',data_json),
        empty(kolom_sebelum),'Nilai sebelum perubahan tidak tersedia; data sesudah tersedia.',
        empty(beda),'Tidak ada perubahan kolom yang dapat dibuktikan dari data tersedia.',
        arrayStringConcat(arrayMap(k -> concat(k,': ',ifNull(nilai_sebelum[k],'NULL'),' → ',
            ifNull(nilai_sesudah[k],'NULL')),beda),'; ')) AS ringkasan_perubahan,
    sebelum_json AS data_sebelum_json,
    if(operasi='d',CAST(NULL,'Nullable(String)'),data_json) AS data_sesudah_json,
    data_dibaca_json
FROM perubahan"""


def current_query(source):
    # Tuple wrapping retains NULL column values and the latest delete until after selection.
    return f"""SELECT sistem_sumber,tabel,id_sumber,
    terakhir.1 AS data_json,terakhir.2 AS topik,terakhir.3 AS partisi,
    terakhir.4 AS offset_kafka,terakhir.5 AS waktu_diterima,jumlah_versi AS versi
FROM
(
    SELECT sistem_sumber,tabel,id_sumber,
        argMax(tuple(data_json,topik,partisi,offset_kafka,waktu_diterima,operasi),offset_kafka) AS terakhir,
        uniqExact(tuple(topik,partisi)) AS jumlah_aliran_identitas,
        count() AS jumlah_versi
    FROM {source}
    WHERE jenis_pesan = 'event' AND operasi IN ('r','c','u','d') AND id_sumber IS NOT NULL
    GROUP BY sistem_sumber,tabel,id_sumber
) WHERE jumlah_aliran_identitas = 1 AND terakhir.6 != 'd'"""


def typed_columns(columns, data="data_json"):
    values = []
    for name, kind in columns:
        value = f"JSONExtract({data}, 'Map(String,Nullable(String))')[{literal(name)}]"
        if kind == "BOOLEAN":
            value = f"multiIf({value}='true',1,{value}='false',0,toUInt8OrNull({value}))"
        values.append(f"CAST({value}, {literal(column_type(kind))}) AS `{name}`")
    return ",\n    ".join(values)


def summary_query(tables):
    return f"""WITH dasar AS
(
 SELECT sistem_sumber,tabel,count() AS baris_mentah,
    uniqExact(tuple(topik,partisi,offset_kafka)) AS peristiwa_unik,
    countIf(jenis_pesan='gagal_parse') AS gagal_parse,countIf(jenis_pesan='tombstone') AS tombstone,
    max(toNullable(waktu_diterima)) AS waktu_terakhir_diterima
 FROM pemantauan.peristiwa_cdc GROUP BY sistem_sumber,tabel
), identitas AS
(
 SELECT sistem_sumber,tabel,id_sumber,count() AS jumlah_event,countIf(operasi='u') AS jumlah_update,
    uniqExact(tuple(topik,partisi)) AS jumlah_aliran,argMax(operasi,offset_kafka) AS operasi_terakhir
 FROM pemantauan.peristiwa_unik
 WHERE jenis_pesan='event' AND operasi IN ('r','c','u','d') AND id_sumber IS NOT NULL
 GROUP BY sistem_sumber,tabel,id_sumber
), valid AS
(
 SELECT sistem_sumber,tabel,sum(jumlah_event) AS peristiwa_valid,sum(jumlah_update) AS perubahan_update,
    countIf(jumlah_aliran>1) AS identitas_urutan_ambigu,
    countIf(jumlah_aliran=1 AND operasi_terakhir!='d') AS baris_terkini
 FROM identitas GROUP BY sistem_sumber,tabel
), daftar AS
(
 SELECT sistem_sumber,tabel FROM (SELECT arrayJoin(['mysql','postgresql']) AS sistem_sumber) AS sumber
 CROSS JOIN (SELECT arrayJoin([{','.join(literal(t) for t in tables)}]) AS tabel) AS tabel_sumber
)
SELECT d.sistem_sumber AS sistem_sumber,d.tabel AS tabel,ifNull(b.baris_mentah,0) AS baris_mentah,
    ifNull(b.peristiwa_unik,0) AS peristiwa_unik,ifNull(v.peristiwa_valid,0) AS peristiwa_valid,
    ifNull(v.baris_terkini,0) AS baris_terkini,ifNull(v.perubahan_update,0) AS perubahan_update,
    baris_mentah-peristiwa_unik AS duplikat_transport,ifNull(b.gagal_parse,0) AS gagal_parse,
    ifNull(b.tombstone,0) AS tombstone,
    if(baris_mentah=0,CAST(NULL,'Nullable(DateTime64(6, \\'Asia/Jakarta\\'))'),b.waktu_terakhir_diterima) AS waktu_terakhir_diterima,
    dateDiff('second',waktu_terakhir_diterima,now64(6,'Asia/Jakarta')) AS detik_sejak_pesan_terakhir,
    ifNull(v.identitas_urutan_ambigu,0) AS identitas_urutan_ambigu
FROM daftar d LEFT JOIN dasar b USING(sistem_sumber,tabel)
LEFT JOIN valid v USING(sistem_sumber,tabel)"""


def retired_views():
    """Exact obsolete wrappers; caller must validate dependencies before explicit removal."""
    return tuple(sorted(
        [f"pemantauan.{table}_terkini" for table in contract() if table != "pelanggan"]
        + [f"pemantauan.riwayat_{table}" + ("_saja" if table == "pesanan" else "") for table in contract()]
        + ["pemantauan.relasi_entitas", "pemantauan.hubungan_pesanan", "pemantauan.riwayat_pesanan"]
    ))


def migration_sql():
    tables = contract()
    statements = ["-- Generated by python scripts/scope_a_monitoring.py --write-sql.\n"
                  "-- Read-only views only; no Bronze mutation, offset reset, or fabricated actor.\n"
                  "-- Values are synthetic and may contain contact/game target data; local access only.\n"
                  "CREATE DATABASE IF NOT EXISTS pemantauan;"]

    def view(name, sql):
        statements.append(f"CREATE OR REPLACE VIEW pemantauan.{name}\nDEFINER = porto_admin SQL SECURITY DEFINER AS\n{sql};")

    view("peristiwa_cdc", "\nUNION ALL\n".join(event_select(t, c) for t, c in tables.items()))
    view("peristiwa_unik", unique_query("pemantauan.peristiwa_cdc"))
    view("peristiwa_urut", ordered_query("pemantauan.peristiwa_unik"))
    view("keadaan_terkini", current_query("pemantauan.peristiwa_unik"))
    view("riwayat_perubahan", history_query("pemantauan.peristiwa_urut"))
    view("entitas_terkini", """WITH JSONExtract(data_json, 'Map(String,Nullable(String))') AS nilai
SELECT sistem_sumber,tabel,id_sumber,waktu_diterima,topik,partisi,offset_kafka,versi,
    coalesce(nullIf(nilai['nama_tampilan'],''),nullIf(nilai['kode_pesanan'],''),
        nullIf(nilai['kode_pelanggan'],''),toString(id_sumber)) AS label_entitas,
    arrayStringConcat(arrayMap(k -> concat(k,': ',ifNull(nilai[k],'NULL')),mapKeys(nilai)),'; ') AS ringkasan_data,
    data_json AS data_terkini_json
FROM pemantauan.keadaan_terkini""")
    metadata = "sistem_sumber,topik,partisi,offset_kafka,waktu_diterima"
    view("pelanggan_terkini", f"SELECT {typed_columns(tables['pelanggan'])},\n    {metadata}\nFROM pemantauan.keadaan_terkini WHERE tabel='pelanggan'")
    view("ringkasan_cdc", summary_query(tables))
    return "\n\n".join(statements) + "\n"


def fixture_source():
    """Independent synthetic CDC cases; no tables, files, or mutations are used."""
    identities = [f"a0000000-0000-4000-8000-{i:012d}" for i in range(1, 6)]
    events = []

    def add(identity, offset, operation, values, *, source="postgresql", partition=0, kind="event", received=0):
        data = {"id": identity, **values} if identity else values
        events.append(f"""SELECT '{source}' AS sistem_sumber,'pelanggan' AS tabel,'fixture' AS topik,
            toUInt64({partition}) AS partisi,toUInt64({offset}) AS offset_kafka,
            toDateTime64('2026-10-23 10:00:00',6,'Asia/Jakarta') + toIntervalMicrosecond({offset + received}) AS waktu_diterima,
            CAST(1792724400000,'Nullable(UInt64)') AS waktu_sumber_ms,
            CAST({literal(identity) if identity else 'NULL'},'Nullable(UUID)') AS id_sumber,
            '{operation}' AS operasi,'{kind}' AS jenis_pesan,{literal(json.dumps(data))} AS data_json,
            [{','.join(literal(k) for k in data)}] AS kolom_diketahui,
            '{{}}' AS sebelum_cdc_json,CAST([],'Array(String)') AS kolom_sebelum_cdc""")

    a, b, c, d, e = identities
    add(a, 1, "c", {"nama": "Awal", "catatan": "isi"})
    add(a, 1, "c", {"nama": "Awal", "catatan": "isi"}, received=100)
    add(a, 2, "u", {"nama": "Baru", "catatan": None})
    add(a, 3, "d", {})
    add(b, 4, "r", {"nama": "Tetap", "catatan": "isi"})
    add(b, 5, "u", {"nama": "Tetap", "catatan": None})
    add(c, 6, "u", {"nama": "Tanpa before"})
    add(d, 7, "c", {"nama": "Partisi nol"})
    add(d, 1, "u", {"nama": "Partisi satu"}, partition=1)
    add(e, 8, "d", {})
    add(None, 9, "", {}, kind="tombstone")
    add(None, 10, "", {}, kind="gagal_parse")
    add(a, 1, "c", {"nama": "Sumber lain"}, source="mysql")
    return "\nUNION ALL\n".join(events), identities


def verify_fixtures():
    """Run SELECT-only regression fixtures using the existing local query helper."""
    from bronze_source_columns import query
    raw, (a, b, c, d, e) = fixture_source()
    unique = unique_query(f"({raw})")
    ordered = ordered_query(f"({unique})")
    history = history_query(f"({ordered})")
    rows = query(f"SELECT * FROM ({history}) ORDER BY sistem_sumber,id_sumber,partisi,offset_kafka")
    assert len(rows) == 10, "Transport replay, tombstone, and parse errors must not add history versions"
    lookup = {(r["sistem_sumber"], r["id_sumber"], r["partisi"], r["offset_kafka"]): r for r in rows}
    deleted = lookup[("postgresql", a, 0, 3)]
    assert json.loads(deleted["data_sebelum_json"])["nama"] == "Baru"
    assert json.loads(deleted["data_dibaca_json"])["catatan"] is None
    assert deleted["data_sesudah_json"] is None
    assert lookup[("postgresql", b, 0, 5)]["kolom_berubah"] == ["catatan"]
    assert lookup[("postgresql", c, 0, 6)]["data_sebelum_json"] is None
    assert lookup[("postgresql", e, 0, 8)]["data_sebelum_json"] is None
    assert all(r["jumlah_aliran_identitas"] == 2 for r in rows if r["id_sumber"] == d)
    current = query(f"SELECT * FROM ({current_query(f'({unique})')}) ORDER BY sistem_sumber,id_sumber")
    assert {(r["sistem_sumber"], r["id_sumber"]) for r in current} == {("postgresql", b), ("postgresql", c), ("mysql", a)}
    assert json.loads(next(r["data_json"] for r in current if r["id_sumber"] == b))["catatan"] is None
    assert int(next(r["versi"] for r in current if r["id_sumber"] == b)) == 2
    summary_sql = summary_query(["pelanggan"]).replace(
        "WITH dasar AS", f"WITH fixture_raw AS ({raw}), fixture_unique AS ({unique_query('fixture_raw')}), dasar AS"
    ).replace("pemantauan.peristiwa_cdc", "fixture_raw").replace("pemantauan.peristiwa_unik", "fixture_unique")
    summary = query(summary_sql)
    checks = ("baris_mentah", "peristiwa_unik", "peristiwa_valid", "baris_terkini", "perubahan_update",
              "duplikat_transport", "gagal_parse", "tombstone", "identitas_urutan_ambigu")
    expected = {"postgresql": (12,11,9,2,4,1,1,1,1), "mysql": (1,1,1,1,0,0,0,0,0)}
    for row in summary:
        assert tuple(int(row[k]) for k in checks) == expected[row["sistem_sumber"]]
    assert len(summary) == 2
    return {"history_events": len(rows), "current_rows": len(current), "summary_groups": len(summary), "fixtures_failed": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-sql", action="store_true", help="Write SQL artifact only; never apply it")
    parser.add_argument("--check-parsing", action="store_true", help="Run independent SELECT-only CDC history fixtures")
    args = parser.parse_args()
    if args.check_parsing:
        print(json.dumps(verify_fixtures()))
    elif args.write_sql:
        sql = migration_sql()
        OUTPUT.write_text(sql, encoding="utf-8")
        print(f"Wrote {OUTPUT.relative_to(ROOT)}")
    else:
        print(migration_sql())
