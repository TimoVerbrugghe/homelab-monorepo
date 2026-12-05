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

| Server | Configuration | Secret source | Status |
| --- | --- | --- | --- |
| Shelly docs | HTTP: `https://shelly-api-docs.mcp.shelly.link/mcp` | None | Ready to add |
| SideroLabs docs | HTTP: `https://docs.siderolabs.com/mcp` | None | Ready to add |
| Themarr | HTTP: `https://themarr.timo.be/mcp`; header `X-Themarr-Api-Key: $COPILOT_MCP_THEMARR_API_KEY` | Vaultwarden: `kubernetes-secrets` / `themarr-secrets`, key `API_KEY` | Public authenticated initialization verified |
| Subgen | HTTP: `https://subgen.timo.be/mcp/`; header `X-API-Key: $COPILOT_MCP_SUBGEN_API_KEY` | Vaultwarden: `kubernetes-secrets` / `subgen-secrets`, key `AGENT_API_KEY` | Public authenticated initialization verified |
| Home Assistant | HTTP: existing `ha-mcp` webhook path from `.github/mcp.json` on `https://hass.timo.be`; header `Authorization: Bearer $COPILOT_MCP_HA_TOKEN` | Manually retrieve or create a long-lived Home Assistant access token; the required token was not identified in Vaultwarden | Unauthenticated request rejected; authenticated access unverified |
| UniFi | HTTP: `https://unifi-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_UNIFI_HTTP_TOKEN` | Vaultwarden: `kubernetes-secrets` / `unifi-mcp-ingress`, password | Public authentication and inventory request verified |
| Portainer | Local: command `uvx`, arguments `--from mcp-portainer~=2.45.0 mcp-portainer`; environment `PORTAINER_URL=https://portainer.timo.be` and `PORTAINER_API_KEY=$COPILOT_MCP_PORTAINER_TOKEN` | Manually retrieve or create a Portainer API key; the required key was not identified in Vaultwarden | Verify cloud sandbox prerequisites |
| Proxmox | HTTP: `https://proxmox-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_PROXMOX_HTTP_TOKEN` | Vaultwarden: `kubernetes-secrets` / `proxmox-mcp-ingress`, password | Public gateway verified; backend credentials are placeholders |
| Kubernetes | HTTP: `https://kubernetes-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_KUBERNETES_TOKEN` | Vaultwarden: `kubernetes-secrets` / `kubernetes-mcp-ingress`, password | Public authentication and private read/write verified; cluster-admin access |
| TrueNAS | HTTP: `https://truenas-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_TRUENAS_HTTP_TOKEN` | Vaultwarden: `kubernetes-secrets` / `truenas-mcp-ingress`, password | Public gateway verified; backend credentials are placeholders |
| Talos Linux | HTTP: `https://talos-mcp.timo.be/mcp`; header `Authorization: Bearer $COPILOT_MCP_TALOS_HTTP_TOKEN` | Vaultwarden: `kubernetes-secrets` / `talos-mcp-ingress`, password | Public authentication and node reads verified; restricted read-oriented policy |
| Tailscale | Local: command `npx`, arguments `--yes --package=@hexsleeves/tailscale-mcp-server@1.3.4 tailscale-mcp-server`; environment below | Manually obtain a suitable OAuth client ID and secret; Vaultwarden `operator-oauth` is a candidate but its scopes are unverified | Local stdio startup verified; OAuth API access and Cloud execution unverified |
| Bitwarden | Keep the existing local laptop MCP configuration | No personal Cloud secret; retain local vault access | Official server is local-only; personal-vault Cloud migration is unsupported |
| Cloudflare | Enable the Cloudflare Copilot connector | Connector sign-in; no MCP secret listed | Connector rather than a personal MCP server |

## Secrets

Vaultwarden entries above were found in `kubernetes-secrets`; their current
values have not been independently compared with the live service credentials.
For Themarr and Subgen, the Login password is mapped to a Kubernetes Secret
key by the `secret-key-password` field. Gateway ingress tokens are distinct
from the Proxmox and TrueNAS backend credentials described below.

GitHub does not return existing repository secret values, so they cannot be
copied directly into personal secrets. The protected local session artifact
`copilot-mcp-recovered-secrets.md` contains the recovered Themarr and Subgen
keys and the newly generated UniFi, Proxmox, Kubernetes, TrueNAS and Talos ingress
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

