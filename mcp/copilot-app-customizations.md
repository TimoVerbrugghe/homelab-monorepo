# GitHub Copilot app customizations

Reinstall inventory for customizations **not already covered by**
[the homelab MCP README](README.md). This is documentation, not an executable
configuration or credential backup.

Sources: the app's session customization inventory, global
`~/.copilot/mcp-config.json`, `~/.copilot/settings.json`, installed-plugin
metadata in `~/.copilot/config.json`, and Agency's global configuration.
Enabled/disabled describes the inspected configuration, not successful
authentication. Organization-specific URLs and credentials are intentionally
excluded.

## Restore after reinstalling

1. Open **Customize > Installed** and check which plugins the app already
   provides. Install the missing plugins below through their original
   marketplaces or approved distribution.
2. Restore the organization-provided marketplace sources for `eui-marketplace`,
   `msx-mcp`, and `msx-partner-association`. Other registered marketplaces are
   `agency`, `agency-playground`, and `copilot-plugins`; enabled plugins also
   reference `awesome-copilot`. A marketplace name alone is not its source URL.
3. Under **Customize > MCP**, add the required manual servers. Existing
   Copilot global registrations are also available to the app. Local servers
   need their runtime and files on the execution host.
4. Add the connectors separately and sign in through the app. For installed
   MCP servers requiring authentication, use their **Sign in** action.
5. Preserve intentional disabled states and avoid duplicate registrations.
   Verify required servers with a read-only call; do not assume old sign-ins
   or local paths survive a reinstall.

## Plugin-provided MCP servers

Install the plugin rather than recreating each of its servers manually.
Plugin identifiers below preserve the configured marketplace names.

| Plugin / installation route | MCP server names | Observed state |
| --- | --- | --- |
| `msx-mcp@msx-mcp` | `action360`, `customer360`, `earnings`, `finhub`, `msx` | Enabled |
| `ai-sales-kit`, installed directly from a GitHub repository, without a marketplace identifier | `cxp`, `esxp`, `msxi`, `sales` | Enabled |
| `ai-sales-kit` | `agent365-calendartools`, `agent365-mail`, `agent365-meserver`, `agent365-sharepoint`, `agent365-teamsserver`, `agent365-wordserver`, `azure_learn_mcp`, `icm` | Disabled |
| `eui-account-iq@eui-marketplace` | `EUIBA` | Enabled; the session uses the plugin-provided registration |
| `azure@awesome-copilot` | `azure` | Enabled |
| `workiq@copilot-plugins` | `workiq` | Plugin enabled, MCP server disabled |

**EUIBA also exists in the manual global configuration.** Its active session
provenance is `eui-account-iq`, not that manual entry. Restore the plugin first;
add a manual EUIBA registration only if the plugin does not provide the needed
environment.

Other enabled customizations worth restoring are
`agency-gh-app-extensions@agency`, `github-security@awesome-copilot`,
`eui-pipeline-builder@eui-marketplace`,
`belux-seller-toolkit@eui-marketplace`, and
`msx-partner-association@msx-partner-association`. They were installed, but no
additional MCP servers in the session were attributed to them. The app also
listed `agency` and `agency-conversation-tracking`.

`dataverse@awesome-copilot` and `webwright@webwright` were disabled in global
settings; they are not required enabled plugins in this inventory.

## Manually registered MCP servers

These registrations are in the Copilot global MCP configuration. HTTP endpoints
below are public service endpoints or deliberately incomplete environment
placeholders, not secret-bearing URLs.

