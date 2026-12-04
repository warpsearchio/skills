#!/usr/bin/env python3
"""Lint the skills in this repo. Exit 1 on any error. Standard library only."""
import json
import re
import sys
from pathlib import Path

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
MANIFESTS = [".claude-plugin/marketplace.json", ".claude-plugin/plugin.json",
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
    for p in ROOT.rglob("*"):
        if p.is_dir() or ".git" in p.parts or p.suffix not in {".md", ".json", ".py", ".yml", ".yaml"}:
            continue
        if p == Path(__file__).resolve() or p.name == "AGENTS.md":  # AGENTS.md states the rules
            continue
        text = p.read_text(errors="ignore")
        for rx, why in BANNED:
            if rx.search(text):
                err(p, f"banned content: {why}")


def check_manifests(skill_names):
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
        if m.endswith("marketplace.json"):
            listed = set()
            for plugin in data.get("plugins", []):
                for s in plugin.get("skills", []):
                    if not (ROOT / s / "SKILL.md").exists():
                        err(p, f"plugin {plugin['name']} lists missing skill {s}")
                    listed.add(Path(s).name)
            for s in skill_names - listed:
                err(p, f"skill {s} is not in any plugin")


def main():
    dirs = sorted(d for d in SKILLS.iterdir() if d.is_dir())
    for d in dirs:
        check_skill(d)
    check_banned()
    check_manifests({d.name for d in dirs})
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} error(s)")
        sys.exit(1)
    print(f"ok: {len(dirs)} skills")


if __name__ == "__main__":
    main()
