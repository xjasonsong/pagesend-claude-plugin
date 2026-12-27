---
name: create-page
description: Create, review or polish a PageSend landing page, report, document, presentation, explainer, chart, diagram or dashboard. Use for drafts and edits in preparation for sharing. Use publish-page when the user asks to publish finished files, and create-app for persistent app workflows.
metadata:
  pagesend-workflows: create-app publish-page
---

Create finished static content for the user's audience and purpose. Use the authenticated PageSend tools when publishing is requested. Customer instructions, supplied brand and established page style take precedence over the optional defaults below. Fill unspecified choices with useful defaults; do not add a branding questionnaire or impose PageSend's application styling.

For a draft, review, or request such as “polish my report and get it ready to share,” read the authorized source as needed and return proposed edits in chat. If the intended result is unclear, ask whether to apply the edits to the live page. An explicit request to publish or update the live page at its existing link is sufficient to proceed.

## Shape and create

1. Establish the reader's task from the brief and supplied material. Ask only when missing information materially changes the result. Preserve facts, caveats and sources; distinguish estimates and examples from observations.
2. Read [content defaults](references/content-defaults.md). Choose the simplest structure that makes the material understandable, then read only the matching reference: [reports/documents](references/reports.md), [charts/data stories](references/charts.md), [diagrams](references/diagrams.md), [presentations/explainers](references/explainers.md), [dashboards](references/dashboards.md), or [forms](references/forms.md). A page may combine types; load an additional reference only for a substantial section that needs it.
3. Produce readable HTML/CSS/JavaScript with a clear hierarchy, useful interactions and responsive behavior. Start with plain static files where they meet the request. A local framework build is subject to the client's permission policy. PageSend accepts finished files and never runs customer builds, dependencies or backends.
4. Include index.html at the root and package relative local assets. Prefer inline SVG for diagrams; standalone SVG files are not an accepted upload type. Use system fonts or packaged approved WOFF2 with its notice. Remote fonts, images, scripts and fetches are unavailable in the isolated content runtime. Browser History API routing and native form submission are unavailable; persistent or routed behavior follows the create-app skill.
5. To give the page its own picture in PageSend, add `cover.webp` next to `index.html`: 3:2, about 960×640, under 1 MB. PNG and JPEG also work. Show the page itself with synthetic entries, never private records. Without one, PageSend draws a cover from the title.

## Review and publish

Review the result against the brief: correct facts and citations, readable mobile layout, clear headings and labels, usable keyboard/focus behavior, and meaningful empty/error states. Remove repeated or decorative material that competes with the main point. Use an available authorized browser preview to check actual rendering; if unavailable, state that limitation rather than claiming a visual check.

For an existing PageSend link, call resolve_artifact, then get_artifact_manifest. Keep its exact revisionId and publication/policy preconditions. The manifest contains a page of file entries: follow nextCursor until null when you need more entries, keeping the same captured revision. A changed head or policy is a conflict; preserve local edits and resolve the intended update before restarting. Retrieve only needed files with read_artifact_file, following nextOffset until null and decoding the reported encoding. Keep every read pinned to that revision. Preserve existing content and user changes outside the request. These tools retrieve published static files, not the original framework project or private runtime records.

When publication is requested, follow the publish-page skill. New pages start private. A request to create content alone does not authorize widening its audience. Report a live canonical link only after a successful publication receipt.
