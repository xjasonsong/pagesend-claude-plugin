# Static app runtime

pagesend injects window.pagesend into its scripts-only isolated frame. Do not replace it or construct a parent message channel yourself. Await pagesend.ready before data or routing. Package relative assets; customer backend execution, arbitrary remote fetches, native form submission, browser History API routing, popups and service workers are unavailable.

Before generating persistent behavior, follow the capability and collection setup in [data access](data-access.md). Version2 uses independent Read/Add/Edit/Delete permissions. The page never implements its own authorization or supplies an artifact, subject or creator identity.

## Read, add, edit and delete

```js
await pagesend.ready;
const current = await pagesend.data.get("notes", "draft");
// Retain the whole attempt unchanged if acknowledgment is lost.
const attempt = {
  value: { text: "Updated text" },
  etag: current?.etag ?? null,
  schemaVersion: current?.schemaVersion ?? 1,
  retryKey: crypto.randomUUID()
};
const result = await pagesend.data.put(
  "notes", "draft", attempt.value,
  attempt.etag, attempt.schemaVersion, attempt.retryKey
);
// Acknowledged write: retain the ETag even when Read is not permitted.
const etag = result.etag;
const readableRecord = result.record; // DataRecord or null, never implied by Add/Edit.
await pagesend.setSaveStatus(false);
await pagesend.setReloadReadiness(true);
```

get(collection,key) returns a readable DataRecord or null when absent. list(collection,{limit,cursor}) returns {items,nextCursor}; limits are1–50 and each item has key,value,etag,schemaVersion,createdAt,updatedAt. The server filters creator-only records before pagination. Preserve permission/network errors visibly; they are not an empty list. There is no SQL, arbitrary query/filter expression or client-selected viewer.

put(collection,key,value,etag,schemaVersion,retryKey) requires Add when etag is null and creates only if absent. Personal viewer keyed creation uses its isolated viewer namespace. New keyed shared creation additionally requires unconditional shared Read and matching data:read authority; creator-dependent Read is not enough. Without that authority, SERVER_KEY_REQUIRED is returned before checking whether the supplied key exists. Prefer submit for new shared records; do not try other keys or broaden Read to bypass this result. A non-null current ETag requires Edit and updates only the existing record. It returns {receipt,etag,schemaVersion,record}. record is null without current Read permission; successful writing is not evidence of reading. Keep the returned ETag/schemaVersion for subsequent conditional writes. remove(collection,key,etag,retryKey) requires Delete and returns {deleted:true,key}. Stale ETags conflict; never silently fetch a fresh ETag and overwrite the user's or another person's work. put's sixth argument and remove's fourth argument are optional bounded retry keys with the same grammar as submit. Keep the same key, ETag and payload for an uncertain retry; generate a new key for a new edit or deletion. All keys are scoped to the current render, artifact, collection and operation, never a caller-selected identity. A successful delete retry acknowledges that original generation and must not delete a replacement record.

Anyone permissions can separately allow anonymous get/list, put creation, put editing and remove through the current live public-page render. A public page or anonymous Add never implies Edit/Delete. Creator requires sign-in, and anonymous visitors cannot claim ownership or use attachment operations. Previews never write. Every request and replay checks the current page, render and collection policy; changing access or disabling the feature can revoke a formerly allowed action.

## New shared records

Use submit as the standard creation path for shared collections, including private forms and creator-only shared data. Its receipt is the server-generated record key. Read back with get only when the current viewer has Read permission and matching data:read authority; an acknowledged submission does not grant either. Use put for known-key personal records, new shared records whose namespace the current caller can fully read, and permitted edits with a current ETag.

### Private shared form

A visitor with Add but no Read submits and receives a receipt only. Keep the private response and its fields out of the visitor's read path:

```js
await pagesend.ready;
const attempt = {
  retryKey: crypto.randomUUID(),
  value: { message: "Please contact me" }
};
const saved = await pagesend.data.submit(
  "contact_requests", attempt.value, 1, attempt.retryKey
);
const requestKey = saved.receipt;
```

### Creator-only shared notes

For a signed-in creator with Read permission and data:read authority, create with submit and then get using the returned key. Do not invent a shared key or widen Read to everyone:

```js
await pagesend.ready;
const attempt = {
  retryKey: crypto.randomUUID(),
  value: { text: "My shared-collection note" }
};
const saved = await pagesend.data.submit(
  "shared_notes", attempt.value, 1, attempt.retryKey
);
const note = await pagesend.data.get("shared_notes", saved.receipt);
```

## Server-keyed submissions

submit(collection,value,schemaVersion,retryKey) requires Add. It appends a server-keyed record in an allowed shared, personal or receipt-only collection and returns {receipt}. It does not return stored values or promise read/list permission. Receipt-only collections never permit reading or listing responses. Private forms that owners must read use the shared private-response-form preset.

An optional retryKey contains16–96 ASCII letters, numbers, underscores or hyphens. Keep the same key and value for retries of one submission after a lost acknowledgment. The server namespaces it to the current render, artifact, collection and operation; a changed value with the same key conflicts. Generate a new key for a new submission.

```js
// Keep this attempt while pending or uncertain; reuse it for the same retry.
const attempt = {
  retryKey: crypto.randomUUID(),
  value: { title: "My idea" }
};
const result = await pagesend.data.submit(
  "requests", attempt.value, 1, attempt.retryKey
);
```

## Pending work and routing

Preserve the latest returned ETag, schemaVersion and local draft. Mark save status dirty and reload readiness false while edits or requests are pending. If the user edits again during an in-flight save, that acknowledgment must not clear the newer draft. Keep drafts on permission, network and ETag failures. Signal safe reload only after work is acknowledged and the app can restore state. Report success after acknowledgment, never on a timer. Republishing or file rollback preserves saved records and collection permissions.

For routing use pagesend.location, pagesend.navigate(route) and pagesend.subscribe(listener). Declare supported SPA routes during upload and use an in-memory router. Ordinary multipage relative links navigate through the trusted shell. Preview actual behavior in the authorized runtime; opening HTML directly can check its visual fallback but does not verify saving, permissions or revocation.
