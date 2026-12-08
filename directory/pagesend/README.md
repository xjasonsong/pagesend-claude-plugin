# PageSend for Claude

Turn project notes into a report, build a dashboard, or make a small interactive tool. Publish the result as a private PageSend page when you are ready. In a later conversation, give Claude the page link and ask for an update. Publishing a new version keeps the same link, audience, and saved records.

## Connect your workspace

Add PageSend from the Claude directory. Start a conversation, select the PageSend connection, and sign in through your browser. Choose a workspace and approve read and publish access. You can choose to stay connected between sessions or revoke access in [PageSend account settings](https://pagesend.to/app/connections).

## Try it

- “Turn these project notes into a one-page report. Show me a draft.”
- “Publish the finished report privately and give me the link.”
- “Update the milestones on this PageSend page. Keep its link and audience.”

## Files and permissions

The plugin uses the PageSend MCP server at `https://pagesend.to/mcp` to send publication metadata and the HTML you choose to publish. When you request an edit, it can read the authorized published files. Self-contained HTML up to 64 KiB can be published directly from the conversation. For larger pages or bundles with separate assets, [upload the finished files in PageSend](https://pagesend.to/app/new). To update a larger page, open that page in your library and upload its new version.

New pages start private. Sharing with a wider audience requires separate permission and your explicit request. Apps with saved data use separate permissions for configuring collections and reading or writing records.

[Documentation](https://pagesend.to/docs/connect) · [Terms of Service](https://pagesend.to/terms) · [Privacy policy](https://pagesend.to/terms#privacy) · [Support](https://pagesend.to/support)
