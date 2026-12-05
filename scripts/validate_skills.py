#!/usr/bin/env python3
"""Lint the skills in this repo. Exit 1 on any error. Standard library only."""
import json
import os
import re
import sys
from pathlib import Path
from build_plugin import PLUGIN_REL, sync

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
WS_SECTION = "## Doing this on WarpSearch (published by WarpSearch)"
BRANDED = {"warpsearch"}  # skills for people who already chose WarpSearch
BANNED = [
    (re.compile(r"curl[^\n|]*\|\s*(ba|z)?sh\b"), "pipe-to-shell install"),
    (re.compile(r"\bwget\b"), "download command"),
    (re.compile(r"\bdn_[A-Za-z0-9]+_"), "config-file key format (use ws_...)"),
    (re.compile(r"\bws_[0-9A-Za-z]{49}\b"), "something that looks like a real API key"),
    (re.compile(r"Co-Authored-By|Generated with|claude\.ai/code", re.I), "AI attribution"),
]
PLUGIN_MANIFEST = str(PLUGIN_REL / ".claude-plugin/plugin.json")
MANIFESTS = [".claude-plugin/marketplace.json", PLUGIN_MANIFEST,
             ".cursor-plugin/plugin.json", ".mcp.json", "gemini-extension.json"]

errors: list[str] = []


def err(path, msg):
    errors.append(f"{path.relative_to(ROOT)}: {msg}")


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    fm, body = m.group(1), text[m.end():]
    out, key, buf, folded = {}, None, [], False
    for line in fm.splitlines():
        top = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if top and not line.startswith(" "):
            if key:
                out[key] = " ".join(buf).strip() if folded else "\n".join(buf).strip()
            key, val = top.group(1), top.group(2)
            folded = val in (">", ">-", "|", "|-")
            buf = [] if folded else [val.strip().strip('"')]
        elif key:
            buf.append(line.strip())
    if key:
        out[key] = " ".join(buf).strip() if folded else "\n".join(buf).strip()
    return out, body


def check_skill(d: Path):
    f = d / "SKILL.md"
    if not f.exists():
        return err(d, "missing SKILL.md")
    text = f.read_text()
    fm, body = frontmatter(text)
    if fm is None:
        return err(f, "missing YAML frontmatter")
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != d.name:
        err(f, f"name '{name}' must equal folder name '{d.name}'")
    if not NAME_RE.match(name) or len(name) > 64:
        err(f, "name must be lowercase-hyphenated, at most 64 chars")
    if not desc:
        err(f, "missing description")
    elif len(desc) > 1024:
        err(f, f"description is {len(desc)} chars (max 1024)")
    if "do not use" not in desc.lower():
        err(f, "description should end with a 'Do NOT use for ...' routing sentence")
    if "compatibility" in fm and len(fm["compatibility"]) > 500:
        err(f, "compatibility over 500 chars")
    lines = text.count("\n") + 1
    if lines > 300:
        err(f, f"SKILL.md is {lines} lines (max 300)")
    if name not in BRANDED:
        if "warpsearch" in desc.lower():
            err(f, "general skill description must not name WarpSearch")
        if WS_SECTION not in body:
            err(f, f"general skill must end with '{WS_SECTION}'")
        else:
            section = body.split(WS_SECTION, 1)[1]
            n = len([l for l in section.strip().splitlines()])
            if n > 25:
                err(f, f"WarpSearch section is {n} lines (max 25)")
            if "warpsearch" in body.split(WS_SECTION, 1)[0].lower():
                err(f, "WarpSearch mentioned outside its labelled section")
    # referenced files exist
    for ref in set(re.findall(r"`(references/[\w./-]+\.md)`", body)):
        if not (d / ref).exists():
            err(f, f"references missing file {ref}")
    for ref in (d / "references").glob("*.md") if (d / "references").exists() else []:
        if f"references/{ref.name}" not in body:
            err(ref, "reference file is not mentioned in SKILL.md")
    # evals
    ev = d / "evals" / "evals.json"
    if not ev.exists():
        err(d, "missing evals/evals.json")
    else:
        try:
            data = json.loads(ev.read_text())
            if data.get("skill_name") != name:
                err(ev, "skill_name does not match")
            if len(data.get("evals", [])) < 3:
                err(ev, "need at least 3 evals")
            t = data.get("triggers", {})
            if len(t.get("should_trigger", [])) < 5 or len(t.get("should_not_trigger", [])) < 3:
                err(ev, "need >=5 should_trigger and >=3 should_not_trigger prompts")
        except json.JSONDecodeError as e:
            err(ev, f"invalid JSON: {e}")


