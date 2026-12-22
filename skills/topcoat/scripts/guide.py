#!/usr/bin/env python3
"""Read a Topcoat guide from the project's resolved crates without network access."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = "https://github.com/tokio-rs/topcoat/blob/"
REFS = Path(__file__).resolve().parents[1] / "references"


def topics():
    # Keep one source of truth for the catalog and its topic groups.
    pattern = re.compile(re.escape(REPO) + r"main/docs/([\w/-]+)\.md\)")
    return {
        f.stem: sorted(set(pattern.findall(f.read_text(encoding="utf-8"))))
        for f in sorted(REFS.glob("*.md"))
    }


def output(cmd, cwd):
    # A rustup proxy can download a missing toolchain before Cargo sees --offline.
    env = dict(os.environ, RUSTUP_AUTO_INSTALL="0", CARGO_NET_OFFLINE="true")
    return subprocess.check_output(
        cmd, text=True, cwd=cwd, env=env, stderr=subprocess.PIPE, timeout=30
    )


def cargo_packages(manifest):
    cwd = manifest.resolve().parent if manifest else Path.cwd()
    cmd = ["cargo", "metadata", "--offline", "--locked", "--format-version", "1"]
    if manifest:
        cmd.extend(["--manifest-path", str(manifest.resolve())])
    # Avoid resolving uncached dependencies for other platforms.
    host = re.search(r"^host: (\S+)", output(["rustc", "-vV"], cwd), re.MULTILINE)
    if host:
        cmd.extend(["--filter-platform", host[1]])
    try:
        metadata = json.loads(output(cmd, cwd))
    except subprocess.CalledProcessError:
        # In Topcoat's own workspace the manuals exist even without cached dependencies.
        metadata = json.loads(output([*cmd, "--no-deps"], cwd))
    return [p for p in metadata["packages"] if p["name"].startswith("topcoat")]


def local_guides(packages, topic, relative_path):
    # The source tree centralizes guides. Published crates package them separately.
    group, _, subpath = topic.partition("/")
    crate = "topcoat-" + {"context": "core"}.get(group, group)
    for p in packages:
        root = Path(p["manifest_path"]).parent
        if p["name"] == "topcoat":
            yield root / relative_path
            if root.parent.name == "crates":
                yield root.parent.parent / relative_path
        if subpath and p["name"] in (crate, crate + "-macro", crate + "-coherence"):
            yield root / "docs" / (subpath + ".md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("topic", nargs="?", help="e.g. README, router/href or view/view")
    parser.add_argument("--list", action="store_true", help="list topics by reference")
    parser.add_argument("--checkout", type=Path, help="read from a Topcoat repository root")
    parser.add_argument("--manifest-path", type=Path, help="path to the app's Cargo.toml")
    args = parser.parse_args()
    catalog = topics()
    if args.list:
        print("Overview  README")
        for name, keys in catalog.items():
            print(f"{name}.md  " + "  ".join(keys))
        return 0
    topic = (args.topic or "").removeprefix("docs/").removesuffix(".md")
    if topic != "README" and not any(topic in keys for keys in catalog.values()):
        parser.error("Choose a guide from --list.")
    relative_path = "README.md" if topic == "README" else f"docs/{topic}.md"
    if args.checkout:
        local = args.checkout / relative_path
        if not local.is_file():
            parser.error(f"Missing file in checkout: {local}")
        print(local, file=sys.stderr)
        sys.stdout.buffer.write(local.read_bytes())
        return 0
    try:
        packages = cargo_packages(args.manifest_path)
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Locked offline Cargo metadata unavailable.", file=sys.stderr)
        packages = []
    apps = [p for p in packages if p["name"] == "topcoat"]
    source_ref = "main"
    if len(apps) == 1:
        app = apps[0]
        print("Topcoat " + app["version"], file=sys.stderr)
        paths = {
            f.resolve() for f in local_guides(packages, topic, relative_path) if f.is_file()
        }
        if len(paths) == 1:
            guide = paths.pop()
            print(guide, file=sys.stderr)
            sys.stdout.write(guide.read_text(encoding="utf-8"))
            return 0
        vcs = Path(app["manifest_path"]).with_name(".cargo_vcs_info.json")
        source = app["source"] or ""
        revision = ""
        if source.startswith("registry+") and vcs.is_file():
            info = json.loads(vcs.read_text(encoding="utf-8"))
            revision = info.get("git", {}).get("sha1", "")
        elif re.match(r"git\+https://github\.com/tokio-rs/topcoat(?:\.git)?[?#]", source):
            revision = source.partition("#")[2]
        if re.fullmatch(r"[a-f0-9]{40}", revision):
            source_ref = revision
    else:
        print(f"Found {len(apps)} Topcoat packages. Cannot select a release.", file=sys.stderr)
    print("No unique local guide. Check the upstream version and path at",
          f"{REPO}{source_ref}/{relative_path}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
