"""Contract checks for generated monitoring SQL; live fixture check is SELECT-only."""

import re
import unittest

from bronze_source_columns import column_type, contract
from scope_a_monitoring import current_query, event_select, fixture_source, history_query, migration_sql, ordered_query, retired_views, summary_query, typed_columns, unique_query


class MonitoringContractTests(unittest.TestCase):
    def test_generic_views_cover_all_sources_and_only_customer_wrapper_remains(self):
        sql = migration_sql()
        for table, columns in contract().items():
            self.assertIn(f"FROM bronze.{table}", sql)
            self.assertIn(f"'{table}' AS tabel", sql)
            projection = typed_columns(columns)
            for name, kind in columns:
                self.assertIn(" AS `" + name + "`", projection)
                self.assertIn(column_type(kind).replace("'", "\\'"), projection)
        self.assertIn("CREATE OR REPLACE VIEW pemantauan.pelanggan_terkini\n", sql)
        self.assertEqual(len(retired_views()), 2 * len(contract()) + 2)
        self.assertNotIn("pemantauan.pelanggan_terkini", retired_views())
        self.assertIn("pemantauan.riwayat_pesanan", retired_views())
        for name in retired_views():
            self.assertNotIn(name, sql)

    def test_transport_dedup_precedes_history_and_current_selection(self):
        sql = migration_sql()
        self.assertIn("PARTITION BY sistem_sumber,tabel,topik,partisi,offset_kafka", unique_query("raw"))
        self.assertIn("FROM pemantauan.peristiwa_unik", sql)
        self.assertIn("operasi IN ('r','c','u','d') AND id_sumber IS NOT NULL", ordered_query("deduplicated"))
        self.assertIn("WHERE jumlah_aliran_identitas = 1", current_query("deduplicated"))
        self.assertTrue(current_query("deduplicated").endswith("AND terakhir.6 != 'd'"))
        self.assertIn("argMax(tuple(data_json,", current_query("deduplicated"))
        self.assertIn("count() AS jumlah_versi", current_query("deduplicated"))
        self.assertNotIn(" OVER ", current_query("deduplicated"))
        self.assertNotIn("peristiwa_urut", summary_query(contract()))
        self.assertNotIn("keadaan_terkini", summary_query(contract()))

    def test_unknown_before_and_partition_ambiguity_remain_explicit(self):
        sql = history_query("ordered")
        self.assertIn("CAST(NULL, 'Nullable(String)')", sql)
        self.assertIn("Ambigu lintas topik/partisi", sql)
        self.assertIn("Dari event sebelumnya dalam partisi yang sama", sql)
        self.assertIn("rekaman_sebelumnya.3 IN ('r','c','u')", sql)
        self.assertIn("tuple(isNull(nilai_sebelum[k])", sql)
        self.assertIn("if(operasi = 'd', ifNull(sebelum_json, data_json), data_json)", sql)
        self.assertIn("if(sistem_sumber = 'mysql'", event_select("pelanggan", contract()["pelanggan"]))

    def test_views_only_definer_security_and_same_record_history(self):
        sql = migration_sql()
        views = re.findall(r"CREATE OR REPLACE VIEW pemantauan\.(\w+)", sql)
        self.assertEqual(len(views), 8)
        self.assertEqual(len(views), len(set(views)))
        self.assertEqual(sql.count("SQL SECURITY DEFINER"), len(views))
        self.assertNotRegex(sql, r"\b(?:ALTER TABLE|DROP TABLE|CREATE TABLE|INSERT INTO|TRUNCATE|OPTIMIZE)\b")
        self.assertNotRegex(sql, r"(?i)\b(?:actor|aktor|pelaku_perubahan)\s+(?:AS|String)")
        self.assertIn("pemantauan.entitas_terkini", sql)
        self.assertNotIn("hubungan_pesanan", sql)
        self.assertNotIn("relasi_entitas", sql)
        self.assertNotIn("riwayat_pesanan", sql)

    def test_fixture_includes_delete_nullable_replay_and_second_source(self):
        sql, identities = fixture_source()
        self.assertEqual(len(identities), 5)
        self.assertIn("'mysql' AS sistem_sumber", sql)
        self.assertIn("'postgresql' AS sistem_sumber", sql)
        self.assertIn("'d' AS operasi", sql)
        self.assertIn('"catatan": null', sql)
        self.assertIn("toUInt64(1) AS partisi", sql)
        self.assertIn("'tombstone' AS jenis_pesan", sql)
        self.assertIn("'gagal_parse' AS jenis_pesan", sql)


if __name__ == "__main__":
    unittest.main()
