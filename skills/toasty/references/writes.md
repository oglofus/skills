# Changing records

## Create rows and graphs

Use [create!](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/creating-records.md) for known input and `Artist::create()` for conditional assignments. Both produce builders. Supply each required field once, skipping generated fields when appropriate. Fields accept values convertible to the corresponding expression. Use Rust shorthand for a variable named after a field. Omitted nullable values without defaults become NULL.

When inserting a child under an existing parent, use `toasty::create!(in artist.tracks() { title: "North" })` from [relations](relations.md). A nested object creates one related row. A list such as `tracks: [{ title: "North" }, { title: "East" }]` creates children in the parent insert. Use a reference to associate an existing record.

For several records, `toasty::create!(Artist::[{ ... }, { ... }])` returns a builder for a homogeneous batch. A tuple inside `create!` can mix model types. For a bulk insert into one table build `Artist::create_many()` with `.item(builder)` or `.with_item(|item| item...)`. Check how the driver returns generated keys. See [batches](transactions.md).

## Update an instance or a set

[Instance updates](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/updating-records.md) change the loaded Rust value on success. Run these examples in order after the insert in [setup](setup.md).

```rust
let mut artist = saved;
toasty::update!(artist { name: "Cedar Grove" })
    .exec(&mut db)
    .await?;
assert_eq!(artist.name, "Cedar Grove");
```

Use `artist.update().name(value)` for a conditional builder. To clear a nullable string pass `Option::<String>::None`. For counters use a relative operation such as `toasty::update!(counter { hits.increment() })` to avoid a read followed by a stale replacement. Use `add` or `subtract` for other deltas. For list and embed operations check [field storage](fields.md).

A query such as `Artist::filter_by_id(id).update().name("Cedar")` changes all matching rows when executed. `Artist::update_by_id(id)` is the corresponding shortcut. Keep other conditions, including ownership, on the query. Reload any previously held instances. Only instance writes check a loaded [version](transactions.md).

## Resolve a specific conflict

Choose [upsert_by_*](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/upserting-records.md) for a complete primary key or unique constraint. The method supplies the target fields for the insert. Ordinary setters apply to both branches. Supply everything needed for creation, even when a row probably exists.

```rust
let changed = Artist::upsert_by_slug("cedar")
    .name("Cedar Trio")
    .exec(&mut db)
    .await?;
assert_eq!(changed.id, artist.id);

let ignored = Artist::upsert_by_slug("cedar")
    .name("Ignored")
    .or_ignore()
    .exec(&mut db)
    .await?;
assert!(ignored.is_none());
```

- `.on_create(|row| row.name(...))` sets only the new record. `.on_update(|row| ...)` can reference the proposed value via `row.incoming()`. A shared relative mutation needs `#[default(...)]` as its starting value on insert.
- `.or_ignore()` returns `None` for a conflict on the selected target and `Some(record)` on insertion. Other constraints can still fail. Keep nested relation changes separate.
- SQLite, Turso and PostgreSQL support explicit conflict targets. MySQL cannot select the conflicting constraint. DynamoDB limits upserts to the primary key with extra restrictions. Check [backend differences](backends.md) before choosing an alternative.

## Delete with a bounded scope

An [instance delete](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/deleting-records.md) consumes the record. A generated `Artist::delete_by_slug(&mut db, "cedar").await?` executes immediately. A query followed by `.delete().exec(&mut db).await?` removes **every** match unless explicitly bounded. Verify the filter and [dependent rows](relations.md) first. Use an instance for a guarded delete.

```rust
changed.delete().exec(&mut db).await?;
let missing = Artist::filter_by_slug("cedar").first().exec(&mut db).await?;
assert!(missing.is_none());
```

On supporting 0.12 drivers, bound cleanup with `.order_by(...).limit(n).delete()` and request `.affected_count()` before execution for the direct row count. The count excludes indirect database actions. Toasty can reject a counted delete that requires cascading writes or a condition. Preserve the guard or bound if a driver rejects it and choose a supported strategy.
