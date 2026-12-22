# Schema changes

## Select the CLI for the project

Read [schema management](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/schema-management.md) alongside `Cargo.lock`, the selected package, any wrapper in the app and `toasty --version`. On 0.12.0 the standalone command is `toasty migrate`. For a SQLite-only tool installation, the matching command is `cargo install toasty-cli --version '=0.12.0' --no-default-features --features sqlite`. Omit the feature flags for the default drivers. Use a project toolchain or an isolated `--root` for a temporary install.

Older apps may embed `toasty_cli::ToastyCli::new(db).parse_from(args)` and expose a subcommand through `cargo run`. Inspect that binary's help and locked dependencies before using its commands. The 0.12.0 library removed `ToastyCli`. If a scaffold still calls it, resolve that version mismatch before attempting schema extraction. When upgrading, migrate the wrapper and its callers to the standalone command and preserve unrelated startup logic. Adding the standalone executable alone cannot fix a Rust import error.

## Identify the stored schema

For a fresh disposable database, `db.push_schema().await?` creates the schema directly. Use migrations for persistent upgrades. Check the package's `Toasty.toml`, migration history and most recent snapshot. Determine the actual database URL and table prefix independently. Never assume a development URL points to a disposable database.

`migrate snapshot` and `migrate generate` compile the dev target, then run the binary or load a compiled library with `TOASTY_DUMP_SCHEMA`. Toasty extracts the linked models before `main`. Check build failures, model visibility and feature flags if tables disappear. A prefix supplied only to `Db::builder()` is invisible to extraction.

- In workspaces choose the package with `toasty -p api migrate snapshot --flavor sqlite`. Use `--bin NAME` after `snapshot` or `generate` when ambiguous. Forward Cargo features with `-F`.
- `[migration]` in `Toasty.toml` defaults to `path = "toasty"` and `prefix_style = "Sequential"`. `"Timestamp"` is another naming scheme. Match `table_name_prefix` to the app. Set `flavor` or pass it explicitly. Supported choices are `sqlite`, `postgresql`, `mysql`, `mariadb` and `turso`.
- `snapshot` prints TOML for the **model definitions**. Generation compares the extracted schema with saved snapshots. Neither operation introspects the live database. Compare actual tables separately when drift is possible.

## Generate and review

Run these commands from the intended package after changing its models. The example uses SQLite. Run the final command only against a verified disposable path for the test.

```sh
toasty migrate snapshot --flavor sqlite
toasty migrate generate --flavor sqlite --name create_artists
# Inspect the generated history, SQL and snapshot before applying.
toasty migrate apply --url sqlite:./test.db
```

1. Confirm any rename prompts against the old and new names. A drop plus an add can destroy data. Check table rebuilds, uniqueness against existing rows, non-null additions requiring a backfill, casts, default values and indexes.
2. Keep `Toasty.toml`, `toasty/history.toml`, `toasty/migrations/*.sql` and `toasty/snapshots/*.toml` together. Preserve `-- #[toasty::breakpoint]` separators. If editing generated SQL, keep its final schema consistent with the snapshot. Correct deployed changes with a new migration.
3. Apply to a clean test database and to a copy or fixture at the previous version. Verify preserved values, indexes and constraints. Run apply again. Toasty records IDs in `__toasty_migrations` and skips them on the next run. `DATABASE_URL` is an alternative to `--url`. Check the target privately and keep secrets out of logs.
4. Distinguish generating files from deploying them. `migrate drop` removes migration artifacts without undoing database changes. `migrate reset` drops tables and normally reapplies migrations. Neither is a general rollback procedure.

## Ship migrations inside a binary

With Toasty's `migration` feature and an existing migration directory, put this item at module scope.

```rust
static MIGRATIONS: toasty::migration::MigrationSet = toasty::embed_migrations!();
```

Use these lines after connecting, in place of `push_schema`.

```rust
let report = MIGRATIONS.apply(&db).await?;
println!("Applied {} migrations", report.applied());
assert_eq!(MIGRATIONS.apply(&db).await?.applied(), 0);
```

The macro embeds history and referenced SQL, excluding snapshots. An explicit path such as `toasty::embed_migrations!("toasty/audit")` is relative to the crate manifest. Match each set to the correct database and rebuild the binary when files change.
