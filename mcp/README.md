# Homelab MCP servers

Configure these servers in your client, not in this repository. For hosted
server operations and credential rotation, see the
[Kubernetes MCP guide](../kubernetes/mcp/README.md).

For additional plugin-provided and manually registered MCP servers in the GitHub
Copilot app, see the [Copilot customization inventory](copilot-app-customizations.md).

## Remote servers

All endpoints use Streamable HTTP. Gateway tokens come from the password of
the named Vaultwarden Login in `kubernetes-secrets`; they are distinct from
backend credentials.

| Server | URL | Authentication and source | Suggested Cloud secret |
| --- | --- | --- | --- |
| Bifrost (`copilot` key) | `https://bifrost-mcp.timo.be/mcp` | Bearer: virtual key, the `bifrost-secrets` password | `COPILOT_MCP_BIFROST_TOKEN` |
| Bifrost (operator key) | same endpoint | Bearer: virtual key, the `bifrost-operator-secrets` password | Keep in a trusted, private client |
| Shelly docs | `https://shelly-api-docs.mcp.shelly.link/mcp` | None | None |
| SideroLabs docs | `https://docs.siderolabs.com/mcp` | None | None |
| Tailscale docs | `https://tailscale.mcp.kapa.ai/` | OAuth sign-in when required by the endpoint | None |
| Themarr | `https://themarr.timo.be/mcp` | `X-Themarr-Api-Key`: `themarr-mcp-auth` key `API_KEY` | `COPILOT_MCP_THEMARR_API_KEY` |
| Subgen | `https://subgen.timo.be/mcp/` | `X-API-Key`: `subgen-mcp-auth` key `AGENT_API_KEY` | `COPILOT_MCP_SUBGEN_API_KEY` |
| Home Assistant | `https://hass.timo.be/<ha-mcp-webhook-path>` | Bearer: Home Assistant long-lived access token | `COPILOT_MCP_HA_TOKEN` |
| UniFi Network | `https://unifi-mcp.timo.be/mcp` | Bearer: `unifi-mcp-ingress` | `COPILOT_MCP_UNIFI_HTTP_TOKEN` |
| Proxmox | `https://proxmox-mcp.timo.be/mcp` | Bearer: `proxmox-mcp-ingress` | `COPILOT_MCP_PROXMOX_HTTP_TOKEN` |
| Kubernetes | `https://kubernetes-mcp.timo.be/mcp` | Bearer: `kubernetes-mcp-ingress` | `COPILOT_MCP_KUBERNETES_TOKEN` |
| TrueNAS | `https://truenas-mcp.timo.be/mcp` | Bearer: `truenas-mcp-ingress` | `COPILOT_MCP_TRUENAS_HTTP_TOKEN` |
| Talos | `https://talos-mcp.timo.be/mcp` | Bearer: `talos-mcp-ingress` | `COPILOT_MCP_TALOS_HTTP_TOKEN` |
| Tailscale | `https://tailscale-mcp.timo.be/mcp` | Bearer: `tailscale-mcp-ingress` | `COPILOT_MCP_TAILSCALE_HTTP_TOKEN` |

