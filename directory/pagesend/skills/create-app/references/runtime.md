# Static app runtime

Use the PageSend bridge injected into the isolated app frame. Wait for `pagesend.ready` before data or navigation. Package relative assets with the app. Follow the [collection permissions guide](data-access.md) before implementing persistence.

## Read and query

Use `pagesend.data.get` with the collection and record key to read one record. It returns a readable record or null.

Use `pagesend.data.query` with the collection name and an options object. The result contains `items` and `nextCursor`. Each record includes its key, value, ETag and schema version. Use the same filter, projection, ordering and total limit when requesting the next page, together with the returned cursor. A null cursor ends pagination.

| Option | Meaning |
| --- | --- |
| filter | A declared `field`, comparison `op` and typed `value`. Use an `args` list for `and` or `or` groups. |
| select | Declared fields to include in the result. |
| orderBy | Up to two declared numeric fields with asc or desc direction. |
| pageSize | One to 50 records per page. |
| limit | Total maximum records across the query. |
| cursor | The continuation from the preceding page. |

String and number filters support `eq`, `ne`, `gt`, `ge`, `lt` and `le`. Boolean and null filters support `eq` and `ne`. Use a page size of three and a descending timestamp field for a recent activity panel. Start a separate paginated query for a history view. PageSend applies current Read permissions before returning matching records. Show permission and network errors separately from an empty result.

The authenticated `query_records` MCP tool takes an artifact ID, collection and the same query options. It requires both `data:read` and collection Read.

## Add, edit and delete

`pagesend.data.submit` takes the collection, record value, schema version and an optional retry key. Prefer it for new shared records. Its receipt contains the server-generated record key. A private form can accept submissions without allowing the visitor to read them.

`pagesend.data.put` takes the collection, key, value, ETag, schema version and an optional retry key. Use a null ETag for authorized keyed creation. Shared keyed creation also requires unconditional shared Read. When PageSend returns `SERVER_KEY_REQUIRED`, use server-keyed submission. For edits, supply the current record ETag. Use the returned ETag and schema version for later edits. The returned record may be null when the writer lacks Read.

`pagesend.data.remove` takes the collection, key, current ETag and an optional retry key. It requires Delete. An acknowledged retry applies to the original record generation.

Keep the same key, payload and ETag when retrying an uncertain mutation. A retry key contains 16 to 96 ASCII letters, digits, underscores or hyphens. Start a new attempt after resolving an ETag conflict and preserve the user's draft. Every operation checks current viewer and collection access. Preview sessions are read-only.

## Pending work and routing

Use `pagesend.setSaveStatus` and `pagesend.setReloadReadiness` to mark pending edits and acknowledge saves. Mark reload as safe only after the app can restore its state. Preserve edits made after an earlier save started. Republishing preserves records and collection permissions.

Use `pagesend.location`, `pagesend.navigate` and `pagesend.subscribe` for app routing. Declare supported routes when uploading a single-page app and use an in-memory router. Ordinary multipage links use relative paths.
