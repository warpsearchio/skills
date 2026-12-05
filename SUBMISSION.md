# Claude directory submission

## Listing fields

| Field | Value |
|---|---|
| Type | Plugin bundle |
| Permanent slug / plugin name | `warpsearch` |
| Title | WarpSearch - Full-Text & Vector Search |
| Tagline / manifest description | Build full-text, vector and hybrid search for apps |
| Full description | `plugins/warpsearch/README.md` |
| Recommended categories | Developer tools; Data & analytics |
| Repository | https://github.com/warpsearchio/skills |
| Plugin path | `plugins/warpsearch` |
| Version | 0.1.2 |
| MCP connector URL | https://api.warpsearch.io/mcp |
| Documentation | https://warpsearch.io/docs/agents |
| Privacy policy | https://warpsearch.io/privacy |
| Support | https://warpsearch.io/contact |
| Terms of service | https://warpsearch.io/terms |
| Icon | Manifest-relative PNG, displayed in the plugin README |

The manifest's `keywords` cover the requested application development, full-text, vector,
hybrid, RAG, migration, serverless, commerce, website, management, performance and advanced
retrieval intents. Its `metadata.categories` records the requested categories; custom metadata
does not guarantee that the directory applies them. Select categories in the portal if offered.
The plugin README explains these capabilities and their limits without changing the routing of the
four engine-neutral skills.

## Distribution folder

Submit `plugins/warpsearch`, not the repository root. The root marketplace points to this
folder. It contains the plugin manifest and icon, a listing README, the license, and exact
copies of skill Markdown. Repository scripts, evaluations, contributor instructions and
other clients' manifests are not part of the installed plugin.

After changing source skills, run `python3 scripts/build_plugin.py`, then
`python3 scripts/validate_skills.py`. The latter rejects drift and unexpected distribution
files. Keep the generated files committed: the portal reads GitHub, not a local build.
The build script runs only during development, never on installation.

The December 5 portal report also flagged download-and-run documentation and image paths
mentioned by development scripts. The distribution excludes those scripts, skill installation
commands now link to upstream setup instructions, and images appear only as listing metadata
and Markdown images. The `icon` and `privacyPolicyUrl` notices explicitly require no action;
keep both listing fields. Local checks cannot establish portal approval.

## Remaining publication blockers

- **Remote service OAuth:** the hosted MCP endpoint currently offers anonymous registration
  followed by API-key authentication. The optional sensitive plugin setting makes that flow
  usable in Claude Code; it is not OAuth and does not satisfy the directory's authenticated
  connector requirement. Implement and deploy OAuth in the gateway/web services, then test
  connection, consent, account selection, token refresh and revocation in Claude.
- **Authenticated tool testing:** enumerate and exercise the authenticated tools using an
  authorized test account, verify titles and read/write/destructive annotations, and test
  access boundaries. Anonymous `tools/list` checks do not cover those tools.
- **Portal review:** validate the exact published commit in the developer portal, supply the
  support contact and accurate data-handling/retention answers, resolve findings, and complete
  review before publication. Neither local validation nor this file claims directory approval.
- **Release evidence:** consult `evals/EVAL_RESULTS.md` for task, routing and live-engine
  coverage. Response evaluations are not proof that every reference example runs on an engine.

## Credential handling and review

The submitted plugin declares its MCP connection only in its manifest. It passes the sensitive
user-provided `api_key` as `X-API-Key`; an empty value preserves anonymous registration.
The repository-root `.mcp.json` remains credential-free for other clients and is not shipped
in the Claude plugin.

Examples show credential-free request bodies or accept clients configured by the calling
application. Setup guidance uses dedicated application keys and a secret store; examples do
not read credentials from the user's machine. The plugin continues to use sensitive
`userConfig` for its own authentication. Re-validate the new commit in the portal to confirm
that the credential findings are resolved.

## Submission sequence

1. Complete the service and release checks above.
2. Use the Claude organization that should own WarpSearch's listings, with an eligible paid
   account and a connected GitHub account that can push to this repository.
3. Submit the remote server as an **MCP connector** first. Then submit `plugins/warpsearch` as a
   **Plugin bundle** from the same organization, referencing the same MCP URL, and pair them.
4. Validate the intended release commit. Review the listing drawn from the manifest and README,
   enter the requested categories if supported, and complete the data-handling questions.
5. Submit for review and publish only after the required approval. Bump versions for updates.

## Sources

- [Plugin structure and client support](https://claude.com/docs/plugins/build)
- [Plugin manifest and configuration](https://code.claude.com/docs/en/plugins/manifest-reference)
- [Plugin pre-submission checklist](https://claude.com/docs/plugins/pre-submission-checklist)
- [Submitting a plugin](https://claude.com/docs/plugins/submit)
- [Paired plugin and connector submissions](https://claude.com/docs/directory/publish)
- [Connector authentication and submission](https://claude.com/docs/connectors/building/submission)
- [Developer portal](https://claude.ai/directory/manage)
