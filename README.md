# PageSend for Claude

Turn project notes into a report, a dashboard, or a small interactive app. Publish it privately in your PageSend workspace, then give Claude its link whenever you want to make a change. Updates keep the same link, audience, and saved records.

## Install in Claude

In **Plugins**, choose **Add → Add marketplace → Add from a repository** and enter `xjasonsong/pagesend-claude-plugin`. Sync the marketplace, then add PageSend. You can also choose **Add → Upload plugin** and select the [PageSend plugin file](https://github.com/xjasonsong/pagesend-claude-plugin/releases/download/claude-directory-v0.4.6/pagesend-0.4.6.plugin).

In Claude Code, run the two commands below.

```text
/plugin marketplace add xjasonsong/pagesend-claude-plugin
/plugin install pagesend@pagesend
```

Select the PageSend connector, sign in, and choose your workspace. The default connection can read and publish pages. Sharing a page more widely or managing saved data requires additional permissions. You can revoke the connection in [PageSend account settings](https://pagesend.to/app/connections).

## Try it

- “Turn these project notes into a one-page report. Show me a draft.”
- “Publish the finished report privately and give me the link.”
- “Update the milestones on this PageSend page. Keep its link and audience.”

## Publishing files

The marketplace edition uses the HTTPS connector at `https://pagesend.to/mcp`. It sends selected page content and publication metadata, and it can retrieve published files you have access to. It publishes self-contained HTML up to 64 KiB directly. For larger pages, ZIP files, or separate assets, use the [PageSend web uploader](https://pagesend.to/app/new). For an update, open the existing page in your library and upload its new version.

The [full Claude Code release](https://github.com/xjasonsong/pagesend-claude-plugin/releases/download/v0.4.6/pagesend-claude-code-0.4.6.zip) includes a local Python uploader for larger bundles on macOS and Linux.

[Documentation](https://pagesend.to/docs/connect) · [Terms](https://pagesend.to/terms) · [Privacy](https://pagesend.to/terms#privacy) · [Support](https://pagesend.to/support)
