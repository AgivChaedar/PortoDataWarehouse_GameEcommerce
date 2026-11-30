---
name: airflow-authoring-dags
description: Use when creating, reviewing, or changing Apache Airflow DAGs and task dependencies for this project's local OSS Airflow setup.
metadata:
  source: astronomer/agents (authoring-dags)
  source_commit: 1ec1a1fa00efadd58037fc8bff4e06e707139fc5
  license: Apache-2.0
---
# Authoring Airflow DAGs

First inspect this repository's DAGs, Compose configuration, Airflow version, providers, and dependency pins. Propose the DAG shape and dependencies before implementing substantial new workflow behavior. Follow `references/best-practices.md` for scheduling, task boundaries, retries, idempotency, secrets, XCom, and performance.

## Local OSS constraints

- Do not assume Astro, the `af` CLI, an Astro deployment, or an Airflow MCP server exists. Use the project's pinned OSS Airflow interface and existing Compose service when appropriate.
- Do not print connection values, Variables, environment variables, or secrets. Refer to connection IDs and secret backends only.
- Keep continuous CDC outside scheduled Airflow polling when the project architecture assigns streaming to Debezium/Kafka. Use Airflow for bounded orchestration, checks, backfills or maintenance jobs that the design actually calls for.
- DAG parsing and local unit/static validation are distinct from triggering a run. Never trigger a DAG, deploy, pause/unpause, or change a live Airflow configuration unless the user explicitly requests that operation and the target is confirmed.
- Keep tasks idempotent and retries safe; avoid passing dataframes or large payloads through XCom.

No CLI, plugin, hook, or runtime dependency is included with this skill.