| Registration | Setup / runtime | Observed state |
| --- | --- | --- |
| `CLOUDIII_Dataverse` | HTTP: the CLOUD III Dataverse environment URL followed by `/api/mcp`; obtain the environment URL through the approved organization source and sign in | Disabled |
| `EUIBA` | HTTP: the EUIBA Dataverse environment URL followed by `/api/mcp`; prefer the plugin above | Duplicate manual entry; plugin supplies the enabled session server |
| `com-microsoft-microsoft-fabric` | Local: `dnx`, package `Microsoft.Fabric.Mcp`; requires .NET/DNX and the package's server-start arguments | Enabled |
| `fabric-iq` | HTTP: `https://api.fabric.microsoft.com/v1/mcp/fabricaihub/integrations/m365`; the registration includes an `X-Variants` header, whose setting must be restored from the service's setup guidance | Enabled |
| `FabricIQ` | HTTP: `https://fabriciq.svc.cloud.microsoft/v1/mcp/fabriciq`; distinct from the lowercase registration | Disabled |
| `powerbi-modeling-mcp` | HTTP: `https://api.fabric.microsoft.com/v1/mcp/powerbi/authoring` | Disabled |
| `io-github-github-github-mcp-server` | HTTP: `https://api.githubcopilot.com/mcp/`; GitHub sign-in | Enabled; separate from the app's built-in GitHub server |
| `io-github-microsoft-EnterpriseMCP` | HTTP: `https://mcp.svc.cloud.microsoft/admin`; organization access/sign-in | Disabled |
| `microsoftdocs-mcp` | HTTP: `https://learn.microsoft.com/api/mcp`; Microsoft Learn documentation | Enabled; overlaps the Learn connector below |
| `io-github-ChromeDevTools-chrome-devtools-mcp` | Local: `npx`, package `chrome-devtools-mcp`; Node.js and a supported browser | Enabled |
| `microsoft-playwright-mcp` | Local: `npx @playwright/mcp@latest`; Node.js and the browser runtime | Enabled |
| `io-github-microsoft-awesome-copilot` | Local: Docker image `ghcr.io/microsoft/mcp-dotnet-samples/awesome-copilot`, launched with `run -i --rm`; requires a working Docker runtime | Disabled |
| `whatsapp` | Local: Python virtual environment running `whatsapp-mcp-server/main.py` under `~/.local/share/whatsapp-mcp/`; restore the server/bridge installation and re-link WhatsApp as needed | Enabled |
| `msxi-snap` | Local: the MSXi Snap app executable, `mcp --data-dir`, and its local data directory | Enabled when inspected; optional, previously not required for the Mac reinstall |

The configured package/image versions and machine-specific paths are not
portable installation instructions. Use compatible publisher-supported
versions and update local executable/data paths after reinstalling.

The session additionally listed `io.github.microsoft/awesome-copilot` as a
disabled user registration. It was not in the inspected global MCP file, so
its installation source could not be verified; do not recreate it by guessing.

## App-provided and Agency servers

| Component | MCP server names | Reinstall note |
| --- | --- | --- |
| Copilot Browser | `browser-use` | Reported as built in; check the app-provided browser customization rather than adding a manual server |
| Computer Use | `computer-use` | Reported as built in; enable required macOS permissions if using it |
| GitHub Copilot | `github-mcp-server` | Built in; not the manually registered GitHub API server above |
| Agency watcher | `watch` | Enabled in the session and present in Agency's server catalog; restore Agency. The session labels it user configuration, but it is absent from the global MCP file |

The app also listed `excel-agent`, `powerpoint-agent`, and `word-agent` as
enabled plugins. Check their availability and Microsoft 365 account setup
in the reinstalled app; plugin presence does not establish a signed-in account.

Agency's older global server settings explicitly disable `calendar`, `engage`,
`gateway`, `graph`, `m365-copilot`, `m365-user`, `mail`, `msft-learn`, `onedrive`,
`planner`, `powerbi`, `sharepoint`, `teams`, and `word`. These are not additional
enabled servers to restore.

## Connectors

The following connector-backed services were exposed to this session.
Their identities are verified from tool descriptions; the app's generated
`cc-*` server identifiers are not reusable configuration names.

| Connector | Purpose / setup |
| --- | --- |
| Microsoft Learn | Documentation search, fetching pages, and code samples; overlaps `microsoftdocs-mcp`, so avoid restoring both unnecessarily |
| Work IQ / Microsoft 365 | Microsoft 365 search and enterprise entity operations; reconnect through the app with the appropriate organization account. This is separate from the disabled `workiq` plugin MCP |

Cloudflare was also exposed as a connector; its setup remains in
[the homelab MCP README](README.md), rather than being duplicated here.

This connector list covers the services verified in the session, not every
catalog entry or any unexposed/disabled account-level connector. Direct app UI
inspection was unavailable, so those additional account-level entries could
not be checked.
