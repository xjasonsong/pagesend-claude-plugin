# Collection permissions

Page visibility, collection permissions and the agent's OAuth permissions are independent. PageSend verifies the current page, viewer and collection on every record operation.

## Configure a collection

After creating the private page identity, call `get_data_capabilities` and `list_collections`. Require enabled permissions version 2. Follow any continuation and preserve existing collection definitions and schema versions. Both tools require `artifact:manage` and return metadata.

Use a preset returned by the deployment or configure Read, Add, Edit and Delete explicitly. Explain who can do each action. Use `define_collection` for a new collection. Supply permissions version 2, all four permissions, declared fields, bounded limits, the acknowledged public actions and a durable idempotency key.

For an explicitly requested change to existing shared permissions, use `preview_collection_permissions`. Explain the effect on existing records. Apply through `update_collection_permissions` using the exact preview target, policy digest, review digest, public-action acknowledgments and retry key. A stale digest requires a fresh preview after resolving the conflict. Shared policy edits preserve schema and audience. Personal and receipt-only permissions are fixed.

`get_collection_access` reports advisory access. A creator-dependent result applies only to the current record's signed-in creator. Confirm success from the returned policy and continue to enforce current Read permissions when showing data.

## Permissions and presets

The six audiences are none, owner, members, authenticated, anyone and creator. Members include the workspace viewer role. Authenticated means signed-in people with page access. Anyone includes anonymous visitors only on a current live public page. Creator means the signed-in original record creator and is unavailable for Add.

| Preset | Scope | Read | Add | Edit | Delete |
| --- | --- | --- | --- | --- | --- |
| Personal notes | Viewer | Creator | Authenticated | Creator | Creator |
| Team workspace | Shared | Members | Members | Members | Owner |
| Private response form | Shared | Owner | Anyone | Owner | Owner |
| Public feedback board | Shared | Anyone | Anyone | Owner | Owner |

Custom shared collections default to owner-only for every action. Viewer scope isolates each person's records. Receipt-only scope permits submission and keeps responses unreadable to everyone. Use a shared private response form when owners must read submissions.

Public page viewing and anonymous Add are separate from anonymous Read, Edit and Delete. Acknowledge each public action the user authorized. Anyone Edit or Delete allows visitors to change or remove other visitors' records. Creator access depends on server-derived identity. Anonymous visitors cannot claim creator rights. Keep public and private fields in separate collections.

## Saved records and retries

Use `pagesend.data.submit` for new shared records. The receipt contains the server-generated key. Reading it back requires both current Read and `data:read`. Keyed creation in shared collections requires unconditional shared Read. A `SERVER_KEY_REQUIRED` result means use server-keyed submission for the intended workflow.

Preserve request keys and payloads on retries. Seed bounded values only when explicitly requested for an unpublished page. Seeding requires the owner, `artifact:manage`, `data:write`, and collection Add. Publishing preserves saved records and permissions. See the [runtime guide](runtime.md) for query, editing and conflict behavior.
