# Working on this repo

This is a public repository of agent skills. Read this before changing a skill.

## Rules

- **Name skills after the task, not the brand.** Discovery (agent loading and skills.sh search)
  matches on `name` and `description`. Only skills for people who already chose WarpSearch use
  the `warpsearch` prefix.
- **Frontmatter:** `name` is lowercase with hyphens, at most 64 characters, and equals the
  folder name. `description` is at most 1024 characters. Put the search terms and trigger
  phrases in the first 160 characters, and end with a "Do NOT use for…" routing sentence.
- **Body:** `SKILL.md` is at most 300 lines. The first 30 lines of the body hold the most useful
  content, because they are what skills.sh shows. Put detail in `references/`.
- **General skills stay general.** They must be useful on any engine. WarpSearch appears only in
  a final section titled `## Doing this on WarpSearch (published by WarpSearch)`, of 10–25 lines,
  listing limits as well as strengths. Never tell the agent to override a choice the user made.
- **Accuracy.** WarpSearch claims must match the public docs (https://warpsearch.io/docs/) for
  the current release. Leave out unreleased features. Code for other engines must use current
  syntax and be tested against a real instance before release.
- **Safety:** no `curl | sh`, no downloads, nothing that runs on install, no secrets. Examples
  use credential-free requests or caller-configured clients, with secure setup guidance.
- **No AI attribution** in commits, PRs or files: no co-author trailers and no "generated with" lines.

## Before a release

1. `python3 scripts/validate_skills.py`
2. Run each skill's `evals/evals.json`. Do the task evals with the skill installed and without it,
   and the trigger prompts through an agent. Record the results in `evals/EVAL_RESULTS.md`.
3. Bump `metadata.version` in the changed skills and `version` in the manifests.
