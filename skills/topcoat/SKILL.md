---
name: topcoat
description: >-
  Build, debug, or review Rust web applications that use tokio-rs/topcoat. Use for Topcoat routing, view! components, browser signals, shards, procedures, request context, assets, and CLI setup.
license: MIT
---

# Topcoat

## Start with the app

Check the target package's `Cargo.toml`, `Cargo.lock`, enabled features, `build.rs`, router and nearest similar handler. Check `topcoat --version` separately for CLI work. Match the dependency source as well as the version. The published 0.12.1 crate and the upstream snapshot below share a version number but differ in view rendering and mail APIs. Keep the existing routing, styling and interaction choices unless the task changes them.

Choose the smallest mechanism that fits the behavior.

| Need | Use |
| --- | --- |
| A document or reusable HTML | `#[page]` for the document, `#[component]` for reusable markup |
| A form mutation, API, download or protocol endpoint | `#[route(...)]` with one optional extractor and a response |
| Immediate browser feedback | A `signal` read by `$(...)` in `view!` |
| Fresh server HTML as state changes | `#[shard]` for a region, a tracked server read for a whole page |
| Data or a mutation from a browser event | `#[procedure]` awaited inside a runtime event handler |
| Output over time | `suspense` for a delay, `live!` and `emit!` for repeated replacement |

Use `cx: &Cx` first on macro handlers and components. Call components by name in markup without `cx`. Pass it explicitly to ordinary helpers. Prefer `href!` for internal destinations. Keep mutations out of rendering because components may run concurrently, pages can be prefetched and renders can repeat. Authorize and validate each endpoint, including shard and procedure requests that bypass page guards.

## Read the relevant reference

| Task | Local guidance |
| --- | --- |
| Scaffold, select features, run, format or host | [Setup and CLI](references/setup.md) |
| Route discovery, URL parameters, links, layouts, layers, redirects, 404 or 405 | [Routing](references/routing.md) |
| Templates, props, attributes, keyed loops, status and streaming | [Views](references/views.md) |
| Signals, expressions, records, procedures, shards, navigation and runtime tests | [Browser runtime](references/runtime.md) |
| Context, cached reads, guards, cookies and sessions | [Request state](references/context.md) |
| Bundling, Tailwind, UI, custom registries, fonts and icons | [Assets and UI](references/assets.md) |
| Extractors, multipart, SSE, sockets, Tower, OpenAPI, htmx, Alpine AJAX or Datastar | [HTTP and interop](references/http.md) |
| Metadata, sitemaps, localized text, Fluent and mail | [Publishing and messages](references/services.md) |

## Check a guide against the application

The [optional helper](scripts/guide.py) requires Python 3.9+. Run it from the Rust project with `SKILL` set to the absolute path of this skill's directory. It reads locked Cargo metadata offline. Use `--manifest-path path/to/Cargo.toml` for another package or `--checkout PATH` for a local Topcoat source tree.

```sh
python3 "$SKILL/scripts/guide.py" --list
python3 "$SKILL/scripts/guide.py" router/href
python3 "$SKILL/scripts/guide.py" view/view
```

If no unique packaged guide is available, the helper reports an upstream link and exits nonzero. Links to `main` are unpinned. Check CLI flags with `--help`.

## Verify the changed behavior

Use the project's Rust checks and `topcoat fmt --check` on the changed files. For routing, exercise the built router and check status, headers and body on success and a relevant failure. For interactive changes, check initial HTML and browser updates separately, including network requests, focus and retained state where relevant. For assets, test the matching bundle. State which checks actually ran.

The references cover the [README](https://github.com/tokio-rs/topcoat/blob/main/README.md) and [documentation at 2a3ce69](https://github.com/tokio-rs/topcoat/tree/2a3ce694b5f9b9f6541c3da79ae163348c1bcea3/docs). Their topic links follow `main`. For further detail see [upstream examples](https://github.com/tokio-rs/topcoat/tree/main/examples), [llms.txt](https://github.com/tokio-rs/topcoat/blob/main/llms.txt) and the [crate API](https://docs.rs/topcoat/) for the resolved version. Treat roadmap items as proposals.