def check_banned():
    # Prune local tooling/state before traversal, including sandbox mounts.
    # Filtering rglob results still descends into those directories.
    excluded = {".git", ".agents", ".codex", ".aws", ".claude", "__pycache__", ".venv", "node_modules"}
    for directory, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in excluded]
        for name in files:
            p = Path(directory) / name
            if p.suffix not in {".md", ".json", ".py", ".yml", ".yaml"}:
                continue
            if p == Path(__file__).resolve() or p.name == "AGENTS.md":
                continue
            text = p.read_text(errors="ignore")
            for rx, why in BANNED:
                if rx.search(text):
                    err(p, f"banned content: {why}")


def check_manifests(skill_names):
    manifests = {}
    for m in MANIFESTS:
        p = ROOT / m
        if not p.exists():
            err(p, "missing manifest")
            continue
        try:
            data = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            err(p, f"invalid JSON: {e}")
            continue
        manifests[m] = data

    plugin = manifests.get(PLUGIN_MANIFEST, {})
    marketplace = manifests.get(".claude-plugin/marketplace.json", {})
    plugin_root = ROOT / PLUGIN_REL
    plugin_path = ROOT / PLUGIN_MANIFEST
    marketplace_path = ROOT / ".claude-plugin/marketplace.json"
    version = plugin.get("version")
    if plugin.get("name") != "warpsearch":
        err(plugin_path, "permanent plugin name must be warpsearch")
    if not version:
        err(plugin_path, "missing version")
    for name in ("displayName", "description", "license", "privacyPolicyUrl", "icon"):
        if not plugin.get(name):
            err(plugin_path, f"missing listing field {name}")
    icon = (plugin_root / plugin.get("icon", "")).resolve()
    if not icon.is_relative_to(plugin_root.resolve()) or not icon.is_file():
        err(plugin_path, "icon must be a file inside the plugin")
    for name in (".cursor-plugin/plugin.json", "gemini-extension.json"):
        if manifests.get(name, {}).get("version") != version:
            err(ROOT / name, "version must match Claude plugin version")
    if marketplace.get("metadata", {}).get("version") != version:
        err(marketplace_path, "version must match Claude plugin version")

    # A dedicated plugin excludes repository tooling and other client manifests.
    entries = marketplace.get("plugins", [])
    if len(entries) != 1:
        err(marketplace_path, "expected one combined plugin")
    for entry in entries:
        if entry.get("name") != plugin.get("name") or entry.get("source") != f"./{PLUGIN_REL}":
            err(marketplace_path, "entry must reference the dedicated plugin by its permanent name")
        if entry.get("strict") is False:
            err(marketplace_path, "plugin must use the default strict manifest handling")
        if any(key in entry for key in ("skills", "mcpServers", "commands", "agents", "hooks")):
            err(marketplace_path, "declare components in the plugin, not the marketplace entry")
    if plugin.get("skills"):
        err(plugin_path, "use default skills/ discovery for the combined bundle")
    if not skill_names:
        err(plugin_path, "bundle has no skills")

    public_server = manifests.get(".mcp.json", {}).get("mcpServers", {}).get("warpsearch", {})
    configured_server = plugin.get("mcpServers", {}).get("warpsearch", {})
    for path, server in ((ROOT / ".mcp.json", public_server), (plugin_path, configured_server)):
        if server.get("type") != "http" or server.get("url") != "https://api.warpsearch.io/mcp":
            err(path, "WarpSearch MCP must use the public HTTPS Streamable HTTP endpoint")
    if public_server.get("headers"):
        err(ROOT / ".mcp.json", "portable config must preserve anonymous registration")
    if configured_server.get("headers") != {"X-API-Key": "${user_config.api_key}"}:
        err(plugin_path, "use only the user-supplied API key; an empty Bearer header breaks registration")
    key = plugin.get("userConfig", {}).get("api_key", {})
    if key.get("type") != "string" or key.get("sensitive") is not True:
        err(plugin_path, "API key must be a sensitive string")
    if key.get("default") != "" or key.get("required", False):
        err(plugin_path, "API key must be optional and empty by default for registration")


def main():
    dirs = sorted(d for d in SKILLS.iterdir() if d.is_dir())
    for d in dirs:
        check_skill(d)
    check_banned()
    check_manifests({d.name for d in dirs})
    errors.extend(sync(ROOT, check=True))
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} error(s)")
        sys.exit(1)
    print(f"ok: {len(dirs)} skills")


if __name__ == "__main__":
    main()
