# Browser runtime

## Wire the runtime

For the [runtime](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime.md) enable `runtime`, `asset`, `router` and `view` plus `discover` when using discovery. Render `topcoat::runtime::script()` in the document head and serve the [asset bundle](assets.md). Import `asset::{AssetBundle, RouterBuilderAssetExt}`, `router::{module_router, RouterBuilderDiscoverExt}` and `runtime::RuntimeLayer` from `topcoat`.

```rust
let router = module_router!()
    .discover()
    .assets(AssetBundle::load()?)
    .layer(RuntimeLayer::new())
    .build();
```

Add application layers before the runtime layer. It translates runtime page reruns to GET so application layers handle the rerendered page. `.discover()` registers procedures and shards, or use explicit `.route(name)` registrations. Their generated POST paths can change when code moves. A stable override must be absolute with no dynamic segments.

## Choose where reads happen

| Code | Effect when the value changes |
| --- | --- |
| `$(query.get())` in markup | Browser updates the expression locally |
| `results(query: $(query.get()))` | Browser asks the shard for new HTML |
| `query.get()` or `query.read()` in ordinary server Rust | Tracks the enclosing page or shard for server rerender |
| `get_untracked()` or `read_untracked()` | Server takes a snapshot without subscribing |
| Pass a `Signal<T>` handle | Only subsequent reads establish dependencies |

This public, self-contained example filters a server-side list and echoes a count. It needs the setup above.

```rust
use topcoat::{
    Result,
    context::Cx,
    runtime::{Event, shard, signal},
    view::{View, component, view},
};

#[component]
pub async fn search(cx: &Cx) -> Result<impl View> {
    let term = signal(cx, String::new);
    Ok(view! {
        <label>
            "Filter tracks"
            <input
                type="search"
                :value=$(term.get())
                @input=$(|e: Event| term.set(e.target.value))
            >
        </label>
        results(term: $(term.get()))
    })
}

#[shard]
async fn results(cx: &Cx, term: String) -> Result<impl View> {
    let query = term.trim().to_lowercase();
    let matches = ["Blue", "Amber", "Blush"]
        .into_iter()
        .filter(|name| name.to_lowercase().contains(&query))
        .count();
    Ok(view! {
        <output>
            (matches)
            if matches == 1 {
                " match"
            } else {
                " matches"
            }
        </output>
    })
}
```

A [shard](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/shard.md) renders inline initially. Later requests carry arguments and restored signal values. Same-tick changes batch and newer requests supersede older ones. Authenticate and authorize inside every protected shard and validate all client-controlled values before using them. Page and layout checks do not protect these POST endpoints.

## Expressions and procedures

- [`$(...)` / `expr!`](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/expr.md) compiles a limited Rust vocabulary to JavaScript and evaluates initial values on the server. Use supported primitive, collection, tuple, `Option`, `Result` and signal operations. Check the guide for allowed methods. Unsuffixed integers use `usize`, operand types must agree and overflow panics. String length counts UTF-8 bytes.
- `@click=$(|_e| open.toggle())` binds an event. `:hidden=$(!open.get())` binds an attribute. Plain `value`, `selected` and `checked` establish defaults. A signal binding updates the live value. For a static expression use `.dynamic()` when every rerender should reset the current control.
- Captures send snapshots to the browser. A [`#[record]`](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/record.md) must have named fields of supported types and no generics. Even private fields cross the wire. Use a dedicated public-data type. Supply all fields in expressions, derive `Clone` for `.get()` or borrow with `.read()`. Render individual fields. Whole-record comparison and direct rendering are unsupported.
- `raw!` accepts JavaScript with interpolated bindings and an optional equivalent Rust fallback. The fallback must read every signal the JavaScript depends on. Omit it only for browser-only evaluation.
- A [procedure](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/procedure.md) returns data. Declare an async `#[procedure]` with `cx: &Cx` first and expression-compatible arguments and success type. In an event callback such as `@click=$(async |_e| { saved.set(save(term.get()).await); })` omit `cx`. Calling it during server evaluation panics. Validate and authorize inside it. Await yields the outer `Ok` value. Return an inner `Result` as data for recoverable UI errors. Outer errors fail the expression.

## Navigation and verification

[`runtime::link(href: href!(page), "Open")`](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/link.md) renders an anchor and preserves shared signals across runtime navigation. Prefetch defaults to `PrefetchMode::Intent`. Select `Viewport` or `Never` per link, via `cx.with(mode)` or on the router. For custom anchors spread `link_attrs(cx, href!(page), prefetch_mode(cx))`. Keep page renders free of mutations even if the link is never followed.

Check the script URL and status, the first HTML, subsequent requests and DOM updates. A page refresh instead of a region update often means a tracked server read escaped the shard. For a 404 or 405 check endpoint registration, method, runtime headers and layer ordering. For lost focus or misassigned state, check loop keys and element IDs. Test direct navigation, back/forward and a rapid sequence of changes.

When contributing to Topcoat itself, [the coherence suite](https://github.com/tokio-rs/topcoat/blob/main/docs/runtime/coherence.md) compares Rust with JavaScript in V8. Run `cargo test -p topcoat-runtime-coherence` at the upstream workspace root. Add deterministic `coherent!` cases, including `async =>` where needed. Rebuild changed browser code in `crates/topcoat-runtime/browser` with `yarn install --frozen-lockfile`, `yarn build` and `yarn test`. The suite compares expression outcomes. Browser interaction and markup still need separate checks.
