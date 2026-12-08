---
name: connect-pagesend
description: Set up, reconnect or revoke a pagesend connection in an MCP client. Use to verify access and review its workspace and permissions.
---

Use the PageSend connection configured by the plugin. For a direct MCP connection, the Streamable HTTP endpoint is `https://pagesend.to/mcp`. The client discovers the authorization server and registers through its OAuth flow.

## Connect a workspace

1. Open the client's MCP connection settings and select PageSend. In Claude Code, use `/mcp`. The [connection guide](https://pagesend.to/docs/connect) has setup details for users connecting directly.
2. In the browser, have the user verify the connecting app, sign in to PageSend and select their workspace. A display name alone does not establish a client's identity.
3. Request `artifact:read` and `artifact:publish` for publishing. If the client requests `offline_access`, the user chooses whether to **Stay connected between sessions**.
4. After approval, call `list_artifacts` for the selected workspace to verify access. A successful empty list is valid for a new workspace.

## Additional permissions

Request additional permissions only for an action the user asks for. Changing a page's audience requires `artifact:visibility`. Creating collections or managing their permissions requires `artifact:manage`. Explain that management also covers page settings, access and deletion. Runtime record access has its own scopes and collection rules.

For additional permissions, the client must request the scope during registration and authorization, and the owner must select the corresponding permission in browser consent. If the original registration omitted a required scope, start a fresh registration and authorization in the client. Refreshing a token preserves its existing scopes.

## Reconnect or revoke

The user can review or revoke a connection in [PageSend account settings](https://pagesend.to/app/connections). If a grant expires or access is revoked, reconnect through the client's OAuth flow. If that fails, report the error shown by the client and keep credentials in client-managed storage. Never request tokens, cookies, secrets or a registered client ID in chat, or extract them from another application.
