# Working on Toasty itself

## Locate a regression

Use the [contributor index](https://github.com/tokio-rs/toasty/blob/main/docs/dev/README.md) and [crate overview](https://github.com/tokio-rs/toasty/blob/main/docs/dev/architecture/README.md) to locate the first stage where a minimal example goes wrong. Keep one model, a single operation and an expected result. Distinguish a missing generated Rust method from a runtime schema failure or a driver-specific query failure.

1. Inspect the derive and generated code in `toasty-macros`. Compare the public builder in `toasty` with the registered application schema. Missing methods often depend on key prefixes, field shape or projection state.
2. Follow the [path](https://github.com/tokio-rs/toasty/blob/main/docs/dev/architecture/path-system.md) from the model or variant root through field indices. A typed `Path<Model, Field>` identifies an application field. A scalar column, a flattened embed and a to-many relation can produce different database expressions for that path. Check variant guards and cardinality across each step.
3. Check each layer of the [type system](https://github.com/tokio-rs/toasty/blob/main/docs/dev/architecture/type-system.md). Rust generics constrain builder arguments. The erased statement carries runtime types such as `stmt::Type`. Schema mapping converts application records, keys, lists and options to driver values. Compare result decoding with the original Rust shape, including missing rows, NULLs and unloaded fields.
4. Trace the [query engine](https://github.com/tokio-rs/toasty/blob/main/docs/dev/architecture/query-engine.md) from statement normalization and simplification through lowering and planning to execution. Check for invalid rewrites before blaming SQL generation. Inspect table and column selection, relation constraints, required driver capabilities and the resulting actions. An action can populate an intermediate variable that a later projection, merge or guard consumes. Check both populated and empty inputs.
5. For a driver issue, compare emitted SQL or key operations, bind values from synthetic fixtures, returning values, error classification and transaction boundaries. Compare SQLite with the affected driver. Reproduce the failure before the fix and add a focused regression test.

Architecture documents explain the responsibilities. Check the actual pass order and module layout at the selected revision, especially when a [design](design.md) suggests a different pipeline.

## Check a release change

Use the changelog for the component that owns the behavior. Compare the old and new lockfiles and include changes in intermediate releases. Match each breaking entry to a concrete call site, stored value or generated file. For app work, inspect the installed crate's `CHANGELOG.md` or select an original below with `guide.py`.

- Start with the [public ORM](https://github.com/tokio-rs/toasty/blob/main/crates/toasty/CHANGELOG.md) and [CLI](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-cli/CHANGELOG.md) for user-facing changes. For example, 0.12.0 moved CLI commands out of the application and added opt-in migration comments. Recheck [schema generation](migrations.md) after the upgrade.
- Trace a generated method to [macros](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-macros/CHANGELOG.md), a runtime type or plan to [core](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-core/CHANGELOG.md), and a dialect change to [SQL](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-sql/CHANGELOG.md). Compare compiled signatures and emitted statements before updating application code.
- Check behavior on the affected driver in the [SQLite](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-sqlite/CHANGELOG.md), [Turso](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-turso/CHANGELOG.md), [PostgreSQL](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-postgresql/CHANGELOG.md), [MySQL](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-mysql/CHANGELOG.md) or [DynamoDB](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-dynamodb/CHANGELOG.md) notes. For changes to supported test cases, inspect the [integration suite](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-integration-suite/CHANGELOG.md) and its [test macros](https://github.com/tokio-rs/toasty/blob/main/crates/toasty-driver-integration-suite-macros/CHANGELOG.md).

## Prepare a contribution

The [contributor guide](https://github.com/tokio-rs/toasty/blob/main/CONTRIBUTING.md) accepts small fixes and tests directly. For broad public API or driver changes it recommends discussing the problem, proposing a design with its roadmap entry, then implementing the accepted behavior. Include examples a user can run and explain guarantees for driver authors.

From the upstream workspace run `cargo fmt --check`, `cargo clippy` and `cargo test`. The default integration suite uses SQLite. Add the target driver's tests for backend-specific work. Use the repository's [Conventional Commits guidelines](https://github.com/tokio-rs/toasty/blob/main/docs/dev/COMMITS.md) for commit messages and PR titles. Limit commit lines to 100 characters. The [label scheme](https://github.com/tokio-rs/toasty/blob/main/docs/dev/labels.md) helps find related issues by area and category. Maintainers handle triage.

## Keep the book executable

The [guide workflow](https://github.com/tokio-rs/toasty/blob/main/docs/guide/README.md) starts at `docs/guide/src/SUMMARY.md`. Add a new chapter there, keep relative links working and include small examples with hidden Rust setup when needed. From the Toasty repository root run the following checks.

```sh
cargo test -p tests --doc
mdbook build docs/guide
```

Use `mdbook serve docs/guide --open` for preview. Match the guide's CI version of mdBook. Review the [book configuration](https://github.com/tokio-rs/toasty/blob/main/docs/guide/book.toml) and optional link checker. The Python [version preprocessor](https://github.com/tokio-rs/toasty/blob/main/docs/guide/mdbook-toasty-version) substitutes `{{toasty_version}}` using major and minor from `crates/toasty/Cargo.toml`. Raw Markdown may still contain this placeholder. Consult the built guide or the manifest before pasting dependency examples.
