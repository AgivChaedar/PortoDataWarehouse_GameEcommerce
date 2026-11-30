---
name: clickhouse-best-practices
description: Use when designing or reviewing ClickHouse tables, ORDER BY keys, data types, partitions, joins, ingestion, mutations, or query performance. Applies to ClickHouse OSS in this project.
metadata:
  source: ClickHouse/agent-skills
  source_commit: 356a8c1b9a7392adb389a132f5ad3fec38532a03
  license: Apache-2.0
---
# ClickHouse best practices

Use the relevant files under `references/rules/` when reviewing or designing ClickHouse SQL and configuration. These upstream rules are from ClickHouse Inc.; confirm version-sensitive details against the ClickHouse version and official docs used by this project.

## Scope and safety

- Review repository files and explain findings by default. Do not connect to a database, inspect credentials, or query live data unless the user explicitly asks for that operation.
- Treat sample thresholds as workload guidance, not universal requirements. Explain trade-offs for a local laptop/demo workload.
- Never run DDL, mutations, `OPTIMIZE`, or data writes as part of a review. Propose SQL for the user to inspect.
- Check the existing Compose config, schema and query patterns before proposing new engines, indexes, or materialized views.

## Focus areas

- For table design: primary/sort key, filter patterns, native types, nullability, partition cardinality and lifecycle.
- For queries: sort-key alignment, join semantics/algorithm and whether skipping indexes or materialized views are justified by measured workload.
- For ingestion: batching and async insert trade-offs; CDC updates/deletes must preserve source ordering/version semantics.
- Distinguish official rules from assumptions about workload. Ask for workload facts when a recommendation depends on them.

Relevant upstream rules are available in `references/rules/`. Official reference: https://clickhouse.com/docs/best-practices
