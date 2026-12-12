# GitHub Copilot app customizations

Reinstall inventory for customizations **not already covered by**
[the homelab MCP README](README.md). This is documentation, not an executable
configuration or credential backup.

Sources: the app's session customization inventory, global
`~/.copilot/mcp-config.json`, `~/.copilot/settings.json`, installed-plugin
metadata in `~/.copilot/config.json`.
Enabled/disabled describes the inspected configuration, not successful
authentication. Organization-specific URLs and credentials are intentionally
excluded.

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
additional MCP servers in the session were attributed to them.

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
| `io-github-github-github-mcp-server` | HTTP: `https://api.githubcopilot.com/mcp/`; GitHub sign-in | Enabled |
| `io-github-microsoft-EnterpriseMCP` | HTTP: `https://mcp.svc.cloud.microsoft/admin`; organization access/sign-in | Disabled |
| `microsoftdocs-mcp` | HTTP: `https://learn.microsoft.com/api/mcp`; Microsoft Learn documentation | Enabled |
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
