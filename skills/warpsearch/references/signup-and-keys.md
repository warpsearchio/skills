# Sign-up, keys and roles

## The MCP sign-up flow

1. Connect to `https://api.warpsearch.io/mcp` **without** an `Authorization` header.
2. If registration is enabled, the server lists two tools:

| Tool | Arguments | Returns |
|---|---|---|
| `register` | `email` (required, from the user), `name`, `agent`, `role` (`admin` default, `editor`, `writer`, `viewer`) | `user_code` (shown as `XXXX-XXXX`) and `claim_token` (`wsclaim_...`) |
| `claim_registration` | `claim_token` | `status`: `pending`, `approved` (with `api_key`, shown once), `denied`, `expired` or `claimed` |

3. Show the user the `user_code` and tell them to look for the WarpSearch email. The email names
   the agent and repeats the code. The user checks the code, chooses **Create account and
   approve** (a new address confirms the email and sets a password), then picks the
   organization and role. They can lower the role you asked for. They need to be at least a
   writer in that organization.
4. Poll `claim_registration` only after the user says they're done, and then no more often than
   every 10 seconds.
5. If `register` answers `personal_email`, the server accepts only work addresses: ask the user
   for one and don't retry the same address.
6. Limits: a request expires after 60 minutes, and you get at least 10 minutes to claim after
   approval. Each address gets at most 3 sign-up emails an hour.

If the anonymous connection answers **401**, or lists no tools, self-registration is turned off.
The 401 response has a `Link` header pointing to the agent guide. Ask the user to sign up at
https://warpsearch.io and create a key in the console under **API keys**.

## Storing the key

- In the Claude Code plugin, use the sensitive `api_key` configuration field. It is passed to
  the server as `X-API-Key` and stored in the client's secure credential storage. Leave it
  blank for anonymous registration. A blank `X-API-Key` preserves anonymous access; a header
  containing `Bearer ` does not. Reconnect after changing the key.
- Never search for existing environment credentials or copy them into plugin settings. Ask
  the user to provide the credential through the client's secure configuration mechanism.
- For the user's application or a standalone REST script, have the user provision a dedicated
  key in `WARPSEARCH_API_KEY` or the project's secret store. Add the file to `.gitignore` if
  it is a `.env` file. Environment-based examples are application templates, not instructions
  to harvest credentials from the machine running the plugin.
- Keys look like `ws_` followed by 49 letters and digits. Secret scanners can match
  `\bws_[0-9A-Za-z]{49}\b`.
- The secret is shown only once. If it's lost, create a new key and delete the old one in the
  console.

## Auth header forms

| Form | Use |
|---|---|
| `Authorization: Bearer ws_...` | Default, for REST and MCP |
| `X-API-Key: ws_...` | When a client can't set the Authorization header |
| `Authorization: ApiKey ws_...` | Elasticsearch clients (`api_key="ws_..."`) |
| HTTP Basic: username `apikey` or empty, password `ws_...` | Solr clients and tools that only do Basic auth |

## Roles

| Role | Can |
|---|---|
| `viewer` | List and describe collections, search, count, translate queries, get documents by id, read usage |
| `writer` | Also index, replace and delete documents, and refresh |
| `editor` | Also create collections, change schemas, descriptions, labels, synonyms, rules and search settings |
| `admin` | Also delete collections, manage members and all keys |

MCP tools and error messages call the per-collection levels `monitor`, `read`, `write`,
`manage` and `admin`. A collection you have no role on answers `404`. Too low a role answers
`403 forbidden`.

Key rules: a key never outranks the person who created it, and it stops working if that
person leaves the organization. A key can't create other keys or invite people.

## Key per purpose

- **Agent key**: whatever role was approved. Use it for setup.
- **App search key**: `viewer`, created in the console, kept in the app's configuration.
- **Indexer key**: `writer`, for the sync worker or bulk loader.
