# Batches, transactions and conflicts

## Group independent requests

[Batch operations](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/batch-operations.md) preserve input order. Supply a tuple of up to eight builders for different result types, or an array or vector for homogeneous queries. Creations also work in batches. For one large homogeneous insert consider `create_many()`. Check backend limits, the actual statements emitted and atomicity before depending on a batch for a business invariant.

This example follows the insert in [setup](setup.md).

```rust
let (all, matching) = toasty::batch((
    Artist::all(),
    Artist::filter_by_slug("cedar"),
))
.exec(&mut db)
.await?;
assert_eq!(all.len(), 1);
assert_eq!(matching[0].id, saved.id);
```

## Keep dependent work on one connection

Use an [interactive transaction](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/transactions.md) when later operations depend on earlier results. Supply `&mut tx` to every query, including raw SQL and nested helpers. A fresh `Db` clone escapes the transaction. An in-memory SQLite pool can deadlock waiting for its one checked-out connection.

```rust
let mut tx = db.transaction().await?;
Artist::filter_by_id(saved.id)
    .update()
    .name("Temporary")
    .exec(&mut tx)
    .await?;
assert_eq!(Artist::get_by_id(&mut tx, saved.id).await?.name, "Temporary");
tx.rollback().await?;
assert_eq!(Artist::get_by_id(&mut db, saved.id).await?.name, "Cedar");
```

Call `tx.commit().await?` on success. Explicit rollback lets you observe errors. Dropping an uncommitted transaction also triggers rollback. `tx.transaction().await?` creates a savepoint on supported databases. An inner commit still depends on the outer commit. Keep slow work and external side effects outside the transaction.

Configure options on `db.transaction_builder()` before `.begin().await?`. In 0.12.0, `IsolationLevel` and `TransactionMode` come from `toasty_core::driver::operation` and require a matching direct `toasty-core` dependency. Check the driver before relying on an isolation or read-only setting. SQLite ignores `.read_only(true)`.

Lock acquisition is a separate choice. SQLite and Turso accept `Default`, `Deferred`, `Immediate` and `Exclusive`. PostgreSQL and MySQL accept the first two. DynamoDB lacks interactive transactions.

## Detect concurrent edits

For [optimistic concurrency control](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/concurrency-control.md), add the following field to the `Artist` model and recreate the disposable test schema. Run this independent example after setup.

```rust
#[version]
version: u64,
```

```rust
let mut writer = saved;
let mut stale = Artist::get_by_id(&mut db, writer.id).await?;
assert_eq!(writer.version, 1);
writer.update().name("Revised").exec(&mut db).await?;
assert_eq!(writer.version, 2);
let err = stale.update().name("Old edit").exec(&mut db).await.unwrap_err();
assert!(err.is_condition_failed());
```

A loaded instance update or delete checks the version. A query update increments versions without comparing an earlier value. A query delete also lacks the instance guard. When a client posts an edit later, compare its original version with the authorized row and still use an instance update to protect the interval after the read.

Handle a failed condition as a conflict. Distinguish a missing row with `is_record_not_found()` when the driver reports it. Reload and merge, or return the conflict for resolution. Avoid replaying an uncertain write after a connection loss.