### Talos Linux

Add the token from Vaultwarden Login `talos-mcp-ingress` (password), or its
protected recovery copy, as `COPILOT_MCP_TALOS_HTTP_TOKEN`. Register the HTTP
endpoint above using a distinct name such as `homelab-talos`. This is the
[official operational server](https://github.com/siderolabs/mcp-server),
separate from the SideroLabs documentation MCP.

The existing `upgrade-notification/talosconfig-secret` is reflected into `mcp`.
No Omni account or new Talos credential is needed. Calls must supply `nodes`,
for example `["william.local.timo.be"]`, and omit `cluster` to use direct Talos.
Public initialization, tool listing, node version and service reads succeeded;
missing/invalid tokens, machineconfig/secret reads and mutations were rejected.
The server reuses an `os:admin` certificate but enforces a read-oriented
allowlist; it does not expose the full admin API. See the
[hosted MCP guide](README.md#talos-configuration-and-policy) for rotation and
revocation.

### Tailscale

The portable `.mcp.json` uses a dotenv wrapper around
[HexSleeves' Tailscale MCP](https://github.com/HexSleeves/tailscale-mcp).
GitHub can supply environment secrets directly, so omit `dotenv-cli`,
`mcp-secrets.env` and the nested `npx` command. Add a personal **Local** server
named `homelab-tailscale` using the command and separate arguments above, with:

| Runtime environment variable | Value in Copilot Customize |
| --- | --- |
| `TAILSCALE_OAUTH_CLIENT_ID` | `$COPILOT_MCP_TAILSCALE_OAUTH_CLIENT_ID` |
| `TAILSCALE_OAUTH_CLIENT_SECRET` | `$COPILOT_MCP_TAILSCALE_OAUTH_CLIENT_SECRET` |
| `TAILSCALE_TAILNET` | `pony-godzilla.ts.net` |
| `TAILSCALE_ALLOWED_TOOL_RISK` | `read` |

Create those two personal secrets from an existing suitable OAuth client, or
create a dedicated client with read scopes covering the API operations you
want. Vaultwarden contains an `operator-oauth` Login with a `client_id` field
and password, but its suitability and scopes for this MCP are unverified.
Do not assume a client used for an operator or Actions runners has inventory,
DNS or policy permissions. The command requires Node 20+ and npm registry access.

API-backed tools call `https://api.tailscale.com` and do **not** require joining
the tailnet. CLI-backed tools (local status, connect/disconnect, ping, local
version and some exit-node changes) still require the Tailscale CLI and daemon;
do not rely on them in a Cloud sandbox without those prerequisites. Some tools
mix API and CLI operations, so availability is operation-specific.

The direct `npx` command initialized and listed tools locally with placeholder
OAuth values, proving the dotenv wrapper is unnecessary. This does not prove
OAuth authentication or GitHub Cloud execution. No real OAuth values were
available in this worktree, and none were recovered or transferred. Verify a
read-only device inventory call in a fresh Cloud session before relying on it.

### Bitwarden feasibility

The portable configuration runs `npx --yes --package=@bitwarden/mcp-server
mcp-server-bitwarden`. Downloading that package in a sandbox is technically
possible, but the [official server](https://github.com/bitwarden/mcp-server)
explicitly requires local-only operation and warns against cloud hosting,
containers, public servers or network exposure. Do not deploy a public bridge.

Personal-vault tools require Node 22+, the Bitwarden CLI, its authenticated
encrypted local state and `BW_SESSION`. A session key alone does not recreate
that state in an ephemeral sandbox. The server's native unlock flow requires
an OS GUI and refuses headless operation.

Organization API variables `BW_CLIENT_ID` and `BW_CLIENT_SECRET` support
organization administration, not personal-vault unlock; they are different
from CLI API-login variables `BW_CLIENTID` and `BW_CLIENTSECRET`. Organization
API credentials therefore do not solve this migration, and compatibility
with the self-hosted Vaultwarden organization API must not be assumed.

Keep personal-vault MCP access on the laptop. Continue using the existing
Vaultwarden-to-Kubernetes controller for hosted workload Secrets, without
exporting a master password, CLI state or `BW_SESSION` to GitHub. No Bitwarden
credentials were exported for this migration.
