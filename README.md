# PageSend for Claude

Turn a report, dashboard, or small interactive app into a page you can share. Ask Claude to publish it privately in your PageSend workspace. When you need to change it, give Claude the page link and ask for an update. The link, audience, and saved records carry over.

## Connect in Claude Code

Run this command inside Claude Code using an account with access to the plugin repository.

```text
/plugin install pagesend --marketplace xjasonsong/pagesend-claude-plugin
```

Open `/mcp`, select PageSend, and sign in through your browser. Choose your workspace and review the permissions. The plugin requests permission to read and publish pages. You can also choose to stay connected between sessions. Manage or revoke a connection from your [PageSend account](https://pagesend.to/app/connections).

## Try it

- “Turn these project notes into a one-page report. Show me a draft.”
- “Publish this finished report privately and give me the link.”
- “Update the timeline on this PageSend page. Keep its link and audience.”

For an app with saved data, choose whether each viewer gets personal records, a group shares records, or a form accepts submissions. Configuring collections requires additional management permission. Changing a page’s audience also requires separate permission and your explicit request.

## What the plugin sends and runs

The plugin connects to the PageSend MCP server at `https://pagesend.to/mcp`. For a new publication, it sends page metadata and the finished files you select. To edit a page by link, it can retrieve the published files your connection is allowed to read. Small HTML pages up to 64 KiB can go directly through MCP.

For larger files in Claude Code, the bundled Python helper reads the selected HTML, ZIP, or static output folder, checks the files, and sends the snapshot to PageSend using a short-lived upload URL. It needs Python 3.12 or later on macOS or Linux. Snapshot files and retry information stay in a local directory outside the upload. You can also upload finished files in your browser. PageSend hosts the finished output. Any project build runs in your own environment.

[Publishing guide](https://pagesend.to/docs/publish-from-claude-code) · [Privacy](https://pagesend.to/terms#privacy) · [Terms](https://pagesend.to/terms) · [Support](https://pagesend.to/support)
