---
name: connect-pagesend
description: Connect, reconnect or revoke PageSend in Claude. Use when a user needs to verify workspace access or recover a missing permission.
---

## Connect a workspace

Select PageSend in Claude's connector settings and continue in the browser. Have the user verify the connecting app, sign in and select the intended workspace. A display name alone does not establish a client's identity.

Publishing uses `artifact:read` and `artifact:publish`. Request `offline_access` for a renewable connection. The user can choose whether to stay connected between sessions. After approval, call `list_artifacts` for the selected workspace. An empty list is valid for a new workspace.

## Recover a missing permission

`INSUFFICIENT_SCOPE` identifies the missing permission in `error.fields.scope`. Check the active grant under Connections in PageSend. For the action the user requested, request the indicated permission through Claude's browser consent when the client supports it. A refresh preserves existing permissions. Request new authorization if the client's existing registration omitted the permission.

Audience changes require `artifact:visibility`. Collection setup and policy management require `artifact:manage`, which also covers page settings, access and deletion. Reading saved records separately requires `data:read` and collection Read. Request only the permissions required for the task.

### Recover collection access

Check the workspace and that the grant includes the management permission. For an older server that returns `NOT_FOUND`, check the same artifact with `get_artifact`. If that read fails, verify the page's identity, workspace and access. Use `get_data_capabilities` and `list_collections` for the original artifact after reconnecting. If Claude cannot request that scope, the page owner can manage the collection in the page's Data tab.

## Reconnect or revoke

Use Connections in PageSend to review or revoke a grant. If a grant expires or access is revoked, reconnect through Claude's browser consent. If the connection lacks refresh access, request a fresh authorization including `offline_access` and have the user review whether to stay connected between sessions. An initial successful tool call confirms access but cannot prove automatic renewal. If failures recur, report the error and whether refresh access was approved. Leave sign-in material in the service's authorization flow.
