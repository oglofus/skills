# Design and roadmap lookup

## Establish feature status

Use the [roadmap](https://github.com/tokio-rs/toasty/blob/main/docs/dev/roadmap.md) for open work and the [design index](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/README.md) for intended behavior. Designs can describe shipped features, gaps or proposals. Check the selected release's public signatures, driver capabilities and an executable test before recommending an API. For new proposals use the [template](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/_template.md) and spell out user-visible results, errors and driver responsibilities. Follow the [contribution workflow](internals.md).

## Models and values

- Compare the [option roadmap](https://github.com/tokio-rs/toasty/blob/main/docs/dev/roadmap/option-semantics.md) and [option design](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/option-semantics.md) when a predicate involves nullable fields. Test two absent values, one absent value and two present values under equality and negation. Distinguish a missing row, a loaded null and an unloaded relation in both predicates and projections.
- [Document fields](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/document-fields.md) separate a typed structured value from opaque JSON. Trace scalar paths through the driver mapping and verify null leaves, collection replacement and push behavior.
- [Enum extensions](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/enums-and-embedded-structs.md) discuss tuple variants, shared accessors and partial updates. Check each separately. For [polymorphic relations](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/polymorphic-relations.md), verify that the variant discriminator remains part of the relation even with a shared key. Exercise two parent types with equal key values.
- [Required create fields](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/static-assertions-create-macro.md) distinguishes static checks from runtime constraints. Test omission, explicit fields, automatic keys, defaults and required associations independently. Dynamic builders may require checks at execution.

## Query semantics

- [Projection](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/column-projection.md) tracks return types across optional and to-many paths. Exercise empty collections, absent parents and terminal methods on narrowed results.
- [Filtered includes](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/include-filters.md) discuss a partial load state. Distinguish filtering the parent set from filtering each child collection. Verify what callers can infer from a loaded field before treating a subset as complete.
- [Query macro](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/query-macro.md) discusses relation predicates, presence checks, eager loading and booleans. Compare a macro expansion with the equivalent typed builder. A predicate involving a child can require an existential subquery.
- [Lowering before simplification](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/lower-then-simplify.md) explores removing a costly early pass. Compare equivalent expressions with and without pre-folding, check the lowered shape and benchmark large disjunctions.

## Execution contracts

- [Atomic batches](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/atomic-batches.md) contrasts streamed SQL writes inside a transaction with submitting a complete write set to DynamoDB. Determine what a driver actually supports. Force failure in the middle and check persisted results before relying on all-or-nothing behavior.
- [Drivers without interactive transactions](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/transaction-less-backends.md) distinguish multi-statement reads from dependent writes. Check snapshot consistency of eager loads and whether an unsupported write is rejected before any mutation.
- [DynamoDB errors](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/ddb-error-handling.md) distinguish unsupported user operations from violated internal invariants. Test how existing drivers surface each failure. Some paths may still panic.
- [Connection recovery](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/retry-safe-recovery.md) considers bounded retries of classified read-only statements on fresh connections. Check the active transaction and statement classification. Avoid blind retries of mutations whose outcome is unknown.
- [Turso modes](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/turso-default-transaction-mode.md) relate URL selection, explicit overrides and implicit transaction starts. Verify the mode on the exact local, sync or serverless driver.

## Schema tooling

- [Standalone CLI](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/standalone-cli.md) explains build targets, schema export before application startup and separation from file-based commands. Verify the binary, package and enabled features when output omits models.
- [Schema comments](https://github.com/tokio-rs/toasty/blob/main/docs/dev/design/schema-comments.md) distinguishes model metadata from generated migration changes. Check the `schema_comments` setting, supported database catalogs and diffs for edits or removed comments.
