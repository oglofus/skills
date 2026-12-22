# Metadata, localization and mail

## Produce public URLs and head tags

Register the app's public origin with `.with(BaseUrl::new(origin)?)` using `topcoat::context::BaseUrl`. Relative URLs used in absolute contexts, including canonical links, preview assets and sitemaps, can panic without it. Preserve the deployment's configured origin.

Enable [`metadata`](https://github.com/tokio-rs/topcoat/blob/main/docs/metadata.md) for page titles, descriptions, canonical URLs, viewport, robots, theme color and social cards. Set defaults with a layout attribute such as `#[layout(with(Metadata::new().title("Library")))]`. Override fields on a page using `with(...)`. Render `topcoat::metadata::tags()` first in `<head>` so the charset appears early. It also emits a default viewport. Remove duplicate manual tags.

- Read merged fields with `metadata(cx).await?`. A raw context lookup sees only the closest entry. Unset fields inherit. Removal methods such as `no_description` explicitly suppress inheritance.
- Use `Metadata::from_fn` for an async per-request loader. Share database reads through [memoized helpers](context.md). Translations from `t!` and images from `asset!` can be passed directly.
- `Url::Current` excludes the query. Use `Url::route(&handler)` for parameterless routes and `href!` in a loader for dynamic routes. Open Graph can inherit page title, description and canonical URL. An explicit layout Open Graph title takes precedence over the page's ordinary title. A page's image list replaces the inherited list. Add image size and alt text. X cards use Open Graph content with `Twitter` settings for format and accounts.
- For [XML sitemaps](https://github.com/tokio-rs/topcoat/blob/main/docs/router/content/sitemap.md), enable `sitemap` and return `Sitemap::new().url("/").urls(entries)` from a route at `/sitemap.xml`. `SitemapUrl` accepts `last_modified`, `change_frequency` and `priority`. Include only public locations. Check rendered URLs against the canonical tags.

## Choose the locale and load Fluent

With [`l10n`](https://github.com/tokio-rs/topcoat/blob/main/docs/l10n.md), pick a `Locale` in a layer. Use `negotiate(accept_language(cx), &available)` with an explicit default or parse a `module_param!` of type `Locale` and reject unsupported languages. Pass `next.run(&cx.with(locale), body).await`. A child context created in a layout does not reach the page handler. Set `<html lang=(locale(cx).id()) dir=(locale(cx).id().direction())>`. For mail select the recipient's locale.

- `l10n-number` enables `Number`. `l10n-datetime` enables `DateTime` with date and time styles. Enabling `jiff` also supports `DateTime::from` for Jiff values. Zoned values keep their zone and timestamps render in UTC.
- `l10n-fluent` adds [`messages!`](https://github.com/tokio-rs/topcoat/blob/main/docs/l10n/fluent/messages.md) and number support. Declare it once per module. `messages!("{mod}/l10n/{locale}.ftl")` in `src/library.rs` loads `src/library/l10n/en.ftl` and siblings. Use exactly one `{locale}` placeholder. For multiple files per locale use `"./l10n/{locale}/**/*.ftl"`. Relative paths beginning with `./` resolve from the source file, bare paths from the crate root.
- Each declaration creates its own `t!` and `t::locales()`. Use `t!(greeting, name: display_name)`, `t!(search.placeholder)` or quoted hyphenated keys. Render directly in markup. Use `.resolve(cx)` or `.resolve_in(&locale)` for strings. Fluent `NUMBER` and `DATETIME` take formatting options.
- Regional messages can inherit within the same language. An unavailable translation displays its key and arguments. Run `topcoat l10n check` to reload files and check keys, attributes, variables and references. Plain Cargo builds may miss newly added files. Test the chosen locale, fallback locale and generated document direction.

## Compose and test email

Enable [`mail`](https://github.com/tokio-rs/topcoat/blob/main/docs/mail.md) and register `.with(Mailer::new(transport))`. Use a cloned `MemoryTransport` in tests to inspect the collected messages or `FileTransport` to review local `.eml` files. `SmtpTransport` needs `mail-smtp`. Choose the transport for the requested environment.

Build through `Mail::builder()`. Supply a sender via `Mailbox::new` or `Mailbox::named`, a recipient collection, subject and body. A non-live HTML view generates a plain-text alternative unless overridden. On `main` use `.html(view).await?`. The 0.12.1 API uses `.html(cx, view).await?`. Check absolute links and image URLs. Pair `Attachment::inline` with `cid:` references and use `Attachment::new` for downloads.

`.build()?` validates the message. `send(cx, mail).await?` delegates to the configured transport. The receipt confirms transport acceptance only. Use its message ID for reply threading. For custom transports `Mail::formatted` provides the wire representation.
