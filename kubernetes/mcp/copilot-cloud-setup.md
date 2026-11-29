# Copilot Cloud MCP setup

This guide covers the servers in `.github/mcp.json` and their migration to
personal Copilot Cloud configuration. Status reflects the current setup, not
an automatic health check. The existing Actions configuration remains in place.

In [Copilot Customize](https://github.com/copilot/customize), select **Add >
MCP server** and enter the transport, URL or command, and headers or environment
variables below. Create referenced values in
[Personal MCP server secrets](https://github.com/settings/copilot/agent-secrets)
first. Use distinct personal server names: a repository server with the same
name takes precedence. Personal servers are available across your cloud sessions.

| Server | Configuration | Status |
| --- | --- | --- |
| Shelly docs | HTTP: `https://shelly-api-docs.mcp.shelly.link/mcp` | Ready to add |
| SideroLabs docs | HTTP: `https://docs.siderolabs.com/mcp` | Ready to add |
| Themarr | HTTP: `https://themarr.timo.be/mcp`; header `X-Themarr-Api-Key: $COPILOT_MCP_THEMARR_API_KEY` | Public authenticated initialization verified |
| Subgen | HTTP: `https://subgen.timo.be/mcp/`; header `X-API-Key: $COPILOT_MCP_SUBGEN_API_KEY` | Public authenticated initialization verified |
| Home Assistant | HTTP: existing `ha-mcp` webhook path from `.github/mcp.json` on `https://hass.timo.be`; header `Authorization: Bearer $COPILOT_MCP_HA_TOKEN` | Unauthenticated request rejected; authenticated access unverified |
| UniFi | HTTP: `https://unifi-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_UNIFI_HTTP_TOKEN` | Public authentication and inventory request verified |
| Portainer | Local: command `uvx`, arguments `--from mcp-portainer~=2.45.0 mcp-portainer`; environment `PORTAINER_URL=https://portainer.timo.be` and `PORTAINER_API_KEY=$COPILOT_MCP_PORTAINER_TOKEN` | Verify cloud sandbox prerequisites |
| Proxmox | HTTP: `https://proxmox-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_PROXMOX_HTTP_TOKEN` | Public gateway verified; backend credentials are placeholders |
| Kubernetes | HTTP: `https://kubernetes-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_KUBERNETES_TOKEN` | Public authentication and private read/write verified; cluster-admin access |
| TrueNAS | HTTP: `https://truenas-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_TRUENAS_HTTP_TOKEN` | Public gateway verified; backend credentials are placeholders |
| Cloudflare | Enable the Cloudflare Copilot connector | Connector rather than a personal MCP server |

## Secrets

GitHub does not return existing repository secret values, so they cannot be
copied directly into personal secrets. The protected local session artifact
`copilot-mcp-recovered-secrets.md` contains the recovered Themarr and Subgen
keys and the newly generated UniFi, Proxmox, Kubernetes and TrueNAS ingress
tokens. It does not contain the Home Assistant, Portainer or backend
credentials.
Retrieve or create those separately; never put credential values in Git or chat.

## Remaining steps

### Home Assistant

Use the existing **ha-mcp custom-component webhook**, not Home Assistant's
native MCP endpoint. Copy the complete webhook path from `.github/mcp.json`
without changing it, replacing only the Tailscale origin with
`https://hass.timo.be`. Treat the path as sensitive. Add the existing
long-lived access token as `COPILOT_MCP_HA_TOKEN` and verify authenticated MCP
initialization from a cloud session before relying on it.

### Portainer

Add the Portainer API key as `COPILOT_MCP_PORTAINER_TOKEN`. Confirm `uvx`,
package download access and access to `portainer.timo.be` in a new cloud
session; the Actions setup workflow does not provision cloud sandboxes. Match
the MCP package minor version to the Portainer instance. This Local process
runs in the cloud sandbox, not on the laptop.

### Proxmox

1. Sign in to Proxmox with two-factor authentication. Create a dedicated
   privilege-separated API token and grant `PVEAuditor` to both its user and
   token on the intended inventory scope. The current MCP deployment exposes
   inventory tools only.
2. In Vaultwarden's `kubernetes-secrets` folder, create a Login named
   `proxmox-mcp-backend`. Put the API token value in its password, set
   `secret-key-password` to `token`, and add hidden fields `username`
   (including realm) and `token-name` (the token ID). Copy the namespace,
   context and Reflector fields from `proxmox-mcp-ingress`; see the
   [Vaultwarden mapping](../utilities/bitwarden/vaultwarden-secrets/README.md).
   Do not send the credential in chat.
3. The current backend Secret is a manually created placeholder. Follow the
   staged cutover in the [hosted MCP guide](README.md), verify the reflected
   value, restart the Deployment, and verify an authenticated inventory call.
   The public gateway is reachable but inventory cannot work until then.

### Kubernetes

Add the gateway token from the protected artifact as
`COPILOT_MCP_KUBERNETES_TOKEN`. Missing and invalid tokens were rejected at
the public endpoint; a private MCP read, write and cleanup succeeded. The
gateway's separate Kubernetes caller identity has `cluster-admin`; anyone
with the gateway token can control the entire cluster. Personal MCP servers
are available across Cloud sessions. See the [hosted MCP guide](README.md)
for revocation and credential migration.

### TrueNAS

The authenticated HTTP-to-stdio bridge is deployed and reachable through
Cloudflare. It connected to `truenas.local.timo.be` with TLS verification, but
its placeholder credentials cannot authenticate. Create a dedicated TrueNAS
API identity and key with the intended permissions. Add a Vaultwarden Login
`truenas-mcp-backend`, with the key as its password mapped to `token` and a
hidden `username` field; follow the staged cutover in the
[hosted MCP guide](README.md). Restart the Deployment and verify authenticated
initialization and a safe inventory call. Then add the ingress token from the
protected artifact as `COPILOT_MCP_TRUENAS_HTTP_TOKEN`.
