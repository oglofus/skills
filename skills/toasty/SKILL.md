---
name: toasty
description: >-
  Build, debug, or review Rust database code using the tokio-rs/toasty async ORM. Use for Toasty model derives, associations, generated queries, transactions, migrations, and driver-specific behavior.
license: MIT
---

# Toasty

Start with the target package's `Cargo.toml`, `Cargo.lock`, existing models, `Db::builder()`, driver URL scheme and migration directory. Confirm the active backend and the resolved ORM and CLI versions separately. Keep credentials out of output. Toasty generates methods from model attributes, and the engine checks capabilities against the selected driver. A successful build alone cannot verify either the schema or the executed query.

## Choose a workflow

| Task | Read |
| --- | --- |
| Connect a pool, register models, integrate with Topcoat, diagnose slow queries | [Setup and tracing](references/setup.md) |
| Define keys, indexes, column names, defaults or timestamps | [Models and indexes](references/models.md) |
| Choose a flattened embed, enum, document, opaque JSON, vector or deferred column | [Field storage](references/fields.md) |
| Load related data, prevent N+1 queries, reason about unlinking or cascades | [Relations](references/relations.md) |
| Filter, project, paginate or bind raw SQL | [Queries](references/queries.md) |
| Create, update, upsert or delete records | [Writes](references/writes.md) |
| Group operations, roll back, use savepoints or detect stale writers | [Transactions and concurrency](references/transactions.md) |
| Generate, inspect, apply or embed migration files, troubleshoot CLI version conflicts | [Schema changes](references/migrations.md) |
| Check SQLite, Turso, PostgreSQL, MySQL, MariaDB or DynamoDB behavior | [Backend differences](references/backends.md) |
| Check crate changelogs, trace the engine or contribute code and docs | [Architecture and contributing](references/internals.md) |
| Investigate proposed features or driver contracts | [Design documents](references/design.md) |

Use `#[derive(toasty::Model)]` for independently stored rows. Start reads from the narrowest generated key, index or relation scope. Use `.exec(&mut db).await?` for a builder, or pass `&mut tx` throughout a transaction. Keep ownership and authorization filters on updates and deletes. Inspect foreign-key nullability before unlinking. Use `db.push_schema().await?` on a fresh disposable database and reviewed migrations for persistent data.

## Find the matching source

These references cover the [README](https://github.com/tokio-rs/toasty/blob/main/README.md), [documentation at 0e1ac9d](https://github.com/tokio-rs/toasty/tree/0e1ac9d9b436467f3ba1b4c6dad7f8044039a235/docs), examples index, contributor guide and crate changelogs. The Rust examples target Toasty 0.12.0 with SQLite. Topic links follow `main`. For app code prefer the resolved release's [API](https://docs.rs/toasty/) and guide. Verify proposals against shipped code before using them.

Run [guide.py](scripts/guide.py) with Python 3.9+ from the app directory. Substitute the absolute skill directory for `$SKILL`.

```sh
python3 "$SKILL/scripts/guide.py" --list
python3 "$SKILL/scripts/guide.py" preloading-associations
python3 "$SKILL/scripts/guide.py" crates/toasty/CHANGELOG
python3 "$SKILL/scripts/guide.py" schema-management --fetch
```

The optional helper checks locked Cargo metadata offline. It prints a local original when available, otherwise a bundled summary with the path to its full reference and a source link. Toasty's published crate omits the guide directory. Use `--fetch` for the full upstream file on demand, `--checkout PATH` for a local Toasty source tree or `--manifest-path PATH` for another package. Without a resolved revision, the helper labels links to `main`.

## Verify the result

Check formatting, compile the changed targets and run focused tests on the intended driver. Exercise missing and duplicate records, relationship loading, pagination ties, rollback or conflicting updates as relevant. For schema changes verify both a clean install and an upgrade from representative existing rows. Report the versions and backends tested, and distinguish generated files from changes applied to a database.
