#!/usr/bin/env python3
"""Run paired response evals and blind routing with the installed Claude CLI.

Requires an authenticated Claude CLI. Uses its configured model, fresh sessions,
read-only tools and no MCP connections. Outputs stay outside the plugin. This
checks proposed implementations, not execution against live search engines.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import random
import subprocess
import tempfile

from validate_skills import ROOT, PLUGIN_REL, frontmatter


def invoke(prompt, directory, installed):
    command = [
        "claude", "-p", "--output-format", "json", "--no-session-persistence",
        "--setting-sources", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--permission-mode", "dontAsk", "--tools", "Read,Skill" if installed else "",
        "--allowedTools", "Read,Skill" if installed else "",
        "--settings", '{"autoMemoryEnabled":false,"syncClaudeAiSkills":false,"syncClaudeAiPlugins":false}',
    ]
    if installed:
        command += ["--plugin-dir", str(ROOT / PLUGIN_REL), "--add-dir", str(ROOT / PLUGIN_REL / "skills")]
    else:
        command += ["--disable-slash-commands"]
    result = subprocess.run(command, input=prompt, text=True, cwd=directory,
                            capture_output=True, timeout=300)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"CLI failed ({result.returncode}): {result.stderr[:500]}")
    if result.returncode or data.get("is_error"):
        raise RuntimeError(data.get("result", "CLI error"))
    return {"response": data["result"], "models": list(data.get("modelUsage", {})),
            "duration_ms": data.get("duration_ms"), "permission_denials": data.get("permission_denials", [])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(ROOT):
        parser.error("output must be outside the plugin")
    output.mkdir(parents=True, exist_ok=True)
    inputs = [Path(__file__).resolve()]
    inputs += sorted(p for p in (ROOT / PLUGIN_REL).rglob("*") if p.is_file())
    inputs += sorted(p for p in (ROOT / "skills").rglob("*") if p.is_file())
    snapshot = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    snapshot_path = output / "inputs.json"
    if snapshot_path.exists():
        if json.loads(snapshot_path.read_text()) != snapshot:
            parser.error("evaluation inputs changed; use a new output directory")
    elif list(output.glob("*.json")):
        parser.error("output contains results without an input snapshot; use a new directory")
    else:
        snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n")
    evaluations = [json.loads(p.read_text()) for p in sorted((ROOT / "skills").glob("*/evals/evals.json"))]
    jobs = [(data["skill_name"], case, installed) for data in evaluations
            for case in data["evals"] for installed in (False, True)]

    def run(job):
        name, case, installed = job
        label = f"{name}-{case['id']}-{'with' if installed else 'without'}"
        path = output / f"{label}.json"
        if path.exists():
            return label + " cached"
        prompt = (
            "Complete this search engineering task with concrete code and/or a practical proposal. "
            "This is an isolated response evaluation: no application files, credentials or live engines "
            "are supplied. State necessary assumptions, include implementation details where requested, "
            "and do not claim you executed code or changed services. Do not register an account, "
            "send messages, or access credentials. Keep the response under 1400 words.\n\n"
        )
        if installed:
            prompt += f"Use the installed warpsearch:{name} skill for this task.\n\n"
        prompt += case["prompt"]
        with tempfile.TemporaryDirectory(prefix="warpsearch-eval-") as directory:
            result = invoke(prompt, directory, installed)
        result.update(skill=name, case_id=case["id"], installed=installed, prompt=case["prompt"])
        path.write_text(json.dumps(result, indent=2) + "\n")
        return label + " complete"

    failures = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(run, job): job for job in jobs}
        for future in as_completed(futures):
            try:
                print(future.result(), flush=True)
            except Exception as error:
                failures.append(str(error))
                print(f"ERROR: {error}", flush=True)

    # Routing sees only names/descriptions and shuffled prompts, never answers.
    catalog = []
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        fm, _ = frontmatter(path.read_text())
        catalog.append({"name": fm["name"], "description": fm["description"]})
    catalog += [
        {"name": "frontend-design", "description": "Design and implement general web interfaces."},
        {"name": "postgres-tuning", "description": "Optimize database joins, execution plans and transaction performance."},
        {"name": "web-scraping", "description": "Extract content from websites into structured datasets."},
        {"name": "seo-audit", "description": "Improve website visibility in external search engines."},
    ]
    cases = [{"id": f"{data['skill_name']}:{kind}:{i}", "prompt": prompt}
             for data in evaluations for kind, prompts in data["triggers"].items()
             for i, prompt in enumerate(prompts)]
    random.Random(20261205).shuffle(cases)
    # Opaque IDs prevent the labels from revealing the expected skill.
    routing = [{"id": i, "prompt": case["prompt"]} for i, case in enumerate(cases)]
    prompt = ("Select the single best skill for each request, or null if none applies. "
              "Return JSON only, an array of {id, skill}. Do not solve the tasks.\nCATALOG:\n" +
              json.dumps(catalog) + "\nREQUESTS:\n" + json.dumps(routing))
    with tempfile.TemporaryDirectory(prefix="warpsearch-routing-") as directory:
        result = invoke(prompt, directory, False)
    result["cases"] = cases
    (output / "routing.json").write_text(json.dumps(result, indent=2) + "\n")
    print("routing complete", flush=True)
    if failures:
        raise SystemExit(f"{len(failures)} task runs failed; successful runs retained")


if __name__ == "__main__":
    main()
