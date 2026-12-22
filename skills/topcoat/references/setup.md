# Project setup and CLI

## Choose a starting point

For an existing app, start at its package root and inspect `Cargo.toml`, `Cargo.lock`, application entry point and generated README. Keep build dependencies separate from normal dependencies. Use `cargo tree -e features -i topcoat` to inspect feature activation. Check the [facade manifest](https://github.com/tokio-rs/topcoat/blob/main/crates/topcoat/Cargo.toml) for exact feature names. With `default-features = false` even common capabilities can be absent. Enable only the features needed. Import the relevant `RouterBuilder…Ext` trait for its methods and register services before `.build()`.

For a new app, install the CLI with `cargo install topcoat-cli` if needed. Follow [getting started](https://github.com/tokio-rs/topcoat/blob/main/docs/getting_started.md) and choose a [generator preset](https://github.com/tokio-rs/topcoat/blob/main/docs/cli/new.md).

- `topcoat new my-app --minimal --no-interactive` gives module routing and plain CSS. Add `--interaction topcoat` for browser signals.
- `topcoat new my-app --recommended --no-interactive` adds a Toasty/SQLite example, runtime, Tailwind, UI, Iconify and Fontsource. To omit Tailwind also specify `--no-ui`. The generator's UI option requires both Tailwind and Iconify.
- The destination must be absent. Without a preset the wizard requests missing choices. `--routing` selects `module`, `discover` or `manual`, and `--interaction` can select `htmx`, `alpine-ajax`, `datastar` or `none`. See `topcoat new --help` for compatible overrides. Use `--no-git` when a new repository is unwanted.

Topcoat 0.12.1 requires Rust 1.99 or later. Check `rustc -V` in the project directory so that toolchain overrides take effect.

For [manual setup](https://github.com/tokio-rs/topcoat/blob/main/docs/manual_setup.md) add `topcoat` and `tokio` with Tokio's `rt-multi-thread,macros` features. This complete starting point uses Topcoat's defaults.

```rust
use topcoat::{
    Result,
    context::Cx,
    router::{module_router, page},
    view::{View, view},
};

#[tokio::main]
async fn main() {
    topcoat::start(module_router!().build()).await.unwrap();
}

#[page]
async fn index(cx: &Cx) -> Result<impl View> {
    Ok(view! {
        <!DOCTYPE html>
        <html lang="en">
            <head>
                <title>"Library"</title>
                topcoat::dev::script()
            </head>
            <body><main><h1>"Library"</h1></main></body>
        </html>
    })
}
```

## Run the application

- Check the generated manifest, application entry point and migration history first. The [recommended generator](https://github.com/tokio-rs/topcoat/blob/main/crates/topcoat-cli/src/new/generate.rs) at the documented revision selects Toasty 0.11. For its fresh SQLite todo example, run `cargo run -- toasty migration generate`, review the SQL, confirm the local database path, then run `cargo run -- toasty migration apply` before starting the server.
- Toasty 0.12 removed the embedded `ToastyCli`. For an app already using 0.12 with SQLite, generate new migrations with the matching standalone `toasty migrate generate --flavor sqlite`. Review the SQL and target before using `toasty migrate apply --url sqlite:data.db` or starting an app that applies embedded migrations. An unresolved `ToastyCli` import requires reconciling the application code and dependency versions first.
- Run `topcoat dev` from the app directory. It rebuilds and bundles, and `r` triggers a manual rebuild. `topcoat::dev::script()` enables browser refresh. The [runtime script](runtime.md) has a separate purpose. `cargo run` works for the manual example. Apps with assets also need a [matching bundle](assets.md).
- `topcoat::start` defaults to `127.0.0.1:3000` and honors `HOST` and `PORT`. Preserve configured public origins when generating links and testing cookies. Use `serve(listener, router)` for a custom listener or `Router::handle(request)` to embed without `serve`. See the [Worker example](https://github.com/tokio-rs/topcoat/tree/main/examples/cloudflare-worker) for a fetch handler.

## Format and check

[Topcoat's formatter](https://github.com/tokio-rs/topcoat/blob/main/docs/cli/fmt.md) handles macro bodies. Run `cargo fmt` for surrounding Rust and `topcoat fmt src/app.rs` for the changed macro files, or `topcoat fmt --rustfmt src/app.rs` with the package edition set in `rustfmt.toml`. Without paths, the CLI scans recursively. Use `--check` for read-only checks and `--macros view,class` to restrict macro names. Aliased macro names can be missed. Editor integrations can pipe source via `topcoat fmt --stdin --rustfmt`.

Run the package's relevant `cargo check` and tests, then exercise the changed app paths. Compilation alone cannot detect missing request context, missing bundled assets or mismatched routes.
