"""Create/update the local A/B/C monitoring dashboard; never edit business cards.

Default: print the plan without login or writes. --apply saves managed metadata
and archives obsolete owned cards after the new layout is saved. --verify checks
the existing dashboard using --record mysql=UUID and --record postgresql=UUID.
Requires curated pemantauan
views and the existing metabase_reader database connection used by business card 40.
No credentials, profile rows, session tokens, or generated files are printed/saved.
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "http://localhost:13000"
COLLECTION = "Porto · Pemantauan CDC A/B/C"
LEGACY_COLLECTION = "Scope A · Pemantauan data"
DASHBOARD = "Pemantauan CDC e-commerce A/B/C"
LEGACY_DASHBOARD = "Scope A · Pemantauan perubahan data"
ENTITY_OPTIONS_CARD = "CDC · Pilihan ID record"
TABLES = ("pelanggan", "pesanan", "rincian_pesanan", "percobaan_pembayaran",
          "permintaan_pemenuhan", "percobaan_pemenuhan", "tujuan_pemenuhan",
          "detail_tujuan_isi_ulang", "layanan_digital", "produk_digital",
          "metode_pembayaran", "detail_produk_isi_ulang", "unit_voucher",
          "percobaan_penerbitan_voucher", "kode_voucher", "percobaan_pengiriman_voucher",
          "program_promo", "klaim_promo", "penggunaan_promo", "reseller",
          "harga_reseller", "rekening_saldo", "deposit_saldo",
          "percobaan_pembayaran_deposit", "mutasi_saldo")
FILTER = " WHERE sistem_sumber = {{source_filter}} AND tabel = {{table_filter}}"
ENTITY_FILTER = " AND id_sumber = toUUIDOrNull({{entity_filter}})"
PUBLIC_VIEWS = {"ringkasan_cdc", "riwayat_perubahan", "entitas_terkini"}
LEGACY_TITLES = (
    "Data terkini", "Peristiwa CDC valid", "Perubahan update", "Duplikat transport",
    "Pesan gagal dibaca", "Detik sejak pesan terakhir", "Peristiwa valid menurut operasi",
    "Peristiwa valid diterima per hari", "Ringkasan per tabel sumber",
    "Angka di balik grafik operasi", "Angka di balik grafik harian",
    "Riwayat perubahan — 200 peristiwa terbaru",
    "Riwayat terkait pesanan — 200 peristiwa terbaru",
    "Data terkini — 200 record terbaru", "Pelanggan terkini — 200 profil terbaru",
)


def stable_id(value):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "porto-dwh-monitoring:" + value))


def tags(key, detail=False):
    result = [dict(id=stable_id(key + ":" + name), name=name, type="text",
                   required=True, default=value, **{"display-name": label})
              for name, label, value in (("source_filter", "Sumber data", "postgresql"),
                                         ("table_filter", "Entitas sumber", "pelanggan"))]
    if detail:
        result.append(dict(id=stable_id(key + ":entity_filter"), name="entity_filter",
                           type="text", required=True, **{"display-name": "Record"}))
    return result


def table_settings(columns):
    return {"table.pivot": False, "column_settings": {
        json.dumps(["name", name], separators=(",", ":")): {
            "column_title": name, **settings} for name, settings in columns.items()}}


def definitions():
    """One summary query and two same-record detail queries; no network calls."""
    return [
        dict(key="summary", title="Ringkasan per tabel sumber", aliases=(), display="table", detail=False,
             sql="SELECT tabel AS `Tabel`, baris_terkini AS `Data terkini`, "
             "peristiwa_valid AS `Peristiwa valid`, perubahan_update AS `Update`, "
             "duplikat_transport AS `Duplikat transport`, gagal_parse AS `Gagal dibaca`, "
             "waktu_terakhir_diterima AS `Pesan terakhir (WIB)`, "
             "detik_sejak_pesan_terakhir AS `Detik sejak pesan terakhir` "
             "FROM pemantauan.ringkasan_cdc" + FILTER,
             settings=table_settings({})),
        dict(key="current", title="Data terkini — ID yang dipilih",
             aliases=("Data terkini — 200 record terbaru",), display="table", detail=True,
             sql="SELECT toString(id_sumber) AS `ID record`, label_entitas AS `Record`, "
             "versi AS `Jumlah versi tercatat`, ringkasan_data AS `Isi data`, "
             "waktu_diterima AS `Diterima (WIB)`, data_terkini_json AS `Data terkini` "
             "FROM pemantauan.entitas_terkini" + FILTER + ENTITY_FILTER,
             settings=table_settings({"ID record": {"column_width": 310}, "Isi data": {"column_width": 500}})),
        dict(key="history", title="Riwayat versi record — 200 peristiwa terakhir",
             aliases=("Riwayat perubahan — 200 peristiwa terbaru",), display="table", detail=True,
             sql="SELECT * FROM (SELECT versi AS `Versi`, "
             "coalesce(nullIf(JSONExtractString(data_dibaca_json,'nama_tampilan'),''), "
             "nullIf(JSONExtractString(data_dibaca_json,'kode_pesanan'),''),toString(id_sumber)) AS `Nama / record`, "
             "waktu_sumber AS `Waktu sumber (WIB)`, "
             "aksi AS `Operasi`, ringkasan_perubahan AS `Perubahan`, kondisi_sebelum AS `Kondisi data sebelum`, "
             "kolom_berubah AS `Kolom berubah`, data_sebelum_json AS `Data sebelum`, "
             "data_sesudah_json AS `Data sesudah`, toString(id_sumber) AS `ID record`, "
             "status_urutan AS `Status urutan`, topik AS `Topik`, partisi AS `Partisi`, "
             "offset_kafka AS `Offset`, waktu_diterima AS `Diterima (WIB)` "
             "FROM pemantauan.riwayat_perubahan" + FILTER + ENTITY_FILTER +
             " ORDER BY waktu_diterima DESC, topik, partisi, offset_kafka DESC LIMIT 200) "
             "ORDER BY `Topik`, `Partisi`, `Offset`",
             settings=table_settings({"ID record": {"column_width": 310}, "Perubahan": {"column_width": 500}})),
    ]


def parameters(entity_options_card_id: int):
    return [dict(id="source_filter", name="Sumber data", slug="sumber_data", type="string/=",
                 default=["postgresql"], required=True, isMultiSelect=False,
                 values_query_type="list",
                 values_source_type="static-list", values_source_config={"values": ["mysql", "postgresql"]}),
            dict(id="table_filter", name="Entitas sumber", slug="tabel_sumber", type="string/=",
                 default=["pelanggan"], required=True, isMultiSelect=False, values_source_type="static-list",
                 values_query_type="list", values_source_config={"values": list(TABLES)}),
            dict(id="entity_filter", name="Record (detail)", slug="id_record", type="string/=",
                 isMultiSelect=False, values_query_type="list", values_source_type="card",
                 values_source_config={"card_id": entity_options_card_id,
                     "value_field": ["field", "value", {"base-type": "type/Text"}],
                     "label_field": ["field", "label", {"base-type": "type/Text"}]})]


def entity_options_query():
    return ("SELECT DISTINCT concat(sistem_sumber, ' · ', tabel, ' · ', toString(id_sumber)) AS `label`, "
            "toString(id_sumber) AS `value` FROM pemantauan.riwayat_perubahan "
            "ORDER BY `label`")


def ensure_entity_options_card(api, collection_id, database_id, items):
    card = one_named(items, ENTITY_OPTIONS_CARD, "card")
    payload = dict(name=ENTITY_OPTIONS_CARD, collection_id=collection_id,
        description="Sumber pilihan searchable ID record untuk detail CDC; bukan kartu dashboard.",
        display="table", dataset_query={"database": database_id, "type": "native",
            "native": {"query": entity_options_query()}}, visualization_settings={})
    saved = api(f"/api/card/{card['id']}", payload, "PUT") if card else api("/api/card", payload)
    options = api(f"/api/card/{saved['id']}/query", {}, "POST")
    if options.get("status") != "completed" or [c.get("name") for c in options.get("data", {}).get("cols", [])] != ["label", "value"]:
        raise RuntimeError("Daftar ID record tidak dapat dibaca untuk dropdown.")
    return saved["id"]


class Metabase:
    def __init__(self):
        credentials = dict(line.split("=", 1) for line in
                           (ROOT / ".secrets/metabase_admin_credentials").read_text(encoding="utf-8").strip().splitlines())
        self.token = None
        self.token = self.api("/api/session", {"username": credentials["email"].strip(),
                                              "password": credentials["password"].strip()})["id"]

    def api(self, path, payload=None, method=None):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["X-Metabase-Session"] = self.token
        request = urllib.request.Request(BASE + path,
                 data=None if payload is None else json.dumps(payload).encode("utf-8"),
                 headers=headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Metabase {path}: HTTP {exc.code}; periksa layanan, izin, dan log lokal.") from None
        except urllib.error.URLError:
            raise RuntimeError("Metabase lokal belum dapat dihubungi pada localhost:13000.") from None


def one_named(items, name, model=None):
    matches = [item for item in items if item.get("name") == name and
               (model is None or item.get("model") == model) and not item.get("archived")]
    if len(matches) > 1:
        raise RuntimeError(f"Nama objek tidak unik: {name}; selesaikan duplikasi sebelum setup.")
    return matches[0] if matches else None


def collection_items(api, collection_id):
    response = api(f"/api/collection/{collection_id}/items")
    return response.get("data", []) if isinstance(response, dict) else response


def collection(api, create=False):
    collections = api("/api/collection")
    result = one_named(collections, COLLECTION)
    previous = one_named(collections, LEGACY_COLLECTION)
    if result and previous and result["id"] != previous["id"]:
        raise RuntimeError("Koleksi monitoring lama dan baru sama-sama ada; selesaikan duplikasi sebelum setup.")
    if result is None and previous:
        result = previous
        if create:
            result = api(f"/api/collection/{previous['id']}", {
                "name": COLLECTION,
                "description": "Pemantauan CDC sintetis untuk entitas e-commerce A/B/C; dipisahkan dari analitik bisnis."
            }, "PUT")
    if result is None and create:
        result = api("/api/collection", {"name": COLLECTION,
            "description": "Pemantauan CDC sintetis untuk entitas e-commerce A/B/C; dipisahkan dari analitik bisnis."})
    if result is None:
        raise RuntimeError("Collection monitoring belum ada; jalankan --apply terlebih dahulu.")
    return result["id"]


def query_payload(spec, database_id):
    return {"database": database_id, "lib/type": "mbql/query", "stages": [
        {"lib/type": "mbql.stage/native", "native": spec["sql"],
         "template-tags": tags(spec["key"], spec["detail"])}]}


def apply(api, specs):
    # Reuse the approved reader connection; never create a connection or store CH credentials.
    business = api("/api/card/40")
    database_id = business["dataset_query"]["database"]
    try:
        protected = api("/api/dashboard/2")
    except RuntimeError as exc:
        if "HTTP 404" not in str(exc):
            raise
        protected = {"dashcards": []}
    protected_queries = {dc["card_id"]: dc["card"]["dataset_query"]
                         for dc in protected["dashcards"] if dc.get("card_id")}
    coll_id = collection(api, create=True)
    items = collection_items(api, coll_id)
    entity_options_card_id = ensure_entity_options_card(api, coll_id, database_id, items)
    card_ids = {}
    managed_names = {"CDC · " + title for title in LEGACY_TITLES}
    managed_names.update("CDC · " + spec["title"] for spec in specs)
    old_managed_ids = {item["id"] for item in items if item.get("model") == "card" and item.get("name") in managed_names}
    if old_managed_ids & set(protected_queries):
        raise RuntimeError("Card bisnis tidak boleh menjadi target setup monitoring.")
    for spec in specs:
        name = "CDC · " + spec["title"]
        candidate_names = {name} | {"CDC · " + title for title in spec["aliases"]}
        matches = [item for item in items if item.get("model") == "card" and item.get("name") in candidate_names]
        if len(matches) > 1:
            raise RuntimeError("Card monitoring memiliki duplikasi nama lama/baru; tinjau sebelum setup.")
        previous = matches[0] if matches else None
        payload = dict(name=name, description="Ringkasan per sumber/tabel; detail hanya untuk versi pada ID record yang sama. Tanpa ID, detail tidak dijalankan.",
                       display=spec["display"], collection_id=coll_id,
                       dataset_query=query_payload(spec, database_id), visualization_settings=spec["settings"])
        if previous:
            saved = api(f"/api/card/{previous['id']}", payload, "PUT")
        else:
            saved = api("/api/card", payload)
        card_ids[spec["key"]] = saved["id"]
    previous = one_named(items, DASHBOARD, "dashboard") or one_named(items, LEGACY_DASHBOARD, "dashboard")
    payload = dict(name=DASHBOARD, collection_id=coll_id, parameters=parameters(entity_options_card_id),
                   description="Pemantauan perubahan entitas e-commerce sintetis A/B/C dari MySQL dan PostgreSQL. Waktu penerimaan event bukan ukuran lag/SLA; identitas aktor belum dicatat.")
    if previous:
        dashboard_id = previous["id"]
        if dashboard_id == 2:
            raise RuntimeError("Dashboard bisnis bukan target setup monitoring.")
        dashboard = api(f"/api/dashboard/{dashboard_id}", payload, "PUT")
    else:
        dashboard = api("/api/dashboard", payload)
        dashboard_id = dashboard["id"]
    dashboard = api(f"/api/dashboard/{dashboard_id}")
    old_by_card = {dc["card_id"]: dc for dc in dashboard.get("dashcards", []) if dc.get("card_id")}
    if set(old_by_card) - old_managed_ids - set(card_ids.values()):
        raise RuntimeError("Dashboard monitoring memuat card di luar script; tinjau sebelum menata ulang.")
    old_text = sorted([dc for dc in dashboard.get("dashcards", []) if not dc.get("card_id")], key=lambda d: d["row"])
    dashcards = []

    def text(index, row, content, height=3):
        identity = old_text[index]["id"] if index < len(old_text) else -100 - index
        dashcards.append(dict(id=identity, card_id=None, row=row, col=0, size_x=24, size_y=height,
            parameter_mappings=[], visualization_settings={"text": content, "virtual_card": {
                "display": "text", "dataset_query": {}, "visualization_settings": {}, "archived": False}}))

    def place(key, row, height):
        spec = next(s for s in specs if s["key"] == key)
        card_id = card_ids[key]
        dashcards.append(dict(id=old_by_card.get(card_id, {}).get("id", -len(dashcards)-1), card_id=card_id,
            row=row, col=0, size_x=24, size_y=height, visualization_settings={},
            parameter_mappings=[dict(parameter_id=t["name"], card_id=card_id,
                 target=["variable", ["template-tag", t["name"]]]) for t in tags(key, spec["detail"])]))

    text(0, 0, "## Cakupan pemantauan\nData sintetis · WIB. Pilih satu sumber dan entitas. Event diterima bukan ukuran lag/SLA; aktor belum dicatat.")
    place("summary", 3, 5)
    text(1, 8, "## Detail record\nPilih record dari dropdown **Record (detail)**; label pilihan menyertakan sumber, entitas, dan ID agar mudah dicari. Detail terkini dan riwayat selalu merujuk ID yang sama. Tanpa pilihan record, dua kartu berikut tidak meminta data. Riwayat dibatasi 200 peristiwa terakhir dan urutannya bermakna dalam topik/partisi; nilai sebelum yang tidak tertangkap tetap tidak tersedia.", height=4)
    place("current", 12, 6)
    place("history", 18, 10)
    api(f"/api/dashboard/{dashboard_id}", {"dashcards": dashcards,
        "parameters": parameters(entity_options_card_id)}, "PUT")
    saved = api(f"/api/dashboard/{dashboard_id}")
    assert {dc["card_id"] for dc in saved["dashcards"] if dc.get("card_id")} == set(card_ids.values())
    try:
        after = api("/api/dashboard/2")
    except RuntimeError as exc:
        if "HTTP 404" not in str(exc):
            raise
        after = {"dashcards": []}
    assert {dc["card_id"]: dc["card"]["dataset_query"] for dc in after["dashcards"] if dc.get("card_id")} == protected_queries
    obsolete = old_managed_ids - set(card_ids.values())
    for card_id in sorted(obsolete):
        card = api(f"/api/card/{card_id}")
        if card.get("collection_id") != coll_id or card["name"] not in managed_names:
            raise RuntimeError("Kepemilikan card lama berubah; pengarsipan dihentikan.")
        api(f"/api/card/{card_id}", {"archived": True}, "PUT")
    print(f"Archived obsolete managed cards: {len(obsolete)}")
    print(f"Saved monitoring dashboard: {BASE}/dashboard/{dashboard_id}")
    return dashboard_id


def run_card(api, dc, spec, source, table, entity=None):
    """Do not send even a Metabase query request for detail without a record ID."""
    if spec["detail"] and not entity:
        return None
    values = {"source_filter": source, "table_filter": table, "entity_filter": entity}
    params = [dict(id=t["id"], type="string/=", target=["variable", ["template-tag", t["name"]]], value=values[t["name"]])
              for t in tags(spec["key"], spec["detail"])]
    result = api(f"/api/card/{dc['card_id']}/query", {"parameters": params})
    if result.get("status") != "completed":
        raise RuntimeError(f"Query monitoring belum berhasil: {spec['key']}; periksa log lokal.")
    data = result["data"]
    return [dict(zip((c["name"] for c in data["cols"]), row)) for row in data["rows"]]


def verify(api, specs, records):
    coll_id = collection(api)
    items = collection_items(api, coll_id)
    dashboard = one_named(items, DASHBOARD, "dashboard")
    if dashboard is None:
        raise RuntimeError("Dashboard monitoring belum ada; jalankan --apply dahulu.")
    dashboard = api(f"/api/dashboard/{dashboard['id']}")
    managed = {dc["card"]["name"]: dc for dc in dashboard["dashcards"] if dc.get("card_id")}
    assert len(managed) == 3, "Dashboard harus memiliki tiga card data."
    params_by_id = {parameter["id"]: parameter for parameter in dashboard["parameters"]}
    assert params_by_id["source_filter"]["values_query_type"] == "list"
    assert params_by_id["table_filter"]["values_query_type"] == "list"
    assert params_by_id["entity_filter"]["values_query_type"] == "list"
    assert params_by_id["entity_filter"]["values_source_type"] == "card"
    assert set(params_by_id["table_filter"]["values_source_config"]["values"]) == set(TABLES)
    entity_values = api(f"/api/dashboard/{dashboard['id']}/params/entity_filter/values").get("values", [])
    selectable_ids = {str(row[0]) for row in entity_values}
    assert all(identity in selectable_ids for _, identity in records)
    for spec in specs:
        dc = managed["CDC · " + spec["title"]]
        mappings = {m["parameter_id"] for m in dc["parameter_mappings"]}
        expected_tags = tags(spec["key"], spec["detail"])
        actual_tags = dc["card"]["dataset_query"]["stages"][0]["template-tags"]
        assert mappings == {t["name"] for t in expected_tags}
        assert all(t.get("required") for t in actual_tags)
        if spec["detail"]:
            entity_tag = next(t for t in actual_tags if t["name"] == "entity_filter")
            assert "default" not in entity_tag or entity_tag["default"] is None
            def forbidden(*args):
                raise AssertionError("Detail kosong tidak boleh mengirim query.")
            assert run_card(forbidden, dc, spec, "postgresql", "pelanggan") is None
    by_key = {s["key"]: s for s in specs}
    dc = lambda key: managed["CDC · " + by_key[key]["title"]]
    for source in ("postgresql", "mysql"):
        for table in ("pelanggan", "unit_voucher", "mutasi_saldo"):
            summary = run_card(api, dc("summary"), by_key["summary"], source, table)
            assert len(summary) <= 1
            if summary:
                assert all(summary[0][name] >= 0 for name in ("Data terkini", "Peristiwa valid", "Update", "Duplikat transport", "Gagal dibaca"))
                print(f"PASS summary source={source} table={table}; current={summary[0]['Data terkini']} valid_events={summary[0]['Peristiwa valid']}")
            else:
                print(f"PASS summary source={source} table={table}; no CDC rows yet")
    updates = unavailable = 0
    for source, identity in records:
        current = run_card(api, dc("current"), by_key["current"], source, "pelanggan", identity)
        history = run_card(api, dc("history"), by_key["history"], source, "pelanggan", identity)
        assert len(current) <= 1 and history, "Pilih ID pelanggan dengan histori yang tersimpan."
        assert all(row["ID record"] == identity for row in current + history)
        assert len(history) <= 200
        streams = {}
        for row in history:
            streams.setdefault((row["Topik"], row["Partisi"]), []).append(row["Offset"])
            if row["Kondisi data sebelum"] == "Tidak tersedia":
                assert row["Data sebelum"] is None
                unavailable += 1
            if row["Operasi"] == "Diubah":
                updates += 1
        assert all(offsets == sorted(offsets) for offsets in streams.values())
        print(f"PASS same-record source={source}; current={len(current)} versions={len(history)}")
    assert updates, "Pilih setidaknya satu ID dengan event update untuk memeriksa perubahan versi."
    for key in ("current", "history"):
        assert run_card(api, dc(key), by_key[key], "postgresql", "pelanggan", "not-a-uuid") == []
    print(f"PASS: three cards, required source/table, no detail request without ID, update_events={updates}, unavailable_before_checked={unavailable}")
    return dashboard["id"]


def record_argument(value):
    source, separator, identity = value.partition("=")
    if separator != "=" or source not in {"mysql", "postgresql"}:
        raise argparse.ArgumentTypeError("Gunakan SOURCE=UUID; SOURCE adalah mysql atau postgresql.")
    try:
        return source, str(uuid.UUID(identity))
    except ValueError:
        raise argparse.ArgumentTypeError("ID record harus UUID yang valid.") from None


def validate_plan(specs):
    assert len(specs) == 3 and {s["key"] for s in specs} == {"summary", "current", "history"}
    assert all(s["display"] == "table" for s in specs)
    assert set(re.findall(r"pemantauan\.(\w+)", " ".join(s["sql"] for s in specs))) == PUBLIC_VIEWS
    assert all(p.get("required") for p in parameters(0)[:2])
    assert set(TABLES) == {"pelanggan", "pesanan", "rincian_pesanan", "percobaan_pembayaran",
        "permintaan_pemenuhan", "percobaan_pemenuhan", "tujuan_pemenuhan", "detail_tujuan_isi_ulang",
        "layanan_digital", "produk_digital", "metode_pembayaran", "detail_produk_isi_ulang",
        "unit_voucher", "percobaan_penerbitan_voucher", "kode_voucher", "percobaan_pengiriman_voucher",
        "program_promo", "klaim_promo", "penggunaan_promo", "reseller", "harga_reseller",
        "rekening_saldo", "deposit_saldo", "percobaan_pembayaran_deposit", "mutasi_saldo"}
    for spec in specs:
        assert "{{source_filter}}" in spec["sql"] and "{{table_filter}}" in spec["sql"]
        assert "[[" not in spec["sql"]
        assert not re.search(r"\b(?:INSERT|UPDATE|DELETE|ALTER|DROP)\s", spec["sql"], re.IGNORECASE)
        if spec["detail"]:
            assert ENTITY_FILTER in spec["sql"] and all(t["required"] for t in tags(spec["key"], True))
            def forbidden(*args):
                raise AssertionError("Rencana detail tanpa ID tidak boleh mengirim query.")
            assert run_card(forbidden, {}, spec, "postgresql", "pelanggan") is None
    assert "LIMIT 200" in next(s for s in specs if s["key"] == "history")["sql"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Create/update only managed monitoring collection, cards, and dashboard.")
    parser.add_argument("--verify", action="store_true", help="Read/query-check the existing dashboard; supply --record for both sources.")
    parser.add_argument("--record", action="append", type=record_argument, default=[], metavar="SOURCE=UUID", help="Known customer ID for detail verification; repeat for mysql and postgresql.")
    args = parser.parse_args()
    if args.verify and {source for source, _ in args.record} != {"mysql", "postgresql"}:
        parser.error("--verify memerlukan --record mysql=UUID dan --record postgresql=UUID.")
    if args.record and not args.verify:
        parser.error("--record hanya dipakai bersama --verify.")
    specs = definitions()
    validate_plan(specs)
    if not (args.apply or args.verify):
        print(f"Plan only: {len(specs)} managed cards; no login, writes, or generated files.")
        print("Apply with --apply after views/grants exist. Verify with --verify --record mysql=UUID --record postgresql=UUID.")
        return
    client = Metabase()
    if args.apply:
        apply(client.api, specs)
    if args.verify:
        dashboard_id = verify(client.api, specs, args.record)
        print(f"Verified dashboard: {BASE}/dashboard/{dashboard_id}")


if __name__ == "__main__":
    main()
