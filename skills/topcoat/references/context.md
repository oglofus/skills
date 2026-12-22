# Request state, cookies and sessions

## Pick the scope

[`Cx`](https://github.com/tokio-rs/topcoat/blob/main/docs/context.md) stores values by exact Rust type. Retrieve an `Arc<Pool>` as `context::<Arc<Pool>>(cx)` if that is what the app registered. This panics if missing. Use `try_context` when absence is expected and `iter_context::<T>(cx)` to collect shadowed entries from nearest to farthest. Give unrelated values of the same type distinct wrappers. Access HTTP details through `router::request`.

| Where a value originates | How to expose it |
| --- | --- |
| App-wide pool or configuration | `builder.with(value)` for a shared `Send + Sync + 'static` value |
| Static information about the matched handler | `with(...)` on a layer, layout, page or route attribute |
| Request-specific derived data | `cx.with(value)` or `cx.with_many((a, b))` returns a child. Pass it to `next.run(&cx, body).await` or shadow `cx` before `view!` |
| Routerless rendering and tests | `Cx::new().with(value)` or `.with_shared(Arc<ContextMap>)` |
| A stream or task outliving the handler | Clone the context and move the clone into the task |

Precedence rises from the builder through outer to inner layers, outer to inner layouts, the handler and finally request-local overrides. Route context is available when the router selects the handler, including in an outer layer, and absent on misses. Values are built once. For per-request computation store a `BoxCxFn` and call `.call(cx).await`. Use `router.context()` and `router.routes()` to inspect configuration.

## Deduplicate reads

Call a helper like `require_member(cx).await?` wherever protected data is used. Put shared reads behind [`#[memoize]`](https://github.com/tokio-rs/topcoat/blob/main/docs/context/memoize.md) where appropriate. This example returns a borrowed title to all callers of the same lookup within a request.

```rust
use topcoat::context::{Cx, context, memoize};
use std::collections::HashMap;

struct Titles(HashMap<u64, String>);

#[memoize(as_ref)]
fn title(cx: &Cx, id: u64) -> Option<String> {
    context::<Titles>(cx).0.get(&id).cloned()
}
```

The declared output must be owned, `Send + Sync + 'static`. Callers pass `cx` explicitly. Ordinary memoization returns `&T`. `as_ref` turns `Option<T>` into `Option<&T>` and `Result<T, E>` into `Result<&T, &E>`. Inputs other than `cx` must implement `Hash`. Include every relevant field because Topcoat keys by hash.

Concurrent calls can share work. Context reads, including missing values and indirect reads, are dependencies. Shadowing a dependency can trigger a new lookup. Mutating a value in place or writing to the database does not invalidate a cached result. Avoid relying on stale lookups after a write. Recursing with the same unfinished inputs panics.

## Write cookies before streaming

Enable `cookie`, add `.layer(CookieLayer::new())` and import `topcoat::cookie::Cookies`. The [request jar](https://github.com/tokio-rs/topcoat/blob/main/docs/cookie.md) from `cookies(cx)` reflects pending additions and removals. `add` accepts a tuple or `Cookie::build((name, value))` with attributes. To clear a cookie, match its name, path and domain. Defaults fill missing attributes while overrides replace existing ones. Host-prefix adapters enforce secure host scoping when the override variant is used.

Pending writes can accompany errors or redirects. A sealed jar panics on writes. Use the same persisted `Key` across instances via `.with(key)` for `signed_cookies(cx)` (tamper detection) or `private_cookies(cx)` (also confidential). Use `cookie_store::<T, _>(jar, name)` for typed JSON. `parse()` distinguishes missing and malformed cookies. Fallbacks like `parse_or_default()` combine those cases. After `set` or `update`, call `commit()?` to queue the change.

## Manage a login

The [session module](https://github.com/tokio-rs/topcoat/blob/main/docs/session.md) handles token transport. The app owns the user lookup, authorization, expiry and revocation. Enable `session` and, for the default cookie store, `cookie` and its layer. Use HTTPS for the default `__Host-` cookie. It uses `Secure`, `HttpOnly`, `SameSite=Lax` and `Path=/`. Make changes before streaming.

| Action | Server responsibility |
| --- | --- |
| Login | Authenticate first. Call `session::start(cx).await?` and persist `token_hash`, user ID and `expires_at`. Keep raw tokens out of storage and logs. |
| Resolve | `session::token_hash(cx).await?` can be absent. Reject unknown, expired and revoked records. Check access to the requested resource. |
| Slide expiry | Validate the session before `refresh` and save the renewed expiry. |
| Change privileges | Use `rotate`, revoke `rotation.revoked` and save `rotation.session` together. |
| Logout | Use a mutation route. Delete the record for the hash returned by `stop`. Revoke other sessions explicitly if requested. |

Override the default 30-day lifetime with `SessionLifetime(duration)`. A custom `SessionTokenStore::new(store)` changes token transport only. Test missing and expired sessions, replay of the old token after rotation or logout, and direct access to every protected endpoint.
