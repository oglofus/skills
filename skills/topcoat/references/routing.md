# Routing and errors

## Register the handler

Use the project's [router](https://github.com/tokio-rs/topcoat/blob/main/docs/router.md) style. In [module routing](https://github.com/tokio-rs/topcoat/blob/main/docs/router/module.md), place `module_router!()` in the route root, typically `src/app.rs`. Declare each child via `mod`. The root serves `/`. The module path `app::_public::record_labels` serves `/record-labels`. Function names have no effect. A path beginning with `./` extends the module path. `./` alone adds a trailing slash. The default router redirects the other slash form.

- `module_router!()` collects module-derived handlers under its module. An absolute path opts out. For explicit paths use `Router::builder()` or append registrations to the module builder. Add `.page(handler)`, `.route(handler)`, `.layout(handler)` and `.layer(handler)` as needed.
- `.discover()` via `RouterBuilderDiscoverExt` collects absolute handlers and integrations such as procedures, shards and fonts. Both forms of discovery need `discover`. Avoid registering the same path and method twice. Logical groups vanish from the URL and can cause collisions.
- [Pages](https://github.com/tokio-rs/topcoat/blob/main/docs/router/page.md) serve GET by default and return `Result<impl View>`. [Routes](https://github.com/tokio-rs/topcoat/blob/main/docs/router/route.md) take a method such as `#[route(POST)]` or `#[route(GET "/health")]` and return `Result<T>` with `T: AsyncIntoResponse`. Both can specify a list like `[GET, POST]` or `*`. An explicit method wins over `*`. GET covers HEAD unless overridden. See [HTTP](http.md) for bodies.

## Capture parameters and generate links

Here `mod tracks;` belongs in the root. The following file defines a list and a detail page together for illustration. The inner module could live in `src/app/tracks/track_id.rs`.

```rust
// src/app/tracks.rs
use topcoat::{
    Result,
    context::Cx,
    router::{href, page},
    view::{View, view},
};

mod track_id {
    use super::*;
    use topcoat::router::module_param;

    module_param!(pub(super) track_id: u64 else bad_request);

    #[page]
    pub(super) async fn detail(cx: &Cx) -> Result<impl View> {
        let id = track_id(cx)?;
        Ok(view! {
            <h1>
                "Track "
                (id)
            </h1>
        })
    }
}

#[page]
async fn list(cx: &Cx) -> Result<impl View> {
    Ok(view! { <a href=(href!(track_id::detail, track_id: 7))>"Track seven"</a> })
}
```

- [`module_param!`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/module_param.md) declares the capture and sets the module's segment. Nest modules for multiple captures. Alternatively [`segment!`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/segment.md) sets `rename: "..."` verbatim or `kind: Static`, `Group`, `Param` or `CatchAll`. Use one segment declaration per non-root module. A bare segment override creates no accessor.
- [`path_param!(slug)`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/path_param.md) creates an accessor for a capture written in a path such as `#[page("./{slug}")]`. Untyped values are decoded `&str`. Typed declarations parse once via `FromStr`, returning a borrowed value or error. `else bad_request` or `else not_found` maps the error for `?`. Reading a missing capture panics. A final `{*rest}` consumes one or more segments. `path_param!(*rest)` preserves decoded boundaries, including encoded slashes. Typed tails return a parsed slice on success.
- For [query strings](https://github.com/tokio-rs/topcoat/blob/main/docs/router/query_params.md) use `#[query_params(error = bad_request)]` on a named-field struct, then `query_params::<Filters>(cx)?`. The macro derives Deserialize and memoizes parsing. Use `Option<T>` for missing or empty keys. `#[serde(default)]` does not supply missing required fields. Only redirect invalid queries to `"?"` when the empty query is valid.
- For [links and form actions](https://github.com/tokio-rs/topcoat/blob/main/docs/router/href.md) render `href!(handler, name: value)` directly. Supply every parameter exactly once. Make the parameter declaration visible and qualify it by module path if out of scope. Use a collection for a catch-all. Values are encoded per segment. Reject empty, `.` and `..` segments before building links. Use `.query(serializable)`, `.fragment("lyrics")` and `.absolute()` with a configured `BaseUrl`. `.is_current(cx)` ignores fragments and checks the query only if the link supplies one. Use `.resolve(cx)` for a string. For a heterogeneous navigation list store `&(dyn HrefTarget + Sync)` and use `href!(*target)`. External links can use URL strings.

## Wrap the right scope

A [layout](https://github.com/tokio-rs/topcoat/blob/main/docs/router/layout.md) takes `(cx: &Cx, slot: Slot<'_>)`, returns `Result<impl View>` and renders `(slot)` for inner pages. An API route skips layouts. A [layer](https://github.com/tokio-rs/topcoat/blob/main/docs/router/layer.md) takes `(cx: &Cx, body: Body, next: Next<'_>)`, often returns `Result<Response>` and calls `next.run(cx, body).await`. Use a layer to pass request values to the handler. See [request state](context.md).

Matching uses registered logical prefixes, including group segments and exact parameter names. A literal `/admin` will miss `/(staff)/admin`. Broader scopes run outside narrower ones. Explicit layers at one path run last-registered first. Keep discovered layer paths unique.

## Diagnose the response

- Inspect `router.routes()`, each `path()` and `methods()`, then test `router.handle(request).await`. A missing path gives 404. A method mismatch gives 405 with `Allow`. Only a pathless layer, e.g. `LayerFn::new(None::<&Path>, handler)`, sees both as errors from `next.run`. `#[layer("/")]` is scoped to matched handlers. For runtime POSTs check [runtime setup](runtime.md) first.
- Use [`not_found!()`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/not_found.md) in the module to send otherwise unmatched descendants through a layout's error boundary. Its catch-all excludes the prefix itself. Keep a page for that URL.
- Use [`router::error::RouterErrorExt`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/error.md) for `.ok_or_not_found()?` and similar conversions. A `bad_request` description reaches the client. Unexpected errors default to 500. A boundary must render the intended status, e.g. `(StatusCode::NOT_FOUND)`, and propagate unrelated errors.
- After a successful POST use `Ok(see_other(href!(list).resolve(cx)))` for a 303 GET. `redirect` preserves the method (307). For server-side redispatch use `Err(rewrite(target, body).method(Method::GET).with(value).into())`. Rewrites restart matching, layers and memoization, discard pending response changes and retain the browser URL. Check `original_uri(cx)` when the incoming URL matters. Repeating a method, path and query, or exceeding eight rewrites, fails.
