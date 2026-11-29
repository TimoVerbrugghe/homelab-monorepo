# Hosted MCP servers

For the complete personal Cloud registration list and outstanding steps, see
[Copilot Cloud MCP setup](copilot-cloud-setup.md).

The `mcp` Kustomization installs UniFi Network, Proxmox and Kubernetes MCP.
UniFi and Proxmox expose only `/mcp` through Traefik. Kubernetes MCP has no
Service or ingress; use a local `kubectl port-forward` for administrative work.
Do not bind the server identity to `cluster-admin` or store a cluster-admin
credential in personal Copilot settings: personal MCP servers are available
across all of your Cloud sessions.

## Provision credentials

Create separate Vaultwarden Logins using the
[Vaultwarden mapping](../utilities/bitwarden/vaultwarden-secrets/README.md).
Sync the Secrets into `shared-credentials` and reflect each only into `mcp`.

| Secret | Keys | Value source |
| --- | --- | --- |
| `unifi-mcp-controller` | `username`, `password` | Dedicated local UniFi account; the server verifies the controller's publicly trusted certificate |
| `unifi-mcp-ingress` | `token` | Fresh random bearer token (at least 32 printable characters) |
| `proxmox-mcp-backend` | `username`, `token-name`, `token` | Dedicated Proxmox identity and privilege-separated API token with `PVEAuditor` on the intended inventory scope |
| `proxmox-mcp-ingress` | `token` | Fresh random bearer token, distinct from both the Proxmox API token and the UniFi bearer token |

Both deployments require their Secrets at startup. UniFi disables mutations
via its tool policy, and Proxmox exposes only inventory tools. Enforce these
permissions on the backend identities too. After rotating a Secret, restart
the corresponding Deployment; environment variables are not updated in
running containers.

## Add to Copilot Cloud

Use **Add > MCP server** in [Copilot Customize](https://github.com/copilot/customize)
with Streamable HTTP. Create the gateway tokens in
[Personal MCP server secrets](https://github.com/settings/copilot/agent-secrets)
and reference them in the `Authorization` header:

| Server name | URL | Header value |
| --- | --- | --- |
| `homelab-unifi` | `https://unifi-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_UNIFI_HTTP_TOKEN` |
| `homelab-proxmox` | `https://proxmox-mcp.timo.be/mcp` | `Bearer $COPILOT_MCP_PROXMOX_HTTP_TOKEN` |

If public DNS or the Cloudflare tunnel does not already route these hosts to
Traefik, configure that route before adding either server. From outside the
LAN, verify that an unauthenticated MCP `initialize` returns `401`, then
initialize with the bearer token and call an inventory tool. Do not copy
backend credentials into Copilot or migrate the old Actions configuration
until the new route works.

For Home Assistant, use the existing **ha-mcp custom-component webhook**, not
the native Home Assistant MCP endpoint. Copy the webhook path from
`.github/mcp.json` and replace its Tailscale origin with
`https://hass.timo.be`; keep the existing bearer-token header. Confirm an
authenticated MCP initialization works through that public address before
switching. Treat the webhook path as sensitive.

Portainer can instead use a personal **Local** server: command `uvx`,
arguments `--from mcp-portainer~=2.45.0 mcp-portainer`, and environment
variables `PORTAINER_URL=https://portainer.timo.be` and
`PORTAINER_API_KEY=$COPILOT_MCP_PORTAINER_TOKEN`. This runs inside the cloud
sandbox, not on the laptop, and requires `uvx`, package access, and a
reachable Portainer API there; verify those prerequisites in a cloud session.
The MCP server's minor version should match the Portainer instance.

Kubernetes MCP uses the caller's Kubernetes bearer token, with authorization
enforced by Kubernetes RBAC. The server ServiceAccount has no additional RBAC
grants. For occasional remote changes, prefer reviewed GitHub PRs and the
existing deployment workflow; do not register this private endpoint in
Copilot Cloud.
