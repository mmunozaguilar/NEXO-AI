# NEXO-AI MCP (experimental v0.4, stdio)

The read-only server supports the legacy MCP initialize/initialized, tools/list, tools/call and ping flow (2024-11-05 through 2025-11-25 negotiated versions). Newer protocol revisions or specific desktop clients are not certified. See [MCP tools specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).

Clone the repository, then configure your MCP client's stdio server list. Example JSON:

```json
{
  "mcpServers": {
    "nexo-ai": {
      "command": "python3",
      "args": [
        "/absolute/path/NEXO-AI/nexo_mcp.py",
        "--root", "/absolute/path/approved-corpus",
        "manual.md", "notes.txt"
      ]
    }
  }
}
```

On Windows substitute the appropriate Python executable and absolute paths. For TOML-configured clients use the same command and args array in their MCP server section. The operator must explicitly list allowed files relative to the chosen root. Dotfiles, directory traversal, escaping symlink targets and files outside the corpus are refused. The model cannot supply a file path, start a GPU or change data. Default response cap is 96,000 bytes; exceeding it returns an explicit error rather than truncation. Set `--max-bytes` deliberately or narrow the approved corpus.

Use `nexo_context` with question and optional mode adaptive/full. The tool is read-only, returns sources and a route; the connected assistant may send the result to its own service, so do not approve sensitive documents for a cloud client. No network requests are initiated by the server. No automatic client installation or account changes.

Protocol tests exercise negotiation, tool listing, call, invalid parameters, path rejection and output cap. Real-client interop is still to be validated. The standalone CLI supports CPU adaptive mode without configuration. The server also exposes `nexo_route` to resolve exact deterministic tasks; see [router documentation](router.md).

The v0.4 tool `nexo_progressive` performs CPU equivalence routing and suggests a next stage, but does not launch or invoke a model. For explicit local-backend usage see [progressive documentation](progressive.md).