Bifrost combines the homelab and public documentation servers into one
[Code Mode](https://docs.getbifrost.ai/mcp/code-mode) endpoint.

**The `copilot` and `homelab-operator` keys both reach every server and every
tool, including writes and deletes.** That covers the cluster, the hosts,
Home Assistant and the signed-in Google and Microsoft accounts. Treat either
key like your own administrator credential.

Sure uses a static bearer token upstream; its direct OAuth connection is
unchanged. Tailscale Docs requires
[one-time Bifrost sign-in](../kubernetes/mcp/README.md#tailscale-docs-oauth).
Google Workspace and [Microsoft personal](../kubernetes/mcp/README.md#microsoft-personal-oauth)
require consent in the Bifrost dashboard.

Bifrost exposes [UniFi Network, Protect and InnerSpace](../kubernetes/mcp/README.md#unifi).
Use `unifi` for Network, `unifi_protect` for camera metadata and events, and
`unifi_innerspace` for floor plan metadata. The direct UniFi endpoint above
still serves Network only. Access, Drive and Site Manager are not configured.

Some servers are only reachable through Bifrost and have no direct URL:

| Bifrost name | Covers |
| --- | --- |
| `arr` | Sonarr, Radarr, Prowlarr, TRaSH guides |
| `seerr` | Media requests |
| `jellyfin` | Jellyfin, with full administrator rights |
| `plex` | Plex |
| `qbittorrent` | Downloads |
| `mediastack` | Bazarr subtitles and Tracearr playback analytics |
| `gatus` | Service uptime and health |
| `traefik` | Traefik routers, services and TLS, read-only |
| `adguardhome` | DNS queries, statistics and filtering, read-only |
| `nextcloud` | Personal files, calendar, contacts, mail and more |
| `cloudflare` | Cloudflare account API, with the permissions granted at sign-in |
| `cloudflare_docs`, `microsoft_docs`, `deepwiki`, `context7`, `nixos_docs` | Documentation |
| `paypal` | PayPal account, including payments and refunds, after sign-in |

See [media, Nextcloud, Cloudflare and docs servers](../kubernetes/mcp/README.md#media-nextcloud-cloudflare-and-docs-servers)
for setup.

Use the existing **ha-mcp custom-component** webhook path and keep it private.
The Subgen trailing slash is required. The Kubernetes token grants cluster-admin
access. Cloudflare security rules can block clients before they reach a server;
test an authenticated tool call from each intended client.

## Configure clients

- **Copilot Cloud:** In [Copilot Customize](https://github.com/copilot/customize),
  add each HTTP server with its URL and header. First add credentials in
  [personal MCP secrets](https://github.com/settings/copilot/agent-secrets),
  then reference them as `$COPILOT_MCP_<NAME>` in header values, for example
  `Authorization: Bearer $COPILOT_MCP_PROXMOX_HTTP_TOKEN`. Enable the
  Cloudflare connector separately.
- **VS Code:** Select the Copilot harness, open **Chat: Open Customizations** >
  **MCP Servers** > **Add Server**, and select **Global > Copilot Global**.
  Add the URL and header; use `${VARIABLE}` references and provide the values
  in the environment where the Copilot process runs. See the
  [MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).
- **GitHub Copilot app:** Open **Customize > MCP**, add a custom server, and
  enter the same URL and header. Existing Copilot CLI global servers are also
  available in the app. Manage installed servers under **Installed**.

If Bifrost is enabled in the session, you do not need to register its upstream
servers separately. Set `"deferTools": "never"` on the existing `bifrost` entry
in `~/.copilot/mcp-config.json` to keep its four tools visible without disabling
tool search globally. Start a new session after changing the client settings.
Disable duplicate registrations under **Customize > Installed**; keeping direct
Kubernetes and Talos disabled rather than deleting them gives you a fallback
when their endpoints are reachable but Bifrost is not.

Copilot discovers upstreams through `listToolFiles`, which advertises live
descriptions for the selected key, and reads their signatures with
`readToolFile`. No separate routing catalog is needed. Use `microsoft_personal`
for personal Microsoft data, not work or school accounts.
`executeToolCode` approval covers the entire call, not each tool within it.
Do not grant standing approval to operator-key execution.

Personal configuration files are not secret stores. Do not commit credentials,
webhook paths, or populated headers. Check that the selected client actually
receives its secret and can call a read-only tool after setup.

## Local servers and connector

These are direct alternatives or separate integrations. Only Portainer is also
available through Bifrost; its local registration is optional.

| Server | Command and configuration |
| --- | --- |
| Bitwarden | `npx --yes --package=@bitwarden/mcp-server mcp-server-bitwarden`; unlock the local vault when prompted |
| Portainer | `uvx --from mcp-portainer~=2.45.0 mcp-portainer`; set `PORTAINER_URL=https://portainer.timo.be` and `PORTAINER_API_KEY` |
| Cloudflare | Use the Copilot connector and sign in |

Portainer requires `uvx`; Bitwarden requires Node.js and `npx`. Local processes
and credentials must be available on the execution host.
