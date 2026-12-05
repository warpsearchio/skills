#!/usr/bin/env python3
"""Copy distributable skill Markdown into the Claude plugin; --check detects drift.

Root skills/ remains the source for Agent Skills and other clients. This script
runs during development only, never on plugin installation. It does not rewrite
skill content or copy repository tooling, evals, or client configuration.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_REL = Path("plugins/warpsearch")


def expected_files(root):
    files = {Path("LICENSE"): (root / "LICENSE").read_bytes()}
    for skill in sorted((root / "skills").iterdir()):
        if not skill.is_dir():
            continue
        for source in [skill / "SKILL.md", *sorted((skill / "references").glob("*.md"))]:
            files[source.relative_to(root)] = source.read_bytes()
    return files


def sync(root=ROOT, check=False):
    plugin = root / PLUGIN_REL
    expected = expected_files(root)
    # These files are maintained directly in the plugin, not generated.
    manual = {Path("README.md"), Path(".claude-plugin/plugin.json"), Path(".claude-plugin/icon.png")}
    actual = {p.relative_to(plugin) for p in plugin.rglob("*") if p.is_file() or p.is_symlink()}
    issues = []
    for relative in sorted(actual - expected.keys() - manual):
        issues.append(f"unexpected plugin file: {relative}")
    for relative in sorted(manual):
        if not (plugin / relative).is_file() or (plugin / relative).is_symlink():
            issues.append(f"missing or symlinked plugin file: {relative}")
    for relative, content in expected.items():
        target = plugin / relative
        if any(p.is_symlink() for p in [target, *target.parents]):
            issues.append(f"symlinked plugin path: {relative}")
        elif not target.is_file() or target.read_bytes() != content:
            if check:
                issues.append(f"stale or missing plugin file: {relative}")
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    issues = sync(check=args.check)
    if issues:
        raise SystemExit("\n".join(issues))
    print("ok: Claude plugin matches source skills")


if __name__ == "__main__":
    main()
