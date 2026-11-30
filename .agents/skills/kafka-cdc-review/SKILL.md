---
name: kafka-cdc-review
description: Use when reviewing Kafka topic, schema, Kafka Connect, or Debezium CDC configuration and reliability in this project.
metadata:
  sources: lensesio/agentic-engineering-for-apache-kafka
  source_commit: 8cee08b1681c38c1daef956ce8b3d9c515fde765
  license: MIT
---
# Kafka and CDC review

Review the files in the repository: Compose, connector JSON/YAML, topic declarations, schemas, Debezium configuration, and consumer configuration. Consult `references/topic-audit-rules.md` and `references/schema-compatibility-rules.md` where relevant. The references originate from Lenses.io's Kafka skills and are adapted here for file-based review.

## Review checklist

- Topics: partitions, keying, retention, compaction, replication factor in context of local versus production environment, and documented ownership.
- Schema evolution: identify compatibility mode assumptions, additions/removals/type changes/defaults, and producer/consumer rollout order. Do not claim compatibility without knowing the serialization format and configured policy.
- Connect/Debezium: connector class and version, snapshot mode, database/table filters, key and tombstone behavior, offset/config/status storage, schema history where applicable, retries, error handling/DLQ, and secret references. Check the specific connector's official docs at its pinned version.
- CDC correctness: preserve source identity, event key, ordering/version, delete semantics and replay behavior through Kafka into ClickHouse. Flag assumptions requiring evidence.

## Safety

- Local file/config inspection is the default. Do not connect to a Kafka cluster, query Schema Registry, list live consumer groups, or access secrets unless the user explicitly requests it.
- Never create/delete topics, register schemas, deploy/restart/alter connectors, produce messages, or replay data during review. Report proposed changes for review.
- Do not treat demo replication/retention settings as production recommendations. Distinguish local Compose settings from production availability requirements.
- Do not assume Lenses MCP, Confluent Cloud, Schema Registry, or a specific serializer is present.

This skill supplies review guidance only; it installs no Kafka tools or services.
