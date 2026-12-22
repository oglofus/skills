# Reading records

## Choose cardinality before execution

[Query builders](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/querying-records.md) compose until execution. The examples below use the `Artist` definition from [setup](setup.md).

| Need | Expression |
| --- | --- |
| Required row by unique value | `Artist::get_by_slug(&mut db, "cedar").await?` |
| Required match after additional filters | `query.get(&mut db).await?` |
| Optional first match | `query.first().exec(&mut db).await?` |
| Collection | `query.exec(&mut db).await?` |
| A different return shape | `query.select((Artist::fields().id(), Artist::fields().name())).exec(&mut db).await?` |

`get_by_*` is already async. `filter_by_*` yields a builder that can be scoped further. Use an explicit ordering before `first` when several rows could match. For a lookup that must be unique, enforce that invariant in the schema. Use `.select(field)` for scalar values or `.select((a, b))` for tuples. Include relations when full records are needed. Check which terminals are available after changing the projection.

## Build predicates

Start with [typed field paths](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/filtering-with-expressions.md). Each extra `.filter(...)` adds an AND. Chain `.eq`, `.ne`, `.gt`, `.ge`, `.lt`, `.le` or `.in_list` on the appropriate field. Use `.is_some()` and `.is_none()` for optional values. For grouped conditions, `a.or(b).and(c)` means `(a OR b) AND c`. Attach mandatory tenant or owner constraints outside the entire user-supplied OR. Negate with `!` or `.not()`.

```rust
let rows = Artist::filter(Artist::fields().name().starts_with("Ce"))
    .order_by(Artist::fields().id().asc())
    .select((Artist::fields().id(), Artist::fields().slug()))
    .exec(&mut db)
    .await?;
assert_eq!(rows, vec![(saved.id, "cedar".to_owned())]);
```

`.starts_with` performs a case-sensitive prefix match. `.like` takes a SQL pattern where `%` and `_` are wildcards. Case folding varies by backend. Reserve `.ilike` for PostgreSQL. On a collection relation use `.any(child_predicate)` for an existential test or `.all(child_predicate)` for a universal one. A parent with no children satisfies the universal test. Check optional comparisons, collation and empty-set behavior on the target backend.

## Keep pages stable

For [sorting and pagination](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/sorting-limits-and-pagination.md), order by one field or a tuple such as `(rank.desc(), id.asc())`. `.latest_by(path)` selects descending order. Use `.limit(n).offset(k)` for bounded offsets. A short page may reflect post-filtering, and large offsets can be costly.

```rust
let page = Artist::all()
    .order_by(Artist::fields().name().asc())
    .paginate(10)
    .exec(&mut db)
    .await?;
let next = page.next(&mut db).await?;
assert!(next.is_none()); // Only the single setup row exists.
```

Read `page.items` and use `.next` or `.prev` where supported. Toasty adds key fields to break ties. A manually supplied `.after` or `.before` prefix can skip ties. Continue with the page's full cursor and the same filter and order. A full page can yield a cursor even when the next page is empty. See the [duplicate-name test with preloaded tracks](relations.md). DynamoDB has no reverse cursor and requires a pinned partition for ordering.

## Use raw SQL when necessary

For [SQL execution](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/raw-sql.md) choose `toasty::sql::statement` for affected-row counts or `toasty::sql::query` for `Vec<Value>`. Each row is a `Value::Record` in selected-column order. Bind arguments in order. Use `.bind_typed(value, db_type)` for ambiguous NULL or empty lists, and `.column_types(...)` for result decoding, particularly SQLite booleans and UUIDs. Keep identifiers fixed or explicitly allowlisted.

```rust
let rows = toasty::sql::query("SELECT name FROM artists WHERE slug = ?1")
    .bind("cedar")
    .exec(&mut db)
    .await?;
assert_eq!(rows.len(), 1);
```

Use `db.capability().sql_placeholder`. SQLite and Turso use `?1`, PostgreSQL `$1` and MySQL `?`. Toasty passes placeholders through unchanged. Preserve the active transaction and account for table prefixes, version predicates, defaults and cascades that raw SQL must handle itself. DynamoDB has no raw SQL support.
