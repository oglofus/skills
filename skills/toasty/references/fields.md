# Field storage

## Choose by access pattern

| Requirement | Representation |
| --- | --- |
| Independent identity, indexes on child records or a separate lifecycle | A [related model](relations.md) |
| Typed subfields in ordinary columns, partial updates or leaf indexes | A flattened `#[derive(toasty::Embed)]` |
| One structured column and typed scalar predicates | `#[document]` on a named embed |
| An opaque serialized payload | `toasty::Json<T>` or `serde_json::Value` with explicit storage |
| A homogeneous scalar collection | `Vec<T>`. Reserve `Vec<u8>` for binary data |

## Flattened structs and enums

[Embedded types](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/embedded-types.md) live in the parent row. A tuple newtype such as `struct ArtistId(u64)` maps to one column and supports ordering, keys and indexes. A named struct flattens to prefixed columns such as `address_city`. Filter through `Person::fields().address().city()`. Equality on the whole struct compares all columns. Order by a specific leaf. Use nested assignments in `toasty::update!` or `stmt::patch` to update only selected leaves.

Enums store a discriminant and nullable columns for variant data. The default label is snake case. `#[column(rename_all = "kebab-case")]` changes the convention and `#[column(variant = "live")]` sets an individual label. Integer labels must be supplied for every variant, nonnegative and within the chosen storage width. Review data migrations before changing stored labels. Filter with `.is_active()` or a variant's `.matches(|v| ...)`. Replace the whole enum when changing variant data. A patch into a variant is unsupported.

A belongs-to relation in an embed refers to a sibling key. For polymorphic ownership, put a relation inside each enum variant. `#[shared(id)]` can share a compatible key column across variants. Include each deferred relation's full path and test identical IDs belonging to different variants. Loading only the outer embed can leave nested relations unloaded.

## Documents and opaque JSON

A [document field](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/document-fields.md) keeps field paths for scalar comparisons and optional-leaf checks. PostgreSQL uses JSONB, MySQL JSON, SQLite and Turso JSON text, and DynamoDB a map. Let the driver select storage. Avoid `#[column]`, `#[unique]` or `#[index]` on the document and column renames within it. In 0.12 the root must be a named embedded struct or a collection of them. Nullable scalar leaves are supported. Optional roots, embedded enums and relations are excluded.

Replace a document as a unit. Whole-document equality and in-place patches are unavailable. Document collections support replacement and `stmt::push`. Use a related model if you need removal or predicates on individual embedded elements.

For [opaque JSON](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/json-encoding.md) enable Toasty's `serde` feature. Use a serializable and deserializable payload in `toasty::Json<T>`, or `serde_json::Value` for dynamic content. Choose `#[column(type = text)]` for a text representation, `json` on a supporting driver or `jsonb` on PostgreSQL. There are no generated paths inside the serialized value. `Option<Json<T>>::None` is SQL NULL. `Json::<Option<T>>(None)` represents JSON null in a present column. Test both separately.

## Scalar lists

[Scalar vectors](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/vec-scalar-fields.md) are always present. An empty list means no elements. Storage is a PostgreSQL array, MySQL JSON, SQLite/Turso JSON text or DynamoDB list. Use `.contains(value)`, `.intersects(values)`, `.is_superset(values)`, `.len()` or `.is_empty()` on the field path. Length is an `i64` expression. DynamoDB needs concrete values for intersection and superset checks.

Replace a list or use `stmt::push`, `extend` or `clear`. `stmt::apply` composes supported operations in order. The guide lists PostgreSQL for `pop`, `remove` and `remove_at`. PostgreSQL uniqueness compares the entire ordered array, including repetitions. For per-element indexing or uniqueness, model separate rows.

## Omit large columns

Use [`toasty::Deferred<T>`](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/deferred-fields.md) when a field should usually be omitted from reads. For a nullable body use `Deferred<Option<String>>`. Add `.include(Article::fields().body())` to the query that needs it. Deferred scalar includes extend the projection. A predicate or sort referencing the column does not load it.

A create or instance update returns the field it just wrote as loaded. A fresh ordinary query can leave it unloaded. `.get()` only reads a loaded field and panics otherwise. Use `.try_get()` when the caller can supply either shape. For related records see [preloading](relations.md).
