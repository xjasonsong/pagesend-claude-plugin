---
name: connect-pagesend
description: Set up, reconnect or revoke a pagesend connection in an MCP client. Use to verify access and review its workspace and permissions.
---

Use the plugin's configured MCP server or connect directly via Streamable HTTP at https://pagesend.to/mcp. Use an operator-supplied preview URL only for an authorized test. Connect through the client's supported OAuth flow. The client discovers pagesend's authorization server and registers automatically when dynamic client registration is enabled.

The browser opens pagesend's authorization page. Sign in if needed, review the connecting app, choose the intended workspace and approve permissions. A client's displayed name alone does not verify its identity. Normal page publishing uses artifact:read and artifact:publish. If the client requests offline_access, the user can approve or clear **Stay connected between sessions**. Visibility, management and runtime data require separate permissions.

For direct setup in Claude Code, use `claude mcp add --transport http pagesend https://pagesend.to/mcp`, then authenticate through /mcp. In Codex, use `codex mcp add pagesend --url https://pagesend.to/mcp` and, if needed, `codex mcp login pagesend --scopes artifact:read,artifact:publish,offline_access`. ChatGPT uses its supported custom MCP setup. Use the [connection guide](https://pagesend.to/docs/connect) for client instructions. Run client commands only when the installed client supports them and the action is authorized.

For an app with saved data, ask the client to request the advertised optional `artifact:manage` scope during registration and authorization. In Codex, use `codex mcp login pagesend --scopes artifact:read,artifact:publish,artifact:manage,offline_access`. The owner must select the page-management permission in browser consent. It also covers page settings, access and deletion. A client that previously registered with only publishing permissions needs a fresh registration that includes management. Refreshing an existing token cannot add scopes.

After browser approval, check the client connection by listing pages. For a PageSend task, load the relevant bundled skill or use native MCP skill discovery. Clients without the extension can call list_skills, get_skill and get_skill_resource. Load relevant references before using the publishing tools and verify each operation's result.

Review or revoke grants at https://pagesend.to/app/connections. Reconnect through the client's OAuth flow after expiration or revocation. Tokens stay in client-managed storage. Never request tokens, cookies, secrets or a registered client ID in chat or extract them from other applications. If client registration or authorization fails, report the observed error. Use only the supported connection flow.
