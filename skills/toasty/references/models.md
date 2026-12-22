# Model design

## Map a row

Start with the [model definition](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/defining-models.md). A named Rust struct with `#[derive(Debug, toasty::Model)]` maps to a table and generates builders, accessors and schema registration at compile time. Add a primary key. Use concrete types for required values and `Option<T>` for nullable columns. An omitted optional field ordinarily stores NULL. See [field storage](fields.md) for embeds, collections and deferred loading.

Toasty pluralizes table names and derives column names from fields. For an existing schema use `#[table = "people"]` on the model and `#[column("display_name")]` on a field. Check the generated snapshot before inferring how a rename or a nested field will map. Rust names still drive generated method names.

## Choose a key

[Key generation](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/keys-and-auto-generation.md) depends on the type and backend.

- A single `#[key]` field named `code` generates `get_by_code`. Supply it when creating a record unless an automatic strategy provides it.
- `#[key] #[auto]` on an integer requests database auto-increment. For `uuid::Uuid`, bare `#[auto]` uses client-generated UUID v7. Use `#[auto(uuid(v4))]` for random IDs. An embedded single-field newtype can preserve domain identity and inherit its inner auto strategy. DynamoDB lacks auto-increment.
- `#[key(org_id, slug)]` at the struct level defines a composite identity. `get_by_org_id_and_slug` requires both values. `filter_by_org_id` can return many rows. Multiple field-level `#[key]` annotations also form a composite key.
- For explicit roles use `#[key(partition = org_id, local = slug)]`. Each side can name an ordered list. Avoid mixing this syntax with positional fields. Check the driver's actual key limits before committing to a physical layout.

## Generate access paths

[Indexes and unique constraints](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/indexes-and-unique-constraints.md) describe both the stored schema and the available methods.

| Attribute | Generated access |
| --- | --- |
| `#[index]` | `filter_by_*`, `update_by_*` and `delete_by_*`, potentially matching multiple rows |
| `#[unique]` or full primary key | Those methods plus `get_by_*` and `upsert_by_*` identifying a single conflict target |
| `#[index(org_id, status, rank)]` | Filters on `org_id`, then `org_id` with `status`, then all three |
| `#[unique(org_id, slug)]` | Uniqueness across the pair. Only the complete pair gets a unique lookup or upsert |

Choose the leading fields from real filters. An org-scoped index provides no independent status-only prefix. With named partition fields, supply every partition component before adding a local prefix. Use `name = "..."` for a stable database index name. Put indexes on flattened embed leaves or directly on a single-column newtype. Check [driver limitations](backends.md) for unique arrays and composite constraints. If a method is missing, inspect the derive, which type owns the field, its visibility and the exact attribute order before adding a new index.

## Set values at the right time

[Field options](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/field-options.md) are part of the model contract. `#[column(type = varchar(80))]`, `numeric(12, 2)` and temporal precision overrides depend on backend capabilities. Inspect DDL and round-trip boundary values. Validate length in the app if storage cannot enforce it.

- `#[default(expr)]` supplies a Rust expression for omitted values on insert. It also supplies the create side of an upsert. External SQL writers need their own values.
- `#[update(expr)]` alone applies on both insert and update. With both attributes, `default` controls creation and `update` controls changes. Explicit assignments take precedence.
- With feature `jiff`, `#[auto]` on `created_at: jiff::Timestamp` sets the creation instant and on `updated_at` refreshes on every write. Other names need explicit defaults or update expressions.
- Enable the matching features for `rust_decimal`, `bigdecimal`, `jiff`, `net` or `serde`. Check representations on each target before relying on database arithmetic, sort order or precision. For lost updates see [version checks](transactions.md).
