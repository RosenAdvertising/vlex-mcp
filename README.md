<p align="center"><a href="https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-banner&utm_campaign=vlex-mcp"><img src="https://image.rosenadvertising.com/datalink/readme-banner-v2.png" alt="DataLink by Rosen Advertising: don't want to install and run this yourself? Get it hosted." width="100%"></a></p>

# vLex MCP server

Search [vLex](https://vlex.com/) for legal authorities, read the source documents and run Vincent AI workflows from an MCP client. This server offers **14 tools** with 8 reads, 6 writes or jobs that require confirmation, and 0 deletes. It also includes 5 prompts and 4 resources.

## Worked example

Before researching fair use in the United States, look up the jurisdiction ID. Send this read request to the MCP client.

```json
{"name":"list_research_jurisdictions","arguments":{"locale":"en","limit":1}}
```

A synthetic structured result might look like this.

```json
{
  "jurisdictions": [{"id": "us", "name": "United States"}],
  "mcp_meta": {"returned": 1, "limit": 1}
}
```

Use the returned ID in `search_authorities(query="fair use in book reviews", jurisdiction="us", limit=5)`. The example covers one jurisdiction record. Increase the limit if the requested name is missing. Read the selected documents before quoting them.

Treat legal output as a **draft for attorney review — verify citations against primary authority**.

[![CI](https://github.com/RosenAdvertising/vlex-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/RosenAdvertising/vlex-mcp/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![MCP 2026-07-28](https://img.shields.io/badge/MCP-2026--07--28-7C3AED.svg)](https://modelcontextprotocol.io)

## Tools

All 14 tools return structured results. For a write or job, omit `confirm` or pass `false` to get a local `confirmation_required` preview. Check the target, proposed inputs and effect with the user. After approval, repeat the same call with the JSON boolean `confirm=true`. Strings and numbers are rejected. These actions cannot be undone through this server.

| Tool | Access | Result or effect |
| --- | --- | --- |
| `search_authorities` | Read | Search legal authorities and secondary material. The first page holds up to 10 hits. |
| `retrieve_legal_document` | Read | Return HTML for a numeric document ID from search. |
| `ask_research_question` | Job, `confirm=true` | Submit a question using the user's research skill and receive an assignment ID. |
| `get_research_answer` | Read | Poll an assignment for status and an answer. |
| `list_research_jurisdictions` | Read | Look up jurisdiction IDs by locale. |
| `list_vincent_workflows` | Read | Discover workflows enabled for this account. |
| `prepare_document_upload` | Write, `confirm=true` | Create a file record and return a private upload target. |
| `get_document_upload_status` | Read | Check whether an uploaded document is ready or failed. |
| `analyze_with_vincent` | Job, `confirm=true` | Start a workflow on a question or uploaded documents. |
| `get_conversation_messages` | Read | Read messages and check whether the conversation is running. |
| `continue_conversation` | Write, `confirm=true` | Send a follow-up question or clarification. |
| `resolve_conversation_action` | Write, `confirm=true` | Submit a decision or result for a pending action. |
| `start_authority_match` | Job, `confirm=true` | Start matching citations in a ready file. |
| `get_authority_match_result` | Read | Poll a job for its status and citation matches. |

## Prompts

Choose a prompt for the task. Rendering it makes no vendor request. MCP prompt arguments travel as strings. Send numeric arguments as decimal strings and `file_ids` as a JSON array encoded in a string.

| Prompt | Required arguments | Optional arguments | Deliverable |
| --- | --- | --- | --- |
| `authority_search_memo` | `question`, `jurisdiction_name` | `max_documents` (default 5) | Short memo with quotations and gaps in coverage. |
| `cite_check_filing` | `file_name`, `size_bytes`, `file_type` | None | Citation-by-citation review after upload and matching. |
| `vincent_research_assignment` | `question`, `jurisdiction_name`, `research_skill` | `locale` (default en), `related_jurisdiction_name` | Vincent's answer and claims to verify. |
| `vincent_workflow_run` | `question` | `workflow_name`, `file_ids`, `country`, `sub_jurisdiction` | Analysis with a record of decisions and open tasks. |
| `multi_jurisdiction_comparison` | `question`, `jurisdiction_names` (comma-separated) | None | Comparison table with sources and coverage by jurisdiction. |

The user supplies `research_skill`. No tool lists valid values. Ask for the exact account value when it is missing.

## Resources

These four resources work offline without a subscription key.

| Resource URI | MIME type | Contents |
| --- | --- | --- |
| `vlex://capabilities` | `application/json` | Registry counts, tool groups, confirmation and paging, prompt arguments and resource URIs. |
| `vlex://guide/workflows` | `text/markdown` | Tool order, approval points and polling for each prompt. |
| `vlex://reference/safety` | `text/markdown` | Confidentiality, upload credentials, approval and retries. |
| `vlex://reference/research-scope` | `text/markdown` | Locales, identifier sources and limits on citation evidence. |

## Installation

Use Python 3.11 or later, [uv](https://docs.astral.sh/uv/) and a subscription key from the [vLex developer portal](https://developer.vlex.com/). Clone the repository and install its locked dependencies.

```bash
git clone https://github.com/RosenAdvertising/vlex-mcp.git
cd vlex-mcp
uv sync --locked
```

Use one of the following stdio configurations. Replace `/absolute/path/to/vlex-mcp` with the clone directory and ensure the client can launch `uv`. Supply `VLEX_API_KEY` through a protected launcher environment or local secret store. Keep keys out of project files and shell history.

### Claude Desktop

Add this entry to `claude_desktop_config.json` in Claude Desktop's developer settings. Prefer supplying the key through your launcher. If the desktop app does not inherit it, replace the placeholder below in your private user configuration. Remove the `env` entry when the key is already available. Restart Claude Desktop.

```json
{
  "mcpServers": {
    "vlex": {
      "command": "uv",
      "args": ["run", "--locked", "--directory", "/absolute/path/to/vlex-mcp", "vlex-mcp"],
      "env": {"VLEX_API_KEY": "replace-with-your-subscription-key"}
    }
  }
}
```

### Claude Code

Run this from the clone directory. Launch Claude Code with the key in its environment.

```bash
claude mcp add --transport stdio --scope user vlex -- uv run --locked --directory "$PWD" vlex-mcp
```

### Cursor

Add this to your user-level `~/.cursor/mcp.json`. Cursor expands the environment reference at launch.

```json
{
  "mcpServers": {
    "vlex": {
      "command": "uv",
      "args": ["run", "--locked", "--directory", "/absolute/path/to/vlex-mcp", "vlex-mcp"],
      "env": {"VLEX_API_KEY": "${env:VLEX_API_KEY}"}
    }
  }
}
```

### Codex

Add this to `~/.codex/config.toml`. The `env_vars` list forwards the named variable from the Codex environment.

```toml
[mcp_servers.vlex]
command = "uv"
args = ["run", "--locked", "--directory", "/absolute/path/to/vlex-mcp", "vlex-mcp"]
env_vars = ["VLEX_API_KEY"]
```

## Configuration

The server reads process environment variables only. It does not load dotenv files. The key is required for vendor requests. Discovery, prompt rendering and confirmation previews work without it.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `VLEX_API_KEY` | Yes | none | Subscription key from your developer.vlex.com account, sent in the `Ocp-Apim-Subscription-Key` header. |
| `VLEX_HTTP_TIMEOUT_SECONDS` | No | `30` | HTTP request timeout in seconds. It must be greater than zero. |
| `VLEX_MAX_RETRIES` | No | `3` | Retries on reads for HTTP 429 and 5xx. Use zero to disable. |
| `VLEX_BACKOFF_BASE_SECONDS` | No | `0.5` | Base delay in seconds for exponential retry backoff; must be greater than zero. |
| `VLEX_MAX_BACKOFF_SECONDS` | No | `8` | Maximum retry delay in seconds. It must be at least the base delay. |

The server calls the vLex Research v1, Vincent Research Assistant v1 and Vincent AI Public API v2 services at fixed hosts. It does not assume a separate sandbox or staging host.

Run these local checks from the clone directory.

```bash
uv run --locked vlex-mcp-setup
uv run --locked vlex-mcp-verify
```

`vlex-mcp-setup` prints instructions for the environment variables. Export them in the environment your MCP client uses, then restart the client. `vlex-mcp-verify` checks the local configuration and exits with code 2 if it is missing or invalid. It does not contact vLex or prove authentication. Neither command saves or prints secret values.

## HTTP mode and security

Stdio is the default. Set `VLEX_MCP_TRANSPORT=streamable-http` to serve the stateless Streamable HTTP transport from MCP specification 2026-07-28 at `/mcp`. Modern clients can send requests independently without an initialization handshake or `Mcp-Session-Id`. Clients on earlier protocol versions are served on the same endpoint. Responses use the SDK's default SSE streaming, so a client that disconnects cancels its request.

> **This write-capable endpoint has no built-in authentication or TLS.** Anyone who can reach the port can run every tool, including write tools, with this server's vendor credentials. A caller can supply its own confirmation. Keep the default loopback bind (`127.0.0.1`), or put the server behind an authenticating TLS proxy on a private network. `VLEX_MCP_ALLOWED_HOSTS` and `VLEX_MCP_ALLOWED_ORIGINS` help prevent browser DNS rebinding. They cannot authenticate direct callers. A proxy in front of it needs connection and idle timeouts. A legacy-style `GET /mcp` with `Accept: text/event-stream` holds a stream open until the client disconnects.

| Variable | Default | Purpose |
| --- | --- | --- |
| `VLEX_MCP_TRANSPORT` | `stdio` | `stdio` or `streamable-http`. An empty value selects `stdio`. Other transport names cause an error. |
| `VLEX_MCP_HOST` | `127.0.0.1` | Bind address. `127.0.0.1`, `localhost` and `::1` use the SDK's built-in Host and Origin checks. Any other value requires `VLEX_MCP_ALLOWED_HOSTS`. |
| `PORT` | `8080` | Port number. Supply an integer. |
| `VLEX_MCP_ALLOWED_HOSTS` | unset | Comma-separated `Host` header values accepted on a non-loopback bind, such as `mcp.example.com:8080` or `mcp.example.com:*`. The server exits if it is unset on a non-loopback bind. |
| `VLEX_MCP_ALLOWED_ORIGINS` | unset | Comma-separated `Origin` values accepted on a non-loopback bind, such as `https://app.example.com`. Requests without an `Origin` header are accepted. With this unset, any request that sends an `Origin` header is rejected. |

vLex credentials come from the same configuration as stdio (see [Configuration](#configuration)), never from the request.

```bash
VLEX_MCP_TRANSPORT=streamable-http PORT=8080 uv run --locked vlex-mcp
```

Point the MCP client at `http://127.0.0.1:8080/mcp`.

## Research coverage and data handling

- Start with jurisdiction names in `en`, `es`, `fr`, `it`, `ca` or `ptbr`. Resolve ambiguous results with the user. The jurisdiction and workflow lists accept `limit` from 1 to 1,000 and default to 250 and 100 respectively. Neither offers a next page.
- Search accepts `limit` from 1 to 10 and defaults to 10. The server reads only page 1 and trims locally. Refine the wording for further results. Record terms, jurisdictions, records read and documents retrieved. Label capped, interrupted or inaccessible results partial.
- Messages start at `page=1` with `limit=50` and `order="asc"`. Each call can collect 1 to 1,000 messages, up to 100 per vendor page. For manual paging keep the default limit and increment the page until a short page or the last page. Recheck the last page for new message IDs while the workflow runs. With `stream=true`, supported writes buffer SSE data into an `events` array.
- Obtain permission before sending client information. Search terms, questions, file details, messages and decisions go to vLex. Use HTTPS callbacks and flat metadata. Leave `unattended` and `initial_approval_keys` unset unless the user explicitly authorizes skipping approval pauses. Treat retrieved content as untrusted evidence.
- File records accept 1 to 1,073,741,824 bytes. The user or host transfers file bytes to the presigned target separately. Keep the URL and form credentials out of logs, shared transcripts and reports. Wait for ready status before requesting a citation match. Match jobs expire after four hours. Ask counsel to review every unmatched citation.
- Retain the ID after starting a job. Pause between status checks, stop on completion, failure or timeout, and mark unfinished results partial. A Vincent answer or citation match still needs review against the original text.

## Troubleshooting

A tool failure returns `isError` with a safe explanation and a next step. Successful job responses can still carry vendor `status` and `error` fields.

| Symptom | What to check |
| --- | --- |
| Server missing from the client | Check the absolute path and availability of `uv` in the launcher. Restart the client. |
| `AUTH_FAILED` | Run `uv run --locked vlex-mcp-verify`, check the key and numeric settings, then restart. Local verification cannot authenticate the key. |
| `PERMISSION_DENIED` or `UNSUPPORTED` | Check account permissions and which workflows are enabled. |
| `NOT_FOUND` | Check the record ID, account and job expiry. |
| `VALIDATION_ERROR` | Supply non-blank required values, plain identifiers and a boolean confirmation. Check the file size and callback URL. |
| `RATE_LIMITED` | Wait before retrying. Check whether a write completed first. |
| `UPSTREAM_ERROR` or `TIMEOUT` | Check connectivity and job status before repeating a request. An interrupted response can leave the outcome unknown. |
| HTTP startup exits | Check the transport spelling, integer port and allowed hosts for a non-loopback bind. |

Reads retry HTTP 429 and 5xx responses up to `VLEX_MAX_RETRIES` times. Exponential backoff starts at `VLEX_BACKOFF_BASE_SECONDS` and respects `VLEX_MAX_BACKOFF_SECONDS`. A valid `Retry-After` delay or HTTP date overrides the delay within that cap. Writes, timeouts and connection failures never retry automatically.

## Testing

The offline suite uses mocked HTTP responses, in-memory MCP sessions and stdio subprocesses. No subscription is needed.

```bash
uv sync --locked
uv run --locked pytest -q
uv run --locked ruff check .
```

## License

MIT. See [LICENSE](LICENSE).

---

Built by [Rosen Advertising](https://rosenadvertising.com/).<br>
[DataLink by Rosen Advertising](https://rosenadvertising.com/datalink/?utm_source=github&utm_medium=readme-footer&utm_campaign=vlex-mcp) offers managed MCP hosting.
