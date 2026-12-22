# HTTP endpoints and integrations

## Read once and return the right content

A page or route has `cx: &Cx` and at most one [`FromRequest` argument](https://github.com/tokio-rs/topcoat/blob/main/docs/router/content.md). Destructure it in the signature, e.g. `Json(input): Json<CreateTrack>`. Use `router::content::Json` for JSON and `Form` for query data on GET/HEAD or URL-encoded bodies on other methods. Add the needed Serde derives. An optional extractor accepts absent input. Malformed input still returns 400. Path and query accessors read from `cx` separately.

- Buffered extractors default to 2 MiB. A larger body gives 413. Use `with(BodyLimit::max(bytes))` on the upload route to scope an exception. Raw `Body` bypasses this limit. Delegate buffering to `router::request::Bytes` in custom extractors.
- For uploads enable `multipart` and accept `mut form: Multipart` from [`router::content::multipart`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/content/multipart.md). Loop over `form.next_field().await?`. Check each field, consume via `text` or `bytes`, stream via `chunk` or drop it before the next field. The request limit spans all fields.
- A response tuple can start with `StatusCode` and contain headers or extensions before the final body. Example return type and value are `Result<(StatusCode, Json<Track>)>` and `Ok((StatusCode::CREATED, Json(track)))`. Use `Js` and `Wasm` for the corresponding browser MIME types. Return a rendered view for an HTML fragment. Check the [release-specific return type](views.md).
- `OriginPolicy` runs before layers and checks cross-origin mutations and WebSocket handshakes by default. Keep writes off GET. Verify authentication, authorization and allowed origins separately. For specific cross-origin clients scope `OriginPolicy::trust_origins` to the required routes. Forwarded addresses only inform `client_ip(cx)` when the app has configured trusted proxies.

## Choose a transport

| Need | Integration and checks |
| --- | --- |
| Push events over HTTP | Enable [`sse`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/content/sse.md). Return `Sse::new(stream)` where items are `Result<Event>`. Use `.data` or `.json_data` and IDs. Add `.keep_alive(KeepAlive::new())` for idle streams. Resume with `last_event_id(cx)`. Test disconnect cleanup and reconnection. |
| Two-way messages | Enable [`websocket`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/content/websocket.md). Accept `WebSocketUpgrade` on GET, check access before `on_upgrade`, select subprotocols and limits, and return the handshake response. Use `recv` and `send` in the callback. Stop when closed. Invalid headers produce 400. |
| Repeated HTML replacement | See [live regions](views.md) and [connected renders](runtime.md) for framework-managed updates. |

Streams and upgrade callbacks outlive handlers. Move owned values or a cloned `Cx` into them. For a returned opaque stream, `impl Stream<Item = Result<Event>> + use<>` avoids implicit captures. Use drop-based cleanup if clients can disconnect before completion.

## Connect Tower

Enable [`tower`](https://github.com/tokio-rs/topcoat/blob/main/docs/router/tower.md). Use `TowerRoute` to mount a service. Register the base URL and its final catch-all separately. It receives the full URI unless you apply `StripPrefixLayer`. Use `TowerLayer` to apply middleware globally, including misses, or scope with `at`. It allows one inner call, so avoid retry middleware. Mounted services and middleware need `Clone + Send + Sync`.

Use `TowerService` to expose a Topcoat router inside another application. Preserve the full path for generated links. Populate `RemoteAddr` from the transport peer in request extensions. Configure proxy trust only for the actual network topology.

## Describe the API

Enable [`openapi`](https://github.com/tokio-rs/topcoat/blob/main/docs/openapi.md), add `schemars` and derive `JsonSchema` for input and response data. Attach `with(Operation::new().request::<Json<Input>>().response_with::<Json<Output>>(StatusCode::OK, "Track"))` to the route. Use `.response` for empty bodies and `.query::<Filters>()` for query parameters. Path parameters default to strings. Override through `Parameter::path("id").schema::<u64>()`. Use `Content` for custom media.

Routes appear with an explicit or inherited operation unless hidden. More specific settings override shared defaults. Parameters and responses merge by parameter or status. A security scheme documents requirements. The handler must enforce them. Generate a document via `OpenApi::new("Library", "1.0").generate(&router(cx))` or use the built router in a test. Compare `.to_json_pretty()` with actual responses, including serialization-specific fields and status codes. Topcoat does not check operation descriptions against handler signatures.

## Use the app's client library

Each integration needs its own browser script. Check both direct full-page visits and library requests, including validation failures and the exact IDs being replaced.

- [htmx](https://github.com/tokio-rs/topcoat/blob/main/docs/htmx.md) (`htmx`). Read `hx_request(cx)` and `hx_target(cx)` to choose a fragment. Put `HxRetarget`, `HxReswap` and other response parts before the body. `HxResponseTrigger` can send client events.
- [Alpine AJAX](https://github.com/tokio-rs/topcoat/blob/main/docs/alpine_ajax.md) (`alpine-ajax`). Load the deferred plugin before deferred Alpine. Check `ajax_request`, `ajax_targets` or `ajax_target`. Return elements with IDs matching `x-target`. Use `x-target.422` for validation errors and `x-sync` for a separate alert.
- [Datastar](https://github.com/tokio-rs/topcoat/blob/main/docs/datastar.md) (`datastar` enables `sse`). `Signals<T>` reads the GET `datastar` query parameter or JSON body for other methods. `Option<Signals<T>>` supports ordinary requests. `PatchElements` morphs by ID unless a selector and mode override it. `PatchSignals` merges data and null removes a key. Return a single patch directly or stream patches converted to SSE events.
