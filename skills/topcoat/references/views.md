# Views and streaming

## Compose HTML

A [view](https://github.com/tokio-rs/topcoat/blob/main/docs/view.md) represents work that runs when rendered. [`view!`](https://github.com/tokio-rs/topcoat/blob/main/docs/view/view.md) captures the surrounding `cx` by move. A borrowed `&Cx` must outlive the view. Shadow `let cx = cx.with(value);` before constructing the view to give its components a different context. Use an owned clone for work that escapes the handler.

- Write quoted text, `(rust_expression)` for server values and `$(...)` for [runtime expressions](runtime.md). Leave void elements like `<input>` unclosed. Close all other tags. Use literal HTML names, including dashed attributes. Parentheses also interpolate dynamic tag or attribute names.
- Use `if`, `match`, `for` and `let` directly within children or attribute lists. Wrap multiple sibling nodes of one match arm in braces. Interpolate numbers directly. Keep static text literal and rely on contextual escaping. Never send untrusted values through unescaped markup APIs.
- `disabled=(flag)` controls presence. `disabled="false"` still disables the control. `title=(optional_title)` omits `None`. Use strings for enumerated and ARIA states such as `aria-expanded="false"`.
- Components can render concurrently. Output keeps markup order. Perform work with ordering requirements before building the view. If a render repeats the same lookup, use [per-request memoization](context.md).

## Define a reusable component

Call a [component](https://github.com/tokio-rs/topcoat/blob/main/docs/view/component.md) inside markup by its Rust name with comma-separated named props. Put child markup after the last comma without separators between sibling nodes. A parameter named `child` with type `Child<'_>` receives the children.

```rust
use topcoat::{
    Result,
    context::Cx,
    view::{Attributes, Child, View, class, component, view},
};

#[component]
pub async fn notice(
    cx: &Cx,
    #[default] important: bool,
    #[default] mut attrs: Attributes,
    child: Child<'_>,
) -> Result<impl View> {
    let extra = attrs.remove("class");
    Ok(view! {
        <aside class=(class!("notice", "font-bold" if important, extra)) (attrs)>
            (child)
        </aside>
    })
}
```

In `view!` with `attributes` imported, call `notice(important: true, attrs: attributes! { class="p-3" }, "Saved")`. Use `#[default]` for an optional child, `#[default(expr)]` for a lazy fallback and `#[into]` for convertible props. A separate [`#[derive(Props)]`](https://github.com/tokio-rs/topcoat/blob/main/docs/view/props.md) struct provides a builder whose `build()` requires all mandatory fields. For recursion or heterogeneous return types import `ViewExt` and box the view with `.boxed()`.

- [`attributes!`](https://github.com/tokio-rs/topcoat/blob/main/docs/view/attributes.md) borrows `cx` and builds immediately. Later insertions replace the same key. Spreading consumes the collection. Clone it only to reuse it.
- [`class!`](https://github.com/tokio-rs/topcoat/blob/main/docs/view/class.md) skips absent entries and joins the rest. Extract a forwarded class before spreading. This preserves caller classes but does not resolve conflicting Tailwind utilities. Use `class="..."` for a fixed list or `StaticClass` for a reusable literal constant.

## Preserve identity and response semantics

- Put `#[key(item.id)]` before each `for item in items` that hosts stateful components, shards or live regions. An unkeyed outer loop makes nested identity ambiguous. Use a stable HTML `id` for DOM reordering too. For a label and its input, call `element_id(cx)` once inside a keyed row component and reuse the result.
- **Loop version difference.** On `main` the loop rebinds `cx` for each iteration. In 0.12.1 ordinary expressions retain the outer binding. For a helper called directly in a loop on that release use `&cx.keyed(item.id)`. A keyed component per item works across both versions.
- A status or header in node position sets response metadata. First status and first occurrence per header name in markup order win. Place layout overrides before `(slot)` and defaults after it. Plain string rendering loses these declarations.
- For one non-live render use `ViewExt::single`. In 0.12.1 `view.single().await?` yields `ViewHandle` and `.render(cx)` gives HTML. On `main` it yields `Rendered` with `.html`. Custom rendering also changed from `NodeViewParts` and `PartsWriter` to `NodeFragment` and `Formatter`. Select the corresponding attribute, element or class trait for other positions. Check the installed guide before implementing one.

## Choose a streaming boundary

Use `suspense(fallback: view! { "Loading…" }, slow_component())` for a delayed child. Use `error_boundary` with a fallback closure to handle a failure and [preserve its status](routing.md). Use [`live!` and `emit!`](https://github.com/tokio-rs/topcoat/blob/main/docs/view/live.md) for multiple replacements.

```rust
use topcoat::view::{emit, live};

Ok(view! {
    (live! {
        emit! { <p>"Reading catalog…"</p> }?;
        let total = load_count(cx).await?;
        emit! {
            <p>
                (total)
                " tracks"
            </p>
        }
    })
})
```

Here `load_count` is application code. The first emission gates initial HTML. Emit at least once on each successful path, propagate intermediate errors and finish with `Result<EmitToken>`. Each emission replaces the whole region. A finite HTTP stream includes its own update script. Apply cookies and headers before streaming. `.single()` panics for live views and `.first()` drops subsequent emissions.

For persistent updates, enable the [browser runtime](runtime.md). `connected(cx)` first returns false and requests a connection after HTTP finishes. Emit the current state and return promptly. On a connected render subscribe before loading fresh data, emit, then wait for changes. A reconnect starts over, so launch durable jobs elsewhere. `connected_untracked(cx)` only checks the current state. The default limit is 64 connected renders per socket, configurable via `max_runs_per_connection`.
