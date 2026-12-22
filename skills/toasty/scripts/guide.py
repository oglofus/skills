#!/usr/bin/env python3
"""Find Toasty documentation for a Cargo project. Only --fetch uses the network."""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1] / "references"
REPO = "https://github.com/tokio-rs/toasty"
RAW = "https://raw.githubusercontent.com/tokio-rs/toasty"
LINK = re.compile(re.escape(REPO) + r"/blob/main/([\w./-]+)\)")


def topic(path):
    return path.removeprefix("docs/").removeprefix("guide/src/").removesuffix(".md")


def catalog():
    """Index the same original sources used by the local topic guides."""
    entries = {}
    for ref in sorted(REFERENCES.glob("*.md")):
        body = ref.read_text(encoding="utf-8")
        for section in re.split(r"(?m)(?=^## )", body):
            for path in LINK.findall(section):
                if ".." in Path(path).parts or Path(path).is_absolute():
                    raise ValueError(f"Bad path in {ref.name}")
                entries.setdefault(topic(path), (path, ref, section.strip()))
    return entries


def output(cmd, cwd):
    # A rustup proxy can download a missing toolchain before Cargo sees --offline.
    env = dict(os.environ, RUSTUP_AUTO_INSTALL="0", CARGO_NET_OFFLINE="true")
    return subprocess.check_output(
        cmd, text=True, cwd=cwd, env=env, stderr=subprocess.PIPE, timeout=30
    )


def resolve(manifest):
    """Return local package, upstream revision if known, and a display label."""
    cwd = manifest.resolve().parent if manifest else Path.cwd()
    cmd = ["cargo", "metadata", "--offline", "--locked", "--format-version", "1"]
    if manifest:
        cmd.extend(["--manifest-path", str(manifest.resolve())])
    host = re.search(r"(?m)^host: (\S+)", output(["rustc", "-vV"], cwd))
    if host:
        cmd.extend(["--filter-platform", host[1]])
    packages = json.loads(output(cmd, cwd))["packages"]
    found = [p for p in packages if p["name"] == "toasty"]
    if not found:
        return None, None, "No resolved Toasty dependency"
    if len(found) > 1:
        return None, None, "Multiple Toasty versions or sources. Use --checkout"
    package = found[0]
    root = Path(package["manifest_path"]).parent
    source = package["source"] or ""
    revision = ""
    vcs = root / ".cargo_vcs_info.json"
    if source.startswith("registry+") and vcs.is_file():
        revision = json.loads(vcs.read_text(encoding="utf-8")).get("git", {}).get("sha1", "")
    elif re.match(re.escape("git+" + REPO) + r"(?:\.git)?[?#]", source):
        revision = source.partition("#")[2]
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        revision = None
    return root, revision, "Toasty " + package["version"]


def original(root, path):
    if root:
        if root.parent.name == "crates":
            source = root.parent.parent / path
            if source.is_file():
                return source
        if path == "crates/toasty/CHANGELOG.md":
            path = "CHANGELOG.md"
        if (root / path).is_file():
            return root / path
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", nargs="?", help="e.g. schema-management or dev/roadmap")
    parser.add_argument("--list", action="store_true", help="show topics by local guide")
    parser.add_argument("--manifest-path", type=Path, help="path to the app's Cargo.toml")
    parser.add_argument("--checkout", type=Path, help="read from a Toasty repository root")
    parser.add_argument("--fetch", action="store_true", help="download a missing original from GitHub")
    args = parser.parse_args()
    entries = catalog()
    if args.list:
        for name in sorted({v[1].name for v in entries.values()}):
            print(name, " ".join(sorted(k for k, v in entries.items() if v[1].name == name)))
        return 0
    key = topic(args.topic or "")
    if key not in entries:
        parser.error("Choose a topic from --list.")
    path, ref, section = entries[key]
    if args.checkout:
        local = args.checkout / path
        if not local.is_file():
            parser.error(f"Missing file in checkout: {local}")
        print(local, file=sys.stderr)
        sys.stdout.buffer.write(local.read_bytes())
        return 0

    try:
        root, revision, label = resolve(args.manifest_path)
    except (OSError, ValueError, subprocess.SubprocessError):
        root, revision, label = None, None, "Locked offline Cargo metadata unavailable"
    branch = revision or "main"
    print(f"{label}. Source: {REPO}/blob/{branch}/{path}", file=sys.stderr)
    local = original(root, path)
    if local:
        print(local, file=sys.stderr)
        sys.stdout.buffer.write(local.read_bytes())
        return 0
    if not revision:
        print("Unpinned upstream reference (main).", file=sys.stderr)
    if args.fetch:
        try:
            with urllib.request.urlopen(f"{RAW}/{branch}/{path}", timeout=15) as result:
                data = result.read()
            sys.stdout.buffer.write(data)
            return 0
        except OSError as err:
            print(f"Download failed: {err}", file=sys.stderr)
    print(f"Bundled summary from {ref} (see SKILL.md for revision)", file=sys.stderr)
    print(ref.read_text(encoding="utf-8").strip() if key == "schema-management" else section)
    return 1 if args.fetch else 0


if __name__ == "__main__":
    sys.exit(main())
