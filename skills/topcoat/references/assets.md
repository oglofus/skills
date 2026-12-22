# Assets, Tailwind and Topcoat UI

## Trace a missing asset

1. **Declaration.** Use [`asset!`](https://github.com/tokio-rs/topcoat/blob/main/docs/asset.md) with a literal and render its handle, e.g. `<img src=(asset!("./art.webp")) alt="Cover">`. `./` and `../` start at the Rust source file. Bare paths start at the crate root. `{mod}/` starts in the module's child directory and `{out_dir}/` in the build output. Missing local files fail compilation. The bundler downloads and caches remote URLs. Use `checksum: "sha256:…"` for pinned inputs. Options include `rename`, `extension` and `content_type`.
2. **Binary.** Only handles retained in the compiled executable are bundled. Inspect `topcoat asset list` for the intended target. `topcoat dev` bundles after building. For release builds use `topcoat asset bundle --release` with the same package, binary and profile as the app.
3. **Server.** Import `asset::{AssetBundle, RouterBuilderAssetExt}`. `.assets(AssetBundle::load()?)` loads `assets/` next to the executable and serves hashed files under `/_topcoat/assets`. Pair custom `--out` with `load_dir`. A missing entry can panic during render. Deploy the binary and bundle together. For external hosting, `AssetConfig::hosted_at(base, catalog)` resolves files against the remote base using the matching manifest. It installs no serving routes.
4. **Browser.** Inspect the emitted URL, HTTP status, content type and applied styles. For fixed or runtime-created files use `fs` and `RouterBuilderDirectoryExt` with `.public_dir("./public")` or `.serve_dir("/files/{*rest}", dir)`. The catch-all excludes the prefix itself.

## Generate CSS and stage icons

Enable [`tailwind`](https://github.com/tokio-rs/topcoat/blob/main/docs/tailwind.md) and [`icon-iconify`](https://github.com/tokio-rs/topcoat/blob/main/docs/icon.md) on both the app and build dependencies if using both. Disable defaults on the build dependency. Integrate with the existing `build.rs`. For a themed project using Lucide, the setup is as follows.

```rust
fn main() {
    topcoat::tailwind::BuildConfig::new()
        .input("styles.css")
        .render()
        .unwrap();
    topcoat::icon::iconify::BuildConfig::new()
        .icon_set("lucide")
        .stage()
        .unwrap();
}
```

- Load `<link rel="stylesheet" href=(topcoat::tailwind::stylesheet!())>` in the root layout. Tailwind scans literal class names. Put complete alternatives in `class!`. Check scan roots and CSS source directives if a utility is missing.
- `render()` uses a standalone CLI and writes to `OUT_DIR`. Select an existing binary via `executable` or `executable_env`, or pin a different download with `version_checksum`. If the build script emits any Cargo rerun directives, track all relevant source, CSS and environment inputs. Exclude directories containing `target/` to avoid rebuild loops.
- For one staged icon use [`iconify_icon!("lucide:music")`](https://github.com/tokio-rs/topcoat/blob/main/docs/icon/iconify/iconify_icon.md). For many, [`iconify::include!("lucide")`](https://github.com/tokio-rs/topcoat/blob/main/docs/icon/iconify/include.md) creates constants such as `lucide::MUSIC`. The `"lucide:*"` form inlines them. Rotated or flipped icons are unsupported. Use `cache_dir` for vendored sets. Custom SVGs can use `IconData`. Render `icon(data: ICON, label: "Play")` when the icon carries meaning. Omit the label for decoration.

## Work with vendored UI

[Topcoat UI](https://github.com/tokio-rs/topcoat/blob/main/docs/ui.md) copies component source into the crate. Read `components.toml`, `styles.css` and the actual component before changing it. Use `topcoat ui list --installed` to check what is present. For fresh setup enable `ui`, configure Tailwind and run `topcoat ui init` once. Track the theme and manifest. `topcoat ui add button` installs the component, its dependencies and module declarations. Choose `--package` in workspaces. Avoid competing `src/components.rs` and `src/components/mod.rs`.

- If Cargo cannot resolve the dependency graph offline, read the installed paths in `components.toml`. For the built-in 0.12.1 registry compare `shasum -a 256 src/components/button.rs` with its recorded hash and the same file in the cached `topcoat-ui-registry` crate. A different local hash signals edits. A different registry hash signals an upstream change. Check these independently.
- Use the copied module's enum variants and sizes. Forward `attrs: attributes! { ... }`, then children. Use class helpers such as `button_variants` for a link styled as a button. Edit defaults directly if Tailwind classes conflict. Theme variables live in `:root` and `.dark`. An ancestor's `dark` class activates dark mode. Check both palettes and shadow variables.
- **Check `topcoat ui --help` before updating.** On upstream `main` update the registry dependency first, inspect `ui list`, preview `topcoat ui update --dry-run` and target names or `--theme`. Merges may leave conflict markers and fail. Resolve those before rebuilding. Preserve the CLI's dirty-tree protections.
- CLI 0.12.1 has no `ui update`. `ui add --overwrite` replaces edited files. To preserve customizations, generate the desired version in a temporary package and merge changes deliberately. `ui remove` deletes the named component but leaves dependencies.
- For a custom registry, declare the registry crate directly, expose `registry.toml` through its Cargo package metadata and select `--registry`. All registries share the install directory.

## Load fonts

Register a [font](https://github.com/tokio-rs/topcoat/blob/main/docs/font.md) via `.discover()` or `.font(FONT)`, render `topcoat::font::link(font: FONT)` in the head and apply its family in CSS. Inspect both stylesheet and font requests.

- [`font!`](https://github.com/tokio-rs/topcoat/blob/main/docs/font/font.md) groups `@font-face` declarations under a family. A standalone [`font_face!`](https://github.com/tokio-rs/topcoat/blob/main/docs/font/font_face.md) requires `font-family` and `src`. Order local and URL sources by preference. Configure weight or range, style, display and Unicode coverage. `url(asset!("./font.woff2"))` needs bundling.
- With `font-fontsource`, [`fontsource_font!`](https://github.com/tokio-rs/topcoat/blob/main/docs/font/fontsource/fontsource_font.md) selects a catalog family. Restrict weights, styles and subsets to avoid multiplying files. Default hosting uses jsDelivr. Set `host: Asset` for self-hosting. [`fontsource_font_face!`](https://github.com/tokio-rs/topcoat/blob/main/docs/font/fontsource/fontsource_font_face.md) selects one face with explicit weight and style.
