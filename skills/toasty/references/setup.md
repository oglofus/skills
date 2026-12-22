# Setup and tracing

## Find the right documentation

Use the [overview](https://github.com/tokio-rs/toasty/blob/main/README.md), [introduction](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/introduction.md) and [guide contents](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/SUMMARY.md) to choose the operation. The [API index](https://github.com/tokio-rs/toasty/blob/main/docs/api/index.html) points to the generated Rust documentation. Check [docs.rs](https://docs.rs/toasty/) at the resolved release for signatures. In `toasty`, `db` owns handles and pools, `schema` describes models and loading, `stmt` provides typed paths and builders and `sql` handles raw statements.

The [runnable examples](https://github.com/tokio-rs/toasty/blob/main/examples/README.md) pair common tasks with packages in the upstream workspace. Start with `cargo run -p example-quickstart-blog` for CRUD. See `product-search` for cursors, `forum-relationships` for includes, `cms-article-fields` or `crm-embedded` for storage, `store-operations` for transactions and `service-ops` for the CLI. Check `TOASTY_CONNECTION_URL` before running upstream examples because it overrides their default test database.

## Start a fresh SQLite test

For the [first connection](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/getting-started.md), use `toasty = { version = "0.12", features = ["sqlite"] }` and Tokio with `macros` and `rt-multi-thread`. Toasty 0.12.0 requires Rust 1.95 or later. Keep the existing versions in established projects. This complete program uses a private, empty database.

```rust
#[derive(Debug, toasty::Model)]
struct Artist {
    #[key]
    #[auto]
    id: u64,
    #[unique]
    slug: String,
    name: String,
}

#[tokio::main]
async fn main() -> toasty::Result<()> {
    let mut db = toasty::Db::builder()
        .models(toasty::models!(crate::*))
        .connect("sqlite::memory:")
        .await?;
    db.push_schema().await?;

    let saved = toasty::create!(Artist {
        slug: "cedar",
        name: "Cedar",
    })
    .exec(&mut db)
    .await?;
    let found = Artist::get_by_slug(&mut db, "cedar").await?;
    assert_eq!(found.id, saved.id);
    Ok(())
}
```

## Configure a shared pool

[Database setup](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/database-setup.md) has two independent steps. Register the model set and select the driver. `toasty::models!(crate::*, shared_models::*, other::Track)` accepts crate wildcards and individual models. Registration follows related models and embedded fields. Check what is linked in the chosen binary, especially when models live in a library or behind features. Use `.connect(url)` with the corresponding [driver feature](backends.md) or `.build(driver)` for a configured driver.

- Keep one pool per database. Cloning `Db` shares it. Use a mutable handle per operation or independent task. In a Topcoat app, store the handle with `router.with(db)` and clone `topcoat::context::context::<toasty::Db>(cx)` inside a helper. For transaction work pass the open transaction to nested helpers. A fresh clone can select a different connection.
- Set `max_pool_size`, `pool_wait_timeout` and `pool_create_timeout` against the connection budget. SQLite in memory limits the pool to one connection. Avoid holding that connection while waiting to acquire another.
- `pool_health_check_interval` controls idle checks. Connection loss also triggers a sweep. `pool_pre_ping(true)` adds a round trip on checkout. Losing a connection can leave the outcome of a write unknown. Check durable state before retrying.
- Mirror `table_name_prefix` and driver settings in [migration configuration](migrations.md). Relative database paths depend on the working directory. Check both the migration and app target before diagnosing missing tables.

## Trace actual statements

Install a subscriber with environment filtering for [Toasty tracing](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/tracing.md). With `RUST_LOG=toasty::query=debug` inspect statement count, elapsed time, rows and failures under the caller's span. Compare a single parent with a larger list to detect N+1 queries. Check the statement and query plan before changing indexes.

One second is the default slow-query warning threshold. Configure `.slow_statement_threshold(Some(duration))` or disable escalation with `None`. Bound values are omitted by default. `.log_statement_params(true)` can expose application data even with truncation. Use only with safe data and a trusted destination.
