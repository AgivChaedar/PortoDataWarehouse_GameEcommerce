# Skill source record

Skills in this folder are project-scoped under `.agents/skills/`. The four data-engineering skills were reviewed and curated on 2026-10-02 for the local OSS stack. The two general dashboard/visualization skills were installed on 2026-10-21 from the same pinned source used in the 2026-10-20 dashboard redesign; their upstream files are unchanged. Project requirements and approved metric definitions take precedence over all skill guidance.

| Local skill | Upstream source and reviewed commit | License | Included |
|---|---|---|---|
| `clickhouse-best-practices` | [ClickHouse/agent-skills](https://github.com/ClickHouse/agent-skills) `356a8c1b9a7392adb389a132f5ad3fec38532a03` | Apache-2.0 | Curated table/query/ingestion rule markdown; excluded MCP connectivity/discovery rules, build tools and scripts. |
| `using-dbt-for-analytics-engineering` | [dbt-labs/dbt-agent-skills](https://github.com/dbt-labs/dbt-agent-skills) `168a2b0b92da59be88866257140907c206ff0e44` | Apache-2.0 | Analytics engineering guide references; removed CLI allowlist and Cloud/MCP assumptions. |
| `airflow-authoring-dags` | [astronomer/agents](https://github.com/astronomer/agents) `1ec1a1fa00efadd58037fc8bff4e06e707139fc5` | Apache-2.0 | DAG authoring best-practice reference; no Astro CLI, MCP, hooks, or executable dependencies. |
| `kafka-cdc-review` | [lensesio/agentic-engineering-for-apache-kafka](https://github.com/lensesio/agentic-engineering-for-apache-kafka) `8cee08b1681c38c1daef956ce8b3d9c515fde765` | MIT | Topic audit and schema compatibility reference; adapted for local, file-based Kafka/Debezium review. |

| `build-dashboard` | [openai/plugins](https://github.com/openai/plugins/tree/0722921d5542fc593105c27bd52630babd8b8c2a/plugins/data-analytics/skills/build-dashboard) `0722921d5542fc593105c27bd52630babd8b8c2a` | Not established; no root or data-analytics LICENSE file found in the reviewed tree. | Complete skill directory: SKILL.md, agents/openai.yaml, four BI/HTML/MCP/Streamlit specifications. |
| `visualize-data` | [openai/plugins](https://github.com/openai/plugins/tree/0722921d5542fc593105c27bd52630babd8b8c2a/plugins/data-analytics/skills/visualize-data) `0722921d5542fc593105c27bd52630babd8b8c2a` | Not established; do not claim MIT/Apache or redistribute without separate review. | Complete skill directory: SKILL.md, agents/openai.yaml, native-inline-visualizations reference. |

For the original four data-engineering skills, no upstream installer/script was run and the license files remain in their directories. For the dashboard skills, the trusted Codex skill-installer was attempted on 2026-10-21 but its archive request returned HTTP 429. All nine files were then fetched directly from raw.githubusercontent.com at the pinned commit, without executing upstream code or adding runtime dependencies. The three previously saved guide files matched their installed counterparts byte-for-byte before the duplicate docs/technical/references/dashboard-skills folder was removed.

Only the two skill directories are installed, not the entire Data Analytics plugin. References to other plugin packages/surfaces do not authorize installing dependencies, publishing content, expanding sources, changing metrics, or replacing Metabase. Follow docs/technical/23-dashboard-design-and-visualization.md for the project delivery boundary. Re-review source commits before upgrading these copies.

