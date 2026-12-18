"""Set up the local B-7 Game Commerce Analytics dashboard in Metabase.

Default mode is a plan only. --apply saves dashboard ID 4 after writing a local
baseline backup. Queries read Gold serving tables and leave other dashboards,
collections, and warehouse data untouched.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dashboards"))
from setup_scope_a_monitoring_dashboard import Metabase, collection_items  # noqa: E402

DASHBOARD_ID = 4
DASHBOARD_NAME = "Analitik Game Commerce"
DATABASE_ID = 2
COLLECTION_ID = 6
BACKUP = ROOT / ".secrets/backups/dashboard-4-before.json"
SOURCE = "sistem_sumber"
ITEM = "gold.game_commerce_item_terbayar"
ATTEMPT = "gold.game_commerce_percobaan_pembayaran"
FULFILL = "gold.game_commerce_item_pemenuhan"
QUEUE = "gold.antrean_pemenuhan_operasional"
FUNNEL = "gold.funnel_tahapan_pesanan"
PROMO = "gold.analisis_promo_harian"
FULFILL_DAILY = "gold.pemenuhan_harian"
REPEAT_30D = "gold.pembelian_ulang_kohor_30_hari"

TABS = ["Ringkasan Bisnis", "Analisis Produk", "Pembayaran & Pemenuhan", "Analisis Promo"]
CONTEXT_NOTES = {
    "product_performance": "**Membaca estimasi laba** · Laba hanya ditampilkan bila data biaya lengkap.",
    "low_margin_products": "**Produk untuk diperiksa** · Ambang margin 10% adalah acuan pemeriksaan. Produk dengan biaya belum lengkap tidak termasuk.",
    "funnel": "**Tahapan pesanan** · Mengikuti tanggal pesanan dibuat. Rasio terpenuhi dari dibayar melengkapi rasio dari dibuat; cohort terbaru punya waktu observasi lebih singkat.",
    "payment_methods": "**Analisis pembayaran** · Mengikuti tanggal percobaan pembayaran. Filter game dan denominasi tidak berlaku.",
    "promo_compare": "**Perbandingan promo** · Pilihan kode promo tidak membatasi tabel ini agar pesanan tanpa promo tetap dapat dibandingkan.",
    "promo_detail": "**Membaca hasil promo** · Margin belum mencakup seluruh biaya usaha. Pemakaian promo belum membuktikan tambahan penjualan.",
    "units_sold": "**Ranking unit** · Mengurutkan jumlah unit pada item order yang dibayar; peringkat unit berbeda dari peringkat nilai penjualan.",
    "retry_by_method": "**Retry pembayaran** · Order retry memiliki sedikitnya dua attempt pada metode yang sama; rasio memakai order yang mencoba metode itu sebagai penyebut.",
    "failure_reasons": "**Alasan gagal** · Hanya attempt gagal ditampilkan. Kode kosong dilabeli Belum tercatat; kode tidak menjelaskan sebab di luar data sumber.",
    "fulfillment_duration": "**Durasi selesai** · Dari permintaan ke sukses pertama, hanya untuk permintaan berhasil. Ini bukan SLA dan tidak mencakup antrean yang masih terbuka.",
    "repeat_cohort": "**Pembelian ulang** · Cohort pelanggan terdaftar; tingkat repeat 30 hari hanya untuk cohort matang. Checkout tamu tanpa ID pelanggan dikecualikan.",
}


def spec(key, title, tab, display, sql, fields=(), settings=None, description=""):
    settings = settings or {}
    original_title = title
    title = title.replace("(IDR)", "(Rp)").replace("Order", "Pesanan").replace("snapshot", "produk").replace("Sukses pembayaran", "Keberhasilan pembayaran").replace("Sukses pemenuhan", "Keberhasilan pemenuhan").replace("Funnel pesanan · kohort tanggal dibuat", "Tahapan pesanan berdasarkan tanggal dibuat").replace("Antrean unik per game / layanan", "Pesanan belum selesai per game / layanan")
    sql = sql.replace("(IDR)", "(Rp)")
    title = {"Rata-rata / order (Rp)": "Rata-rata nilai pesanan (Rp)", "Gagal": "Pembayaran gagal", "Kinerja produk dan cakupan biaya": "Kinerja produk", "Laba produk (Rp)": "Estimasi laba kotor (Rp)", "Laba promo (Rp)": "Estimasi laba kotor promo (Rp)", "Kandidat margin <10% · ambang ilustratif": "Produk dengan margin di bawah 10%", "Antrean pemenuhan · per item": "Rincian pesanan belum selesai"}.get(title, title)
    settings["column_settings"] = {json.dumps(json.loads(k), separators=(",", ":")): v for k, v in settings.get("column_settings", {}).items()}
    column_settings = settings["column_settings"]
    labels = re.findall(r"AS `([^`]+)`", sql)
    if display == "scalar":
        labels.append(title)
    for label in labels:
        if "IDR" in label or "(Rp)" in label:
            column_settings[json.dumps(["name", label], separators=(",", ":"))] = {
                "number_style": "decimal", "prefix": "Rp", "number_separators": ",.", "decimals": 0}
        elif "%" in label or any(word in label.lower() for word in ("margin", "cakupan", "keberhasilan", "terpenuhi (%)")):
            column_settings[json.dumps(["name", label], separators=(",", ":"))] = {
                "number_style": "percent", "decimals": 1}
    if display == "scalar":
        settings["scalar.compact_primary_number"] = False
        if "(Rp)" in title:
            settings["scalar.decimals"] = 0
    if key == "products_below_margin":
        for label in (title, "Jumlah produk"):
            column_settings[json.dumps(["name", label], separators=(",", ":"))] = {"number_style": "decimal", "decimals": 0}
    if display == "table":
        settings["table.pivot"] = False
    return dict(key=key, title=title, original_title=original_title, tab=tab, display=display,
                sql=sql, fields={name:(model,field) for name,model,field in fields},
                settings=settings, description=description)


def specs():
    common_item = (("date_filter", ITEM, "waktu_bayar"), ("source_filter", ITEM, SOURCE),
                   ("game_filter", ITEM, "nama_layanan"), ("denomination_filter", ITEM, "denominasi_saat_pesan"),
                   ("method_filter", ITEM, "nama_metode_pembayaran"))
    sales = f"FROM {ITEM} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]] [[AND {{{{method_filter}}}}]]"
    kpis = [
        ("paid_value", "Penjualan dibayar (IDR)", "sum(nilai_setelah_potongan)", "currency"),
        ("paid_orders", "Order dibayar", "uniqExact(id_pesanan)", "number"),
        ("aov", "Rata-rata / order (IDR)", "sum(nilai_setelah_potongan) / nullIf(uniqExact(id_pesanan), 0)", "currency"),
        ("gross_profit", "Laba kotor (IDR)", "if(countIf(biaya_snapshot IS NULL)=0, sum(estimasi_laba_kotor), NULL)", "currency"),
        ("gross_margin", "Margin kotor", "if(countIf(biaya_snapshot IS NULL)=0, sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0), NULL)", "percent"),
    ]
    result = []
    for i, (key, title, expression, fmt) in enumerate(kpis):
        result.append(spec(key, title, 0, "scalar", f"SELECT {expression} AS `{title}` {sales}", common_item,
                           {"column_settings": {json.dumps(["name", title]): {"number_style": fmt}}}))
    result += [
        spec("daily_value", "Nilai pesanan dibayar per hari", 0, "line",
             f"SELECT toDate(waktu_bayar,'Asia/Jakarta') AS tanggal_wib, sum(nilai_setelah_potongan) AS nilai_idr {sales} GROUP BY tanggal_wib ORDER BY tanggal_wib", common_item, {"graph.dimensions":["tanggal_wib"],"graph.metrics":["nilai_idr"],"graph.x_axis.title.text":"Tanggal (WIB)","graph.y_axis.title.text":"Nilai (IDR)"}),
        spec("daily_orders", "Pesanan dibayar per hari", 0, "line",
             f"SELECT toDate(waktu_bayar,'Asia/Jakarta') AS tanggal_wib, uniqExact(id_pesanan) AS pesanan {sales} GROUP BY tanggal_wib ORDER BY tanggal_wib", common_item, {"graph.dimensions":["tanggal_wib"],"graph.metrics":["pesanan"],"graph.x_axis.title.text":"Tanggal (WIB)","graph.y_axis.title.text":"Pesanan unik"}),
        spec("top_game_sales", "Top game / layanan menurut nilai dibayar", 0, "row",
             f"SELECT nama_layanan AS `Game / layanan`, sum(nilai_setelah_potongan) AS `Nilai dibayar (IDR)` {sales} GROUP BY nama_layanan ORDER BY `Nilai dibayar (IDR)` DESC LIMIT 10", common_item, {"graph.dimensions":["Game / layanan"],"graph.metrics":["Nilai dibayar (Rp)"],"graph.display_values":True}),
        spec("product_performance", "Kinerja produk dan cakupan biaya", 0, "table",
             f"SELECT nama_layanan AS `Game / layanan`, nama_produk_saat_pesan AS `Produk`, denominasi_saat_pesan AS `Denominasi`, uniqExact(id_pesanan) AS `Pesanan unik`, sum(nilai_setelah_potongan) AS `Nilai setelah diskon (IDR)`, sumIf(biaya_snapshot,biaya_snapshot IS NOT NULL) AS `Biaya tercatat (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Estimasi laba kotor (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL) AS `Margin (%)`, countIf(biaya_snapshot IS NOT NULL)/count() AS `Cakupan biaya (%)` {sales} GROUP BY nama_layanan,nama_produk_saat_pesan,denominasi_saat_pesan ORDER BY `Nilai setelah diskon (IDR)` DESC", common_item),
    ]
    product_metrics = [
        ("prod_sales", "Penjualan produk (IDR)", "sum(nilai_setelah_potongan)"),
        ("prod_profit", "Laba produk (IDR)", "if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL)"),
        ("prod_margin", "Margin produk", "if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL)"),
        ("prod_units", "Unit terjual", "sum(jumlah)"),
        ("prod_cost_coverage", "Cakupan biaya snapshot (%)", "countIf(biaya_snapshot IS NOT NULL)/count()"),
    ]
    for key, title, expression in product_metrics:
        result.append(spec(key, title, 1, "scalar", f"SELECT {expression} AS `{title}` {sales}", common_item))
    result += [
        spec("product_margin", "Estimasi margin per produk", 1, "bar",
             f"SELECT nama_layanan AS `Game / layanan`, nama_produk_saat_pesan AS `Produk`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL) AS `Margin estimasi (%)`, sum(nilai_setelah_potongan) AS `Nilai (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Laba estimasi (IDR)` {sales} GROUP BY nama_layanan,nama_produk_saat_pesan ORDER BY `Nilai (IDR)` DESC", common_item, {"graph.dimensions":["Produk"],"graph.metrics":["Margin estimasi (%)"]}),
        spec("low_margin_products", "Kandidat margin <10% · ambang ilustratif", 1, "table",
             f"SELECT nama_layanan AS `Game / layanan`, nama_produk_saat_pesan AS `Produk`, uniqExact(id_pesanan) AS `Order unik`, sum(nilai_setelah_potongan) AS `Nilai (IDR)`, sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0) AS `Margin estimasi (%)` {sales} GROUP BY nama_layanan,nama_produk_saat_pesan HAVING countIf(biaya_snapshot IS NULL)=0 AND sum(nilai_setelah_potongan)>0 AND sum(estimasi_laba_kotor)/sum(nilai_setelah_potongan)<0.10 ORDER BY `Nilai (IDR)` DESC", common_item,
             description="Ambang 10% adalah contoh pemeriksaan, bukan SLA atau klasifikasi kesehatan. Produk dengan biaya belum lengkap tidak dimasukkan."),
        spec("denomination_detail", "Produk dan denominasi", 1, "table",
             f"SELECT nama_layanan AS `Game / layanan`, nama_produk_saat_pesan AS `Produk`, denominasi_saat_pesan AS `Denominasi`, sum(jumlah) AS `Unit terjual`, uniqExact(id_pesanan) AS `Pesanan unik`, sum(nilai_setelah_potongan) AS `Nilai setelah diskon (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(biaya_snapshot),NULL) AS `Biaya snapshot (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Est. laba kotor (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL) AS `Est. margin (%)`, countIf(biaya_snapshot IS NULL) AS `Item tanpa biaya` {sales} GROUP BY nama_layanan,nama_produk_saat_pesan,denominasi_saat_pesan ORDER BY `Nilai setelah diskon (IDR)` DESC", common_item),
        spec("units_sold", "Ranking unit terjual", 1, "table",
             f"SELECT nama_layanan AS `Game / layanan`, nama_produk_saat_pesan AS `Produk`, denominasi_saat_pesan AS `Denominasi`, sum(jumlah) AS `Unit terjual`, uniqExact(id_pesanan) AS `Pesanan unik`, sum(nilai_setelah_potongan) AS `Nilai setelah diskon (Rp)` {sales} GROUP BY nama_layanan,nama_produk_saat_pesan,denominasi_saat_pesan ORDER BY `Unit terjual` DESC, `Nilai setelah diskon (Rp)` DESC", common_item),
        spec("units_sold_chart", "Top 10 produk terlaris menurut unit terjual", 1, "row",
             f"SELECT concat(nama_produk_saat_pesan, ' (', denominasi_saat_pesan, ')') AS `Produk & denominasi`, sum(jumlah) AS `Unit terjual` {sales} GROUP BY nama_produk_saat_pesan,denominasi_saat_pesan ORDER BY `Unit terjual` DESC LIMIT 10", common_item, {"graph.dimensions":["Produk & denominasi"],"graph.metrics":["Unit terjual"],"graph.display_values":True}),
    ]
    attempt_fields = (("date_filter", ATTEMPT, "waktu_percobaan"), ("source_filter", ATTEMPT, SOURCE),
                     ("method_filter", ATTEMPT, "nama_metode_pembayaran"))
    attempt_where = f"FROM {ATTEMPT} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{method_filter}}}}]]"
    result += [
        spec("payment_attempts", "Total percobaan bayar", 2, "scalar",
             f"SELECT count() AS `Total percobaan bayar` {attempt_where}", attempt_fields),
        spec("payment_success", "Sukses pembayaran", 2, "scalar",
             f"SELECT countIf(status_pembayaran='succeeded')/nullIf(count(),0) AS `Sukses (%)` {attempt_where}", attempt_fields),
        spec("payment_failures", "Gagal", 2, "scalar",
             f"SELECT countIf(status_pembayaran='failed') AS `Percobaan gagal` {attempt_where}", attempt_fields),
        spec("fulfillment_rate", "Sukses pemenuhan", 2, "scalar",
             f"SELECT countIf(seluruh_item_selesai)/nullIf(count(),0) AS `Terpenuhi (%)` FROM (SELECT semua_item.sistem_sumber, semua_item.id_pesanan, countIf(semua_item.terpenuhi)=count() AS seluruh_item_selesai FROM {FULFILL} AS semua_item INNER JOIN (SELECT DISTINCT sistem_sumber,id_pesanan FROM {FULFILL} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]] [[AND {{{{method_filter}}}}]]) AS pesanan_terpilih USING (sistem_sumber,id_pesanan) GROUP BY semua_item.sistem_sumber,semua_item.id_pesanan)",
             (("date_filter", FULFILL, "waktu_bayar"),("source_filter",FULFILL,SOURCE),("game_filter",FULFILL,"nama_layanan"),("denomination_filter",FULFILL,"denominasi"),("method_filter",FULFILL,"nama_metode_pembayaran"))),
        spec("funnel", "Funnel pesanan · kohort tanggal dibuat", 2, "table",
             f"SELECT tanggal_wib AS `Tanggal dibuat (WIB)`, sum(total_dibuat) AS `Dibuat`, sum(total_dibayar) AS `Dibayar`, sum(total_terpenuhi) AS `Terpenuhi`, sum(total_dibayar)/nullIf(sum(total_dibuat),0) AS `Dibayar (%)`, sum(total_terpenuhi)/nullIf(sum(total_dibuat),0) AS `Terpenuhi dari dibuat (%)`, sum(total_terpenuhi)/nullIf(sum(total_dibayar),0) AS `Terpenuhi dari dibayar (%)` FROM {FUNNEL} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] GROUP BY tanggal_wib ORDER BY tanggal_wib",
             (("date_filter",FUNNEL,"tanggal_wib"),("source_filter",FUNNEL,SOURCE))),
        spec("payment_methods", "Percobaan pembayaran per metode", 2, "bar",
             f"SELECT nama_metode_pembayaran AS `Metode`, count() AS `Percobaan`, countIf(status_pembayaran='succeeded') AS `Sukses`, countIf(status_pembayaran='failed') AS `Gagal`, countIf(status_pembayaran='pending') AS `Menunggu`, countIf(status_pembayaran='unknown') AS `Status tidak diketahui`, countIf(status_pembayaran='succeeded')/nullIf(count(),0) AS `Sukses (%)` {attempt_where} GROUP BY nama_metode_pembayaran ORDER BY `Percobaan` DESC", attempt_fields, {"graph.dimensions":["Metode"],"graph.metrics":["Sukses","Gagal"],"stackable.stack_type":"stacked","graph.display_values":True}),
         spec("queue_by_game", "Antrean unik per game / layanan", 2, "table",
              f"SELECT nama_layanan AS `Game / layanan`, uniqExact(id_pesanan) AS `Pesanan unik belum terpenuhi`, count() AS `Item belum terpenuhi`, uniqExactIf(id_pesanan,waktu_tunggu_menit>30) AS `Pesanan >30 menit (indikator)`, max(waktu_tunggu_menit) AS `Tunggu terlama (menit)`, max(waktu_snapshot_wib) AS `Snapshot (WIB)` FROM {QUEUE} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]] [[AND {{{{method_filter}}}}]] GROUP BY nama_layanan ORDER BY `Pesanan unik belum terpenuhi` DESC",
             (("date_filter",QUEUE,"waktu_bayar_wib"),("source_filter",QUEUE,SOURCE),("game_filter",QUEUE,"nama_layanan"),("denomination_filter",QUEUE,"denominasi"),("method_filter",QUEUE,"nama_metode_pembayaran"))),
        spec("queue_detail", "Antrean pemenuhan · per item", 2, "table",
             f"SELECT kode_pesanan AS `Kode pesanan`, nama_layanan AS `Game / layanan`, nama_produk AS `Produk`, denominasi AS `Denominasi`, jumlah_unit_terpenuhi AS `Unit selesai`, jumlah_unit_diharapkan AS `Unit diharapkan`, waktu_bayar_wib AS `Waktu bayar (WIB)`, waktu_tunggu_menit AS `Tunggu (menit)`, nama_metode_pembayaran AS `Metode`, status_pembayaran AS `Status pembayaran`, status_pemenuhan AS `Status pemenuhan`, waktu_permintaan_terakhir AS `Permintaan terakhir (WIB)`, waktu_snapshot_wib AS `Snapshot (WIB)` FROM {QUEUE} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]] [[AND {{{{method_filter}}}}]] ORDER BY waktu_tunggu_menit DESC",
             (("date_filter",QUEUE,"waktu_bayar_wib"),("source_filter",QUEUE,SOURCE),("game_filter",QUEUE,"nama_layanan"),("denomination_filter",QUEUE,"denominasi"),("method_filter",QUEUE,"nama_metode_pembayaran"))),
    ]
    promo_fields = (("date_filter",ITEM,"waktu_bayar"),("source_filter",ITEM,SOURCE),("game_filter",ITEM,"nama_layanan"),("denomination_filter",ITEM,"denominasi_saat_pesan"),("promo_filter",ITEM,"nama_promo"))
    promo_where = f"FROM {ITEM} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]] [[AND {{{{promo_filter}}}}]]"
    promo_kpis = [
        ("promo_orders", "Order promo", "uniqExactIf(id_pesanan,kelompok_promo='Dengan Promo')"),
        ("promo_discount", "Diskon promo (IDR)", "sumIf(potongan_item,kelompok_promo='Dengan Promo')"),
        ("promo_sales", "Penjualan promo (IDR)", "sumIf(nilai_setelah_potongan,kelompok_promo='Dengan Promo')"),
        ("promo_profit", "Laba promo (IDR)", "if(countIf(kelompok_promo='Dengan Promo' AND biaya_snapshot IS NULL)=0,sumIf(estimasi_laba_kotor,kelompok_promo='Dengan Promo'),NULL)"),
        ("promo_margin", "Margin promo", "if(countIf(kelompok_promo='Dengan Promo' AND biaya_snapshot IS NULL)=0,sumIf(estimasi_laba_kotor,kelompok_promo='Dengan Promo')/nullIf(sumIf(nilai_setelah_potongan,kelompok_promo='Dengan Promo'),0),NULL)"),
    ]
    for key, title, expression in promo_kpis:
        result.append(spec(key,title,3,"scalar",f"SELECT {expression} AS `{title}` {promo_where}",promo_fields))
    compare = f"FROM {ITEM} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] [[AND {{{{game_filter}}}}]] [[AND {{{{denomination_filter}}}}]]"
    result += [
        spec("promo_compare_chart", "Perbandingan penjualan dan laba: dengan promo vs tanpa promo", 3, "bar",
             f"SELECT kelompok_promo AS `Kelompok promo`, sum(nilai_setelah_potongan) AS `Nilai setelah diskon (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Est. laba kotor (IDR)` {compare} GROUP BY kelompok_promo ORDER BY kelompok_promo",
             (("date_filter",ITEM,"waktu_bayar"),("source_filter",ITEM,SOURCE),("game_filter",ITEM,"nama_layanan"),("denomination_filter",ITEM,"denominasi_saat_pesan")),
             {"graph.dimensions":["Kelompok promo"],"graph.metrics":["Nilai setelah diskon (Rp)","Est. laba kotor (Rp)"],"graph.display_values":True},
             description="Pilihan promo sengaja tidak diterapkan agar kelompok non-promo tetap menjadi pembanding."),
        spec("promo_detail_chart", "Penjualan dan diskon per program promo", 3, "row",
             f"SELECT coalesce(nullIf(nama_promo,''),'Tanpa nama') AS `Promo`, sum(nilai_setelah_potongan) AS `Penjualan promo (IDR)` {promo_where} AND kelompok_promo='Dengan Promo' GROUP BY nama_promo ORDER BY `Penjualan promo (IDR)` DESC LIMIT 10",
             promo_fields, {"graph.dimensions":["Promo"],"graph.metrics":["Penjualan promo (Rp)"],"graph.display_values":True}),
        spec("promo_compare", "Promo dibanding tanpa promo", 3, "table",
             f"SELECT kelompok_promo AS `Kelompok promo`, uniqExact(id_pesanan) AS `Pesanan unik`, sum(potongan_item) AS `Diskon item (IDR)`, sum(nilai_setelah_potongan) AS `Nilai setelah diskon (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Est. laba kotor (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL) AS `Est. margin (%)`, countIf(biaya_snapshot IS NOT NULL)/count() AS `Cakupan biaya (%)` {compare} GROUP BY kelompok_promo ORDER BY kelompok_promo", (("date_filter",ITEM,"waktu_bayar"),("source_filter",ITEM,SOURCE),("game_filter",ITEM,"nama_layanan"),("denomination_filter",ITEM,"denominasi_saat_pesan")), description="Pilihan promo sengaja tidak diterapkan agar kelompok non-promo tetap menjadi pembanding."),
        spec("promo_detail", "Rincian promo dan biaya", 3, "table",
             f"SELECT nama_promo AS `Promo`, kode_promo AS `Kode`, uniqExact(id_pesanan) AS `Pesanan unik`, sum(potongan_item) AS `Diskon item (IDR)`, sum(nilai_setelah_potongan) AS `Penjualan setelah diskon (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor),NULL) AS `Est. laba kotor (IDR)`, if(countIf(biaya_snapshot IS NULL)=0,sum(estimasi_laba_kotor)/nullIf(sum(nilai_setelah_potongan),0),NULL) AS `Est. margin (%)`, any(penanggung_diskon) AS `Penanggung diskon`, countIf(biaya_snapshot IS NOT NULL)/count() AS `Cakupan biaya (%)` {promo_where} GROUP BY nama_promo,kode_promo ORDER BY `Pesanan unik` DESC", promo_fields),
    ]
    by_key = {item["key"]: item for item in result}
    by_key["product_margin"]["settings"]["graph.x_axis.axis_enabled"] = True
    by_key["product_margin"]["settings"]["graph.y_axis.axis_enabled"] = True
    by_key["product_margin"]["settings"]["graph.display_values"] = True
    by_key["product_margin"]["display"] = "row"
    by_key["product_margin"]["settings"].update({"graph.show_goal": True, "graph.goal_value": 0.10, "graph.goal_label": "Acuan pemeriksaan 10%"})
    payment_volume = dict(by_key["payment_methods"], key="payment_method_detail",
                          title="Rincian pembayaran per metode", original_title="Rincian pembayaran per metode",
                          display="table", settings={"table.pivot": False, "column_settings": by_key["payment_methods"]["settings"].get("column_settings", {})})
    result.append(payment_volume)
    funnel_where = f"FROM {FUNNEL} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]]"
    result.append(spec("funnel_visual", "Perjalanan pesanan", 2, "funnel",
        f"SELECT tupleElement(tahap,1) AS `Tahap`, tupleElement(tahap,2) AS `Pesanan` FROM (SELECT sum(total_dibuat) AS dibuat, sum(total_dibayar) AS dibayar, sum(total_terpenuhi) AS terpenuhi {funnel_where}) ARRAY JOIN [('Dibuat',dibuat),('Dibayar',dibayar),('Dipenuhi',terpenuhi)] AS tahap",
        (("date_filter",FUNNEL,"tanggal_wib"),("source_filter",FUNNEL,SOURCE)),
        {"funnel.dimension":"Tahap", "funnel.metric":"Pesanan"},
        "Pesanan yang dibuat pada periode terpilih, lalu sudah dibayar dan dipenuhi. Filter game, denominasi, dan metode tidak berlaku."))
    result.append(spec("payment_failure_rate", "Persentase percobaan gagal", 2, "scalar",
        f"SELECT countIf(status_pembayaran='failed')/nullIf(count(),0) AS `Gagal (%)` {attempt_where}", attempt_fields,
        description="Percobaan gagal dibagi seluruh attempt pada filter sumber dan waktu attempt yang sama; pending tetap di penyebut."))
    result.append(spec("retry_by_method", "Retry pesanan per metode", 2, "table",
        f"WITH order_method AS (SELECT id_pesanan, coalesce(nullIf(nama_metode_pembayaran,''),'Belum diketahui') AS nama_metode_pembayaran, count() AS jumlah_attempt {attempt_where} GROUP BY id_pesanan,nama_metode_pembayaran) SELECT nama_metode_pembayaran AS `Metode`, count() AS `Pesanan mencoba`, countIf(jumlah_attempt>=2) AS `Pesanan retry`, countIf(jumlah_attempt>=2)/nullIf(count(),0) AS `Rasio retry (%)` FROM order_method GROUP BY nama_metode_pembayaran ORDER BY `Pesanan retry` DESC",
        attempt_fields, description="Order retry memiliki sedikitnya dua attempt pada metode yang sama; rasio = order retry / order yang mencoba metode."))
    result.append(spec("failure_reasons", "Kode alasan gagal per metode", 2, "table",
        f"SELECT coalesce(nullIf(kode_alasan_gagal,''),'Belum tercatat') AS `Kode alasan`, coalesce(nullIf(nama_metode_pembayaran,''),'Belum diketahui') AS `Metode`, count() AS `Percobaan gagal`, uniqExact(id_pesanan) AS `Pesanan dengan gagal` {attempt_where} AND status_pembayaran='failed' GROUP BY `Kode alasan`,`Metode` ORDER BY `Percobaan gagal` DESC",
        attempt_fields, description="Hanya attempt berstatus gagal; kode null/kosong ditampilkan sebagai Belum tercatat."))
    duration_fields = (("date_filter",FULFILL_DAILY,"tanggal_wib"),("source_filter",FULFILL_DAILY,SOURCE))
    result.append(spec("fulfillment_duration", "Durasi pemenuhan berhasil", 2, "line",
        f"SELECT tanggal_wib AS `Tanggal permintaan (WIB)`, rata_durasi_sukses_ms/60000 AS `Rata-rata (menit)`, median_durasi_sukses_ms/60000 AS `Median (menit)` FROM {FULFILL_DAILY} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] ORDER BY tanggal_wib",
        duration_fields, {"graph.dimensions":["Tanggal permintaan (WIB)"],"graph.metrics":["Rata-rata (menit)","Median (menit)"]},
        "Durasi dari waktu permintaan sampai sukses pertama; hanya item/pemenuhan berhasil."))
    repeat_fields = (("date_filter",REPEAT_30D,"bulan_kohor_wib"),("source_filter",REPEAT_30D,SOURCE))
    result.append(spec("repeat_cohort", "Pembelian ulang per cohort 30 hari", 0, "table",
        f"SELECT bulan_kohor_wib AS `Bulan cohort (WIB)`, pelanggan_kohor AS `Pelanggan pertama kali`, pelanggan_repeat_30_hari AS `Pelanggan repeat 30 hari`, tingkat_repeat_30_hari AS `Tingkat repeat 30 hari (%)`, if(kohor_matang,'Matang','Belum matang') AS `Status cohort` FROM {REPEAT_30D} WHERE 1=1 [[AND {{{{date_filter}}}}]] [[AND {{{{source_filter}}}}]] ORDER BY bulan_kohor_wib",
        repeat_fields, description="Cohort pelanggan terdaftar menurut pembayaran pertama; tingkat repeat kosong untuk cohort yang belum matang 30 hari."))
    performance = by_key["product_performance"]
    detail_sql = performance["sql"].split(" ORDER BY ", 1)[0]
    total_sql = detail_sql.split(" GROUP BY ", 1)[0].replace("nama_layanan AS `Game / layanan`", "'Total / Margin agregat' AS `Game / layanan`").replace("nama_produk_saat_pesan AS `Produk`", "'' AS `Produk`").replace("denominasi_saat_pesan AS `Denominasi`", "'' AS `Denominasi`")
    performance["sql"] = detail_sql + " UNION ALL " + total_sql
    by_key["payment_success"]["description"] = "Bagian percobaan pembayaran yang berhasil; pending dan status unknown tetap terlihat dalam jumlah attempt total, bukan disatukan ke gagal. Filter game dan denominasi tidak berlaku untuk kartu ini."
    by_key["funnel"]["description"] = "Pesanan dikelompokkan menurut tanggal dibuat. Rasio terpenuhi ditampilkan terhadap dibuat dan dibayar; cutoff cohort terbaru perlu diperhatikan. Filter game, denominasi, dan metode pembayaran tidak berlaku untuk tabel ini."
    by_key["denomination_detail"]["description"] = "Laba hanya ditampilkan jika data biaya lengkap. Satu pesanan dapat memuat beberapa produk."
    by_key["promo_detail"]["description"] = "Margin menggambarkan transaksi yang memakai promo; belum membuktikan tambahan penjualan akibat promo. Penanggung diskon belum tercatat."
    result = [item for item in result if item["key"] not in ("gross_profit", "gross_margin", "prod_cost_coverage")]
    for key in ("payment_success", "fulfillment_rate"):
        item = dict(by_key[key], key="summary_" + key, tab=0)
        result.insert(3, item)
    low = by_key["low_margin_products"]
    result.append(spec("products_below_margin", "Jumlah produk bermargin di bawah 10%", 1, "scalar",
                       "SELECT count() AS `Jumlah produk` FROM (" + low["sql"] + ")", common_item,
                       description="Ambang pemeriksaan 10%. Produk dengan biaya belum lengkap tidak termasuk."))
    by_key["low_margin_products"]["sql"] = by_key["low_margin_products"]["sql"].replace(" AS `Nilai (Rp)`, sum(estimasi_laba_kotor)/", " AS `Nilai (Rp)`, sum(estimasi_laba_kotor) AS `Estimasi laba kotor (Rp)`, sum(estimasi_laba_kotor)/")
    queue = by_key["queue_by_game"]
    result.append(dict(queue, key="summary_queue", tab=0, title="Pesanan yang perlu ditindaklanjuti", original_title="Pesanan yang perlu ditindaklanjuti"))
    CONTEXT_NOTES["summary_queue"] = "**Perhatian operasional** · Periksa pesanan dengan waktu tunggu terlama. Penanda 30 menit adalah acuan pemeriksaan, bukan janji layanan."
    payment_volume["sql"] = payment_volume["sql"].replace(" AS `Sukses (%)`", " AS `Sukses (%)`, countIf(status_pembayaran='failed')/nullIf(count(),0) AS `Gagal (%)`, countIf(status_pembayaran='unknown') AS `Status tidak diketahui`")
    payment_volume["settings"]["column_settings"][json.dumps(["name", "Gagal (%)"], separators=(",", ":"))] = {"number_style":"percent", "decimals":1}
    by_key["aov"]["description"] = "Nilai dibayar dibagi pesanan. Saat produk dipilih, angka menunjukkan rata-rata nilai produk terpilih per pesanan."
    for key, note in CONTEXT_NOTES.items():
        if key in by_key and not by_key[key]["description"]:
            by_key[key]["description"] = note.replace("**", "")
    queue_where = queue["sql"].split(" FROM ", 1)[1].split(" GROUP BY ", 1)[0]
    result.append(spec("unfulfilled_2", "Pesanan dibayar belum selesai", 2, "scalar",
                       "SELECT uniqExact(id_pesanan) AS `Pesanan` FROM " + queue_where,
                       tuple((name, model, field) for name, (model, field) in queue["fields"].items()),
                       description="Pesanan yang telah dibayar dan masih menunggu penyelesaian."))
    active_keys = {key for items in TAB_LAYOUT.values() for key, _, _ in items}
    return sorted((item for item in result if item["key"] in active_keys), key=lambda item: (item["tab"], item["display"] != "scalar"))


TAB_LAYOUT = {
    0: [
        ("paid_value", 5, 4), ("paid_orders", 5, 4), ("aov", 5, 4), ("summary_payment_success", 5, 4), ("summary_fulfillment_rate", 4, 4),
        ("daily_value", 12, 7), ("daily_orders", 12, 7),
        ("top_game_sales", 12, 7), ("summary_queue", 12, 7),
        ("product_performance", 24, 8),
    ],
    1: [
        ("prod_sales", 5, 4), ("prod_profit", 5, 4), ("prod_margin", 5, 4), ("prod_units", 5, 4), ("products_below_margin", 4, 4),
        ("product_margin", 12, 7), ("low_margin_products", 12, 7),
        ("units_sold_chart", 24, 7),
        ("denomination_detail", 24, 8),
    ],
    2: [
        ("payment_attempts", 5, 4), ("payment_success", 5, 4), ("payment_failures", 5, 4), ("fulfillment_rate", 5, 4), ("unfulfilled_2", 4, 4),
        ("funnel_visual", 12, 7), ("payment_methods", 12, 7),
        ("fulfillment_duration", 12, 7), ("failure_reasons", 12, 7),
        ("queue_detail", 24, 8),
    ],
    3: [
        ("promo_orders", 5, 4), ("promo_discount", 5, 4), ("promo_sales", 5, 4), ("promo_profit", 5, 4), ("promo_margin", 4, 4),
        ("promo_compare_chart", 12, 7), ("promo_detail_chart", 12, 7),
        ("promo_detail", 24, 8),
    ],
}


def build_dashcards(plan, saved_cards, tab_ids):
    dashcards, pos = [], 0
    by_key = {s["key"]: s for s in plan}
    for tab_index in range(4):
        col, row, row_height = 0, 0, 0
        for key, width, height in TAB_LAYOUT[tab_index]:
            if key not in by_key:
                raise RuntimeError(f"Kartu layout tidak ditemukan di plan: {key}")
            card_id, mappings = saved_cards[key]
            if col + width > 24:
                row += row_height
                col = 0
                row_height = 0
            dashcards.append({
                "id": -(pos + 1), "card_id": card_id, "row": row, "col": col,
                "size_x": width, "size_y": height, "dashboard_tab_id": tab_ids[tab_index],
                "series": [], "visualization_settings": {}, "parameter_mappings": mappings,
            })
            pos += 1
            col += width
            row_height = max(row_height, height)
            if col >= 24:
                row += row_height
                col = 0
                row_height = 0
        if col:
            row += row_height
    return dashcards


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Backup dashboard 4 lalu terapkan layout/kartu B-7.")
    parser.add_argument("--verify", action="store_true", help="Jalankan query kartu tersimpan dengan filter default.")
    args = parser.parse_args()
    plan = specs()
    if len({s['key'] for s in plan}) != len(plan):
        raise SystemExit("Kunci kartu duplikat.")
    print(f"B-7: {len(plan)} kartu, 4 tab; target dashboard ID {DASHBOARD_ID}; mode=" + ("verify" if args.verify else "apply" if args.apply else "plan"))
    if not (args.apply or args.verify):
        for item in plan:
            print(f"  Tab {item['tab']+1}: {item['title']} [{item['display']}]")
        print("Run --apply to save a backup and update dashboard 4; --verify checks current cards.")
        return
    client = Metabase()
    dashboard = client.api(f"/api/dashboard/{DASHBOARD_ID}")
    if dashboard.get("id") != DASHBOARD_ID or dashboard.get("collection_id") != COLLECTION_ID:
        raise RuntimeError("Target dashboard/collection tidak cocok; tidak ada perubahan.")
    if args.verify:
        if len(dashboard.get("tabs", [])) != 4:
            raise RuntimeError("Dashboard belum berisi empat tab B-7.")
        cards = {c.get("name"):c for c in collection_items(client.api, COLLECTION_ID)
                 if c.get("model")=="card" and not c.get("archived")}
        current_names = {dc.get("card",{}).get("name") for dc in dashboard.get("dashcards",[]) if dc.get("card_id")}
        for i, item in enumerate(plan, 1):
            card = cards.get(item["title"])
            if card is None or item["title"] not in current_names:
                raise RuntimeError("Kartu B-7 belum lengkap: " + item["key"])
            result = client.api(f"/api/card/{card['id']}/query", {"parameters":[]}, "POST")
            if result.get("status") != "completed":
                raise RuntimeError("Query verifikasi gagal: " + item["key"])
            print(f"[{i:02d}/{len(plan)}] Query kartu OK: {item['title']}", flush=True)
        print(f"\nSukses: Seluruh {len(plan)} kartu query B-7 dan 4 tab Metabase terverifikasi tanpa error.")
        return
    if not BACKUP.exists():
        if not BACKUP.parent.is_dir():
            raise RuntimeError(f"Direktori backup tidak ada; menolak membuat folder baru: {BACKUP.parent}")
        BACKUP.write_text(json.dumps(dashboard, ensure_ascii=False, indent=2), encoding="utf-8")
    db_tables = client.api(f"/api/database/{DATABASE_ID}/metadata?include_tables=true")
    tables = {t["name"]: t for t in db_tables.get("tables", []) if t.get("schema") == "gold"}
    table_ids = {name: tables[name.split(".",1)[1]]["id"] for name in
                 (ITEM, ATTEMPT, FULFILL, QUEUE, FUNNEL, PROMO, FULFILL_DAILY, REPEAT_30D)
                 if name.split(".",1)[1] in tables}
    if len(table_ids) != 8:
        raise RuntimeError("Metadata Gold belum lengkap; dashboard tidak diubah.")
    field_meta = {}
    for model, table_id in table_ids.items():
        table = client.api(f"/api/table/{table_id}/query_metadata")
        field_meta[model] = {f["name"]: f for f in table.get("fields", [])}
    saved_cards = {}
    for item in plan:
        tags = []
        mappings = []
        for name, (model, field_name) in item["fields"].items():
            field = field_meta[model][field_name]
            base_type = field["base_type"]
            tag = {"type": "dimension", "dimension": ["field", {
                "lib/uuid": str(uuid.uuid5(uuid.NAMESPACE_URL, "porto-b7:" + item["key"] + ":" + name)),
                "base-type": base_type, "effective-type": field.get("effective_type", base_type)}, field["id"]],
                "widget-type": "date/range" if name == "date_filter" else "category",
                "id": str(uuid.uuid5(uuid.NAMESPACE_URL, "porto-b7-tag:" + item["key"] + ":" + name)),
                "name": name, "display-name": {"date_filter":"Rentang tanggal (WIB)","source_filter":"Sistem sumber",
                "game_filter":"Game / layanan","denomination_filter":"Denominasi","method_filter":"Metode pembayaran",
                "promo_filter":"Promo"}[name], "required": False}
            tags.append(tag)
            mappings.append({"parameter_id": name, "card_id": None,
                             "target": ["dimension", ["template-tag", name]]})
        query = {"database": DATABASE_ID, "lib/type": "mbql/query", "stages": [
            {"lib/type": "mbql.stage/native", "native": item["sql"], "template-tags": tags}]}
        payload = {"name": item["title"], "description": item["description"] or "Data simulasi bisnis; laba dan margin tersedia sesuai cakupan data biaya.",
                   "collection_id": COLLECTION_ID, "display": item["display"], "dataset_query": query,
                   "visualization_settings": item["settings"]}
        old = next((c for c in collection_items(client.api, COLLECTION_ID)
                    if c.get("model") == "card" and c.get("name") in (item["title"], item["original_title"]) and not c.get("archived")), None)
        card = client.api(f"/api/card/{old['id']}", payload, "PUT") if old else client.api("/api/card", payload)
        for mapping in mappings:
            mapping["card_id"] = card["id"]
        saved_cards[item["key"]] = (card["id"], mappings)
    for item in plan:
        card_id, _ = saved_cards[item["key"]]
        result = client.api(f"/api/card/{card_id}/query", {"parameters":[]}, "POST")
        if result.get("status") != "completed":
            raise RuntimeError("Preflight query kartu gagal: " + item["key"])
    parameters = [
        {"id":"date_filter","name":"Rentang tanggal (WIB)","slug":"rentang_tanggal_wib","type":"date/range"},
        {"id":"source_filter","name":"Sistem sumber","slug":"sistem_sumber","type":"category","default":["mysql"],"required":True,"isMultiSelect":False,"values_query_type":"list","values_source_type":"static-list","values_source_config":{"values":["mysql","postgresql"]}},
    ]
    option_fields = {"game_filter":(ITEM,"nama_layanan"),"denomination_filter":(ITEM,"denominasi_saat_pesan"),
                     "method_filter":(ATTEMPT,"nama_metode_pembayaran"),"promo_filter":(ITEM,"nama_promo")}
    for key, label, slug in (("game_filter","Game / layanan","game_layanan"),("denomination_filter","Denominasi","denominasi"),
                             ("method_filter","Metode pembayaran","metode_pembayaran"),("promo_filter","Promo","promo")):
        field_model, field_name = option_fields[key]
        table_name = field_model.split(".",1)[1]
        helper_name = "B-7 · Pilihan " + label
        helper_sql = (f"SELECT DISTINCT toString({field_name}) AS `label`, toString({field_name}) AS `value` "
                      f"FROM {field_model} WHERE {field_name} IS NOT NULL AND toString({field_name}) != '' ORDER BY `label`")
        helper_query = {"database":DATABASE_ID,"type":"native","native":{"query":helper_sql}}
        helper = next((c for c in collection_items(client.api,COLLECTION_ID)
                       if c.get("model")=="card" and c.get("name")==helper_name and not c.get("archived")),None)
        helper_payload = {"name":helper_name,"description":"Sumber nilai filter B-7.","collection_id":COLLECTION_ID,
                          "display":"table","dataset_query":helper_query,"visualization_settings":{}}
        helper_saved = client.api(f"/api/card/{helper['id']}",helper_payload,"PUT") if helper else client.api("/api/card",helper_payload)
        helper_result = client.api(f"/api/card/{helper_saved['id']}/query",{"parameters":[]},"POST")
        if helper_result.get("status") != "completed":
            raise RuntimeError("Daftar pilihan filter gagal: " + key)
        parameters.append({"id":key,"name":label,"slug":slug,"type":"category","isMultiSelect":True,
                           "values_query_type":"list","values_source_type":"card",
                           "values_source_config":{"card_id":helper_saved["id"],
                               "value_field":["field","value",{"base-type":"type/Text"}],
                               "label_field":["field","label",{"base-type":"type/Text"}]}})
    description = ("Penjualan, produk, pembayaran, pemenuhan, dan promo. Data simulasi bisnis. "
                   "Pilih satu sumber data untuk analisis.")
    client.api(f"/api/dashboard/{DASHBOARD_ID}", {"name":DASHBOARD_NAME,"collection_id":COLLECTION_ID,
        "description":description,"parameters":parameters}, "PUT")
    existing_tabs = {t["name"]: t["id"] for t in dashboard.get("tabs", [])}
    tab_ids = [existing_tabs.get(name, -(i + 1)) for i, name in enumerate(TABS)]
    dashcards = build_dashcards(plan, saved_cards, tab_ids)
    client.api(f"/api/dashboard/{DASHBOARD_ID}/cards", {"cards":dashcards,
        "tabs":[{"id":tab_ids[i],"name":TABS[i],"position":i} for i in range(4)]}, "PUT")
    final = client.api(f"/api/dashboard/{DASHBOARD_ID}")
    if len(final.get("tabs", [])) != 4 or len(final.get("dashcards", [])) != len(dashcards):
        raise RuntimeError("Jumlah tab/kartu sesudah penerapan tidak sesuai.")
    print(f"Applied and query-checked {len(plan)} cards across 4 tabs: {final.get('name')}")
    print(f"Backup: {BACKUP}")
if __name__ == "__main__":
    main()
