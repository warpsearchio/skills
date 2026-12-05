# Claude directory submission

## Listing fields

| Field | Value |
|---|---|
| Type | Plugin bundle |
| Permanent slug / plugin name | `warpsearch` |
| Title | WarpSearch - Full-Text & Vector Search |
| Tagline / manifest description | Build full-text, vector and hybrid search for apps |
| Full description | Opening six paragraphs of `README.md`, following the tagline |
| Recommended categories | Developer tools; Data & analytics |
| Repository | https://github.com/warpsearchio/skills |
| Plugin path | Leave blank: repository root |
| Version | 0.1.1 |
| MCP connector URL | https://api.warpsearch.io/mcp |
| Documentation | https://warpsearch.io/docs/agents |
| Privacy policy | https://warpsearch.io/privacy |
| Support | https://warpsearch.io/contact |
| Terms of service | https://warpsearch.io/terms |
| Icon | `.claude-plugin/icon.png` |

The manifest's `keywords` cover the requested application development, full-text, vector,
hybrid, RAG, migration, serverless, commerce, website, management, performance and advanced
retrieval intents. Its `metadata.categories` records the requested categories; custom metadata
does not guarantee that the directory applies them. Select categories in the portal if offered.
The README explains these capabilities and their limits without changing the routing of the
four engine-neutral skills.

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

Claude Code reads the root `.mcp.json` first and then the manifest's `mcpServers` override.
The same server name and URL produce one connection. The override passes only the sensitive
user-provided `api_key` as `X-API-Key`; an empty value preserves anonymous registration.
The portable `.mcp.json` remains credential-free for other clients.

Application examples read dedicated keys from environment variables, as required by this
repository. The skill explicitly prohibits discovering existing machine credentials for the
plugin. Anthropic's checklist can still hold environment-credential examples for review,
including documentation examples. Resolve that finding in the portal; do not claim that
secure plugin configuration alone clears it or silently remove the application examples.

## Submission sequence

1. Complete the service and release checks above.
2. Use the Claude organization that should own WarpSearch's listings, with an eligible paid
   account and a connected GitHub account that can push to this repository.
3. Submit the remote server as an **MCP connector** first. Then submit this root folder as a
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
