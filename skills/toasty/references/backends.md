# Driver selection and portability

Match the Cargo feature, URL scheme and migration flavor. Recheck types, locking, generated values, filtering and ordering on every supported backend. Inspect the selected driver's capabilities before using optional operations.

## SQLite

Use [SQLite](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/sqlite.md) with `sqlite` and `sqlite::memory:` for disposable tests or `sqlite:./app.db` for a file relative to the running process. The in-memory pool has one connection. Foreign keys are on by default and the default busy timeout is five seconds. Choose a journal mode explicitly if needed. Observe lock contention with multiple file-backed connections.

- UUIDs use blobs and integers are signed. Bound unsigned values by `i64::MAX`. Decimal text needs care for numeric comparisons. Enforce required text lengths in application validation. Inspect actual DDL before relying on type modifiers.
- `.like` folds ASCII case by default. `.starts_with` is case-sensitive. `.ilike` is unsupported. Array predicates can scan a JSON value.
- Test migrations on populated copies. A change to a column type or nullability can require a replacement table, data copy and index recreation. Check foreign keys after the rebuild.

## Turso

[Turso](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/turso.md) uses `turso::memory:` or `turso:./app.db` with feature `turso`. In-memory connections share the database through the driver. Start from SQLite's type mappings and review Turso exceptions. In particular, the `main` guide documents `json` for `Json<T>`. Verify the pinned release's mapping before changing an existing column.

`.concurrent_writes()` enables MVCC and can change the default transaction start to `BEGIN CONCURRENT`. Explicit `Deferred` requests classic `BEGIN`. Test concurrent updates and handle conflicts. For replicas use Toasty's `turso-sync` or the direct driver's `sync` feature and a configured driver. Call `pull().await?` and `push().await?` deliberately. `turso-serverless` is a separate feature. Avoid logging tokens.

## PostgreSQL

Use [PostgreSQL](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/postgresql.md) with `postgresql` and `postgres://` or `postgresql://`. Check the driver's TLS features and certificate configuration for `sslmode=verify-full`. Use `$1` parameters. Supported operations include targeted upserts, returning, `.ilike`, arrays and JSONB. Check the mapping for custom enums and their declared ordering before relying on comparisons or changing a label.

UUID is native. Unsigned integers still have a signed storage ceiling. `rust_decimal::Decimal` uses NUMERIC, while `bigdecimal::BigDecimal` uses text in this version. Choose numeric storage for in-database arithmetic. Test precision and bounds.

## MySQL and MariaDB

With [MySQL](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/mysql.md) use `mysql` and `mysql://`. Strings default to `VARCHAR(191)`. Check collation before assuming case sensitivity or uniqueness. Both decimal libraries need explicit precision and scale. The driver supports unsigned integers. Use `?` placeholders.

- Targeted upserts are unavailable because MySQL may match another unique constraint. Design a transaction with explicit conflict handling where necessary.
- Plan for extra statements to retrieve generated values after a single insert. Bulk creation requiring database-generated IDs can fail. Use client-generated IDs or insert individually when returned values matter.
- For MariaDB 11.8+ select `mariadb` and `mariadb://`. The [connection guide](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/database-setup.md#L78-L86) documents native UUID and INSERT RETURNING. Using `mysql://` on that server retains MySQL behavior, including `VARCHAR(36)` UUIDs. Changing schemes requires reviewing and migrating existing storage.

## DynamoDB

Use [DynamoDB](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/dynamodb.md) with `dynamodb`. The `dynamodb://` scheme selects the driver. Configure the AWS SDK region, credentials and endpoint separately. Check the actual target before any schema operations. Pool tuning does not control this backend.

1. Choose access patterns first. Use client IDs such as UUIDs instead of auto-increment. Pin every partition component by equality. Add sort-key conditions from the left with any inequality last. The [GSI notes](https://github.com/tokio-rs/toasty/blob/main/docs/dev/dynamodb-notes.md) describe up to four partition and four sort attributes for a global secondary index. Check the table and driver separately.
2. Non-key predicates and partition inequalities can require scans. Order within one partition using the sort key. An ordered scan and reverse cursor are unsupported. Prefer `starts_with` to SQL patterns. `like` can panic on this driver.
3. Toasty manages a single-field unique constraint via an auxiliary table and transactional writes. Composite unique constraints are unsupported. Upsert by the primary key only. Regular upserts reject update-only assignments, nullable create-only fields and assigning secondary unique fields. Check `or_ignore` for conditional creation.
4. Use instance version checks for stale edits. Avoid interactive SQL transactions, raw SQL, SQL migrations and SQL-only relationship traversals. Verify multi-write guarantees against the driver and separate provisioning from application queries.
